# trip-reels

Turns a trip's worth of photos and videos into short vertical reels, without anyone having to scroll through all of it.

I came back from Thailand with about 1,000 photos and videos (140 GB) and froze. So the work is split: Claude looks through everything and proposes, scripts do the cutting, and I only react to drafts.

Every reel explains itself. See [how the Bangkok reel was made](trips/thailand-2026/bangkok/STORY.md).

## How it works

```mermaid
flowchart LR
  W[("Trip folder<br/>originals + Wander's small copies")] --> S["sheets, close<br/>numbered frames"]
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
copy .env.example .env    # only needed for music
```

## Make a reel

With Claude Code: open this folder and type `/new-reel`. By hand:

| Step | Command (`python reel.py ...`) | You get |
|---|---|---|
| 1 | `sheets thailand-2026/bangkok` | Numbered sheets of every video and photo |
| 2 | `close thailand-2026/bangkok V18@128` | A closer look at one moment |
| 3 | Edit `reel.json` | The chosen shots, each with a reason |
| 4 | `cut`, then `build` | A silent reel and a natural-sound one |
| 5 | `cover` | The cover image |
| 6 | `compose` | Music from Lyria. Shows the cost and asks first |
| 7 | `music` | One finished reel per track |
| 8 | `story` | `STORY.md` and a storyboard picture |

**To use your own music,** drop any audio file into the reel's `music` folder and run `music` again.

Finished files land in `trips/<trip>/<reel>/out/`. Photos, videos and music never go to GitHub.

## More

[SPEC](SPEC.md) · [ROADMAP](ROADMAP.md) · [LEARNINGS](LEARNINGS.md) · [CONTRIBUTING](CONTRIBUTING.md) · [CLAUDE](CLAUDE.md)
