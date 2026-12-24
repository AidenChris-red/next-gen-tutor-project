# Dependency review

The existing [MIT license](LICENSE) and copyright remain unchanged. Local runtime versions are recorded in requirements.lock. requirements.txt gives compatible ranges for maintainers. The ZIP bundles no third-party packages, fonts, recordings or commercial lecture content.

|Package|Installed metadata license|Purpose|
|---|---|---|
|python-pptx, python-docx|MIT|Slide reading and editable Word output|
|pypdf|BSD-3-Clause|PDF extraction|
|SymPy|BSD|Exact mathematical checks|
|WeasyPrint|BSD|Print layout|
|Pillow|MIT-CMU|Progress graph|
|jsonschema|MIT|Validation of host-provided schemas|

Reviewed installed metadata including transitive dependencies. Most are MIT or BSD family. Other declarations include cffi MIT-0, zopfli Apache-2.0 and typing-extensions PSF-2.0. Pyphen offers GPL-2.0-or-later OR LGPL-2.1-or-later OR MPL-1.1. Its dictionaries may have separate terms. Pango and Noto CJK fonts come from the system. The example PDFs may embed font subsets. Noto CJK uses SIL OFL 1.1. Keep upstream notices and review font, dictionary and native library redistribution before shipping a bundled runtime. No bundled runtime is offered. Test-only Ruff, Playwright, Chromium and Poppler are outside the skill.

Optional Poppler command-line tools (pdfinfo and pdftotext, GPL family) run as separate system processes. No Poppler code or executable is distributed. Install the maintained OS package poppler-utils. The PDF reader can use pypdf without these tools, with reduced layout support. Anki is an optional import destination and no Anki code is included.

Optional scan mode invokes system Tesseract OCR (Apache-2.0) with separately installed language data and Poppler pdftoppm. No OCR binaries or trained data are included. The raster-only scan example uses DejaVu Sans glyphs. No new Python runtime package is required.
