# Installing khai-editor (guided, for Claude Code)

These steps are for **Claude** to follow when someone asks to install this skill (for example by pasting the
repo link and saying "install"). Walk the user through them **one step at a time**, in their language (usually
casual Malay), a few lines per message. Say what each step does before running it. Never skip step 0.

`~` below is the user's home folder (`/Users/<name>` on macOS, `C:\Users\<name>` on Windows). On Windows,
Claude Code runs commands in Git Bash, so the bash commands below work there too unless a Windows variant is given.

## Step 0: MacBook or Windows? (always first)

Before installing anything, ask with AskUserQuestion:

> "Nak install khai-editor dekat device apa?" options: **MacBook** / **Windows PC**

Then check the machine yourself (`uname -s`: `Darwin` = macOS, `MINGW*`/`MSYS*` = Windows). If the answer and the
machine disagree, tell the user what you found and ask which one is right before going on. Follow **only** the
steps for that system from here on.

## Step 1: Tell them what will be installed, get one go-ahead

List it in plain words, then ask once ("Boleh saya teruskan install?"):

| | MacBook | Windows |
|---|---|---|
| Basic tools | Xcode Command Line Tools, Homebrew, ffmpeg, Python 3 | Python 3.12, ffmpeg (via winget) |
| Video tools | claude-shorts skill + Whisper speech model (**~3 GB download**) | same |
| Extra | OpenCV (studies reference videos, removes old burned-in captions) | OpenCV (same, and finds the face so subtitles stay under the chin) |
| Folders | `Desktop/AI Video Editor/` with `raw`, `reference`, `assets`, `exports` | same (on the real Desktop, even if OneDrive moved it) |

Mention it needs about 5 GB of free disk and a good internet connection, and takes 15-30 minutes.
Run `python3 scripts/doctor.py` (Windows: `py scripts/doctor.py`) first if the repo is already on the machine:
skip every step whose line is already `OK`.

## Step 2: Basic tools

### MacBook
1. **Xcode Command Line Tools** (git, swiftc for the face check): `xcode-select -p`. If it fails, run
   `xcode-select --install`: a window pops up, tell the user to click **Install** and wait for it to finish
   (5-10 min), then check again.
2. **Homebrew**: `brew --version`. If missing, it needs the user's Mac password, which you cannot type. Ask them
   to open the **Terminal** app and paste:
   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```
   then run the two `echo ... >> ~/.zprofile` / `eval ...` lines it prints at the end. Wait until they say done.
3. `brew install ffmpeg python@3.12 git`

### Windows
1. **Python**: `py --version`. If missing: `winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements`
2. **ffmpeg**: `ffmpeg -version`. If missing: `winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements`
3. winget changes PATH only for **new** terminals. If `py`/`ffmpeg` are still not found, ask the user to close and
   reopen Claude Code, then continue from here (re-run `py scripts/doctor.py` to see where you are).
   If winget itself is missing (old Windows 10), send them to the Microsoft Store "App Installer" first.

## Step 3: The skills

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/enquirykhai-blip/khai-editor ~/.claude/skills/khai-editor
git clone https://github.com/Ansub/claude-shorts ~/.claude/skills/claude-shorts
```
(Already cloned? `git -C <folder> pull` instead.)

Then set up claude-shorts (its venv at `~/.cache/claude-shorts/venv`, whisper.cpp, the Whisper model, Inter font).
**Read its README and setup script first** and follow its instructions for this system:
- **MacBook**: `cd ~/.claude/skills/claude-shorts && bash setup.sh`
- **Windows**: use its Windows instructions if it has them (a `setup.ps1` or a Windows section). Otherwise run
  `bash setup.sh` in Git Bash and fix what fails the Windows way, keeping the same paths:
  - venv: `py -3.12 -m venv ~/.cache/claude-shorts/venv`, then `~/.cache/claude-shorts/venv/Scripts/pip install`
    the packages setup.sh lists.
  - whisper.cpp: download the prebuilt Windows zip (`whisper-bin-x64.zip`) from the latest release at
    github.com/ggml-org/whisper.cpp and put `whisper-cli.exe` with its DLLs in `~/.cache/claude-shorts/bin/`.
  - the model: the same `ggml-large-v3.bin` URL and folder setup.sh uses.

The model download is large: run it in the background and tell the user it will take a while.

## Step 4: khai-editor's changes to claude-shorts

```bash
cd ~/.claude/skills/claude-shorts
git apply --check ~/.claude/skills/khai-editor/patches/claude-shorts.patch && git apply ~/.claude/skills/khai-editor/patches/claude-shorts.patch
```
If `--check` fails, see whether it is already applied (`git apply -R --check ...` succeeds = already done, move on).
If neither works, claude-shorts has changed upstream: tell the user, and apply the same changes by hand
(`--lang` option in `scripts/transcribe.py` and the other hunks in the patch).

## Step 5: OpenCV

Needed on both: it studies the videos in `reference/` (cuts, zoom, b-roll, audio rhythm) and removes old
burned-in captions.
- **MacBook**:
  ```bash
  python3 -m venv ~/.cache/bilik-tour/cvenv && ~/.cache/bilik-tour/cvenv/bin/pip install -q numpy opencv-python-headless
  ```
- **Windows** (it also finds faces for the subtitle safe zone):
  ```bash
  py -3.12 -m venv ~/.cache/bilik-tour/cvenv && ~/.cache/bilik-tour/cvenv/Scripts/pip install -q numpy opencv-python-headless
  ```
  The face model (~230 KB) downloads by itself the first time it is needed.

## Step 6: Project folders

- **MacBook**: `mkdir -p ~/Desktop/"AI Video Editor"/{raw,reference,assets,exports}`
- **Windows**: the Desktop is often inside OneDrive, so ask Windows where it is:
  ```bash
  D="$(powershell -NoProfile -Command "[Environment]::GetFolderPath('Desktop')" | tr -d '\r')"
  mkdir -p "$D/AI Video Editor"/{raw,reference,assets,exports}
  ```
  Tell the user the full path you used.

## Step 7: Check

```bash
python3 ~/.claude/skills/khai-editor/scripts/doctor.py      # Windows: py ~/.claude/skills/khai-editor/scripts/doctor.py
```
Fix every `MISSING` line (each says which step) and run it again until it says **All set.** `WARN` lines are
optional; mention them.

## Step 8: Reference video? (first setup only)

Ask with AskUserQuestion:

> "Dah ada video reference? Video orang lain yang gaya edit dia awak suka, untuk saya jadikan rujukan."
> ▢ **Ada, saya letak sekarang**: "Saya kaji gaya dia dan simpan, nanti boleh pilih 'Ikut reference' masa edit"
> ▢ **Belum ada, guna gaya default dulu**: "Boleh tambah bila-bila masa dalam folder reference"

- **Ada**: tell them the full path of the `reference` folder (from step 6) and to drop one or more videos there
  (TikTok/Reels downloads, `.mp4` or `.mov`), then say "dah". When they do, list the folder; if it is still empty,
  say so kindly and wait. For each video, run the analysis in a scratch folder and save its style exactly as
  SKILL.md "Reference videos" describes (`analyze_ref.py` with the OpenCV python, look at `shots.jpg` /
  `hook.jpg` / stills, write `reference/styles/<video name>.md` and `.json`):
  ```bash
  CV=~/.cache/bilik-tour/cvenv/bin/python     # Windows: ~/.cache/bilik-tour/cvenv/Scripts/python.exe
  "$CV" -I ~/.claude/skills/khai-editor/scripts/analyze_ref.py "<reference>/<video>" "<scratch>/ref_<name>"
  ```
  Then tell them in 4-6 short lines what you learned (pace, caption font and size, zoom, b-roll, audio), and that
  "Ikut reference: <name>" will now show up in the caption and card questions before each edit.
- **Belum ada**: fine, nothing to do; the defaults are used and they can add one any time.

## Step 9: Hand over

End on a happy note: the user just finished a long setup, so celebrate it with
them, in their language, warm and excited, with a few emoji, something like:

> 🎉🎉 **Tahniah, semua dah siap!** Komputer awak sekarang dah jadi studio edit video sendiri 🎬✨
>
> Mulai sekarang awak **dah boleh terus edit video**. Saya dah sediakan 4 folder dalam **Desktop > AI Video Editor**:
> - 📥 **raw**: letak video mentah yang nak diedit.
> - 🎯 **reference**: ada video orang lain yang gaya dia awak suka? Letak sini. Saya akan kaji gaya dia (panjang
>   shot, font, zoom, b-roll, ritma audio) dan simpan, supaya bila awak cakap "ikut reference" saya boleh tiru.
>   *(Kalau tadi dah letak: gaya tu dah saya simpan, pilih "Ikut reference" masa edit nanti 😉)*
> - 🖼️ **assets**: logo, gambar dan klip b-roll awak. Saya masukkan bila kena dengan apa yang awak cakap.
> - 📤 **exports**: video yang dah siap akan keluar di sini.
>
> **Jom cuba sekarang!** 🚀
> 1. Tutup dan buka balik Claude Code sekali (supaya dia kenal skill baru ni).
> 2. Letak satu video dalam folder **raw**.
> 3. Taip **"edit video"** atau `/khai-editor`, dan saya akan buat semuanya untuk awak 💪
>
> Tak sabar nak tengok video pertama awak! 😄

## Updating later

```bash
git -C ~/.claude/skills/khai-editor pull
```
Then run `doctor.py` again; if the patch step shows `MISSING`, redo step 4.
