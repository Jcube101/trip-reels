---
description: Make a new reel from a trip, start to finish
---
Make a reel: $ARGUMENTS

These steps are the only copy. The `video-editor` agent reads this file when Job asks it for a new reel. Follow CLAUDE.md. Use `python reel.py <command> <trip>/<reel>`.

1. **Trip.** If `trips/<trip>/trip.json` is missing, ask Job for the folder and create it. If the folder has no `_tripmap/trip.js`, or no `_tripmap/media`, Job has to run Wander on it first, including the full build ("Add a new trip" in RUNBOOK.md). Job runs Wander, not you: it writes into the trip folder. If the trip has several parts, suggest one reel per part.
2. **Scope.** Create `trips/<trip>/<reel>/reel.json` with `title`, `from` and `to`. Run `status` and confirm the dates and counts with Job.
3. **Score.** If `status` shows moments not scored, tell Job how many and the cost it prints, and wait for his yes. Then run `tag --yes` once. On a trip never scored before, offer `--limit 10` as that first run; when it's done, show the cost of the rest and wait for a second yes. One yes covers one run. Don't retry a failed run without asking.
4. **Look.** Use `find` and `ask` for the strongest moments, then view those with `look` and `close`. Without a Gemini key, run `sheets` and view them instead, and look harder at videos over 2 minutes.
5. **Pitch.** Offer up to 3 story ideas in two lines each, with a recommendation. **Stop until Job picks.**
6. **Write** the shots, each with a `why`, then `story`, `process`, `left_out`, `blind_spots` and `cover`.
7. **Build.** Run `preview` and check it yourself, then show Job. Once he's happy, run `cut`, `build`, `cover` and `story`, and view the storyboard. Run `save "first cut"`.
8. **Music, only if he wants it.** The silent version is the default, because he adds songs in Instagram. Otherwise write up to 3 prompts (instrumental, steady 120 BPM from the first beat, 45 seconds). Run `compose` only after Job agrees to the cost, then `music`.
9. **Hand over** the reels, the cover and the link to `STORY.md`. Remind him to check that people in it are fine with being posted.
10. **Close.** Update ROADMAP.md and LEARNINGS.md, then PR and merge.
