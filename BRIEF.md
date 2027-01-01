# trip-reels: brief

Turn the Thailand 2026 trip (about 1,000 photos and videos) into 4 Instagram reels and 3 photo dumps. Job is overwhelmed by the volume, so he only reacts to drafts and short lists. He never browses the footage.

## Rules
1. The trip folder `D:\2026_ Thailand Trip` is read-only. Never change, move or delete anything in it, or anything Wander made.
2. This repo is private. Never commit media, `.env` or trip data. Nothing from here goes into Wander's public repo.
3. Build only what the next reel needs. No web app, agent or database.
4. Show the estimated cost and wait for a yes before any paid API call. Use the paid Gemini tier, as free-tier content can be used to improve Google's products.
5. Job puts API keys in `.env` himself. Never ask for them in chat.
6. At most 3 options at a time, with a recommendation.
7. No AI-generated trip footage. ArtCraft is for cover art only.
8. Nothing is posted by Claude. Job posts.

## Status (1 Jan 2027)
- [x] Wander's small copies found and readable: 1,044 items, 2.4 GB in `_tripmap/`
- [x] Originals checked (one sample): vertical 1728 x 3072, 10-bit HEVC, normal colour (bt709), 23.976 fps
- [x] Solo Bangkok leg, 8 to 10 Oct: 75 videos (57 min), 54 photos, reviewed
- [x] Bangkok draft 1, 35 seconds, natural sound: `reels/bangkok/bangkok-draft.mp4`
- [ ] Job's feedback on draft 1
- [ ] FilmCraft test on the Bangkok clips (alpha software; FFmpeg is the fallback and made draft 1)
- [ ] Repo on GitHub, private

Filmora is not installed and not needed.

## Order of work
1. **Bangkok reel:** picture first, then music (instrumental Lyria track, cuts timed to it). Titles can move to HyperFrames.
2. **Friends reel** (from 30 Sep; confirm the end date with Job): song added in Instagram, plus real laughter. Nothing from the trip playlist.
3. **Koh Tao reel** (about 5 to 7 Oct; confirm): natural sound only. Little scuba footage, so use the boat, gear and island.
4. **Photo dumps:** one per chapter, from shots already picked for the reels. PhotoCraft for one consistent look.
5. **Full trip reel, last:** the only one with a voiceover (Sarvam Bulbul V4 Flash). Needs Instagram's "Made with AI" label.

Gemini scoring was not needed for Bangkok. Consider it for the friends leg, which has far more footage.

## How a reel is made
1. `sheets.py`: numbered frame sheets from Wander's small copies, plus `work/bkk.json`. It is set to Bangkok; change the date filter for other legs.
2. Pick shots by looking at the sheets, and write `reels/<name>/cutlist.json`.
3. `clips.py <cutlist>`: cuts the shots from the originals. Safe to re-run.
4. `build.py <cutlist> <out.mp4>`: joins shots and adds text.

Needs Python with Pillow, OpenCV and NumPy, plus FFmpeg. Run so far only in Claude's Linux shell, not yet in Windows PowerShell. On Windows set `TRIP_DIR` and `REEL_FONT` as environment variables first; the scripts do not read `.env` yet.

## Check before posting
- People in the hostel, karaoke and group photo shots are fine with being posted.
- The closing group photo came through WhatsApp: check with whoever took it.

## Voiceover script, full trip reel (draft, not confirmed)
> I read that solo trips are lonely.
>
> The first half of my Thailand trip was with my friends. It was fun. Then they went home, as planned, and I stayed.
>
> It was bittersweet. I was a little sad to see them go. I was also happy, because now I could find out how I handle things when nobody is around.
>
> So I went scuba diving in Koh Tao. I explored Bangkok on my own. And I made friends along the way.
>
> It turns out I handle things pretty well.
>
> Solo trips are fun. And not as lonely as I had imagined.
