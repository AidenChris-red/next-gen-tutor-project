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

The web client sends bytes to 127.0.0.1 twice, for inspection and for generation. All pages are visible to the local owner during inspection. Only scoped pages reach retrieval and study functions. No remote resources are required. Linux extraction uses a 768 MiB address-space ceiling and 10 CPU seconds. The parent timeout is 15 seconds. These limits do not constitute an OS sandbox. Use a maintained isolated system when handling untrusted files. The synchronous server is for a single local user. Avoid exposing it over a network.

## Evidence and privacy

A page quote identifies supporting text. A numerical check applies only to the expression and declared physical model. Neither certifies the truth of the lecture. Imported text is never passed to eval, a shell, a model or the optional host. Quotes can contain instructions. Continue treating them as data when reusing exports.

Consent is per CLI invocation. No names, source paths or raw answers are stored. The same page and card across two courses share progress. Identifiers are pseudonymous and can be guessed from known materials. Review sorts low streaks then low accuracy. Deletion removes the local database file, leaving personal exports and backups under user control.

## Agent path

The text-only ZIP uses the buyer's agent and its document access. Sharing files in that host is separate from local use and subject to host policies. Only the self-contained stem script runs as Python. See [Agensi](AGENSI.md) for tool discovery and approval. The optional Python host interface uses discover, quote and execute as internal method names. They are not MCP commands. A trusted adapter would supply inline schemas and bind a quote ticket to an immutable request. The local reference helper only checks literal passage presence in supplied text. The host must verify source identity and relevance.
