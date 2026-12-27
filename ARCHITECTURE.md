# Architecture

## 3.1 evaluation and hosting

PDF extraction → numbered stems → problem.structure → typed facts and target → candidate generation → problem.compute → checked normalized answer or hold. constraints.py matches bounded clauses, canonicalizes relations, branches on absolute values and substitutes candidates under domain restrictions. modeling.py, discrete.py, curves.py and quantities.py handle supported models. Parsing still uses bounded grammars. Missing context, diagrams and unrecognized relations require human review. checks.practical separates input-only prediction from answer-key access.

diagnosis.py checks equation transitions and declared operations. photo.py returns a draft and boxes only on loopback. typesetting.py preserves raw fallback and limits TeX, notation.js displays isolated SVG and render.py generates A4 and native OMML. The browser renders Markdown previews with the bundled MathJax engine.

Keep Vercel Deployment Protection enabled. api/index.py restricts the preview hostname, branch and environment and depends on the platform gateway for identity. Host checks alone cannot authenticate users. There is no separate Tutor password. Verify membership and sharing links in Vercel before using private content. The Cloud owner preview is separate. Never deploy ngt.hosted on a public interface without its authenticated portal.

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

## 3.0 evidence boundaries

- `ngt.problem` represents an extracted page offset, role/value spans, variables, domain, assumptions, units, answer choices, table rows, visible labels and unresolved text. Offsets count Unicode code points in the normalized page, not PDF bytes. Full grammar matches feed the same compute function for direct inspection and model review. Semicolon-separated systems combine linear constraints with polynomial targets. Contradictory or underdetermined systems are withheld. Unknowns retain their text for local review. Legacy exam grammars still cover other supported tasks and do not certify translation.
- `ngt.differentiation` propagates value and derivative pairs in a bounded arithmetic tree and compares to symbolic differentiation. Area uses independent root counts and exact integration by coefficients. Powers use convolution and symbolic expansion. SI calculations reuse the signed model and inverse checks. No raw strings go to eval.
- `ngt.proposal` accepts one JSON object or a CandidateProvider. Compare the full item boundary, normalized operands, source spans, assumptions, domain and exact answer. A legacy SI record reconstructs the map locally and identifies this explicitly. Ollama is opt-in, loopback-only, no redirects. A localhost endpoint can itself forward data. Use only an isolated offline instance and rights-cleared new input. No personal materials or keys in that path.
- `ngt.scan` makes an annotated local draft when explicitly requested. The separate audit-scan command accumulates token counts without outputting text or images. Pixel intersections and cell boxes are candidates. No numerical graph reading is inferred. A 64 MiB ceiling applies to the statistics-only PDF path. Ordinary uploads remain limited to 16 MiB.
- `ngt.diagnosis` returns per-line evidence, first discrepancy, a category and a provisional 0–2 or no grade. It compares declared operations, normalized residuals, final branch unions and substitution. An unsupported line stops grading. Cause hints are hypotheses. The score is heuristic, including credit for two later consistent simplifications. The retry comparison does not persist learner answers.
- `ngt.typesetting` prepares per-document equation fragments with a command allowlist, 240-character bound, 64 unique formulas and a repeated-image budget. The Node worker has a time and heap limit. Web and PDF share SVG path geometry, Word uses Pandoc OMML. Render errors preserve the source with a warning. The only automatic source conversions are narrowly recognized equation lines and selected solver outputs. Arbitrary lecture prose, the plain-text editor, OCR and Markdown keep their literal text.
- `ngt/app.js` moves one canvas between numbered question groups. Note identity includes the generation and line. Inactive sketches are previews. Replay uses original logical point coordinates and pressure widths. New generations, instructor rebuilds and reloads start fresh. Save important notes as PNG before changing documents. Handwriting is displayed for human transcription.

### Column reading order

The optional columns path uses Tesseract page segmentation mode 3. ngt/layout.py looks for central whitespace with body text at overlapping heights, separates widely spaced left and right runs, and keeps spanning lines outside tentative question regions. Leading number size, punctuation, proximity to the margin and nearby body text inform anchor selection. The JSON boxes use top-left x, y, width and height in preview pixels. The audit path returns aggregate counts only. Unverified regions never enter the exam solver.

## Korean math reader and verification

- `material.coordinates` runs the isolated Poppler worker for one page. Review JSON links item labels to row indices and markers in whitespace-stripped rows. Word boxes contain left, top, right and bottom coordinates in PDF points. Box height approximates glyph height. This assumes two columns and the known equation font. It does not validate a shared stem or infer missing diagrams.
- `scan` runs Tesseract modes 3 and 6 when column analysis is requested. Mode 11 provides a fallback only when mode 3 returns no regions. `layout` projects single-block words onto proposed regions. Missing, crossing and contradictory readings remain unverified. `choice_reading` compares isolated masks against local glyphs for five integer options. Raw OCR tokens stay intact. Audit mode discards source and retains counts only.
- `problem.structure` consumes a complete supported clause and records operand offsets. `relations` builds exact polynomial, sequence, probability, geometric and vector relations. It rejects multiple admissible parameters, checks original recurrence sides, tests chord identities, sums binomial probabilities for a moment, checks tangent contact and counts distinct roots. Checks concern the reconstructed relation. They cannot certify the transcription. The optional local proposal provider has no authority to override a failed check.
- `checks.reading_eval` separates question-only triage from key-only scoring of frozen predictions. No scoring files enter the tutor or skill. The standalone skill includes the bounded algebra feedback script. PDF reading and the extended relation solver run in the local application.
