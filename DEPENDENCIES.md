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

## Offline equation typesetting

MathJax 3.2.2 is bundled for its TeX and SVG output under Apache-2.0. See [license](ngt/vendor/MathJax-LICENSE). The minified bundle combines selected upstream modules with [our entry point](typeset/engine.js). It is generated code. Rebuild from the repository with `cd typeset && npm ci --ignore-scripts && sh build.sh`. The pinned build tool esbuild 0.25.12 is MIT and excluded from the runtime bundle. The esbuild input inventory contained only mathjax-full and the entry point. The 3.x npm package is deprecated. Validate the 4.x migration separately before distribution.

Node.js runs the local MathJax worker. Pandoc (GPL-2.0-or-later, external executable) reads a JSON list of math nodes and returns a temporary in-memory DOCX. Only the generated OMML enters the output. Neither executable is shipped. Neither renderer is included in the Agensi package. For the private OCR experiment, the Korean Tesseract fast language data 4.1.0 (Apache-2.0) was used locally and excluded. New Python runtime dependencies were not required.
