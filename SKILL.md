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
  hari tu", "edit hotel video", or types /khai-editor.
---

# khai-editor

One raw room-tour clip in, **one** finished video out (`<clip> - final.mp4`), and nothing else unless asked
(no thumbnails, titles or caption file by default). No draft or "peringkat" exports:
check your work on stills, not by handing the user intermediate videos. Talk to the user in their language
(usually casual Malay), a few lines per message.

The user wants to drop footage and get a finished video: work end to end without stopping for style questions.
Make the calls yourself (card style, flipping a mirrored clip, wording) and list them in the final message. Ask
only when truly blocked, with **one standing exception: the text hook**. Before starting the edit, ask the user
whether this video gets a hook (AskUserQuestion, after the transcript so you can offer 2-3 hook lines written
from what the clip says, plus "Tak perlu hook"). In the same AskUserQuestion call, ask a second question:
**cut or not** ("Nak saya cut sendiri atau biar je?": "Cut sendiri" = word-level cuts (fillers, false starts,
retakes, dead pauses) + strongest line first + zoom as in step 2,
"Biar je" = whole clip, no cuts, no zoom, as for already-edited voiceover clips). Wait for both answers, then
work end to end. The hook is always the clean style (the user removed the Bold TikTok style: "buang gaya bold").

**Project folders** (`$P` = `~/Desktop/AI Video Editor`; the user set these up):
- `$P/raw/`: the user drops raw footage here. **Edit only clips from this folder.** When the user says "edit"
  without naming a clip, take every clip in `raw/` that has no `<clip name> - final*.mp4` in `exports/` yet,
  one after another (one hook + cut question per clip). Never edit, move or delete anything in `raw/`.
- `$P/reference/`: reference videos. Use one only when the user asks to follow a reference ("ikut reference");
  take the file they name, else the newest one there. Match its caption style, cards, pacing and cuts from crops
  at 2x, and say what you copied from it. Never edit anything in `reference/`.
- `$P/asset/`: pictures the user keeps for videos (logo, map, room or product shots). Put one on screen with a
  `photo` scene (step 4) **only when it shows what the speaker is saying right then** and the footage doesn't
  already show it: the logo when the hotel is named, a map when the location is explained, the room when it is
  described off-camera. Not every video needs one; never add a picture just to decorate. Look at each file first
  (open it as an image) so you know what it shows. Never edit, move or delete anything in `asset/`; say which
  picture you used and where.
- `$P/exports/`: every finished video goes here (`<clip name> - final.mp4`, revisions `- final v2 (...)`), plus
  thumbnails/titles when asked. Nothing else: work files stay in `$W`.

Requires the `claude-shorts` skill (venv, whisper, ffmpeg, its scripts). Variables:
- `$SK` = `~/.claude/skills/claude-shorts`, `$BT` = this skill's folder, `$PY` = `~/.cache/claude-shorts/venv/bin/python`
- `$W` = a work folder in the session scratchpad; `$OUT` = `$P/exports/`
- `export PATH="$HOME/.cache/claude-shorts/bin:/opt/homebrew/bin:$PATH"`; run `$BT/scripts/*` with `"$PY" -I`.
- Never overwrite a file in `$OUT`; new files get new names. Only exception: old versions of the same clip (step 7).

**Speed and heat** (the user's 8 GB MacBook Air got hot and an edit took ~8 min: "kenapa sekarang ambil masa
lama, macbook jadi panas"): every video encode uses Apple's media engine (`h264_videotoolbox`: render_cut and zoom at
40M, the final at 14M), the overlay layer is QuickTime RLE, zoom and grade share one encode, and the face check reads
half-size frames in one decode. A 59 s clip now takes ~2 min end to end with the same picture (PSNR ~40 dB against the
old x264 render, no visible difference). Keep it that way: no libx264 `medium`, no extra full pass for a filter that
can join an existing encode, and run long steps in the background.

## 1. Transcript

Probe the clip (must be vertical; note its `r_frame_rate` = `<fps>`, passed everywhere). Look at a contact sheet
(`ffmpeg -i clip -vf "fps=0.5,scale=180:-1,tile=7x2" -frames:v 1 sheet.jpg`) to see what each moment shows.
```bash
"$PY" "$SK/scripts/transcribe.py" <clip> "$W" --lang auto
```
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
   inpaints them, which leaves a much softer trace. One-time setup, then preview before the full pass:
```bash
python3 -m venv ~/.cache/bilik-tour/cvenv && ~/.cache/bilik-tour/cvenv/bin/pip install -q numpy opencv-python-headless
CV=~/.cache/bilik-tour/cvenv/bin/python
"$CV" -I "$BT/scripts/dewm.py" <clip> "$W/dewm_prev.png" 6.8,11.0,35.4 --box 370,710,1110,1190   # before | after
"$CV" -I "$BT/scripts/dewm.py" <clip> "$W/src.mov" --box 370,710,1110,1190 --fps <fps>           # use as <clip>
```
   Size `--box` from crops of the longest burned words (two-word lines like "SAHAJA LAH" are widest). Keep the
   new subtitles' `y` over that box (`chunks.json` `"y"`; the zoom moves the box down ~30-60 px), so they cover
   what trace is left.

**Variable frame rate** (iPhone clips that mix 60 and 30 fps): `nb_frames / duration` far from `r_frame_rate` (IMG_2209:
1143 frames in 27.7 s at a stated 29.97) makes `render_cut.py` cut by the wrong frame numbers ("frame count
mismatch", 711 of 742). Make a constant-rate copy first and use it as `<clip>` everywhere:
```bash
ffmpeg -i <clip> -map 0:v:0 -map 0:a:0 -vf "fps=<fps>,format=yuv420p" -c:v libx264 -crf 12 -preset fast -c:a pcm_s16le "$W/src.mov"
```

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
- **Never cut the speaker's own asides or personality lines** ("Panas lah dekat luar, kita explain dekat dalam
  lah"): only fillers, false starts, retakes and dead pauses go. The user asked why that line was cut and had it
  put back. If a real line seems off-topic, keep it and mention it; cut it only when the user says so.
- **Bloopers go**: a reaction to a mishap ("Eh, what the?" at the door), a mumble or noise is not an aside;
  cut it (the user: "intro kenapa macam ada bloopers, buang").
- **Every word ends whole** (the user: "make sure semua perkataan saya sebut habis"). Whisper often ends a word
  early, so a range ending on its time clips the last syllable ("Damai Avenue Ho-"). `snap_cuts.py` flags
  `<- speech ... right after the end`: read the levels past that edge and move the end to where the word's tail is
  quiet (it was 0.2 s late on "Hotel", 0.3 s on the closing "Hotel."), but not into a filler that follows.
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
"$PY" -I "$BT/scripts/grade.py" "$W" preview 2,<mid>,<late>     # grade_prev.jpg (see Colour grade below)
"$PY" -I "$BT/scripts/grade.py" "$W" vf                           # grade_vf.txt
"$PY" -I "$BT/scripts/zoom.py" "$W" <fps> --grade && mv "$W/cut.mov" "$W/cut_raw.mov" && mv "$W/cut_zoom.mov" "$W/cut.mov"
```
Zoom and grade run in **one encode** (`--grade`): the user's 8 GB MacBook got hot and slow with a separate pass
per step ("macbook saya jadi panas"), so never add a full re-encode where a filter can join an existing one.
`zoom.py`: 1.10x punch-in on every other piece, +3% ease-out push every 3 s. A frame count one short of the
expected count (`1495 (expected 1496)`) is rounding and fine; anything larger, look at the segments.

**Colour grade (default, every video)**: in the zoom encode (and on the "Biar je" path after `render_cut.py`), before
captions and cards, so the white cards stay white:
```bash
"$PY" -I "$BT/scripts/grade.py" "$W" preview 2,<mid>,<late>     # grade_prev.jpg: before on top, after below
```
(the grade itself is applied by `zoom.py --grade` above; on the "Biar je" path, where there is no zoom, run
`"$PY" -I "$BT/scripts/grade.py" "$W" <fps>` and swap `cut_grade.mov` in as `cut.mov`)
Clean, bright, neutral: white balance measured per clip from the white walls/marble, skin lifted (never darker: the
user rejected an S-curve that made their skin look dark), +5% saturation, faint warmth, whites kept white, no
crush, no clip, no teal-orange or matte LUT looks (the user approved this look on The Booster clip). Look at
`grade_prev.jpg` first: faces must be at least as bright as before. A face in shade (outdoors in hard sun, backlit: the user said
"muka saya nampak gelap") needs more: run both commands with `BOOST=0.06` in front, which lifts skin and shadows and
leaves the sky and whites alone. Skip the grade only for a clip that already
comes graded (an edited voiceover export) or when the user asks.

**Voice EQ (default, every video)**: right after the grade, a light EQ on the speaker's **own** voice. No AI
re-synthesis by default: the user heard CrispVoice on IMG_2209 and said "weh peliknya suara aku" (it rebuilds
the voice with a model that never learned Malay), then "ya, matikan". Takes seconds:
```bash
ffmpeg -v error -y -i "$W/cut.mov" -vn -ac 1 -ar 48000 -c:a pcm_s16le "$W/voice_in.wav"
ffmpeg -v error -y -i "$W/voice_in.wav" \
  -af "highpass=f=70,equalizer=f=140:t=o:w=1.4:g=2.5,equalizer=f=320:t=o:w=1.2:g=-1.5,equalizer=f=4000:t=o:w=1.5:g=2,deesser=i=0.3" \
  -c:a pcm_s24le "$W/voice_final.wav"
mv "$W/cut.mov" "$W/cut_rawvoice.mov"
ffmpeg -v error -y -i "$W/cut_rawvoice.mov" -i "$W/voice_final.wav" -map 0:v -map 1:a -c:v copy -c:a pcm_s16le -ar 48000 -shortest "$W/cut.mov"
```
Rumble cut, a little warmth at 140 Hz, a little less mud at 320 Hz, a little clarity at 4 kHz, a soft de-esser:
it only rebalances the real voice, so it still sounds like them. Keep the gains this small; the stronger chain
(bass +5, 4 kHz +3.5, highshelf +2.5) was tuned on CrispVoice output. Skip it on already-edited voiceover clips
with a music bed. `compose.py` sets loudness to -14 LUFS.

**CrispVoice: only when the user asks for it** (installed at `~/.cache/crispvoice`), e.g. very noisy audio. Run it
on `voice_in.wav` before the EQ, in the background (about 8 x the clip's length on this 8 GB Mac):
`~/.cache/crispvoice/enhance "$W/voice_in.wav" "$W/voice_out.wav" --device cpu`, then EQ `voice_out.wav` instead.
Always `--device cpu` (GPU mode runs out of memory on 8 GB, then crashes on the fallback with `device string:
auto`; never raise the memory limit, it can freeze the Mac). Check the duration is unchanged, and warn the user it
can make their voice sound unlike them.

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

**Subtitle style is the default** (the user picked it from a reference video): Avenir Next, ~54 px, white,
regular words Medium, keywords Bold, emphasis italic, the whole line cuts in at once, no colour, no karaoke, firm
tight shadow so the thin face reads on white walls and marble. Use `"style": "karaoke"` (big Inter Bold, dim ->
white, keywords orange) only if the user asks for it. If the user sends a reference clip for captions, match
its font weight, size, position and animation from crops at 2x, and save it as an option here.
**Face safe zone (default, every video)**: a caption must never sit on the speaker's face (the user: "subtitle
buat bawah dagu, buat sebagai safezone kalau nampak subtitle lindung muka"). After writing `chunks.json`:
```bash
"$PY" -I "$BT/scripts/facesafe.py" "$W"     # half-size frames in one pass; writes per-line "ys" into chunks.json
```
It finds the face in each line's start, middle and end frame with macOS Vision (`faces.swift`, compiled once to
`~/.cache/khai-editor/faces`) and moves only the lines that would cross the face to just under the chin; lines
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
**Minimum motion (the user: "banyak motion graphic yang dulu ada sekarang dah tak banyak")**: about one element
every 3-4 s, ~17-22 sound cues in 40-50 s (scale for shorter clips: a 30 s video wants ~12-15), and a mix of types,
never pills or photos alone. Read every line for its shape and give it the matching element:
- a list of things said one after another ("TV, aircon, meja solek") -> `tiles`, each popping on its word;
- a contrast ("bukan X, Y", "tapi", "tak ada ... tapi ada ...") -> `strike`;
- a short strong statement or adjective ("luas.", "selesa.", "murah.", a number or price) -> `headline`;
- a recap of what was covered, or the closing summary -> `checklist` (honest minuses with `ok: false`);
- two options compared (sejuk/panas, with/without) -> `bars` or two side-by-side pills;
- a section change ("bilik air", "kepala katil") -> `pill`.
Pictures from `asset/` come on top of this, never instead of it. The earlier "bukan semua perlu pakai card" means no
white **card** where it adds nothing (use card-free headline/strike instead), not fewer animations. Count the cues
`clicks.py` prints: under the range means lines were missed, go back and fill them.
**No CTA card** (the user: "buang cta card"). The video ends on the speaker's own closing line ("cek beg
kuning", "book sekarang") with captions only, or a plain `headline`/`pill` if it needs one, never the `cta`
question + name card + button. Use `cta` only when the user asks for it in that video.

| type | use | keys |
|---|---|---|
| `hook` | first, **only if the user said yes**: scroll-stopping line from frame 0, no card, no label (see below) | `t1,lines,pill?,style?` (`"dark"` = on a near-black card, only on request) |
| `headline` | big statements ("muat je.", "luas.", "selesa."), no card | `t0,t1,label?,lines:[[{text,style:sans/serif/serif-grey,size?,icon?,t}]],pill?{text,icon,t},hide_captions?,style?` (`"card"` = on a white card) |
| `strike` | "not X, Y": `X?` struck through (orange line), `Y.` below, no card | `t1,from{text,t,strike_t},to{text,icon?,t}` |
| `pill` | short section markers ("📍 Kepala katil", "🚿 Bilik air"); also small facts on a `photo` (two side by side at `y` ~805, `cx` 395 / 690: "🪟 Ada tingkap" + "🚫 Takde tingkap" on IMG_2211, the user asked for them) | `text,icon?,t0,t1,dark?,cx?,y?` |
| `tiles` | facilities popping one by one, then all ticked | `title,t0,t1,tick_t?,items:[{icon,name,t}]` (2-5 items) |
| `bars` | two-option comparisons (air sejuk/panas) | `title,t0,t1,rows:[{icon,name,fill_t,color,note?,note_t?}]` |
| `checklist` | recap card ("Bilik standard king") | `title,t0,t1,rows:[{icon,name,t,ok?}]`; `ok:false` = grey dash, keep honest minuses |
| `photo` | a picture from `asset/` while it is being talked about: rounded, thin white rim, soft shadow, springs in; optional pill under it | `file` (name in `asset/`, or a full path), `t0,t1,w?` (default 600, max height 640)`,y?` (default 240)`,caption?,icon?,caption_t?,rim?` (false = no white rim) |
| `cta` | **off by default, only if the user asks**: closing question, hotel card, dark button | `t0,t1,question?,icon,name,sub?,name_t,button?,button_t` |

`icon` is an emoji (`"tick"` for a green tick in a pill). Style rules from the reference video: bold sans
word + serif-italic word on one line ("**Bilik** *standard.*", "**muat** *je.*"); small grey spaced label above, with no orange dot before it or before card titles (the user: "dot di atas tu semua buang");
**a card only where it holds something together** (the user: "bukan semua perlu pakai card, letak yang mana
sesuai sahaja"). Text-only moments (`hook`, `headline`, `strike`) are card-free: white words with a dark
outline + soft shadow (`glow()`), readable on any footage. Grouped things (`tiles`, `checklist`, `bars`, `cta`)
sit on a **small** white card sized to its content (~360-600 px wide); `pill` stays a small chip.
**Glass cards** (on request, "white glass card"): put `"cards": "glass"` at the top of `scenes.json`. Every white
card, tile and light pill turns frosted: milky see-through white with a bright rim, and `overlay.py` blurs the
footage under it (it reads `cut.mov` frame by frame, so `full` runs a little slower). Labels and bar notes turn
darker so they read on the glass; dark pills (CTA button) stay solid. Everything
lives in the ceiling area y 220-480. The user rejected big cards ("besar sangat, mengganggu"): never pass `size`
above the defaults except for thumbnails. Use `"style": "card"` on a headline only when its footage is so busy
that the glow is not enough (check the still). Colour one line per
headline orange (`"color": "orange"`) for the number or promise that matters ("120 pax.", "kaw-kaw murah.");
cards move in with the measured motion from **motionmaxxing** (installed as its own skill at
`~/.claude/skills/motionmaxxing` -> `~/.cache/motionmaxxing`, the user asked for it): landing decelerates
(`soft_land`, ~12 f) from slightly oversize (pills and tiles from 1.3x with `snap_settle`, cards from 1.06x plus a
64 px rise), nothing grows from zero, no bounce, opacity only over the first ~5 frames, and leaving accelerates
(`accel_exit`: shrink + lift, fading at the very end). For a stand-alone motion graphic (a promo, an intro, a
brand sting rather than an edit of footage) use the motionmaxxing skill itself. Captions hide while a headline repeats the spoken words (`hide_captions`
= start time, `0.0` works for the opening, `strike` and `cta` hide automatically). A sans + serif pair on one
line fits only about 16 characters ("Tak berani bersuara?" overflows): put the serif word on its own line. Some
emoji have no glyph in the card font and render as a box (🛒): use an arrow (↓ ↗) in buttons instead. A CTA button text the user did not say ("Book sekarang")
must be mentioned to them as your suggestion.
**Text hook: only if the user said yes** (ask before the edit, see the top; the user: "tanya dulu saya kena buat
tak dulu sebelum proceed"). Use the line they picked or wrote. It's a `hook` scene: the
same layout as `headline` but **with no card** by default (the user picked card-free over a dark card): white
words (one orange) ~25% bigger than a headline, each with a tight dark outline plus a soft wide shadow (`glow()`
in cards.py), so they read on bright walls and busy signs without a box. On screen from frame 0 so the first
frame (also the feed cover) already says why to keep watching. **No small label above the hook** (the user:
no "ACCESS CARD" over the hook; `cards.py` drops `label` on hooks). Keys: `t1,lines,pill?,style?` (`t0`
defaults to -0.35 so the text is fully in at frame 0).
**The whole title shows at once, from frame 0** (the user: "terus tunjuk semua", so a viewer reads the title
straight away): never give hook words a `t`, no word-by-word build. Write it from what
the video actually says, as a question or a bold claim, max ~6 words in two lines. **Always two fonts**: line 1
bold sans (`"style": "sans"`, the key word `"color": "orange"`), line 2 the serif italic (`"style": "serif"`, white).
Never both lines sans: the user noticed hooks had become "satu font je" and wanted back the look of the first
videos, bold on top and the artistic italic under it (e.g. "Penat bila **petang?**" / *cuba ni.*). Examples:
"Hotel **RM80** / *dekat bandar Kuantan?*", "Bilik **family** / *ada tingkap.*", "**3 jenis** bilik / *pilih
sendiri.*". Hold it through the first spoken sentence (usually 2.5-4.5 s, end on a word end), let captions run
under it, and don't follow it with a headline that repeats the same words: start the next card on the next idea.
It gets a whoosh like any card; every other card stays white. Check the hook still on its frames: orange on
a red sign is the weakest case. `"style": "dark"` puts it on a near-black card instead (only if the user asks).
```json
{"type": "hook", "t1": 4.3,
 "lines": [[{"text": "Hotel", "style": "sans"}, {"text": "RM80", "style": "sans", "color": "orange"}],
           [{"text": "dekat bandar Kuantan?", "style": "serif"}]]}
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

## Reference styles

**"Split graphic" (Claude SEO reel; file: `reference/split graphic style (Claude SEO).mp4`, studied 2026-11-11 when
the user said "belajar style video ni").** Measured on the 720x1280 original, scaled to 1080x1920:
- **Layout:** the top ~70% is a near-black ground (#020002) with a faint dot grid (grey #343134 dots every ~36 px);
  the speaker sits in a **rounded panel at the bottom** (top edge at y ~1405, 34 px side inset, ~24 px corners,
  cropped to head and shoulders). About every 10-15 s it cuts to the speaker **full screen** for one line ("But
  here's the insane part", "every single time"), with the caption small over the chest.
- **Title, top, held from frame 0:** two fonts on two lines, line 1 small white bold sans + one coral serif-italic
  word ("Claude Just *Changed*"), line 2 big white bold sans with a **coral underline** ("SEO Forever"), centred at
  y ~250-380. Same two-font rule as our hook, plus the underline.
- **Captions:** white bold sans (SF Pro / Inter SemiBold), ~68 px, 2-3 words per line, no colour, no shadow
  (black ground), centred on the seam just above the speaker panel (y ~1290). Each line cuts in whole.
- **Graphics fill y ~420-1180 and change on every phrase (~1-1.5 s):** flat white UI mock-ups with soft shadows on
  black, drawn for the point being said: a chat input typing "/seo", a site map whose pages pop in and connect with
  coral lines, a Google results list that re-ranks (green = ours, red "Competitor" tags), a "Pricing" page that
  gets fixed, three tool cards (SEO / Keyword Finder / Page Writer, "SKILL.md") hanging off the brand icon by
  coral lines, a price card "$15,000 / *A Month*" (serif italic sub-line). One brand accent only: coral
  (~#D97757, the Claude sunburst); everything else white, grey, black.
- **Motion:** pieces fly in from the side or pop from small with a little blur, lines draw, lists re-order; the
  frame is never still. The previous graphic shrinks or slides away as the next arrives (no fade to black).
- **Ending:** the reference closes on a coral "Comment SEO" pill; ours does not (the user dropped it): end on the
  speaker's own closing line, at most a `price` or `pill`, like the default style's no-CTA rule.

**When to use it:** when the user asks for this look ("split graphic", "macam video Claude SEO", "graphics atas,
saya bawah"). Best for seated talk-to-camera explainers; on a walk-through room tour the panel follows the face per
cut piece, and pieces with no face show the room. Built 2026-11-11 ("ya, bina"). **How:**
1. Cut, zoom/grade and voice EQ as usual, then write `chunks.json` (skip `facesafe.py`: split.py places captions).
2. Pick 1-3 lines worth a **full-screen** cut-away (the punch line, "tapi yang paling best...", the price), then
   ```bash
   "$PY" -I "$BT/scripts/split.py" "$W" <fps> --full "4.2-7.0,32.3-34.0" && mv "$W/cut.mov" "$W/cut_nosplit.mov" && mv "$W/cut_split.mov" "$W/cut.mov"
   ```
   It draws the black dot-grid ground, puts the speaker in the bottom panel (crop per cut piece from the face),
   and sets the captions: every word bold white on the seam (y 1290), y 1530 inside a full-screen range.
3. Write `scenes.json` with the split scene types (graphics live in y ~420-1180; keep them out of full-screen
   ranges; one per phrase, changing every 1-2 s, coral the only accent):
   | type | keys |
   |---|---|
   | `title` | top title from frame 0: `t1,top:[{text,style:sans/serif,size?,color?}],main,size?,y?` (coral underline under `main`) |
   | `input` | chat box typing its text: `t0,t1,text,type_t?,w?,y?` |
   | `list` | rows popping in order: `t0,t1,bar?,icon?,rows:[{text,t,ok?,tag?,tag_color?}],y?` (`ok` = green outline, `tag` = red pill such as "Kompetitor") |
   | `browser` | window with url, heading, sub, button, 3 blocks that turn coral at `fix_t`: `t0,t1,url,heading,sub?,button?,button_t?,fix_t?,y?` |
   | `tree` | root with child cards on coral lines: `t0,t1,root_icon?/root_text?,children:[{icon,name,sub?,t}],y?` |
   | `price` | big number + coral serif sub: `t0,t1,value,sub?,size?,y?` ("RM80" / *satu malam*) |
   | `comment` | **off by default, only if the user asks** (the user: "comment belakang tu tak perlu"): coral "Comment WORD" over an input typing WORD: `t0,t1,word,y?` |
   `photo`, `tiles`, `checklist`, `pill` and `headline` still work on the black ground.
4. `overlay.py` full, `compose.py`, `clicks.py` as usual (the new types have their sounds).
Check `qa_cards.jpg`: the face is in the panel, nothing overlaps the seam caption, the title clears the top 220 px.
Demo: IMG_2268 rendered in this layout (scratch `demo split graphic`).
**Split + explainer diagram** (the user picked `explainer-diagram` from the claude-video-studio gallery for the top
of the split, on the RM80 video): build the diagram as a 1080x1920 HyperFrames piece (white dot grid, one-word
cards with a line icon, wires that draw, a blue packet arriving at each card on its spoken word, the camera
following the active card with a slow push-in, a pull-out to the whole machine at the recap), keep everything in
y 0-1240, render it with `claude-video-studio/scripts/render.sh ... high`, then
`split.py "$W" <fps> --ground <diagram.mp4> --light` (navy captions, no shadow) and add `{"type": "cue", "t": ...,
"sound": "pop"}` scenes so each card arrival still gets its sound. No `--full` ranges here (navy captions on footage
would not read). The RM80 piece lives in scratch `rm80-diagram/index.html` as a starting point: change `C` (word,
icon, time, x, y) per video.

## 7. Revisions

The user often asks for a change after seeing the video (other caption style, smaller cards, other sounds). Never
overwrite: each revision is `<clip name> - final v2 (<what changed>).mp4`, v3, ... Only re-run what changed:
captions/cards -> overlay `full` + compose + clicks (~3 min); sounds only -> just `clicks.py` on the existing
`final_nosfx.mp4` (seconds). Keep the previous `chunks.json`/`scenes.json` as `*_v<n>.json` before editing.
**Old versions go once the new one is done** (the user: "lepas awak siap baru, buang video lama"): only after
the new revision passes its checks (frame count, 1080x1920, stills), move every older export of **that same clip**
(`<clip name> - final.mp4`, `- final v2 (...)`, ...) from `exports/` to the macOS Trash
(`osascript -e 'tell application "Finder" to delete POSIX file "<path>"'`), never `rm`, so the user can still
restore it. Never touch other clips' exports. Say which file went to the Trash. When a
revision turns out to be a lasting preference, update this skill (defaults in the scripts, rules here).
