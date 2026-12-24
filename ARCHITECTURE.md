# Architecture

## Local path

The dependency-free tutor.py remains isolated. python -m ngt dispatches to the following modules.

|Module|Boundary|
|---|---|
|material|Regular file or in-memory bytes → bounded isolated Python process → ordered page strings → selected 1-based mapping|
|study|Selected text → frequency-ranked sentence cards → interleaved pages → review ordering → student and instructor lines or interactive recall|
|lesson|Keyword passage ranking or standalone equation detection confined to selected pages|
|stem|Restricted numeric grammar → exact rational SI calculation and inverse identity, or real polynomial formula and SymPy solveset plus substitution|
|practice|Original numeric variants, unit prerequisites, demonstration and feedback with changed inputs|
|history|Opt-in SQLite counters keyed by truncated SHA-256 of page, quote and answer or practice model and level|
|render|Literal lines → escaped Markdown, Word paragraphs, or escaped HTML printed with WeasyPrint. Optional first ten progress bars and full table|
|web|Loopback HTML and JS → same-origin JSON upload → in-memory processing → textContent previews and download blobs|
|tools|Optional host contract for tests and future integrations. No transport, automatic calls or account logic|

The web client sends bytes to 127.0.0.1 for inspection, generation and each requested PDF preview. All pages are visible to the local owner during inspection. Only scoped pages reach retrieval and study functions. No remote resources are required. Linux extraction uses a 768 MiB address-space ceiling and 10 CPU seconds. The parent timeout is 15 seconds. These limits do not constitute an OS sandbox. Use a maintained isolated system when handling untrusted files. The synchronous server is for a single local user. Avoid exposing it over a network.

## Evidence and privacy

A page quote identifies supporting text. A numerical check applies only to the expression and declared physical model. Neither certifies the truth of the lecture. Imported text is never passed to eval, a shell, a model or the optional host. Quotes can contain instructions. Continue treating them as data when reusing exports.

Consent is per CLI invocation. No names, source paths or raw answers are stored. The same page and card across two courses share progress. Identifiers are pseudonymous and can be guessed from known materials. Review sorts low streaks then low accuracy. Deletion removes the local database file, leaving personal exports and backups under user control.

## Agent path

The text-only ZIP uses the buyer's agent and its document access. Sharing files in that host is separate from local use and subject to host policies. Only the self-contained stem script runs as Python. See [Agensi](AGENSI.md) for tool discovery and approval. The optional Python host interface uses discover, quote and execute as internal method names. They are not MCP commands. A trusted adapter would supply inline schemas and bind a quote ticket to an immutable request. The local reference helper only checks literal passage presence in supplied text. The host must verify source identity and relevance.

## Study desk additions

- terms normalizes Unicode, strips selected Korean particles for lookup and masks whole terms. This is heuristic token matching.
- deck emits a two-field Anki text import. The client holds the active round in memory. Same-origin /check compares an attempted answer against a card supplied by the same client. Self-study grading is unsuitable for certification or remote testing.
- history updates counters and calendar stages in one SQLite transaction. Old progress rows without a date start due. Browser sessions never call the persistence layer.
- pdftext is a separate isolated PDF worker. It uses installed Poppler tools when available and pypdf otherwise. The Korean two-column adapter infers some powers and indices from coordinates and converts a small subset of font glyphs. An unknown glyph or wrong reading order can still invalidate an expression.
- exam matches restricted sentence structures and delegates residue-class counting to sequence. It does not use answer files, query a remote service or identify a paper by hash. checks/benchmark.py emits the PDF digest and predicted values for independent review. The Agensi candidate continues to include only the original standalone checker.

## Paper desk

The browser posts a document to /study for inspection. The response includes extracted page text and warning indices. The browser retains the file and posts the selected range for generation. Inspection and range editing can expose the whole document to its local owner. Range selection controls study content, not authorization.

- reference.js shows text or requests one PDF page from /page. A separate process checks permissions with pdfinfo and renders a PNG with pdftoppm. Linux limits worker memory and CPU. Closing the dialog revokes its image URL. /calculate delegates only an explicit problem and optional answer to stem.
- pad.js stores typed notes and pen strokes per round and question in tab memory. Pointer samples are smoothed with midpoint quadratic curves. Pen pressure or a speed fallback controls width. Drawing appends segments to the canvas. Resize and history edits replay the samples with a uniform scale. Undo and redo store stroke edits. PNG export happens on a browser canvas. No note endpoint exists.
- app.js separates student and teacher views. Browser print CSS suppresses teacher panels. render.py applies print.css for downloadable PDFs and adds writing lines to student items. Send only the student file to learners.
- After interleaving pages, beginner and intermediate cards can mask another Korean noun to reduce repeated answers. This can change the card identifier used for opt-in review. Existing records are retained.

## Reliability path

1. pdftext normalizes known font glyphs. For Korean two-column layouts it links isolated small digits to nearby base letters and matches stacked tokens to a fraction bar using bounding boxes. Tall parentheses can rejoin a baseline. Ambiguous glyphs and geometric inference require visual review. The scan command independently rasterizes one permitted page, runs Tesseract locally and marks word confidence and line segments. Drafts bearing the OCR warning are refused by material.
2. exam matches complete Korean question bodies. advanced maps a restricted polynomial grammar to exact SymPy objects through allowlisted syntax nodes. It checks candidate counts, local behavior, interval limits and substitutions as applicable. applied handles selected SI and vector sentences. English pattern recognition remains narrower than general language understanding. A check is scoped to the parsed equation.
3. diagnosis compares solution sets of successive real equations. proposal checks a short user-supplied JSON translation against a literal span on an allowed page and calls stem. Neither component delegates execution or transmits source material.
4. The instructor can edit the two generated texts in the current tab. /revise regenerates independent downloads. Only edited DOCX body spans marked with double brackets become OMML objects. Edits are manual and do not receive an automatic correctness guarantee.
5. checks.benchmark never reads the scoring manifest. checks.score compares separate prediction files and fails on unknown paper or item labels. Production modules do not import evaluation data.
