# Runbook

Commands first. Run them in PowerShell from this folder unless a step says otherwise. `<trip>/<reel>` looks like `lisbon-2025/alfama`.

## The one way in
Open Claude Code in this folder and say what you want: "edit the Alfama reel", "new reel for Lisbon", "find a better clip for 12". The `edit-reel` skill (`.claude/skills/edit-reel/`) handles it in the same conversation. Everything below can be done by talking to it. The commands are here for when you want to do it by hand.

## First-time setup
```powershell
python -m pip install -r requirements.txt
copy .env.example .env
```
- Put `TRIPS_ROOT` in `.env`: the folder that holds all your trip folders, such as `D:/`. Check it with `python reel.py trips`.
- Put `GEMINI_API_KEY` in `.env` (paid tier). Only scoring and music need it.
- FFmpeg has to be on the PATH. `ffmpeg -version` should answer.
- Optional, for `polish`: put `POLISH_APP` in `.env`, the full path of [FilmCraft](https://getartcraft.com/apps/filmcraft)'s `filmcraft-cli`. It's alpha software; tested with 0.21.1.
- Optional: put lasting preferences in `trips/preferences.md` (see README).
- Check it all works: `python reel.py status <trip>/<reel>`

## Edit a reel
Say "edit the <name> reel" in Claude Code, then what you think: "12 is boring", "something calmer before the market". It saves a version before each round, shows options, and re-cuts.

By hand:
```powershell
python reel.py status <trip>/<reel>     # where it stands
python reel.py show <trip>/<reel>       # the shots, numbered
python reel.py preview <trip>/<reel>    # quick numbered video
```

## Start a reel
Say "new reel for Lisbon". The skill follows `.claude/skills/edit-reel/new-reel.md`: dates, scoring (it asks first), three ideas, then a first cut.

By hand: create `trips/<trip>/<reel>/reel.json` with `title`, `from` and `to`, then run `status`. [examples/lisbon-2025/](examples/lisbon-2025/) shows a finished one.

## Add footage to a trip
1. Copy the files anywhere into the trip folder.
2. In Wander's editor for that trip, run **Scan for new files**, and wait for it to finish.
3. `python reel.py status <trip>/<reel>` shows the new moments that aren't scored yet, and what scoring them costs.
4. Score only the new ones: `python reel.py tag <trip>/<reel>`, after you agree to the cost.

Existing cuts keep working. Labels like V18 may shift; the saved shots use Wander's IDs, which don't.

## Add a new trip
Wander goes first, and you run it, because it writes into the trip folder. Follow "New trip" in [Wander's RUNBOOK](https://github.com/Jcube101/wander). In short, from your Wander checkout:
```powershell
python tripmap/build.py "<trip folder>" --name "<Title>" --tz +HH:MM --quick
python tripmap/launcher.py "<trip folder>"
```
- `--tz` is the trip's UTC offset, and it's required (Lisbon in summer is `+01:00`). Some cameras also need `--camera-offset +HH:MM` (the camera clock against UTC).
- In Wander's editor, fix places and days, then **Apply to map**.
- Then **Scan for new files**. **This step is required:** it makes the 720p copies this tool reads. `--quick` makes thumbnails only. It can take hours, and it picks up where it left off if stopped.
- You don't need Wander's access or publish steps for reels.

Then, back in trip-reels, check it's there (free):
```powershell
python reel.py trips
```
It lists the folders directly under `TRIPS_ROOT` that Wander has built, and says which are already set up here. Say "new reel for Lisbon" and the skill sets it up. By hand, create `trips/<trip>/trip.json` with the folder's name from that list:
```json
{"title": "Lisbon 2025", "folder": "Lisbon 2025"}
```
A trip kept somewhere else works too: put its full path in `folder`. Then start a reel.

## Polish a shot
Only for a shot that needs it. Say "the wind is loud in 5" or "my face is dark in 12"; the skill shows a before-and-after and waits for your yes.

By hand, for shot 5. `--try` makes the video without changing the reel:
```powershell
python reel.py polish <trip>/<reel> 5 noise --try     # less wind and rumble
python reel.py polish <trip>/<reel> 5 slow --try      # half speed
python reel.py polish <trip>/<reel> 5 grade           # a frame with a grid, for placing the oval on the face
python reel.py polish <trip>/<reel> 5 grade 540 800 300 420 --try
```
- Watch `out/<reel>-polish-5-<fix>.mp4`. Noise removal is the one to play with sound.
- To keep it, run the same line without `--try`. It's quick, because the clip is already made.
- For `grade`, look at the check picture it names: the oval has to stay on the face in the first, middle and last frames.
- Undo: `polish <trip>/<reel> 5 slow off`, or `5 off` for everything.
- Then `cut` and `build` as usual. After `noise` alone, the silent version stays exactly as it was.

## Post a reel
```powershell
python reel.py cut <trip>/<reel>
python reel.py build <trip>/<reel>
python reel.py cover <trip>/<reel>
python reel.py story <trip>/<reel>
```
1. Check that `status` says `Silent: up to date with the shots in reel.json`.
2. Move the video you want (`out/<reel>-silent.mp4` if you'll add a song in the app, `-natural.mp4` for real sound) and `out/<reel>-cover.jpg` to your phone.
3. Add a song if you want one, and set the cover.
4. Before you post, check:
   - the people in it are fine with it
   - who took any photo you didn't take yourself

Claude never posts. You do.

## Go back a version
```powershell
python reel.py versions <trip>/<reel>
python reel.py restore <trip>/<reel> 2
python reel.py preview <trip>/<reel>
```
`restore` saves what you have first, so you can come back to it.

## Back up your reels
`trips/` and `work/` are gitignored, so git doesn't keep them. `trips/` holds your `reel.json` files, versions, music and preferences; `work/<trip>/scores.json` holds the scores you paid for.

Once, put a folder in `.env`, outside this repo and outside your trip folders, ideally on another drive:
```
BACKUP_DIR=E:/trip-reels-backup
```
Then, after each editing session (free):
```powershell
python reel.py backup
```
It copies all of `trips/` and every trip's `scores.json`, skips what's already there, and checks every copy byte for byte. It never deletes anything from the backup, so a file you delete here stays there. Sheets and cut clips in `work/` aren't copied: `sheets` and `cut` make them again for free.

To restore, copy the backup's `trips` and `work` folders back into this folder.

## Common errors
**`Some Python libraries aren't installed yet`**
Run `python -m pip install -r requirements.txt`.

**`FFmpeg isn't on the PATH`**
Install FFmpeg, then open a new terminal.

**`Can't find the trip folder. Tried: ...`** or **`Can't find TRIPS_ROOT. Tried: ...`**
Plug in the drive, and check it still has the same letter. If the letter changed, update `TRIPS_ROOT` in `.env`. If the folder was renamed or moved, update `folder` in that trip's `trip.json`. It never uses another trip's folder instead.

**`Add TRIPS_ROOT to .env first`**
Set it to the folder that holds your trips. It replaces `TRIP_DIR`, which is no longer read.

**`Can't find Wander's files in ...`**
The folder is there, but Wander hasn't built it. Run Wander on the trip first.

**`No trips/.../reel.json yet`**
Start the reel first: see "Start a reel" above.

**`Add GEMINI_API_KEY to .env first`**
Only paid commands need it.

**`Can't ask here. ... run it again with --yes`**
Claude can't type "y" for you. Once you've agreed to the cost, it adds `--yes`.

**`Stopped early: Google said ...`**
What was scored is saved. Running it again carries on and only pays for the rest.

**`Using the plain cut of V18, without ...`**
That shot's `polish` didn't work, and the message says why. The reel is still fine to build. Fix the cause and run `cut` again, or remove it with `polish <trip>/<reel> <shot> off`.

**`FilmCraft isn't set up`** or **`Can't find FilmCraft. Tried: ...`**
Set `POLISH_APP` in `.env` to the full path of `filmcraft-cli`.

**`No V18 in this reel's dates.`**
Labels depend on the reel's dates. Run `show` to see the current ones.

**`Run cut first. Missing: ...`**
Run `cut`, then `build`.

**`Not scored yet: ...`**
Run `tag`, or `ask` for your own question. `--where` terms have to be scored already.

**`Add BACKUP_DIR to .env first`** or **`Can't reach ...`**
Set `BACKUP_DIR` (see "Back up your reels"), and plug in that drive.

**`Silent: built before builds recorded their shots`**
The video predates the build record. Run `build` (no re-cut needed if the clips are cut) and `status` can tell again.

## What costs money
Only these three. Each shows the cost and asks first.

| Command | Cost |
|---|---|
| `tag` | About $0.0002 a moment. 905 moments cost about $0.18 in a real run |
| `ask "..."` | About the same per moment, for one question. `ask "..." --where group night` asks only moments that pass that search, and shows the lower cost |
| `compose` | $0.10 a music track |

Everything else is free: `trips`, `backup`, `status`, `find`, `show`, edits, `polish`, `preview`, `try`, `cut`, `build`, `cover`, `story`, `music`.

`look`, `close` and `sheets` cost nothing in money, but Claude viewing their pictures uses your Claude allowance, and sends those pictures to Anthropic. So it searches scores first and looks only at a shortlist.
