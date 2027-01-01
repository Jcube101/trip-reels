---
description: Make a new reel from a trip, start to finish
---
Make a reel: $ARGUMENTS

Follow CLAUDE.md. Use `python reel.py <command> <trip>/<reel>`.

1. **Trip.** If `trips/<trip>/trip.json` is missing, ask Job for the folder and create it. If the folder has no `_tripmap/trip.js`, Wander has to be run on it first (see `../wander/SETUP.md`). If the trip has several parts, suggest one reel per part.
2. **Scope.** Create `trips/<trip>/<reel>/reel.json` with `title`, `from` and `to`. Confirm the dates and item counts with Job.
3. **Look.** Run `sheets` and view every sheet. Run `close` on the best moments. Look harder at videos over 2 minutes, because the sheets show them thinly.
4. **Pitch.** Offer up to 3 story ideas in two lines each, with a recommendation. **Stop until Job picks.**
5. **Write** the shots, each with a `why`, then `story`, `process`, `left_out`, `blind_spots` and `cover`.
6. **Build.** Run `cut`, `build`, `cover` and `story`. View the storyboard and the cover. Fix anything weak before showing Job.
7. **Music.** Write up to 3 prompts (instrumental, steady 120 BPM from the first beat, 45 seconds). Run `compose` only after Job agrees to the cost, then `music`.
8. **Hand over** the reels, the cover and the link to `STORY.md`. Remind him to check that people in it are fine with being posted.
9. **Close.** Update ROADMAP.md and LEARNINGS.md, then PR and merge.
