# khai-editor

A Claude Code skill that turns one raw vertical clip (room tours, product promos) into a finished
TikTok/Reel: background noise removed from the voice, word-level cuts (fillers, false starts, retakes, dead pauses), strongest line first,
punch-in zoom, a clean colour grade, subtitles, small motion-graphic cards and whoosh/pop/ding sounds.
Works on **MacBook** and **Windows**. `SKILL.md` holds the full workflow.

## Install (easiest)

Open Claude Code and paste:

```
Install skill ni: https://github.com/enquirykhai-blip/khai-editor (ikut INSTALL.md)
```

Claude asks first whether this is a **MacBook or Windows**, explains what it will install, then sets everything
up step by step for that system (ffmpeg, Python, the [claude-shorts](https://github.com/Ansub/claude-shorts)
skill and its Whisper model, OpenCV, the project folders) and checks it at the end with `scripts/doctor.py`.
The steps themselves are in [INSTALL.md](INSTALL.md).

## Check an install

```bash
python3 ~/.claude/skills/khai-editor/scripts/doctor.py
```
(Windows: `py` instead of `python3`.) Every line should say `OK`.

## Use

The installer makes `Desktop/AI Video Editor/` with four folders:

| Folder | What goes in |
|---|---|
| `raw/` | your raw clips to edit |
| `reference/` | videos whose style you like. Claude reverse-engineers each one (shot duration, typography, hierarchy, motion and easing, b-roll placement, audio rhythm; `scripts/analyze_ref.py`) and saves the style in `reference/styles/`, used when you say "ikut reference" |
| `assets/` | your logos, photos and b-roll clips. Claude puts one in only where it matches what is said: on a small card (`photo` scene) or full screen over the speaker (`scripts/broll.py`) |
| `exports/` | finished videos |

Drop footage in `raw/`, then type `/khai-editor` or "edit video" in Claude Code.

## Mac vs Windows

| | MacBook | Windows |
|---|---|---|
| Subtitle font | Avenir Next | Segoe UI |
| Emoji on cards | Apple Color Emoji | Segoe UI Emoji |
| Face check (subtitles under the chin) | macOS Vision (`faces.swift`) | OpenCV YuNet (`faces_cv.py`) |
| Old versions of a video (after asking) | Trash | Recycle Bin |

The scripts pick these by themselves (`scripts/plat.py`).

## License

MIT, see [LICENSE](LICENSE). Free to use, change and share, including commercially, as long as the copyright notice stays.
The [claude-shorts](https://github.com/Ansub/claude-shorts) skill it builds on, and the models and fonts it downloads, keep their own licenses.
