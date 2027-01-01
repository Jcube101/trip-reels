# trip-reels

Turns a trip's worth of photos and videos into short vertical reels, without anyone having to scroll through all of it.

I came back from Thailand with about 1,000 photos and videos (140 GB) and froze. So the work is split: Claude looks through everything and proposes, scripts do the cutting, and I only react to drafts.

Every reel explains itself. See [how the Bangkok reel was made](trips/thailand-2026/bangkok/STORY.md).

## How it works

```mermaid
flowchart LR
  W[("Trip folder<br/>originals + Wander's small copies")] --> G["tag, ask<br/>Gemini scores every moment"]
  G --> S["find, look, close<br/>only the promising ones"]
  S --> C{{"Claude picks shots<br/>and says why"}}
  C --> J["reel.json"]
  J --> B["cut, build, cover"]
  W -- "originals, read-only" --> B
  B --> M["compose, music"]
  M --> O["Finished reels"]
  J --> T["story: STORY.md"]
  O --> R(("I react")) --> J
```

[Wander](https://github.com/Jcube101/wander) goes first: it works out when and where each shot happened and makes small copies. This tool reads those, then cuts from the originals.

## Set up

Needs Python 3.9+, FFmpeg on the PATH, and a trip already built with Wander.

```powershell
pip install -r requirements.txt
copy .env.example .env    # needed for scoring and music
```

## Edit a reel by talking to it

```powershell
cd C:\Users\jobjo\Github\trip-reels
claude --agent video-editor
```

Then say what you think: "12 is boring", "look closer at the Jenga video", "something calmer before karaoke", "go back to yesterday's version". It looks at the footage, shows you options to watch, and re-cuts.

## Start a new reel

The same way in: run `claude --agent video-editor` and say "new reel for Koh Tao". It checks the footage is scored (asking before it spends anything), pitches ideas and waits for you to pick.

Step-by-step for everything else (setup, new footage, a new trip, posting, going back a version, errors, costs): [RUNBOOK.md](RUNBOOK.md).

## By hand

`python reel.py --help` lists everything. All take `<trip>/<reel>`, such as `thailand-2026/bangkok`.

| To | Commands | Cost |
|---|---|---|
| See where a reel stands | `status` | Free |
| Look at footage | `sheets`, `look`, `close` | Free |
| Score it, then ask it anything | `tag`, `ask` | Cents, asks first |
| Search the scores | `find smiling street no-night` | Free |
| Edit | `show`, `swap`, `add`, `drop`, `move`, `try`, `preview` | Free |
| Keep and go back | `save`, `versions`, `restore` | Free |
| Finish | `cut`, `build`, `cover`, `story` | Free |
| Music | `compose`, then `music` | $0.10 a track, asks first |

**To use your own music,** drop any audio file into the reel's `music` folder and run `music` again.

Finished files land in `trips/<trip>/<reel>/out/`. Photos, videos and music never go to GitHub.

## More

[RUNBOOK](RUNBOOK.md) · [SPEC](SPEC.md) · [ROADMAP](ROADMAP.md) · [LEARNINGS](LEARNINGS.md) · [CONTRIBUTING](CONTRIBUTING.md) · [CLAUDE](CLAUDE.md)
