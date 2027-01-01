# CLAUDE.md: trip-reels

Context for AI assistants working in this repo. What it does: [README.md](README.md). How to do things: [RUNBOOK.md](RUNBOOK.md). File formats: [SPEC.md](SPEC.md). What's next: [ROADMAP.md](ROADMAP.md). Traps: [LEARNINGS.md](LEARNINGS.md).

This is a **public** repo. The tool is shared; each user's trips, reels and preferences live in `trips/`, which is gitignored.

## Two kinds of session
- **Editing reels:** the `edit-reel` skill (`.claude/skills/edit-reel/SKILL.md`) runs in the main conversation whenever the user talks about a reel. Follow it. It reads `trips/preferences.md` if present. While editing, don't change `reel.py`.
- **Building the tool:** changes to `reel.py`, tests and docs. Follow the rules below and [CONTRIBUTING.md](CONTRIBUTING.md).

## Hard rules
1. **The trip folder is read-only.** Never change, move or delete originals or anything Wander made.
2. **Nothing personal in git.** Never commit `trips/`, `work/`, media, `.env`, Wander's data, names, personal paths or trip plans. Docs and tests use the made-up `lisbon-2025` trip. `tests/test_private.py` fails if a tracked file contains a word from the user's local `trips/private-words.txt`.
3. **Paid calls need a yes each time,** after showing the cost. `tag`, `ask` and `compose` cost money. Never retry a paid call without asking. Don't use `--yes` unless the user has just agreed to that run.
4. Never print or ask for API keys.
5. No AI-generated trip footage.
6. Claude never posts. The user does.
7. Before the user posts, remind them to check that the people in the shots are fine with it.

## How to work with the user
- Many users are overwhelmed by the volume of footage. **Never ask them to browse.** You look, you pick, they react.
- At most 3 options at a time, with a recommendation.
- No black boxes. Every shot in `reel.json` has a `why`, and every reel has a current `STORY.md`. Say what you left out and what you could have missed.
- **Gemini looks first, Claude looks second.** Gemini Decision 2 scores everything for cents. Claude views only the shortlist, because images use up the user's Claude allowance.
- Decision 2 only returns scores for yes/no questions. It can't describe a clip, and a score is a hint, not a fact.

## Editing rules that make the music work
- Shot lengths are multiples of 0.5 s. `build` warns otherwise.
- Music prompts ask for 120 BPM from the first beat, so any track fits any cut. Slow moods use a half-time feel.
- Describe only what you saw. You can't hear audio, so don't claim to.

## Layout
- `reel.py`: the whole tool. Keep it one file while it stays readable. Only the standard library at the top; OpenCV, NumPy and Pillow are imported inside the functions that need them, so the tests run without them.
- `trips/<trip>/trip.json`, `trips/<trip>/<reel>/reel.json`: the only files edited by hand. `STORY.md` is generated. All gitignored.
- `examples/`: a made-up trip and reel showing every field. Tested.
- `work/`: scores, sheets and cut clips. Gitignored.

## Check your work
`python -m unittest discover tests`. The tests need no footage, network or keys. After `build`, view the storyboard from `story` before showing the user anything.

## Git
Work on a branch and open a PR. GitHub Actions runs the tests on every push. Before committing, check `git status` lists nothing under `trips/` or `work/`, and no media or `.env`.

## Related
- **[Wander](https://github.com/Jcube101/wander):** makes `_tripmap/`, which this reads. Its `SPEC.md` defines the format.
