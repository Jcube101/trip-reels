# Contributing

Thanks for looking. Issues and small pull requests are welcome. It's a small, personal tool, so I'll merge what keeps it simple.

1. Read [CLAUDE.md](CLAUDE.md) first: the hard rules are there, for people and AI assistants alike.
2. `python -m pip install -r requirements.txt`, with FFmpeg on the PATH.
3. Keep the change small, and `reel.py` a single file. If it alters `reel.json` or the outputs, update [SPEC.md](SPEC.md) and [examples/](examples/) in the same PR.
4. Run `python -m unittest discover tests`. The tests need no footage, network or keys, and GitHub Actions runs them on every push.
5. Never commit your own footage or trips. `trips/`, `work/`, media and `.env` are gitignored; check `git status` anyway. Use the made-up `lisbon-2025` trip in docs and tests.
6. To guard against leaks, list words that must never be public (your name, places, paths) in `trips/private-words.txt`, one per line. `tests/test_private.py` then fails if a tracked file contains one.
7. Add anything that surprised you to [LEARNINGS.md](LEARNINGS.md), and tick [ROADMAP.md](ROADMAP.md).

Only Windows is tested. Reports from macOS and Linux are especially welcome.
