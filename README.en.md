# Next Gen Tutor 2.0

[한국어](README.md) · [Design](ARCHITECTURE.md) · [Test report](TEST_REPORT.md) · [Agensi candidate](AGENSI.md)

Select pages from lecture material, build a retrieval practice sheet and check supported calculations. The local Python workflow uses deterministic rules and runs offline after installation. The separate [agent skill](next-gen-tutor.zip) uses the buyer's existing agent for dialogue. Live paid integrations and marketplace review are unverified.

[Real exam evaluation](docs/EXAMS.md) · [Contributing](CONTRIBUTING.md) · [Example solutions](examples/solutions/solutions.pdf)

![Local study desk with the mechanics exercise and pen pad](docs/recall.png)

[Mobile view](docs/mobile.png) · [A4 student PDF](examples/print/student.pdf) · [Teacher PDF](examples/print/teacher.pdf)

Start with the exercise on the first page. Open **교재 보기** to review the source and enter `x² − 9 = 0` with `-3,3` in the calculator. Original PDF zoom needs Poppler's pdfinfo and pdftoppm. PPTX displays extracted text. The controls are in Korean. Choose English for generated instructions and feedback.

On touch screens at least 600 CSS pixels wide, [handwriting](docs/tablet.png) starts enabled. Pick a color and width, then write with a finger or stylus. 펜 전용 accepts only events the browser identifies as pen input. Turn it off for a capacitive stylus. Tap a stroke with 획 지우기 to erase it. Scroll outside the pad. Handwriting is an image. Enter answers separately for grading.

Type or draw in the notebook, undo a stroke and download each note as a PNG before starting another activity or closing the tab. Notes live in tab memory. Printing a mock exam hides the teacher section even if expanded.

Exam reports flag missing symbols, truncated output and possible omissions among Korean items with readable numbers and point markers. Compare against the original for completeness.

## Run from the repository root

Tested on Linux with Python 3.12. For PDF install Pango and Noto Sans CJK KR. Debian packages include libpango-1.0-0, libpangoft2-1.0-0 and fonts-noto-cjk. Install poppler-utils for exam layouts. See [WeasyPrint setup](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html).

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m unittest -v
python -m ngt web
~~~

Open http://127.0.0.1:8765 and select examples/lecture.pptx, page 3, Exam, English, DOCX. Download only student.docx for learners. The instructor key is collapsed on the same page. This is a single-user preparation tool. Stop with Ctrl+C.

~~~bash
python -m ngt study examples/lecture.pptx --pages 3 --mode exam --format docx --out out/english --lang en
python -m ngt lookup examples/mechanics.md voltage --pages 3 --lang en
python -m ngt study examples/mechanics.md --pages 3 --mode notes --lang en
python -m ngt coach examples/mechanics.md --pages 3 --count 1 --lang en
python -m ngt worked examples/lab.txt --pages 3 --lang en
python -m ngt solve "x^2-9=0" --answer="-3,3" --lang en
python -m ngt solve "energy 2 kg -3 m/s" --hint --lang en
python -m ngt practice power --level advanced --lang en
python -m ngt train voltage --lang en
~~~

Use 1-based physical PDF pages, PPTX slides or UTF-8 TXT/Markdown sections split by form feeds or a line of three hyphens. Choose all or ranges like 1,3-5. Brackets indicate evidence locations. Limit files to 16 MiB, 300 pages and 500,000 extracted characters. OCR scans first. Figures, equation objects, layouts and reading order can be lost.

Notes select frequent terms and extracts. Lookup retrieves passages. Quiz and exam use verbatim gaps in sentences of 10–500 characters with two usable tokens. Beginner quizzes supply a word bank, intermediate removes it and advanced asks for longer completions and reasoning. Review synonyms and free responses manually. The count is a maximum. Labels and explanations change language while original quotations stay intact. Export with --out and --format md, pdf or docx using fresh paths.

Worked reads standalone lines in the [sample syntax](examples/lab.txt). Solve accepts integer-coefficient linear and quadratic equations over the reals with rational answer grading or ∅. Use exact SI inputs for force, kinetic energy, voltage across a nonnegative resistor and power under passive sign convention. Checks apply within those models only. Train diagnoses units, explains a worked example and retries mistakes with changed values.

Only coach and train with --save persist progress. The unencrypted ~/.nextgentutor/history.sqlite stores hashed identifiers, counters, review stages and due dates. Use `python -m ngt history show --lang en` for progress or `python -m ngt history delete` to remove it. Exports remain. Use --review with study or coach to prioritize cards with fewer than two consecutive matches.

Legacy prompt generation still runs dependency-free with `python tutor.py --topic Git --question "What is a branch?"`. Grok, Gemini, OCR, transcription and slide editing remain ideas. [MIT](LICENSE) · [Dependency notes](DEPENDENCIES.md).


## Practice and review

Try the sample in the browser and pick Recall for a scored round followed by missed questions. Answers stay in the session. CLI scheduling is opt-in. Misses are due immediately. Successful reviews are due in 1, 3, 7, 14 and then 30 days.

~~~bash
python -m ngt exam examples/paper.txt --lang en
python -m ngt deck examples/mechanics.md --out out/deck
python -m ngt coach examples/mechanics.md --lang en --due
~~~

Import cards.tsv into Anki as plain text with tab separation. The exam beta recognizes a small set of full question patterns. Unmatched questions are unsolved. Verify source notation before relying on a solution.
