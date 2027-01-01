# trip-reels: learnings

| What happened | Why | Rule |
|---|---|---|
| The first reel felt like a black box | The reasons lived only in the chat | Every shot carries a `why`; `story` turns them into `STORY.md` |
| Real sound alone wasn't enjoyable | Twenty short clips means twenty changes of sound | Music by default. Keep the natural version for reels built around it |
| Shot labels (V18) would have shifted when dates or archived shots changed | They are just positions in a list | `reel.json` stores Wander's IDs; labels are for people |
| Swapping music would have meant re-cutting | Cuts and beat have to agree | Every shot is a multiple of 0.5 s, and music is 120 BPM. One picture, any track |
| Cutting 20 shots took several minutes | Originals are 10-bit HEVC at about 70 Mbps | Look at Wander's 720p copies; touch originals only for the final cut. `cut` skips what's done |
| The reel looked horizontal in the Claude app | The player adds side bars | Check the file's real size, or watch it on a phone |
| FFmpeg refused `afade` lengths like `.06` | It wants a leading zero there | Write `0.06` |
| Lyria ignores exact timings (from Craft Studio) | Length and structure are only hints in the prompt | Ask for 45 s, trim to the reel, and use `music_start` to line up the beat |

## Decisions
- **Separate from Wander.** Wander keeps everything, for friends, in a public repo. This throws most of it away, for everyone, in a private one.
- **FFmpeg, not FilmCraft, for now.** FilmCraft is alpha and not yet tested on this footage.
- **No agent.** The steps are fixed, and the two judgement calls (ideas and drafts) are Job's.
