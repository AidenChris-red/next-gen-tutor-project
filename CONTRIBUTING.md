# Contributing

Follow the [local setup](README.en.md) on Linux using Python 3.12. Install the development linter with `python -m pip install ruff==0.17.8`. Run `make check` before opening a pull request. The GitHub workflow runs on pull requests and manual dispatch.

- Keep the original tutor.py and its tests usable without dependencies.
- Include a regression test for a bug fix. Use self-authored material and disposable directories for storage tests.
- For browser changes, run `python -m ngt web` in one terminal. With Playwright and /usr/bin/chromium available, run `python checks/browser.py` in another. Use `CAPTURE_README=1 python checks/browser.py` to refresh the sample screenshot.
- Verify the exact page, domain assumptions and verification status in any new lesson type. A matching passage establishes provenance only.
- Keep all automated tests offline. Never add credentials, private notes, generated study histories or a chargeable call.
- Regenerate the submission candidate with `python package_skill.py` after changing skill sources. Review its allowlist, evidence, permissions and scope before submission.
