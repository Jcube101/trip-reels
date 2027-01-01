# Contributing

A private, personal project. These are notes for future me and for AI assistants.

1. Read [CLAUDE.md](CLAUDE.md) first: the hard rules are there.
2. `pip install -r requirements.txt`, with FFmpeg on the PATH.
3. Make the change small. If it alters `reel.json` or the outputs, update [SPEC.md](SPEC.md) in the same PR.
4. Run `python -m unittest discover tests`. The tests need no footage, network or keys.
5. Check `git status` lists no photos, videos, music or `.env`.
6. Open a PR, merge it, and tick [ROADMAP.md](ROADMAP.md). Add anything that surprised you to [LEARNINGS.md](LEARNINGS.md).
