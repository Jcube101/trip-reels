# Runbook

Commands first. Run them in PowerShell, from `C:\Users\jobjo\Github\trip-reels`, unless a step says otherwise. `<trip>/<reel>` looks like `thailand-2026/bangkok`.

## The one way in
```powershell
claude --agent video-editor
```
It lists your reels and asks which one, or a new one. Everything below can be done by talking to it. The commands are here for when you want to do it by hand.

## First-time setup
```powershell
python -m pip install -r requirements.txt
copy .env.example .env
```
- Put `GEMINI_API_KEY` in `.env` (paid tier). Only scoring and music need it.
- FFmpeg has to be on the PATH. `ffmpeg -version` should answer.
- Check it all works: `python reel.py status thailand-2026/bangkok`

## Edit a reel
```powershell
claude --agent video-editor
```
Pick the reel, then say what you think: "12 is boring", "something calmer before karaoke". It saves a version before each round, shows options, and re-cuts.

By hand:
```powershell
python reel.py status <trip>/<reel>     # where it stands
python reel.py show <trip>/<reel>       # the shots, numbered
python reel.py preview <trip>/<reel>    # quick numbered video
```

## Start a reel
Say "new reel for Koh Tao" to the editor. It follows `.claude/commands/new-reel.md`: dates, scoring (it asks first), three ideas, then a first cut.

By hand: create `trips/<trip>/<reel>/reel.json` with `title`, `from` and `to`, then run `status`.

## Add footage to a trip
1. Copy the files anywhere into the trip folder.
2. Open `Open Wander Editor.bat` in the trip folder, then **⋯ → Scan for new files**. Wait for it to finish.
3. `python reel.py status <trip>/<reel>` shows the new moments that aren't scored yet, and what scoring them costs.
4. Score only the new ones: `python reel.py tag <trip>/<reel>`, after you agree to the cost.

Existing cuts keep working. Labels like V18 may shift; the saved shots use Wander's IDs, which don't.

## Add a new trip
Wander goes first. You run it, because it writes into the trip folder. From `C:\Users\jobjo\Github\wander`:
```powershell
python tripmap/build.py "<trip folder>" --name "<Title>" --tz +HH:MM --quick
python tripmap/launcher.py "<trip folder>"
```
- `--tz` is the trip's UTC offset, and it's required (Thailand is `+07:00`). DJI clips also need `--camera-offset +HH:MM` (the camera clock against UTC).
- Open `Open Wander Editor.bat` in the trip folder. Fix places and days, then **Apply to map**.
- Then **⋯ → Scan for new files**. **This step is required:** it makes the 720p copies this tool reads. `--quick` makes thumbnails only. It can take hours, and it picks up where it left off if stopped.
- You don't need Wander's Access or Publish steps for reels.

Then, back in trip-reels, create `trips/<trip>/trip.json`:
```json
{"title": "Bali 2027", "folder": "D:/Bali 2027"}
```
Then start a reel.

Wander's full steps: `../wander/RUNBOOK.md`, under "New trip".

## Post a reel
```powershell
python reel.py cut <trip>/<reel>
python reel.py build <trip>/<reel>
python reel.py cover <trip>/<reel>
python reel.py story <trip>/<reel>
```
1. Check that `status` says `Silent: up to date`.
2. Move `out/<reel>-silent.mp4` and `out/<reel>-cover.jpg` to your phone.
3. In Instagram, add a song and set the cover.
4. Before you post, check:
   - the people in it are fine with it
   - who took any WhatsApp photo
   - there is no nightclub footage

Claude never posts. You do.

## Go back a version
```powershell
python reel.py versions <trip>/<reel>
python reel.py restore <trip>/<reel> 2
python reel.py preview <trip>/<reel>
```
`restore` saves what you have first, so you can come back to it.

## Common errors
**`Some Python libraries aren't installed yet`**
Run `python -m pip install -r requirements.txt`.

**`FFmpeg isn't on the PATH`**
Install FFmpeg, then open a new terminal.

**`Can't find Wander's files in ...`**
Plug in the drive. If the drive is in, run Wander on the trip first.

**`No trips/.../reel.json yet`**
Start the reel first: see "Start a reel" above.

**`Add GEMINI_API_KEY to .env first`**
Only paid commands need it.

**`Can't ask here. ... run it again with --yes`**
The editor can't type "y" for you. Once you've agreed to the cost, it adds `--yes`.

**`Stopped early: Google said ...`**
What was scored is saved. Running it again carries on and only pays for the rest.

**`No V18 in this reel's dates.`**
Labels depend on the reel's dates. Run `show` to see the current ones.

**`Run cut first. Missing: ...`**
Run `cut`, then `build`.

**`Not scored yet: ...`**
Run `tag`, or `ask` for your own question.

## What costs money
Only these three. Each shows the cost and asks first.

| Command | Cost |
|---|---|
| `tag` | About $0.0002 a moment. All of Bangkok (905 moments) was about $0.18 |
| `ask "..."` | About the same per moment, for one question |
| `compose` | $0.10 a music track |

Everything else is free: `status`, `find`, `show`, edits, `preview`, `try`, `cut`, `build`, `cover`, `story`, `music`.

`look`, `close` and `sheets` cost nothing in money, but the editor viewing their pictures uses your Claude allowance. So it searches scores first and looks only at a shortlist.
