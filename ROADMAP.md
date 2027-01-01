# trip-reels: roadmap

## Done
- [x] First reel: natural sound, then no words, a cover image, silent and natural versions
- [x] One tool for any trip, with stable shot IDs
- [x] `STORY.md`: every reel explains itself
- [x] Music with Lyria, one reel per track, all cut to 120 BPM
- [x] An editor to talk to: previews, options to watch, versions and undo
- [x] Search by Gemini Decision 2: `tag`, `ask`, `find`. First real run: 905 moments, about $0.18 (about 1,980 tokens a moment)
- [x] `status`, and one way in for new and existing reels
- [x] Public: the editor is a skill in a normal Claude Code session, personal data lives in gitignored `trips/`, `ask --where`, build records, CI (2 Jan 2027)
- [x] `TRIPS_ROOT` and `trips`: name a trip and the skill finds its folder (2 Jan 2027)
- [x] `polish`: optional noise removal, half speed and face brightening for single shots (2 Jan 2027)

## Next
- [ ] Mix natural sound under music (laughter, a wave) instead of choosing one or the other
- [ ] Cut to a song: give its tempo, and shot lengths follow it
- [ ] Taste notes: what the user keeps and drops, learned across reels, building on `trips/preferences.md`
- [ ] Re-cut a shot when only `brighten` changes. Today `cut` sees the clip is there and skips it

## Later
- [ ] Reels across trips ("best of the year"). Each reel reads one trip today
- [ ] Test on macOS and Linux
- [ ] Export an editable project for a video editor, so cuts can be nudged by hand

Your own plans, and the skill's "Asks from the editor", go in `trips/ROADMAP.md`, which stays local.
