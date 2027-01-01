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
| `folder` | Trip folder. `TRIP_DIR` in `.env` overrides it |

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

## Outputs, in `out/`
| File | What |
|---|---|
| `<reel>-silent.mp4` | The picture, no sound. Use it when adding a song in Instagram |
| `<reel>-natural.mp4` | Same picture, real sound |
| `<reel>-<track>.mp4` | Same picture, one per track in `music/` |
| `<reel>-cover.jpg` | Cover |
| `<reel>-storyboard.jpg` | Every shot, numbered |

Video: 1080 x 1920, H.264, 23.976 fps (the camera's own rate), AAC 192 kbps. Music at -14 LUFS with a 1.5 s fade out.

## Not in scope
Posting, a web app, a database, an agent, and choosing shots without showing why.
