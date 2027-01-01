# trip-reels: spec

## Inputs
| From | What | Used for |
|---|---|---|
| Wander, `<trip folder>/_tripmap/trip.js` | Every item: `id`, `type`, `day`, `t`, `dur`, `rel` (path to the original), `media`, `card` | Finding and numbering shots |
| Wander, `_tripmap/media`, `cards` | 720p videos, small photos | Sheets and close-ups |
| Wander, `overrides.json` | Archived items | Skipped |
| Originals | Full quality | The final cut, cover |

All read-only.

## Private files, in `trips/`
All of `trips/` is gitignored and stays on your computer. [examples/lisbon-2025/](examples/lisbon-2025/) shows the two files edited by hand.

| File | What |
|---|---|
| `trips/<trip>/trip.json` | The trip. See below |
| `trips/<trip>/<reel>/reel.json` | The reel. See below |
| `trips/preferences.md` | Optional. Lasting preferences, one line each, read by the `edit-reel` skill |
| `trips/ROADMAP.md` | Optional. Your own plans, and "Asks from the editor" |
| `trips/private-words.txt` | Optional. Words that must never appear in a tracked file; `tests/test_private.py` checks |

## `trips/<trip>/trip.json`
| Field | Meaning |
|---|---|
| `title` | Trip name |
| `folder` | The trip folder: its name under `TRIPS_ROOT` (from `.env`), or a full path |

If the folder isn't there, every command that takes a reel stops and says which path it tried. It never falls back to another folder.

`trips` lists the folders directly under `TRIPS_ROOT` that contain `_tripmap/trip.js`, and matches them to each `trip.json` by path. It looks one level down only.

## `trips/<trip>/<reel>/reel.json`
| Field | Meaning |
|---|---|
| `title`, `from`, `to` | Name, and first and last day (`YYYY-MM-DD`, inclusive) |
| `story`, `process`, `left_out`, `blind_spots` | Plain-language explanation, copied into `STORY.md` |
| `shots` | In order. See below |
| `cover` | `id` and `in` (seconds) of the cover frame |
| `music` | Track name to Lyria prompt |
| `music_start` | Optional. Track name to seconds to skip, to line up the beat |

**A shot:** `shot` (label from the sheets, for people), `id` (Wander's ID, what the code uses), `in` (start second, videos only), `d` (length, a multiple of 0.5), `why`. Optional: `brighten` (gamma, e.g. 1.2), and for photos `sound` (`id`, `in`), which borrows audio from a video for the natural-sound version. Videos can also have `polish`.

### `polish`: optional fixes for one shot
Any mix of the three. `polish` in `reel.py` writes them with every setting filled in, so the same settings give the same result.

| Fix | Example | What it does |
|---|---|---|
| `noise` | `{"highpass": 150, "denoise": 90}` | Less wind and rumble: cuts sound below 150 Hz, then removes steady noise at 90%. Sound only |
| `slow` | `0.5` | Half speed, and only half speed for now. **`d` stays the length on screen,** so a 2 s shot uses 1 s of footage, from `in`. The frames in between are made up from the movement. Its sound isn't slowed: the natural version plays the original sound from `in` at normal speed for all of `d`, and fades to silence if the video ends sooner |
| `grade` | `{"mask": [540, 800, 300, 420], "feather": 130, "exposure": 0.95, "shadows": 25, "highlights": -10}` | Brightens inside a soft oval and nowhere else. `mask` is centre x, centre y, width and height in the finished 1080 x 1920 picture, placed on the shot's **first** frame; it then follows the face. Replaces `brighten` on that shot |

- [FilmCraft](https://getartcraft.com/apps/filmcraft) makes them: optional, alpha software, tested with version 0.21.1 (`POLISH_APP` in `.env` is the path of `filmcraft-cli`, driven over MCP on stdin and stdout, with no window). FFmpeg first makes it a short 10-bit ProRes extract at the reel's size, so FilmCraft never opens an original, and FFmpeg makes the finished clip and does the final join.
- `slow` and `grade` make a clip with their settings in its name, as `brighten` does on its own. `noise` makes a separate `.wav`, so the picture is never cut again for it. Both stay in `work/<trip>/<reel>/clips/`, and are only made again when a setting changes.
- If FilmCraft is missing, fails, or takes over 10 minutes, `cut` says so and uses the plain cut. `build` warns about each shot that is in without its polish. The next `cut` tries again.
- A moment too short for `slow`, a photo, or a setting that isn't a number is refused by `polish`. `cut` warns and uses the plain cut.

Labels such as V18 depend on the reel's dates and on what is archived in Wander. IDs don't, so old reels keep working.

## Scores, in `work/<trip>/scores.json`
`{item id: {moment start: {question: 0 to 1}}}`. Shared by every reel of the trip, gitignored, and never paid for twice.

- A **moment** is 4 seconds of video, sent as three frames side by side from Wander's copy. A photo is one moment.
- `tag` asks the standard questions (`QUESTIONS` in `reel.py`). `ask` adds one of your own, stored as `q-...`.
- `find a b no-c` ranks moments by their worst term, shows at most two per clip, and hides anything under 50%.
- `ask "..." --where a b no-c` asks only about moments that `find a b no-c` would accept (every term at 50% or more, no per-clip limit), and shows the best of those.
- Model: `gemini-decision-2`, `POST /v1beta/decisions`. Input tokens only.

## Versions, in `trips/<trip>/<reel>/versions/`
`v1.json`, `v2.json`...: `note`, `saved`, `shots`. Local, like the rest of `trips/`. `restore` saves the current cut before going back.

## Backup
`backup` copies `trips/` and every `work/<trip>/scores.json` to `BACKUP_DIR` (from `.env`), keeping the same layout. It copies only new or changed files, checks each copy's SHA-256, and never deletes. It refuses a destination inside the repo or inside a trip folder.

## Outputs, in `out/`
| File | What |
|---|---|
| `<reel>-preview.mp4` | Small, quick and numbered. For judging, not posting |
| `<reel>-options.mp4` | Labelled options from `try` |
| `<reel>-silent.mp4` | The picture, no sound. Use it when adding a song in Instagram |
| `<reel>-natural.mp4` | Same picture, real sound |
| `<reel>-<track>.mp4` | Same picture, one per track in `music/` |
| `<reel>-cover.jpg` | Cover |
| `<reel>-storyboard.jpg` | Every shot, numbered |
| `<reel>-polish-<shot>-<fix>.mp4` | Before and after, from `polish` |
| `<reel>-built.json` | `built` (time) and `shots`: what the last `build` used. `status` compares its `id`, `in`, `d`, `brighten`, `sound` and `polish` with `reel.json`, so editing a `why` doesn't make a build out of date. `shots` holds the polish that was really used; if some wasn't ready, `wanted` holds what was asked for |

`noise` never changes the silent version: `status` then shows a separate `Natural:` line, and `build` replaces only the sound.

Video: 1080 x 1920, H.264, 23.976 fps (the camera's own rate), AAC 192 kbps. Music at -14 LUFS with a 1.5 s fade out.

## Not in scope
Posting, a web app, a database, an agent, and choosing shots without showing why.
