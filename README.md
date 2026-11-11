# khai-editor

A Claude Code skill that turns one raw vertical clip (room tours, product promos) into a finished
TikTok/Reel: word-level cuts (fillers, false starts, retakes, dead pauses), strongest line first,
punch-in zoom, a clean colour grade, subtitles, small motion-graphic cards and whoosh/pop/ding sounds.
`SKILL.md` holds the full workflow.

## Install

```bash
git clone https://github.com/enquirykhai-blip/khai-editor ~/.claude/skills/khai-editor
```

It builds on the [claude-shorts](https://github.com/Ansub/claude-shorts) skill (whisper, ffmpeg, its
scripts). Install that into `~/.claude/skills/claude-shorts` and run its `setup.sh`, then apply the local
changes this skill relies on (`--lang auto` transcription, words sorted for a hook moved to the front):

```bash
cd ~/.claude/skills/claude-shorts && git apply ~/.claude/skills/khai-editor/patches/claude-shorts.patch
```

Optional AI voice enhancement (off by default, only on request) uses [CrispVoice](https://github.com/Francium-Tech/CrispVoice) (about 3.6 GB, needs `uv`):

```bash
git clone https://github.com/Francium-Tech/CrispVoice.git ~/.cache/crispvoice
sh ~/.cache/crispvoice/setup.sh
```

Card motion uses curves measured by [motionmaxxing](https://github.com/Tejashmakwana/motionmaxxing) (Apache-2.0); install it with `git clone https://github.com/Tejashmakwana/motionmaxxing.git ~/.cache/motionmaxxing && bash ~/.cache/motionmaxxing/install.sh`.

Removing burned-in captions (`scripts/dewm.py`) needs its own small venv; see SKILL.md step 1.

## Use

Drop footage in `~/Desktop/AI Video Editor/raw/`, then type `/khai-editor` or "edit video" in Claude Code.
The finished video lands in `exports/`.
