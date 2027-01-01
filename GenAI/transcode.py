"""
transcode.py — eigenständiges Script: wandelt ein Video (mp4) in eine PNG-Sequenz.

Wird von einem Python mit OpenCV (cv2) ausgeführt — NICHT von Nukes Python (das
hat kein cv2). Bewusst ohne Abhängigkeit zum GenAI-Paket, damit es standalone läuft.

    python transcode.py <input.mp4> <out_dir> [target_fps]

Schreibt <out_dir>/frame.0001.png ... und gibt als letzte Zeile JSON aus:
    {"first": 1, "last": N, "count": N, "fps": 24.0, "native_fps": 24.0, "retimed": false, "bits": 16}

Mit target_fps (Comp-Framerate) wird zeitrichtig umgetaktet: Das Video wird mit
dem naechstliegenden Quellbild auf das Ziel-Raster gelegt (Bilder doppelt/ausgelassen),
damit ein 24-fps-Clip in einer 25/30-fps-Comp in Echtzeit statt zu schnell/langsam
laeuft. Ohne target_fps (oder bei gleicher Rate) bleiben alle Bilder 1:1 erhalten.

Qualitaet: Dekodiert wird bevorzugt mit ffmpeg (imageio-ffmpeg) nach 16 Bit pro Kanal, damit
10-Bit-Master (ProRes/HEVC) nicht auf 8 Bit fallen und beim Umrechnen YUV -> RGB nichts
gerundet wird. Ohne ffmpeg (oder wenn es scheitert) wie frueher 8 Bit ueber cv2.

Grund: Nukes mov-Reader indiziert manche h264-mp4s (z. B. von fal/Seedance) falsch
und sieht nur 1 Frame; eine PNG-Sequenz liest Nuke zuverlaessig.
"""

import json
import math
import os
import re
import subprocess
import sys
import tempfile

import cv2
import numpy as np

_FPS_TOLERANCE = 0.005  # 23.976 vs 24 gilt als gleich


class _WriteError(Exception):
    pass


class _FfmpegReader(object):
    """Liest ein Video Bild fuer Bild als 16-Bit-BGR. Gleiche read()-Form wie cv2.VideoCapture."""

    def __init__(self, path):
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        info = subprocess.run([exe, "-hide_banner", "-i", path], stdin=subprocess.DEVNULL,
                              capture_output=True).stderr.decode("utf-8", "replace")
        line = next((l for l in info.splitlines() if "Video:" in l), "")
        if not line or "rotat" in info:
            raise RuntimeError("no plain video stream")
        size = re.search(r"[ ,](\d{2,5})x(\d{2,5})[ ,\[]", line)
        self.w, self.h = int(size.group(1)), int(size.group(2))
        # Die YUV-Matrix kommt aus dem Farb-Tag der Datei; ohne Tag nimmt swscale BT.601 (wie cv2).
        # Ausnahme: ProRes in HD ohne Tag ist immer BT.709.
        untagged = not re.search(r"bt709|bt2020|smpte|bt470|fcc|gbr", line)
        matrix = ":in_color_matrix=bt709" if "prores" in line and untagged and self.h >= 720 else ""
        self._err = tempfile.TemporaryFile()
        self._p = subprocess.Popen(
            [exe, "-v", "error", "-i", path, "-map", "0:v:0", "-fps_mode", "passthrough",
             "-vf", "scale=flags=bicubic+accurate_rnd+full_chroma_int" + matrix,
             "-f", "rawvideo", "-pix_fmt", "bgr48le", "-"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=self._err)

    def read(self):
        n = self.w * self.h * 6
        buf = self._p.stdout.read(n)
        if len(buf) < n:
            return False, None
        return True, np.frombuffer(buf, np.uint16).reshape(self.h, self.w, 3)

    def release(self):
        self._p.stdout.close()
        code = self._p.wait()
        self._err.seek(0)
        msg = self._err.read().decode("utf-8", "replace").strip()
        self._err.close()
        if code != 0:
            raise RuntimeError("ffmpeg: " + msg[-300:])


def _write_frames(cap, out_dir, ratio, retime):
    """Alle Bilder als PNG schreiben (retime: auf das Ziel-Raster legen). Liefert die Anzahl."""
    count = 0   # geschriebene Bilder
    out_k = 0   # naechstes Ziel-Bild (0-basiert, nur bei retime)
    src_i = -1
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        src_i += 1
        # Ziel-Bild k zeigt das Quellbild round(k * native/target).
        repeat = 1
        if retime:
            repeat = 0
            while int(math.floor(out_k * ratio + 0.5)) == src_i:
                repeat += 1
                out_k += 1
        for _ in range(repeat):
            count += 1
            path = os.path.join(out_dir, "frame.%04d.png" % count)
            if not cv2.imwrite(path, frame):
                raise _WriteError("cannot write " + path + " (disk full?)")
    cap.release()
    return count


def main():
    if len(sys.argv) < 3:
        print(json.dumps({"error": "usage: transcode.py <mp4> <out_dir> [target_fps]"}))
        return 2
    mp4, out_dir = sys.argv[1], sys.argv[2]
    target_fps = None
    if len(sys.argv) > 3:
        try:
            target_fps = float(sys.argv[3]) or None
        except ValueError:
            target_fps = None
    os.makedirs(out_dir, exist_ok=True)

    cap = cv2.VideoCapture(mp4)
    if not cap.isOpened():
        print(json.dumps({"error": "cannot open " + mp4}))
        return 1

    native_fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
    retime = bool(target_fps) and abs(native_fps / target_fps - 1.0) > _FPS_TOLERANCE
    ratio = native_fps / target_fps if retime else 1.0   # Quell-Bilder pro Ziel-Bild

    bits = 16
    try:
        count = _write_frames(_FfmpegReader(mp4), out_dir, ratio, retime)
        if count == 0:
            raise RuntimeError("no frames from ffmpeg")
    except _WriteError as exc:      # Platte voll o. ae.: der 8-Bit-Weg wuerde genauso scheitern
        print(json.dumps({"error": str(exc)}))
        return 1
    except Exception as exc:
        sys.stderr.write("16-bit decode failed, using 8-bit cv2: {e}\n".format(e=exc))
        bits = 8
        count = _write_frames(cap, out_dir, ratio, retime)
    cap.release()

    if count == 0:
        print(json.dumps({"error": "no frames decoded"}))
        return 1
    print(json.dumps({
        "first": 1, "last": count, "count": count,
        "fps": target_fps if retime else native_fps,
        "native_fps": native_fps, "retimed": retime, "bits": bits,
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
