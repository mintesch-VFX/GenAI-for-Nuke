# GenAI for Nuke — Installation & Usage Guide

> **Purpose of this document.** This is a self-contained training source for the
> GenAI node, a native Foundry Nuke tool that generates images and video from inside
> the comp, through your own Magnific login or your own API keys. It is written to be fed into NotebookLM (or a
> similar tool) to produce a narrated training video. It contains two parts:
>
> - **Part 1 — Reference Guide:** everything about installing and using the node.
> - **Part 2 — Voice-Over Script:** a scene-by-scene narration you can record a
>   screen capture against, or let NotebookLM turn into a video overview.

---

# Part 1 — Reference Guide

## 1. What the GenAI node is

GenAI is a single node you add inside a Nuke comp. It sends the images or clips you
connect to it to a generative AI model, and loads the result straight back into your
script, already converted to your comp's color space. The default is **your own Magnific
login**: no API key, the credits of your account are used. Your own API keys are optional.

Key ideas:

- **Native and shot-aware.** Results and uploads are written next to your Nuke script
  in a `GenAI` folder, per shot.
- **Color accurate.** The look the model receives matches what you see in the Viewer,
  and the result is brought back into the comp's color space automatically. This works
  across Nuke versions and OCIO configs (ACES 2.0, ACES 1.x, or the legacy Nuke config).
- **Multi-model.** One node, several models. Only the models covered by your login or by
  an API key you entered appear in the Model dropdown.

## 2. Before you install — prerequisites

- **Nuke 14, 15, 16, or 17** (Python 3.10+). Tested on Nuke 15.2 and Nuke 17.0.
- **Any Python with Tkinter** to run the installer window (the standard system Python
  is fine — no extra packages needed just to install).
- **A Magnific account with credits** (see section 4). API keys are optional.
- **For video only:** a Python (not Nuke's) that has `opencv-python` and
  `imageio-ffmpeg` installed (see section 7). The installer can add them for you. Image generation does
  not need this.

### Getting Python (if you don't have it)

The installer is a small Python program, so you need Python on your machine. **Nuke's
own built-in Python does not count** — it's internal and not available as a normal
`python` command. Get a standard one:

**Windows**
1. Go to **python.org → Downloads** and click **Download Python 3.x**.
2. Run the installer and — this is the important part — tick **"Add python.exe to
   PATH"** at the bottom, then click **Install Now**.
   *Without that checkbox, neither `python install.py` in a terminal nor `install.bat`
   will work — it's the single most common mistake.*
3. Verify: open a terminal and run `python --version`. If it prints a version, you're set.

**macOS**
- Install from **python.org** as well (that installer includes Tkinter, which the
  installer window needs). Then run `python3 install.py` in Terminal. The `.bat` file
  is Windows-only.

> Use the **python.org** installer, not the Microsoft Store or Homebrew build — those
> sometimes ship without **Tkinter**, and the installer window won't open without it.

## 3. Installation (one time)

1. Get the repository: **Code → Download ZIP** on GitHub and unpack it, or
   ```
   git clone https://github.com/mintesch-VFX/GenAI-for-Nuke.git
   ```
2. Open a terminal in that folder and run the installer with any Python (on Windows you
   can double-click `install.bat` instead):
   ```
   python install.py
   ```
3. A small window titled **"GenAI — Installer"** opens. It:
   - copies the `GenAI` package into your `~/.nuke/` folder,
   - adds the **Nodes → GenAI** menu entry to your `~/.nuke/menu.py`,
   - installs the video helper packages if the box is ticked (section 7),
   - optionally stores your own API keys in `~/.nuke/GenAI_keys.json`,
   - optionally stores a **relative output path** worked out from one example shot
     (section 6).
4. *(Optional)* Set the **relative path**: pick one example `.nk` script and the base
   folder where its `GenAI` folder should live. The installer computes the offset between
   them so it applies to every shot automatically.
5. Click **Install**, then **restart Nuke**.

After restarting, the node lives under **Nodes → GenAI**. You can re-run `install.py` at
any time to change keys or paths.

## 4. Login and optional API keys

**The default is the Magnific login.** The first time you add a GenAI node, the setup
window opens by itself. Click **Anmelden** (log in) and confirm the code once in the
browser. You need a Magnific account with credits and nothing else. Each person uses their
own login. The session lasts about 30 days and renews itself while you use it. The
**Setup** button on the node opens the window again.

The dropdown right next to *Model* switches the model list between **MCP** (the Magnific
login, the default) and **API** (your own keys). API keys are only needed for these models:

| Key | Needed for | Where to get it |
|-----|------------|-----------------|
| `MAGNIFIC_API_KEY` | Wan 2.7 Video Edit | magnific.com → account → **API** |
| `FAL_KEY` | Video Depth via fal, file uploads for Wan 2.7 Video Edit | fal.ai → **Keys** (format `id:secret`) |
| `LTX_API_KEY` | Alpha Gen, Upscale | console.ltx.io (Developer Console) |

Enter them in the installer or in the setup window. They are stored locally in
`~/.nuke/GenAI_keys.json`. That file is personal, **do not share it.** Environment
variables of the same name also work and take priority over the file.

> With a fal key, your footage is uploaded to a public fal URL. Check that this is allowed
> before using client footage.

## 5. Using the node — step by step

1. **Add the node:** Nodes → GenAI. A `GenAI` node appears with four inputs,
   `in1`–`in4`.
2. **Pick a Model** from the dropdown. A **rights traffic light** shows next to it:
   🟢 cleared for use, 🟡 only with a proper contract, 🔴 not approved. Red-flagged models
   ask for confirmation before they run; no model in the current list is red.
3. **Pick a Mode** if the model has several. For video models that have it, **Modify** is
   the default: it changes existing footage and keeps its length and fps. Others are for
   example *Image → Video*, *Reference → Video* and *Text → Video*. The **Inputs** hint
   tells you what each connected input means for the current model and mode.
4. **Connect your inputs** to `in1`–`in4` as described by the hint (for example
   `in1` = footage, `in2` to `in4` = reference images).
5. **Write a prompt.** Refer to connected inputs with **`@in1`–`@in4`** (the alias
   `@ref1` also works). Example: *"Make `@in1` look like a rainy night."*
6. **Set the parameters** the model exposes: Aspect Ratio, Resolution, Duration, Quality.
   For modes that render `in1` as video, **Frame Range** picks the frames: *Input*,
   *Global* (Project Settings, default) or *Custom*. The clip is always whole seconds. The
   **Est. cost** line shows a price estimate for LTX models and otherwise tells you which
   account or key is billed.
7. **Optionally set an Output Folder.** Leave it empty to use the relative path from
   the installer, or an automatic `GenAI` folder next to your `.nk`.
8. **Press Generate.** The Status field shows progress and a running timer
   (rendering the inputs, sending them, generating, loading the result). When it finishes, the
   result is wired into the node in your comp's color space.

## 6. Where files go

Per generation the node uses this folder layout, resolved in this order:

1. the node's own **Output Folder** knob, if you set a fixed path;
2. the **relative offset** stored by the installer;
3. otherwise, automatically, a `GenAI` folder next to the `.nk`.

Result:
```
<shot>/GenAI/UPLOAD/     ← inputs sent to the API
<shot>/GenAI/DOWNLOAD/   ← results downloaded back
<shot>/GenAI/generation_log.txt   ← one line per run (time, model, params, prompt)
```

## 7. Video helper Python (video models only)

Video models need a Python (**not Nuke's**) that has these packages. The installer adds
them if the box is ticked; by hand it is:
```
pip install opencv-python imageio-ffmpeg
pip install fal-client      # only with a fal key
```
They are used to turn results into frame sequences and to encode guide and reference
videos. The frames for Nuke are written as 16-bit PNG. The node finds this Python
automatically via your `PATH`, common install locations, or the environment variable
`GENAI_CV2_PYTHON` pointing at such a `python.exe`. **Image-only workflows do not need
this.**

## 8. History and reproducing a generation

The node keeps a history of its recent generations:

- **Generation** dropdown plus **< Prev / Next >** to step through past results — each
  one loads back into the node for comparison.
- **Extract to Read** bakes the currently shown generation into a standalone Read node
  in your comp, so you can keep it and carry on.
- **Restore Settings** loads the shown generation's **model, mode, prompt, and
  parameters** back into the controls. It does **not** re-run — press Generate
  afterwards to reproduce or tweak it. (Only generations made from this version onward
  carry restorable settings; the node connections themselves are not restored, but the
  prompt with its `@in1` references tells you what went where.)

## 9. Troubleshooting

| Symptom | Cause / Fix |
|---------|-------------|
| **GenAI is not in the Nodes menu** | Restart Nuke after installing. Check that `~/.nuke/menu.py` contains the GenAI snippet. |
| **A model is missing from the dropdown** | Check the MCP / API dropdown next to *Model*. MCP models need the Magnific login, API models need their key. Press **Setup** on the node. |
| **"Not logged in to Magnific MCP"** | Press **Setup** on the node and log in again. |
| **"No Python with OpenCV ... found"** | Install the video helper packages (section 7) or set `GENAI_CV2_PYTHON`. |
| **"User is locked. Exhausted balance"** | Only with a fal key: your fal account is out of credit. Top up at fal.ai/dashboard/billing. |
| **Colors look off** | The node auto-matches the active Viewer transform; make sure your Viewer is set to the look you want *before* generating. |

## 10. Model overview

| Model | Interface | Type | Notes |
|-------|-----------|------|-------|
| GPT 2.6 | MCP | image | up to 4k, reference images |
| Nano Banana 3 | MCP | image | up to 8k, mode *Transparent (RGBA)* for cut-outs with alpha |
| Seedream 5.5 | MCP | image | up to 2k, reference images |
| Seedance 2.5 / 2.0 | MCP | video | 4-30 s / 4-15 s |
| Kling 4.5 | MCP | video | start and end frame, 3-45 s; Modify and Reference video run on Kling 4.0 |
| Gemini Omni 1.2 Flash | MCP | video | 3-15 s, up to 4K |
| MiniMax H3 | MCP | video | 5-15 s, up to 2K |
| HappyWan | MCP | video | 2-45 s, up to 1080p |
| Muse Video 2 | MCP | video | 4-30 s, 720p |
| Video Depth | MCP or API (fal) | video → depth | 8-bit video, or float EXR sequence for ZDefocus |
| Wan 2.7 Video Edit | API | video → video | 2-10 s |
| Alpha Gen | API (LTX) | video → matte | optional rough mask in the alpha of `in2` |
| Upscale | API (LTX) | video → video | 1080p, 4K or 8K |
| Generate Only | both | export | writes the inputs to a folder, no API call |

---

# Part 2 — Voice-Over Script (for a screen-recorded tutorial or NotebookLM video)

> Read the **NARRATION** lines aloud over the matching **ON SCREEN** action. Total
> runtime is roughly three to four minutes at a normal speaking pace. Keep the tone
> calm and instructional.

### Scene 1 — Intro (0:00–0:20)
**ON SCREEN:** A Nuke comp; the presenter adds a GenAI node and connects one image.
**NARRATION:**
"This is GenAI — a node that brings generative AI right into your Nuke comp. You
connect an image or a clip, write a prompt, and the result comes back into your script,
already in the right color space. It runs through your own
Magnific account. Let's set it up and make our first generation."

### Scene 2 — Getting Python & running the installer (0:20–1:05)
**ON SCREEN:** The python.org download page; the Python installer with the **"Add
python.exe to PATH"** checkbox highlighted; then a terminal in the unpacked `GenAI-for-Nuke` folder
typing `python install.py`; the installer window opens.
**NARRATION:**
"First you need Python — and note that Nuke's own built-in Python doesn't count here.
Grab it from python dot org, and when you run its installer, tick the box that says
'Add python to PATH' at the bottom. That one checkbox saves a lot of headaches — on
Windows and on Mac. With Python installed, download the project from GitHub, open a
terminal in its folder and run: python install dot py. A small window opens. It copies the node into your Nuke
folder, adds the GenAI menu entry, and installs the helper packages for video. Click
Install, then restart Nuke."

### Scene 3 — Adding the node and logging in (1:05–1:35)
**ON SCREEN:** Nodes → GenAI; the setup window opens; clicking **Anmelden**; confirming
the code in the browser.
**NARRATION:**
"After restarting, you'll find GenAI under the Nodes menu. The first time you add it, the
setup window opens by itself. Log in with your Magnific account and confirm the code once
in the browser. That's all you need, no API key. Your own keys are optional, for a few
extra models like Alpha Gen and Upscale."

### Scene 4 — A look at the node (1:35–1:55)
**ON SCREEN:** The node with inputs in1 to in4; the MCP / API dropdown; the traffic light.
**NARRATION:**
"The node has four inputs, in-one through in-four. Next to the model you switch between
your Magnific login and your own API keys. The traffic light tells you the usage rights:
green is cleared, yellow needs a contract, and red asks for confirmation before it runs."

### Scene 5 — Choosing model, mode, and inputs (1:55–2:30)
**ON SCREEN:** Selecting a video model; the mode shows Modify; the Inputs hint updates;
connecting footage to in1 and a reference image to in2; the Frame Range dropdown.
**NARRATION:**
"Pick a model. Video models that can edit footage start in the Modify mode. Watch the
Inputs hint: it tells you exactly what each connected input means. Here, in-one is the
footage and in-two is a reference image, so we connect those. Frame Range decides which
frames are sent."

### Scene 6 — Prompt and parameters (2:30–3:00)
**ON SCREEN:** Typing a prompt using `@in1`; adjusting Resolution; the Est. cost line.
**NARRATION:**
"Write your prompt, describe what should change, and refer to a connected input with the
at-sign — at-in-one. Then set the parameters the model offers, such as the resolution. The
cost line tells you which account is billed."

### Scene 7 — Generate (3:00–3:30)
**ON SCREEN:** Pressing Generate; Status shows progress and timer; result loads into
the node and Viewer.
**NARRATION:**
"Now press Generate. The status line walks you through it — rendering the inputs,
sending them, generating, and loading the result. When it's done, the result loads straight back
into your comp, matched to your Viewer's look."

### Scene 8 — History and Restore (3:30–4:00)
**ON SCREEN:** Stepping through the Generation dropdown; clicking Restore Settings, then
Extract to Read.
**NARRATION:**
"Every result is kept in the history. Step through them with Prev and Next. If you like
one, Restore Settings brings its model, prompt, and parameters back into the controls,
so you can reproduce it or tweak one thing and run again. And Extract to Read bakes the
result into a standalone Read node, ready to comp. That's GenAI — generative AI, native
to Nuke."

### Closing card (4:00–4:10)
**ON SCREEN:** Text card: "GenAI for Nuke — your login, your comp, your color."
**NARRATION:**
"Your login, your comp, your color. Happy generating."
