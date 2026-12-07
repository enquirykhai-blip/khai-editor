---
name: khai-editor
description: >-
  Edit a raw vertical room-tour clip (hotel, homestay, apartment, Airbnb; walk-and-talk on a phone) into one
  finished TikTok/Reel in the "Apple card" style: word-level cuts that drop every filler and retake, clean
  subtitles at chest height (small white line, keywords bold, emphasis italic; karaoke style on request),
  punch-in + slow zoom, and small white motion-graphic cards synced to each word (room type headline, facility
  icon tiles with ticks, hot/cold water bars, summary checklist), whoosh/pop/ding sound effects on the
  cards (thumbnails, titles and a caption only on request). Removes captions already burned into the clip. Also fits talk-to-camera
  product promos (TikTok Shop books etc.), with the cards rewritten for the product. Builds on the claude-shorts
  skill's tools. Use when someone sends a room, property or product clip and says "edit bilik", "edit video bilik", "room tour", "buat macam video bilik
  hari tu", "edit hotel video", or types /khai-editor. Runs on macOS and Windows. Also use when someone asks to
  install, set up or update khai-editor: then follow INSTALL.md (it asks MacBook or Windows first).
---

# khai-editor

One raw room-tour clip in, **one** finished video out (`<clip> - final.mp4`), and nothing else unless asked
(no thumbnails, titles or caption file by default). No draft or "peringkat" exports:
check your work on stills, not by handing the user intermediate videos. Talk to the user in their language
(usually casual Malay), a few lines per message.

The user wants to drop footage and get a finished video: work end to end without stopping for style questions.
Make the calls yourself (flipping a mirrored clip, wording, where cards go) and list them in the final message.
Ask only when truly blocked, with **one standing exception: the questions before the edit**. This skill is set
up for people new to editing with Claude, so they see their choices instead of having to know the style names.
After the transcript, ask **one AskUserQuestion call with these four questions**, wait for all four answers,
then work end to end:
1. **Hook** ("Nak letak hook dekat 3 saat pertama?"): 2-3 hook lines written from what the clip says, plus
   "Tak perlu hook".
2. **Cut** ("Nak saya cut sendiri atau biar je?"): "Cut sendiri" = word-level cuts (fillers, false starts,
   retakes, dead pauses) + strongest line first + zoom as in step 2; "Biar je" = whole clip, no cuts, no zoom,
   as for already-edited voiceover clips.
3. **Caption style** ("Nak gaya caption macam mana?"):
   - "Subtitle (Recommended)": small clean white line, keywords bold (`"style": "subtitle"`, step 3).
   - "Karaoke": bigger bold words, each lights up as it is said, keywords orange (`"style": "karaoke"`).
   - "Ikut reference: <name>": only when a saved style exists in `$P/reference/styles/` (newest one; name it):
     its `captions` settings.
4. **Card style** ("Nak gaya card macam mana?"):
   - "Putih (Recommended)": small white Apple-like cards (default).
   - "Kaca (glass)": frosted see-through cards, the footage shows through (`"cards": "glass"`, step 4).
   - "Ikut reference: <name>": same condition as above: follow its typography, hierarchy and motion.
   Each option's description says in plain words what it looks like.
For several clips in a row, ask all four again for each clip, but put the previous clip's answers first and mark
them "(sama macam tadi)". Never ask again later in the edit; a style the user names on their own ("guna
karaoke") skips that question.

**Setup check** (first edit on a machine, or when a tool is missing): run
`python3 "$BT/scripts/doctor.py"` (Windows: `py`). If anything is `MISSING`, follow `$BT/INSTALL.md`
step by step (it starts by asking whether this is a MacBook or Windows), then come back to the edit.

**Project folders** (`$P` = `~/Desktop/AI Video Editor`; on Windows the real Desktop, often inside OneDrive:
`powershell -NoProfile -Command "[Environment]::GetFolderPath('Desktop')"`; the user set these up):
- `$P/raw/`: the user drops raw footage here. **Edit only clips from this folder.** When the user says "edit"
  without naming a clip, take every clip in `raw/` that has no `<clip name> - final*.mp4` in `exports/` yet,
  one after another (one set of questions per clip, see above). Never edit, move or delete anything in `raw/`.
- `$P/reference/`: reference videos whose style the user likes. Each one is reverse-engineered once into a saved
  style profile in `$P/reference/styles/` (see **Reference videos** below), which is used when the user asks to
  follow it ("ikut reference", "ikut gaya <name>"). Never edit, move or delete the videos in `reference/`;
  `reference/styles/` is yours to write.
- `$P/assets/`: the user's own material for videos: logos, photos (room, product, map, menu) and b-roll clips.
  Look at every file first (open pictures as images, take a still from each clip) so you know what it shows. Use
  one **only where it shows what the speaker is saying right then** and the footage doesn't already show it: the
  logo when the hotel or brand is named, the pool photo when the pool is mentioned, a lobby clip over "lobby dia
  luas". Two ways: a `photo` scene (a picture on a small card, step 4; a logo with `"rim": false` and a small `w`)
  or full-screen b-roll over the speaker (`broll.py`, step 2). Never add one just to decorate, never edit, move or
  delete anything in `assets/`, and say in the final message which files you used and where.
- `$P/exports/`: every finished video goes here (`<clip name> - final.mp4`, revisions `- final v2 (...)`), plus
  thumbnails/titles when asked. Nothing else: work files stay in `$W`.

Requires the `claude-shorts` skill (venv, whisper, ffmpeg, its scripts). Variables:
- `$SK` = `~/.claude/skills/claude-shorts`, `$BT` = this skill's folder, `$PY` = `~/.cache/claude-shorts/venv/bin/python`
- `$CV` = `~/.cache/bilik-tour/cvenv/bin/python` (OpenCV: reference analysis, burned-in caption removal)
- `$W` = a work folder in the session scratchpad; `$OUT` = `$P/exports/`
- `export PATH="$HOME/.cache/claude-shorts/bin:/opt/homebrew/bin:$PATH"`; run `$BT/scripts/*` with `"$PY" -I`.
- Never overwrite a file in `$OUT`; new files get new names. Only exception: old versions of the same clip (step 7).

**On Windows** (Claude Code runs Git Bash there; `uname -s` starts with `MINGW`), the same commands work with:
- `$PY` = `~/.cache/claude-shorts/venv/Scripts/python.exe`, `$CV` = `~/.cache/bilik-tour/cvenv/Scripts/python.exe`
- `export PATH="$HOME/.cache/claude-shorts/bin:$PATH"` (ffmpeg comes from winget, already on PATH)
- Subtitle font Segoe UI instead of Avenir Next, Segoe UI Emoji on the cards, face check with OpenCV (YuNet)
  instead of macOS Vision: the scripts pick these by themselves (`scripts/plat.py`).
- Pass Windows paths to the scripts with forward slashes (`C:/Users/...`), quoted.

## Reference videos: reverse-engineer and save the style

**When**: at the start of an edit (and whenever the user says "analyse reference" or drops a video in
`reference/`), check `$P/reference/` for videos with no `$P/reference/styles/<video name>.md` yet, and analyse
each of them before editing. Tell the user in one line that you are studying the reference first.

1. Measure (cvenv python, ~1 min per minute of video):
```bash
"$CV" -I "$BT/scripts/analyze_ref.py" "$P/reference/<video>" "$W/ref_<name>"
```
   It writes `analysis.json` (every cut and shot length, zoom and its easing per shot, punch-ins, speaker vs
   b-roll per shot, loudness, onsets, tempo, cuts on a beat, pauses), `shots.jpg` (one frame per shot),
   `hook.jpg` (every 0.5 s of the first 6 s) and full-size `stills/`.
2. Look: read `shots.jpg` and `hook.jpg`, then crop the text in `stills/` at 2x. For text animation, grab
   consecutive frames around a caption change (`ffmpeg -ss <t> -i <video> -frames:v 8 ...`) and count frames.
3. Write the profile, all six parts, numbers wherever there are numbers:
   - **Shot duration**: median / shortest / longest shot, cuts per 10 s, first cut, how long the hook holds,
     whether the pace speeds up or slows down (shots per third).
   - **Typography**: font type (geometric / humanist sans, serif, rounded, handwritten) and the closest font we
     have, weight, case, size in px on a 1080-wide frame, colour, outline / shadow / box, letter spacing, words
     per caption line, caption position (y), word-by-word vs whole line vs karaoke.
   - **Hierarchy**: what is biggest and what is smallest, how a keyword stands out (colour, weight, size jump,
     highlight box), how many text levels on screen at once, labels above headlines.
   - **Motion and easing**: zoom in / out per shot and how much, easing (from `move`), punch-ins and how often,
     how text enters and leaves (pop, scale, slide, fade, typewriter) and in how many frames, transitions.
   - **B-roll placement**: share of time, where it sits (opening, on each mentioned item, on lists, at the end),
     how long each piece is, the speaker / b-roll pattern, whether captions stay on over b-roll.
   - **Audio rhythm**: loudness, music or not (tempo, beat strength), sound effects per 10 s and on what,
     cuts landing on beats, pauses kept or cut tight.
4. Save two files (create `reference/styles/` if needed):
   - `$P/reference/styles/<video name>.md`: the six parts above, written in the user's language with the numbers.
   - `$P/reference/styles/<video name>.json`: the settings this skill can use directly:
```json
{"zoom": {"punch": 1.10, "push": 0.03, "step": 3.0, "ramp": 0.5, "ease": "out"},
 "captions": {"style": "subtitle", "size": 54, "y": 1200, "words_per_line": 3},
 "cut": {"max_pause": 0.3, "hook_seconds": 3},
 "sfx": {"per_10s": 4}, "music": false, "broll_share": 0.3}
```
   Tell the user in a few lines what you learned (pace, font, zoom, b-roll, audio).

**Using a saved style** ("Ikut reference" picked before the edit, or the user says "ikut reference" / "ikut gaya
<name>"; no name = the newest video in `reference/`). Picked for captions only or cards only, use just that part:
read its `.md` and `.json` (analyse first if there is none). Copy `zoom` into `$W/style.json` before `zoom.py`;
put `captions.style`, `size` and `y` into `chunks.json` and split lines to `words_per_line`; cut pauses to
`max_pause`; aim for about `sfx.per_10s` sound effects; follow the typography, hierarchy and text motion when
writing `scenes.json`. This skill edits one clip, so b-roll placement guides where cards and close-up moments go
(and where to cut in any extra clips the user drops in `raw/` for it). Tell the user what you copied and what you
could not.

## 1. Transcript

Probe the clip (must be vertical; note its `r_frame_rate` = `<fps>`, passed everywhere). Look at a contact sheet
(`ffmpeg -i clip -vf "fps=0.5,scale=180:-1,tile=7x2" -frames:v 1 sheet.jpg`) to see what each moment shows.
```bash
"$PY" "$SK/scripts/transcribe.py" <clip> "$W" --lang auto
```
**Background noise (default, every video, before the transcript)**: the user found background noise too loud on
a test edit (aircond, fan, traffic, crowd, wind). Clean the voice first, then use the cleaned copy as `<clip>` in
every step below (the transcript gets better too):
```bash
"$CV" -I "$BT/scripts/denoise.py" <clip> "$W/src_dn.mov"     # --level auto|light|normal|strong|off
```
It measures the noise, picks the level itself (RNNoise speech denoiser + an 80 Hz high-pass, plus an FFT
denoise on noisy clips), and prints the noise floor and speech level before and after. The floor should drop
(10-25 dB); the speech must not drop more than ~2 dB, else rerun one level lighter. If the voice sounds thin or
robotic to the user afterwards, go one level lighter (`--level light`). Skip it (`--level off`) for clips with a
music bed under the voice (already-edited voiceover exports: it would remove the music) and when the user asks
("jangan buang noise"). Say the level used and how much the noise dropped in the final message.

**Not a room?** A talk-to-camera product promo still gets the card style: hook headline, `strike` for the
pain -> promise, `tiles` for what's inside, `checklist` for the results. No CTA card (see step 4).
**Mirrored front-camera clip** (text on the product reads backwards): flip it. If the clip already has burned-in
hook text, crop a still to find its box and paint it out, then work from that copy everywhere below instead of
`<clip>` (replace the burned text with your own opening headline):
```bash
ffmpeg -i <clip> -vf "hflip,delogo=x=..:y=..:w=..:h=.." -c:v prores_ks -profile:v 2 -c:a pcm_s16le "$W/src.mov"
```
(delogo coordinates are on the flipped frame: x' = width - x - w.)

**Burned-in word captions** (the clip was already exported from CapCut/TikTok with one white word at a time on
the chest). Check the contact sheet for them. They are worth two things:
1. **A free transcript check**: crop the caption band (`crop=360:60:360:1115`) at the times of doubtful words and
   read what the creator's tool wrote. Their captions lag the audio ~0.3 s. Patch `transcript.json` in place
   (keep `transcript_orig.json`) before cutting, so every later step uses the right words.
2. **They must go**, or two caption tracks fight. They sit in one fixed box, so remove the letters only:
   `delogo` leaves a blurred rectangle on the shirt; `dewm.py` masks the thin white strokes (top-hat) and
   inpaints them, which leaves a much softer trace. Preview before the full pass:
```bash
CV=~/.cache/bilik-tour/cvenv/bin/python     # made by INSTALL.md; Windows: ~/.cache/bilik-tour/cvenv/Scripts/python.exe
"$CV" -I "$BT/scripts/dewm.py" <clip> "$W/dewm_prev.png" 6.8,11.0,35.4 --box 370,710,1110,1190   # before | after
"$CV" -I "$BT/scripts/dewm.py" <clip> "$W/src.mov" --box 370,710,1110,1190 --fps <fps>           # use as <clip>
```
   Size `--box` from crops of the longest burned words (two-word lines like "SAHAJA LAH" are widest). Keep the
   new subtitles' `y` over that box (`chunks.json` `"y"`; the zoom moves the box down ~30-60 px), so they cover
   what trace is left.

`transcript.json` is `{duration, chunks:[{words:[{w,start,end}]}]}`; print every word with its time. Malay room tours are heavy on fillers ("okay", "so",
"lepas tu", "guys") and repeat lines; whisper mishears room words, e.g. kati -> katil, pelak -> plug,
car -> charge, bagian -> bahagian, aposati -> puas hati, cloud -> Claude, seblank -> blank,
back kuning -> beg kuning, di bayu -> di bio (the bio, not "di bawah"). Flag any word whose meaning you guessed (e.g. "tapi" that should be "tanpa") to the user.

## 2. Cut (word level)

**Already-edited voiceover clips** (b-roll with a scripted voiceover and a music bed, no one talking on camera):
don't cut and don't zoom. The user rejected a cut version of one ("untuk video ni saya taknak awak cut"). Use
one segment for the whole clip (`[{"start":0,"end":<dur>,"sf":0,"ef":<frames>,"chunks":[]}]` as
`segments.json`), run `render_cut.py` + `words_on_cut.py`, copy `cut.mov` to `cut_raw.mov`, and skip `zoom.py`.
Captions, cards and sound effects as usual. The user's answer to "cut sendiri atau biar je" (asked before the
edit, see the top) decides this; "Biar je" always means this no-cut path.

Walk-and-talk clips almost never pause, so `plan_cut.py` cannot find silences. Choose keep ranges from word times
(source seconds). The user's cut rules ("Cut sendiri"), all of them, every time:
- **Every filler goes**: "um", "uh", "aa", "em", "erm", "so", stray "okay"/"guys"/"lepas tu" used as padding,
  wherever they fall, not only at the start of a range. Try each one as its own gap first; only when snapping
  flags it `<- loud` keep it in the audio and `skip` it in the captions, and tell the user which ones stayed.
- **Every false start goes**: a line begun and abandoned ("Bilik ni ada, bilik ni memang ada dua katil") keeps
  only the finished version; cut stutters and half-words at the restart.
- **Repeated takes: keep the best one**, not automatically the last. Best = complete, fluent, no stumble,
  clearest energy; when two are equal, take the later one. Drop every other take of that line, and collapse a
  repeated closing to one clean CTA.
- **Every dead pause goes**: any gap between kept words longer than ~0.3 s (word end -> next word start) is cut
  by splitting the range there, so the speech runs tight. Keep a natural breath only between two ideas.
- Start every range on a word that reads well as a sentence start.

**The first 3 seconds are the strongest hook in the footage.** Before planning the rest, read the whole
transcript and pick the single most scroll-stopping line the speaker says anywhere: a price, a surprising
claim, a "tak sangka", the best feature, a strong question. It must be a complete thought of about 1.5-3 s on
its own. Put that range **first** in the spec, then the rest of the edit in story order with that line removed
from its old place (never use the same source range twice). If the strongest line is already the opening, keep
the order. If nothing in the clip works as a hook, open on the best real line you have, never on a greeting
("Assalamualaikum guys", "okay so hari ni"). Tell the user which line you moved to the front. A text hook (if
the user said yes) sits on top of these same 3 seconds and should agree with what is said.
```bash
"$PY" -I "$BT/scripts/snap_cuts.py" "$W" <fps> "0.75-3.00,4.20-5.28,..."   # -> segments.json
```
Every edge prints its loudness; anything flagged `<- loud` cuts into speech: move that edge one word, or keep the
filler. When a speaker runs words together ("rooftop eh. So ni kita"), snapping can't find a gap: merge the two
ranges, keep the filler in the audio and `skip` it in the captions. Then:
```bash
"$PY" "$SK/scripts/render_cut.py" <clip> "$W"           # cut.mov, checks frame count
"$PY" "$SK/scripts/words_on_cut.py" "$W" --fps <fps>    # words_cut.json (cut-timeline times)
"$PY" -I "$BT/scripts/zoom.py" "$W" <fps> && mv "$W/cut.mov" "$W/cut_raw.mov" && mv "$W/cut_zoom.mov" "$W/cut.mov"
```
`zoom.py`: 1.10x punch-in on every other piece, +3% ease-out push every 3 s. A frame count one short of the
expected count (`1495 (expected 1496)`) is rounding and fine; anything larger, look at the segments.

**B-roll from `assets/`** (only when a clip or photo there matches what is said, see the folder rules above):
write `$W/broll.json` with cut-timeline times from `words_cut.json`, then, after zoom and before the grade so the
grade covers it too:
```bash
"$PY" -I "$BT/scripts/broll.py" "$W" <fps> && mv "$W/cut.mov" "$W/cut_nobroll.mov" && mv "$W/cut_broll.mov" "$W/cut.mov"
```
`[{"file": "lobby.mp4", "t0": 4.2, "t1": 6.0, "from": 1.5}, {"file": "kolam.jpg", "t0": 9.0, "t1": 10.4}]`: each
piece fills the frame (centre-cropped) while the voice runs on; pictures get a slow 4% push. Keep each piece
1-2.5 s, start and end it on word starts, and leave the hook's first 3 s on the speaker. Captions stay on.

**Colour grade (default, every video)**: right after zoom (and on the "Biar je" path after `render_cut.py`), before
captions and cards, so the white cards stay white:
```bash
"$PY" -I "$BT/scripts/grade.py" "$W" preview 2,<mid>,<late>     # grade_prev.jpg: before on top, after below
"$PY" -I "$BT/scripts/grade.py" "$W" <fps> && mv "$W/cut.mov" "$W/cut_ungraded.mov" && mv "$W/cut_grade.mov" "$W/cut.mov"
```
Clean, bright, neutral: white balance measured per clip from the white walls/marble, skin lifted (never darker: the
user rejected an S-curve that made their skin look dark), +5% saturation, faint warmth, whites kept white, no
crush, no clip, no teal-orange or matte LUT looks (the user approved this look on The Booster clip). Look at
`grade_prev.jpg` first: faces must be at least as bright as before. Skip the grade only for a clip that already
comes graded (an edited voiceover export) or when the user asks.

## 3. Captions — `chunks.json`

Write `$W/chunks.json` by hand from `words_cut.json` (a list of `[start, end, word]`; index = position in it). See `$BT/examples/chunks.json`.
- `chunks`: lists of word indices, 2-3 words each (4 only when short), split at commas and clauses, every index
  used once, in order.
- `fix`: display spelling per index (katil, plug, charge, capital at a sentence start).
- `skip`: indices consumed but not shown: fillers that stayed in the audio, word fragments at cut edges.
- `key`: keywords: room type, bed, each facility, numbers, selling points, the hotel name (bold in subtitle style,
  orange in karaoke style). About one or two per line, not every noun.
- `ital`: a few emphasis words said with weight ("*terlalu*", "*lebih*", "***kaw-kaw***" = key + ital).
- `style`: `"subtitle"` (default) or `"karaoke"`; `y`: caption centre (default 1200 subtitle, 1300 karaoke).

**Subtitle style is the default** (the user picked it from a reference video): Avenir Next (Segoe UI on Windows), ~54 px, white,
regular words Medium, keywords Bold, emphasis italic, the whole line cuts in at once, no colour, no karaoke, firm
tight shadow so the thin face reads on white walls and marble. Use the caption style the user picked before the edit: `"style": "karaoke"` (big Inter Bold, dim ->
white, keywords orange) only when they picked "Karaoke" (or asked for it). If the user sends a reference clip for captions, match
its font weight, size, position and animation from crops at 2x, and save it as an option here.
**Face safe zone (default, every video)**: a caption must never sit on the speaker's face (the user: "subtitle
buat bawah dagu, buat sebagai safezone kalau nampak subtitle lindung muka"). After writing `chunks.json`:
```bash
"$PY" -I "$BT/scripts/facesafe.py" "$W"     # half-size frames in one pass; writes per-line "ys" into chunks.json
```
It finds the face in each line's start, middle and end frame with macOS Vision (`faces.swift`, compiled once to
`~/.cache/khai-editor/faces`; on Windows OpenCV YuNet, `faces_cv.py` in the cvenv) and moves only the lines that would cross the face to just under the chin; lines
with no face or already clear keep the default y. A chin too low (caption past y 1560, TikTok's own text) puts the
line above the head. Re-run it whenever the cut or the chunks change.
```bash
FPS=<fps> "$PY" -I "$BT/scripts/overlay.py" "$W" qa      # -> qa_captions.jpg
```
Look at it: no two lines at once, every line readable on bright walls and white bathroom tiles.

## 4. Cards — `scenes.json`

Write `$W/scenes.json` (vocabulary below; full real example in `$BT/examples/scenes.json`). Times are the
`words_cut.json` start of the word that triggers each element, so things appear exactly as they are said.
Leave gaps with no card between scenes (about one in four lines), and only show what the speaker actually says.
**No CTA card** (the user: "buang cta card"). The video ends on the speaker's own closing line ("cek beg
kuning", "book sekarang") with captions only, or a plain `headline`/`pill` if it needs one, never the `cta`
question + name card + button. Use `cta` only when the user asks for it in that video.

| type | use | keys |
|---|---|---|
| `hook` | first, **only if the user said yes**: scroll-stopping line from frame 0, no card (see below) | `t1,label?,lines,pill?,style?` |
| `headline` | big statements ("muat je.", "luas.", "selesa."), no card | `t0,t1,label?,lines:[[{text,style:sans/serif/serif-grey,size?,icon?,t}]],pill?{text,icon,t},hide_captions?,style?` (`"card"` = on a white card) |
| `strike` | "not X, Y": `X?` struck through (orange line), `Y.` below, no card | `t1,from{text,t,strike_t},to{text,icon?,t}` |
| `pill` | short section markers ("📍 Kepala katil", "🚿 Bilik air") | `text,icon?,t0,t1,dark?` |
| `tiles` | facilities popping one by one, then all ticked | `title,t0,t1,tick_t?,items:[{icon,name,t}]` (2-5 items) |
| `bars` | two-option comparisons (air sejuk/panas) | `title,t0,t1,rows:[{icon,name,fill_t,color,note?,note_t?}]` |
| `checklist` | recap card ("Bilik standard king") | `title,t0,t1,rows:[{icon,name,t,ok?}]`; `ok:false` = grey dash, keep honest minuses |
| `photo` | a picture from `assets/` while it is talked about: rounded, thin white rim, soft shadow, springs in; optional pill under it. Logo: `"rim": false`, `w` ~220 | `file` (name in `assets/`, or a full path), `t0,t1,w?` (default 600, max height 640)`,y?` (default 240)`,caption?,icon?,caption_t?,rim?` |
| `cta` | **off by default, only if the user asks**: closing question, hotel card, dark button | `t0,t1,question?,icon,name,sub?,name_t,button?,button_t` |

`icon` is an emoji (`"tick"` for a green tick in a pill). Style rules from the reference video: bold sans
word + serif-italic word on one line ("**Bilik** *standard.*", "**muat** *je.*"); small grey spaced label above;
**a card only where it holds something together** (the user: "bukan semua perlu pakai card, letak yang mana
sesuai sahaja"). Text-only moments (`hook`, `headline`, `strike`) are card-free: white words with a dark
outline + soft shadow (`glow()`), readable on any footage. Grouped things (`tiles`, `checklist`, `bars`, `cta`)
sit on a **small** white card sized to its content (~360-600 px wide); `pill` stays a small chip.
**Glass cards** (when the user picks "Kaca (glass)" before the edit, or asks for "white glass card"): put `"cards": "glass"` at the top of `scenes.json`. Every white
card, tile and light pill turns frosted: milky see-through white with a bright rim, and `overlay.py` blurs the
footage under it (it reads `cut.mov` frame by frame, so `full` runs a little slower). Labels and bar notes turn
darker so they read on the glass; dark pills (CTA button) stay solid. Everything
lives in the ceiling area y 220-480. The user rejected big cards ("besar sangat, mengganggu"): never pass `size`
above the defaults except for thumbnails. Use `"style": "card"` on a headline only when its footage is so busy
that the glow is not enough (check the still). Colour one line per
headline orange (`"color": "orange"`) for the number or promise that matters ("120 pax.", "kaw-kaw murah.");
cards spring in (scale + rise) and words fade in on their beat. Captions hide while a headline repeats the spoken words (`hide_captions`
= start time, `0.0` works for the opening, `strike` and `cta` hide automatically). A sans + serif pair on one
line fits only about 16 characters ("Tak berani bersuara?" overflows): put the serif word on its own line. Some
emoji have no glyph in the card font and render as a box (🛒): use an arrow (↓ ↗) in buttons instead. A CTA button text the user did not say ("Book sekarang")
must be mentioned to them as your suggestion.
**Text hook: only if the user said yes** (ask before the edit, see the top; the user: "tanya dulu saya kena buat
tak dulu sebelum proceed"). Use the line they picked or wrote. It's a `hook` scene: the
same layout as `headline` but **with no card** by default (the user picked card-free over a dark card): white
words (one orange) ~25% bigger than a headline, each with a tight dark outline plus a soft wide shadow (`glow()`
in cards.py), so they read on bright walls and busy signs without a box. On screen from frame 0 so the first
frame (also the feed cover) already says why to keep watching. Keys: `t1,label?,lines,pill?,style?` (`t0`
defaults to -0.35 so the text is fully in at frame 0;
words without `t` show at once, or give each line a `t` 0.2-0.5 s apart for a quick build). Write it from what
the video actually says, as a question or a bold claim, max ~6 words in two lines:
"Hotel **RM80** / *dekat bandar Kuantan?*", "Bilik **family** / *ada tingkap.*", "**3 jenis** bilik / *pilih
sendiri.*". Hold it through the first spoken sentence (usually 2.5-4.5 s, end on a word end), let captions run
under it, and don't follow it with a headline that repeats the same words: start the next card on the next idea.
It gets a whoosh like any card; every other card stays white. Check the hook still on its frames: orange on
a red sign is the weakest case. `"style": "dark"` puts it on a near-black card instead (only if the user asks).
```json
{"type": "hook", "t1": 4.3, "label": "Damai Avenue Hotel",
 "lines": [[{"text": "Hotel", "style": "sans"}, {"text": "RM80", "style": "sans", "color": "orange", "t": 0.25}],
           [{"text": "dekat bandar Kuantan?", "style": "serif", "t": 0.6}]]}
```
```bash
FPS=<fps> "$PY" -I "$BT/scripts/overlay.py" "$W" cardqa 3.4,5.7,12.4,...   # one time inside each scene
```
Look at `qa_cards.jpg`: nothing overlapping, nothing clipped at the edges, labels clear of headlines. Fix and redo.

## 5. Render + click sounds

```bash
FPS=<fps> "$PY" -I "$BT/scripts/overlay.py" "$W" full <frames of cut.mov>   # run in background, ~3 min
"$PY" "$SK/scripts/compose.py" "$W" "$W/final_nosfx.mp4" --no-music
"$PY" -I "$BT/scripts/clicks.py" "$W" "$W/final_nosfx.mp4" "$OUT/<clip name> - final.mp4"
```
`clicks.py` reads `scenes.json` and uses **three distinct sounds, never more**: *whoosh* when a white card
enters (headline, tiles, checklist, bars, cta), *pop* when something small appears (pill, tile, checklist row,
headline pill, strike line), *ding* on a confirm (tiles tick, CTA button, strike result). One sound type for
everything sounded samey to the user; headline words fading in stay silent. ~17-22 sounds in 40-50 s is right;
one on every element (26 in 39 s) was too busy. Always on by default.
Music only if the user asks (then `claude-shorts` step 6, and drop `--no-music`). Check: frame count matches,
1080x1920, -14 LUFS; grab 6 frames across the video and look at them before sending. Send the file with
SendUserFile, and tell the user to listen to the cut joins (you cannot hear them).

## 6. Thumbnails, title, caption — only when asked

**Default: stop after step 5.** The user said "lepas ni tak perlu buat thumbnail, kita buat video je": deliver
only the final video. Do this step only when the user asks for thumbnails, titles or a caption.

Pick face-to-camera frames from `cut_raw.mov` (`$SK/scripts/frame_sheet.py <video> <out_dir> t1,t2,...`; it
writes `<out_dir>/sheet.jpg`), then write `$W/thumbs.json`
(`$BT/examples/thumbs.json`: a headline, a strike and a cta option) and run
```bash
"$PY" -I "$BT/scripts/thumbs.py" "$W" "$OUT"     # -> "thumbnail a/b/c.png", look at $W/thumbs.jpg
```
Write 5 titles under 60 characters from what they said (recommend the strike-style hook), and a caption with
3-5 hashtags that lists only what the video shows, including minuses like "no window". Save as
`$OUT/tajuk & caption - <clip name>.txt`. Thumbnail text sits on a white card too: pick a frame where the card
area is bright ceiling, not a dark wall panel, and a struck `strike` word on a grey ceiling reads faint.

## 7. Revisions

The user often asks for a change after seeing the video (other caption style, smaller cards, other sounds). Never
overwrite: each revision is `<clip name> - final v2 (<what changed>).mp4`, v3, ... Only re-run what changed:
captions/cards -> overlay `full` + compose + clicks (~3 min); sounds only -> just `clicks.py` on the existing
`final_nosfx.mp4` (seconds). Keep the previous `chunks.json`/`scenes.json` as `*_v<n>.json` before editing.
**Old versions: ask first, then move them to the Trash.** This skill is set up for people who are new to editing
with Claude, so never remove anything without asking. Only after the new revision is finished **and** passes its
checks (frame count, 1080x1920, stills), and after you have sent it, ask with AskUserQuestion, listing the old
exports of **that same clip** by name (`<clip name> - final.mp4`, `- final v2 (...)`, ...):
> "Video baru dah siap. Nak saya buang versi lama yang tak jadi ni ke Trash (Recycle Bin di Windows)? Masih boleh
> restore dari situ kalau perlu." options: **Ya, buang versi lama** / **Tak, simpan semua**

Only on "Ya", move them from `exports/` to the Trash (never `rm`, so the user can still restore them). On "Tak",
leave every file where it is and don't ask again for that revision. macOS:
`osascript -e 'tell application "Finder" to delete POSIX file "<path>"'`. Windows (Recycle Bin):
`powershell -NoProfile -Command "Add-Type -AssemblyName Microsoft.VisualBasic; [Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile('<C:\path>', 'OnlyErrorDialogs', 'SendToRecycleBin')"`. Never touch other clips' exports. Say which files went to the Trash and how to restore them (Trash/Recycle Bin -> Put Back/Restore). When a
revision turns out to be a lasting preference, update this skill (defaults in the scripts, rules here).
