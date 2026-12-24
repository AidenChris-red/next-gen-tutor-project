# Contributing

Follow the [local setup](README.en.md) on Linux using Python 3.12. Install the development linter with `python -m pip install ruff==0.17.8`. Run `make check` before opening a pull request. The GitHub workflow runs on pull requests and manual dispatch.

- Keep the original tutor.py and its tests usable without dependencies.
- Include a regression test for a bug fix. Use self-authored material and disposable directories for storage tests.
- For browser changes install poppler-utils, Chromium and `python -m pip install playwright==1.62.0`. Run `make browser-check` to launch and close a temporary loopback server automatically. Set CHROMIUM if the executable is outside /usr/bin/chromium. Use `CAPTURE_README=1 make browser-check` to refresh both sample screenshots.
- Verify the exact page, domain assumptions and verification status in any new lesson type. A matching passage establishes provenance only.
- Keep all automated tests offline. Never add credentials, private notes, generated study histories or a chargeable call.
- Regenerate the submission candidate with `python package_skill.py` after changing skill sources. Review its allowlist, evidence, permissions and scope before submission.
