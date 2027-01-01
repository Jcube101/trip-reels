# trip-reels: spec

## Inputs
| From | What | Used for |
|---|---|---|
| Wander, `<trip folder>/_tripmap/trip.js` | Every item: `id`, `type`, `day`, `t`, `dur`, `rel` (path to the original), `media`, `card` | Finding and numbering shots |
| Wander, `_tripmap/media`, `cards` | 720p videos, small photos | Sheets and close-ups |
| Wander, `overrides.json` | Archived items | Skipped |
| Originals | Full quality | The final cut, cover |

All read-only.

## `trips/<trip>/trip.json`
| Field | Meaning |
|---|---|
| `title` | Trip name |
| `folder` | Trip folder. `TRIP_DIR` in `.env` is used only when this folder isn't there |

## `trips/<trip>/<reel>/reel.json`
| Field | Meaning |
|---|---|
| `title`, `from`, `to` | Name, and first and last day (`YYYY-MM-DD`, inclusive) |
| `story`, `process`, `left_out`, `blind_spots` | Plain-language explanation, copied into `STORY.md` |
| `shots` | In order. See below |
| `cover` | `id` and `in` (seconds) of the cover frame |
| `music` | Track name to Lyria prompt |
| `music_start` | Optional. Track name to seconds to skip, to line up the beat |

**A shot:** `shot` (label from the sheets, for people), `id` (Wander's ID, what the code uses), `in` (start second, videos only), `d` (length, a multiple of 0.5), `why`. Optional: `brighten` (gamma, e.g. 1.2), and for photos `sound` (`id`, `in`), which borrows audio from a video for the natural-sound version.

Labels such as V18 depend on the reel's dates and on what is archived in Wander. IDs don't, so old reels keep working.

## Scores, in `work/<trip>/scores.json`
`{item id: {moment start: {question: 0 to 1}}}`. Shared by every reel of the trip, gitignored, and never paid for twice.

- A **moment** is 4 seconds of video, sent as three frames side by side from Wander's copy. A photo is one moment.
- `tag` asks the standard questions (`QUESTIONS` in `reel.py`). `ask` adds one of your own, stored as `q-...`.
- `find a b no-c` ranks moments by their worst term, shows at most two per clip, and hides anything under 50%.
- Model: `gemini-decision-2`, `POST /v1beta/decisions`. Input tokens only.

## Versions, in `trips/<trip>/<reel>/versions/`
`v1.json`, `v2.json`...: `note`, `saved`, `shots`. Committed. `restore` saves the current cut before going back.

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

Video: 1080 x 1920, H.264, 23.976 fps (the camera's own rate), AAC 192 kbps. Music at -14 LUFS with a 1.5 s fade out.

## Not in scope
Posting, a web app, a database, an agent, and choosing shots without showing why.
