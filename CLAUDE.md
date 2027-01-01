# CLAUDE.md: trip-reels

Context for AI assistants working in this repo. What it does: [README.md](README.md). How to do things: [RUNBOOK.md](RUNBOOK.md). File formats: [SPEC.md](SPEC.md). What's next: [ROADMAP.md](ROADMAP.md). Traps: [LEARNINGS.md](LEARNINGS.md).

## How to work with Job
- He is overwhelmed by the volume of footage. **Never ask him to browse.** You look, you pick, he reacts.
- At most 3 options at a time, with a recommendation.
- No black boxes. Every shot in `reel.json` has a `why`, and every reel has a current `STORY.md`. Say what you left out and what you could have missed.
- No words on the reels unless he asks. Each reel gets a cover image.

## Hard rules
1. **The trip folder is read-only.** Never change, move or delete originals or anything Wander made.
2. **Private repo.** Never commit media, `.env` or Wander's trip data. Nothing from here goes into Wander's public repo.
3. **Paid calls need a yes each time,** after showing the cost. `compose`, `tag` and `ask` cost money. Never retry a paid call without asking. Don't use `--yes` unless Job has just agreed to that run.
4. Never print or ask for API keys.
5. No AI-generated trip footage.
6. Claude never posts. Job does.
7. Before he posts, remind him to check that people in the shots are fine with it, and who took any WhatsApp photo. Flag nightclub footage rather than including it.

## Who does what
- **Design and review:** in a claude.ai chat with Job.
- **Building the tool:** in Claude Code, in any session except the editor.
- **Reels, new or existing:** the `video-editor` agent, run as the main session (`claude --agent video-editor`). It's Job's one way in. It only edits reels and never changes the tool. It starts new reels by following `.claude/commands/new-reel.md`.
- **Gemini looks first, Claude looks second.** Gemini Decision 2 scores everything for cents. Claude views only the shortlist, because images use up Job's Claude allowance.
- Decision 2 only returns scores for yes/no questions. It can't describe a clip, and a score is a hint, not a fact.

## Editing rules that make the music work
- Shot lengths are multiples of 0.5 s. `build` warns otherwise.
- Music prompts ask for 120 BPM from the first beat, so any track fits any cut. Slow moods use a half-time feel.
- Describe only what you saw. You can't hear audio, so don't claim to.

## Layout
- `reel.py`: the whole tool. Keep it one file while it stays readable.
- `trips/<trip>/trip.json`, `trips/<trip>/<reel>/reel.json`: the only files edited by hand. `STORY.md` is generated.
- `trips/<trip>/<reel>/out/`, `music/`, and `work/`: gitignored.

## Check your work
`python -m unittest discover tests`. After `build`, view the storyboard from `story` before showing Job anything.

## Git
Open a PR and merge it yourself once tests pass (`gh pr merge --squash --delete-branch`). Check `git status` lists no media first.

## Related
- **Wander** (`../wander`): makes `_tripmap/`, which this reads. Its `SPEC.md` defines the format.
- **Craft Studio** (`C:\Users\jobjo\projects\craft-studio`, and the `craft-studio` skill): image, photo and video apps. Use PhotoCraft there for photo dumps.
