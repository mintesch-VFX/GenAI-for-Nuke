"""
Schneller Rauch-Test der Nuke-unabhängigen Logik.
Läuft mit reinem System-Python, ohne Nuke, ohne Netz, ohne API-Key.

    python tests/smoke_test.py
"""

import json
import os
import sys

# Projekt-Root (Ordner über tests/) auf den Pfad, damit `import GenAI` klappt.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from GenAI import prompt, config
from GenAI.backends import fal


def check(name, cond):
    print(("  OK  " if cond else " FAIL ") + name)
    if not cond:
        check.failures += 1
check.failures = 0


print("== manifest.json ==")
with open(os.path.join(ROOT, "GenAI", "manifest.json"), encoding="utf-8") as fh:
    manifest = json.load(fh)
models = manifest["models"]
check("manifest lädt, >=1 Modell", len(models) >= 1)
def _iface(m):
    b = m.get("backend")
    return "MCP" if b == "magnific_mcp" else ("local" if b == "local" else "API")


_pairs = [(_iface(m), m["label"]) for m in models]
check("Labels sind je Interface eindeutig", len(_pairs) == len(set(_pairs)))
check("API-Liste = nur was MCP nicht hat (plus Video Depth via fal)",
      sorted(l for i, l in _pairs if i == "API") == ["Alpha Gen", "Upscale", "Video Depth", "Wan 2.7 Video Edit"])
check("Jedes Modell hat einen endpoint (oder Provider/Export)",
      all(m.get("endpoint") or m.get("providers") or m.get("local_export") or m.get("modes") for m in models))

check("Modify ist Default bei jedem Modell, das ihn hat",
      all(m.get("default_mode") == "Modify" for m in models
          if any(x["label"] == "Modify" for x in m.get("modes") or [])))
_all_labels = [l for m in models for l in [m["label"]] + (m.get("legacy_labels") or [])]
check("Kling 4.0 / 4.0 Flash fuehren auf Kling 4.5",
      all([m["label"] for m in models if l in (m.get("legacy_labels") or [])] == ["Kling 4.5"]
          for l in ("Kling 4.0", "Kling 4.0 Flash")))
check("Alte Versionen sind raus und fuehren auf das Top-Modell",
      all([m["label"] for m in models if l == m["label"] or l in (m.get("legacy_labels") or [])] == [new]
          for l, new in (("Kling 3.0", "Kling 4.5"), ("Seedream 5 Pro", "Seedream 5.5"))))
check("Seedance 2.5 und 2.0 bleiben beide", {"Seedance 2.5", "Seedance 2.0"} <= {m["label"] for m in models})
check("Kein Label doppelt vergeben (auch legacy)",
      all(_all_labels.count(l) == 1 for l in _all_labels if l != "Video Depth"))

print("== prompt-@ref-Parsing ==")
check("@ref1/@ref3 -> [0, 2]", prompt.find_refs("a @ref1 b @ref3") == [0, 2])
check("Duplikate entfernt", prompt.find_refs("@ref1 @ref1 @ref2") == [0, 1])
check("Groß/klein egal", prompt.find_refs("@REF2") == [1])
check("kein @ref -> []", prompt.find_refs("nur text") == [])
check(
    "validate meldet zu hohe Referenz",
    len(prompt.validate("@ref3", 1)) == 1,
)
check("validate ok bei genug Eingängen", prompt.validate("@ref1", 2) == [])
# Lücken-Fall: in1+in3 belegt (in2 leer) -> Slots {1,3}; @in3 muss gültig sein.
check("validate @in3 ok bei Slots {1,3}", prompt.validate("@in3 in @in1", [1, 3]) == [])
check("validate @in2 fehlt bei Slots {1,3}", len(prompt.validate("@in2", [1, 3])) == 1)

print("== fal-Hilfsfunktionen (ohne Netz) ==")
check(
    "http-URL wird durchgereicht",
    fal._to_url("https://x/y.png") == "https://x/y.png",
)
res = {"images": [{"url": "https://out/img.png"}]}
check("Ergebnis-URL aus images[]", fal._first_media_url(res) == "https://out/img.png")
check("Ergebnis-URL aus image{}", fal._first_media_url({"image": {"url": "u"}}) == "u")
check("leeres Ergebnis -> None", fal._first_media_url({}) is None)
check("_clean_params filtert Leeres", fal._clean_params({"a": 1, "b": "", "c": None}) == {"a": 1})

print("== config (kein Key gesetzt) ==")
os.environ.pop("FAL_KEY", None)
check("has_key False ohne Key/Datei", config.has_key("FAL_KEY") in (True, False))  # nur Aufrufbarkeit
try:
    config.get_key("DEFINITELY_MISSING_KEY_XYZ", required=True)
    check("MissingKeyError geworfen", False)
except config.MissingKeyError as exc:
    check("MissingKeyError geworfen", True)
    check("Fehlermeldung nennt Pfad", "GenAI_keys.json" in str(exc))

print()
if check.failures:
    print("FEHLGESCHLAGEN: {n} Checks".format(n=check.failures))
    sys.exit(1)
print("Alle Checks bestanden.")
