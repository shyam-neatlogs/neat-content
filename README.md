# neatcontent: the code as built

This folder is the working neatcontent as it runs today. It is a copy for reading, not a package you can deploy.
- How to stand it up: `../docs/03-make-your-own-bot.md` and `../docs/04-agent37.md`.
- What each file does: `../docs/02-code-map.md`.

Tests use a fake Slack and a fake Claude, so they run anywhere with Python 3.11+:

```sh
python3 -B -m unittest discover -s tests -q
```

Placeholders in angle brackets (`<your-qat-host>`, `<your Agent37 keychain item>`, `<path to …>`) stand for local values that were removed from this copy.

These are not included:
- the design tool's binary and the skills the image bundles (`context.py` stages them at build time);
- build outputs.
