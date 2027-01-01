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
| Lyria ignores exact timings | Length and structure are only hints in the prompt | Ask for 45 s, trim to the reel, and use `music_start` to line up the beat |
| Looking at footage with Claude gets expensive | Every frame sheet is an image in the conversation | Gemini scores everything once; Claude views a shortlist |
| A "catalogue" describing every clip wasn't possible with Decision 2 | It returns scores, not words | Ask questions instead. `ask` covers what a description would have missed |
| `tag` won't run on a fresh setup | It needs OpenCV, NumPy and Pillow, from `requirements.txt`, to make the pictures it sends | Run `python -m pip install -r requirements.txt` before `tag`. `reel.py` now checks first and says so |
| The cost estimate for `tag` was low | It guessed 1,500 tokens a moment; the real run used about 1,980 | `TOKENS_EACH` is 2,000. Check it again against the printed total after big runs |
| `TRIP_DIR` could point a trip at another trip's footage | It named one trip's folder, and stood in for any folder that wasn't there | `TRIPS_ROOT` holds all trips, each `trip.json` names its own, and a missing folder stops the command |
| A folder name in `trip.json` would have switched off `backup`'s "not inside a trip folder" check | A bare name was resolved against the current folder | Every use of `folder` goes through `trip_folder()` |
| `status` said a build was out of date after editing only a `why` | It compared file times | `build` records its shots; `status` compares the ones that change the picture |
| `status` refused to run without OpenCV | Every command checked for the image libraries | Commands that only read JSON skip the check |
| Asking a new question cost as much as a full `tag` | It asked every moment | `ask --where` asks only moments that pass a search |
| Untracking `trips/` and then switching branches can delete it from disk | Git removes files a checkout says are gone, even if they're ignored now | Back up `trips/` and `work/` before such a merge, and check them after |
| Stabilising a shot wasn't worth it, so `polish` doesn't offer it | It zoomed in noticeably on the face. A selfie from a moving bike measured worse afterwards (side-to-side wobble up from 14 to 32 pixels). The camera already smooths most clips, so few need it | Pick a steadier moment instead |
| Brightening a whole night shot fogged the sky | The sky and the face got the same lift | `grade` works only inside a soft oval on the face, placed by looking at a frame, then checked on the first, middle and last frames |
| Full-size originals took FilmCraft 83 seconds for 2 seconds of video | They're far bigger than the reel | Give it short, high-quality extracts at the reel's size |
| Cleaning sound took 19 seconds as video, and under 1 as a `.wav` | FilmCraft was rendering every frame too | Sound fixes get their own sound file, and never touch the picture |
| Changing only `brighten` didn't re-cut the shot | `cut` skips clips that exist, and the name didn't include it | Anything that changes a clip goes in its name |

## Decisions
- **The editor is a skill in the main conversation, not a subagent or a separate agent.** A subagent can't hold a back-and-forth; it does one job and reports. A skill works in any normal Claude Code session.
- **Separate from Wander.** Wander keeps everything and maps it. This throws most of it away and cuts reels.
- **The tool is public; the trips are not.** Everything personal lives in gitignored `trips/`: reels, preferences, plans.
- **FFmpeg does every cut and the final join.** It's scriptable and predictable. FilmCraft is optional, for the few shots that need `polish`, and a reel never depends on it.
- **No autonomous agent.** The editor talks and proposes; the user decides.
