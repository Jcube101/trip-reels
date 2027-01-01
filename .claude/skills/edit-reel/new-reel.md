# Start a new reel

Part of the `edit-reel` skill. Follow [SKILL.md](SKILL.md)'s hard rules and `trips/preferences.md` throughout. Use `python reel.py <command> <trip>/<reel>`.

1. **Trip.** If `trips/<trip>/trip.json` is missing, run `python reel.py trips` (free, takes no reel). It lists the trip folders Wander has built and which are already set up. Match the name the user gave, and create the file with the folder name exactly as listed: `{"title": "Lisbon 2025", "folder": "Lisbon 2025"}`. Say which folder you matched; ask only if two could fit. See [examples/](../../../examples/). If the trip isn't listed, or is listed without 720p copies, don't guess at another folder: the user either keeps it elsewhere (put its full path in `folder`) or has to run Wander on it first, including the full build ("Add a new trip" in RUNBOOK.md). The user runs Wander, not you: it writes into the trip folder. If the trip has several parts, suggest one reel per part.
2. **Scope.** Create `trips/<trip>/<reel>/reel.json` with `title`, `from` and `to`. Run `status` and confirm the dates and counts with the user.
3. **Score.** If `status` shows moments not scored, tell the user how many and the cost it prints, and wait for a yes. Then run `tag --yes` once. On a trip never scored before, offer `--limit 10` as that first run; when it's done, show the cost of the rest and wait for a second yes. One yes covers one run. Don't retry a failed run without asking.
4. **Look.** Use `find`, and `ask --where` for narrow questions, to find the strongest moments. Then view those with `look` and `close`. Without a Gemini key, run `sheets` and view them instead, and look harder at videos over 2 minutes, which the sheets see thinly.
5. **Pitch.** Offer up to 3 story ideas in two lines each, with a recommendation. **Stop until the user picks.**
6. **Write** the shots, each with a `why`, then `story`, `process`, `left_out`, `blind_spots` and `cover`. `examples/lisbon-2025/alfama/reel.json` shows every field.
7. **Build.** Run `preview` and check it yourself, then show the user. Once they're happy, run `cut`, `build`, `cover` and `story`, and view the storyboard. Run `save "first cut"`.
8. **Music, only if they want it.** Write up to 3 prompts (instrumental, steady 120 BPM from the first beat, 45 seconds; a half-time feel for slow moods) under `music` in `reel.json`. Run `compose` only after the user agrees to the cost, then `music`.
9. **Hand over** the videos, the cover and the path to `STORY.md`. Remind them to check that the people in it are fine with being posted.
10. **Close.** Note anything the tool lacked under "Asks from the editor" in `trips/ROADMAP.md`.
