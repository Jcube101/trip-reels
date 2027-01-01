# trip-reels

Turn a trip's worth of photos and videos into short vertical reels for Instagram, TikTok or Shorts, without scrolling through all of it yourself.

You talk to Claude Code ("new reel for Lisbon", "12 is boring", "find a better clip"). It searches the footage, shows you short options to watch, and cuts the reel from your originals. You only react to drafts.

## Why I built it

I came back from a long trip with about 1,000 photos and videos (140 GB) and froze. Picking 20 good seconds out of hours of footage was the part I kept putting off. So the work is split: Gemini scores every moment for cents, Claude looks closely at only the best few and proposes a cut, a script does the editing, and I just say what I think.

Every reel explains itself. Each shot carries a reason, and `story` writes a `STORY.md` that says what was used, what was left out and what could have been missed. No black boxes.

## How it works

```mermaid
flowchart LR
  W[("Trip folder<br/>originals + Wander's small copies")] --> G["tag, ask<br/>Gemini scores every moment"]
  G --> S["find, look, close<br/>only the promising ones"]
  S --> C{{"Claude picks shots<br/>and says why"}}
  C --> J["reel.json"]
  J --> B["cut, build, cover"]
  W -- "originals, read-only" --> B
  B --> M["compose, music (optional)"]
  M --> O["Finished reels"]
  J --> T["story: STORY.md"]
  O --> R(("You react")) --> J
```

## You need Wander first

This tool doesn't read your camera folders directly. **[Wander](https://github.com/Jcube101/wander)** runs first: it works out when and where each photo and video was taken, and makes small 720p copies in a `_tripmap` folder inside the trip folder. trip-reels reads those copies to look, and cuts from your originals. It never changes anything in the trip folder.

## Set up

Tested on **Windows only** (PowerShell). It's plain Python and FFmpeg, so macOS and Linux may work, but nobody has tried.

1. Python 3.9 or newer, and [FFmpeg](https://ffmpeg.org/download.html) on the PATH (`ffmpeg -version` should answer).
2. [Claude Code](https://claude.com/claude-code), to edit by talking. Optional: every step also works by hand.
3. A trip folder already built with Wander, including its full build (the 720p copies).
4. In this folder:
   ```powershell
   python -m pip install -r requirements.txt
   copy .env.example .env
   ```
5. In `.env`, set `TRIPS_ROOT` to the folder that holds all your trip folders, such as `D:/`.
6. For scoring and music only: put a Google AI Studio key in `.env` as `GEMINI_API_KEY`. Use the paid tier: on the free tier, Google can use what you send to improve its products.

7. Optional: [FilmCraft](https://getartcraft.com/apps/filmcraft), a free video editor that `polish` uses to fix single shots: less wind noise, half speed, a brighter face. You never open it; `polish` runs it in the background. Put the full path of `filmcraft-cli` in `.env` as `POLISH_APP`. It's alpha software, so expect changes: tested with version 0.21.1 on Windows only. Everything else works without it, and if it fails you get the plain cut.

## Quick start

1. Run `python reel.py trips`. It lists the trips Wander has built under `TRIPS_ROOT`, so you can check yours is there.
2. Open Claude Code in this folder and say **"new reel for Lisbon, the Alfama days"**. The `edit-reel` skill takes over. It finds the trip folder, checks the footage, tells you what scoring would cost and waits for your yes, pitches up to three ideas, and builds a first cut.
3. Watch `trips/lisbon-2025/<reel>/out/<reel>-preview.mp4`. The numbers burned into it are how you talk about shots: "12 is boring", "something calmer before the market".
4. When you're happy, it cuts the final reel from your originals: a silent version, a version with the real sound, and a cover image.

By hand, the same thing, once `trips/lisbon-2025/trip.json` and a `reel.json` exist (see [examples/](examples/)):
```powershell
python reel.py status lisbon-2025/alfama     # where it stands, and what scoring would cost
python reel.py tag lisbon-2025/alfama        # score every moment (asks before spending)
python reel.py find lisbon-2025/alfama street no-night
python reel.py preview lisbon-2025/alfama
```
[RUNBOOK.md](RUNBOOK.md) has every step: new footage, a new trip, posting, going back a version, errors.

## Your preferences

Put lasting preferences in `trips/preferences.md`, one line each, and the skill follows them. For example: "Silent by default: I add songs in Instagram", "No words on screen", "Leave out nightclub footage". When you state a new lasting preference while editing, Claude tells you and adds it there.

## What leaves your computer

- **Google Gemini sees your footage when you score it.** `tag` and `ask` send small frames from your videos (three 360x640 frames per 4-second moment) and Wander's small copy of each photo to Google's Gemini API. Nothing is sent until you agree to the cost shown. `compose` sends only the text of music prompts.
- **Claude sees the frames it looks at.** When Claude Code views a sheet, close-up or search result, those images go to Anthropic as part of the conversation. It searches Gemini's scores first so it looks at as few as possible.
- **`polish` runs on your computer.** FilmCraft gets short extracts, never your originals.
- **Nothing else.** Your originals, cuts, scores and `trips/` stay on your computer, and `trips/` and `work/` are gitignored. Claude never posts anything. You do.

## What costs money

| Command | Cost |
|---|---|
| `tag` | About $0.0002 a moment (4 seconds of video, or one photo). 900 moments is about $0.18 |
| `ask "..."` | About the same per moment, for one question. `--where` asks only about moments that pass a search, for less |
| `compose` | $0.10 a music track (Google's Lyria) |

Each shows the cost and asks first, and nothing is ever scored twice. Everything else is free to run. Claude looking at pictures uses your Claude plan's allowance, not money.

## Commands

`python reel.py --help` lists everything. All take `<trip>/<reel>`, such as `lisbon-2025/alfama`, except `trips` and `backup`.

| To | Commands | Cost |
|---|---|---|
| See which trips are ready | `trips` | Free |
| See where a reel stands | `status` | Free |
| Look at footage | `sheets`, `look`, `close` | Free |
| Score it, then ask it anything | `tag`, `ask` | Cents, asks first |
| Search the scores | `find smiling street no-night` | Free |
| Edit | `show`, `swap`, `add`, `drop`, `move`, `try`, `preview` | Free |
| Fix one shot, with a before-and-after | `polish` (needs FilmCraft, optional) | Free |
| Keep and go back | `save`, `versions`, `restore`, `backup` | Free |
| Finish | `cut`, `build`, `cover`, `story` | Free |
| Music | `compose`, then `music` | $0.10 a track, asks first |

**To use your own music,** drop any audio file into the reel's `music` folder and run `music`.

## More

[RUNBOOK](RUNBOOK.md) · [SPEC](SPEC.md) · [ROADMAP](ROADMAP.md) · [LEARNINGS](LEARNINGS.md) · [CONTRIBUTING](CONTRIBUTING.md) · [CLAUDE](CLAUDE.md) · MIT [LICENSE](LICENSE)
