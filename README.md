# Next Gen Tutor 3.1

[첨삭 예제 PDF](examples/coach31/feedback.pdf) · [편집용 Word](examples/coach31/feedback.docx) · [미적분 해설지](examples/typography/teacher.pdf) · [모바일 해설 화면](docs/answer-375.png)

**3.1 개인 검토판** · 수학 예제에서 교사용 해설을 열고 긴 수식을 누르면 확대됩니다. 교재 대조에서 풀이를 한 줄씩 입력하고 힌트로 먼저 확인하세요. 재풀이 비교에서 총점과 과정 점수를 조절합니다. 로컬판에서만 풀이 사진을 판독하고 대조한 줄을 추가할 수 있습니다. 아래 설치 및 실행 절차는 로컬판 기준입니다.

새 수능 54문항에서 10개 정답, 44개 보류입니다. [검증 보고서](TEST_REPORT.md)를 먼저 확인하세요. Vercel 미리보기는 플랫폼 로그인이 필요하며 개인이 만든 자료만 사용하세요. 서버에 파일 전체가 전송됩니다. Vercel은 Markdown 저장과 브라우저 인쇄를 지원합니다. PDF·Word 내보내기와 OCR은 로컬판을 이용하세요.

[English](README.en.md) · [구조](ARCHITECTURE.md) · [검증](TEST_REPORT.md) · [개발 현황](DEVELOPMENT_PLAN.md) · [Agensi](AGENSI.md)

## 3.1 로컬 검토판

[이전 화면과 비교](docs/design.html) · [노트북](docs/math-1280.png) · [모바일](docs/math-375.png) · [태블릿 모의 필기](docs/tablet3.png) · [재풀이 비교](docs/feedback.png)

Python 3.12 가상환경에 아래의 잠금 파일을 설치하세요. 전체 조판에는 PATH의 Node.js 22 이상과 Pandoc 3.x, PDF에는 Pango와 Noto CJK 글꼴이 필요합니다. MathJax는 저장소에 포함됩니다. npm 설치나 CDN 연결이 필요 없습니다. 실행 파일이 없거나 수식이 지원 범위를 벗어나면 수식 원문과 오류 표시가 남습니다.

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m ngt web
~~~

브라우저에서 http://127.0.0.1:8765 를 열고 **수학 예제 열기 → 여기에 풀기 → 펜 → 첨삭** 순으로 사용하세요. 필기는 사람이 대조할 수 있게 옆에 표시합니다. 확인한 일차·이차방정식은 한 줄에 한 단계씩 입력하세요. 예를 들어 원식이 `3x²=27`이면 첫 줄에 `x²=9 | /3`, 마지막 줄에 `x=±3`을 씁니다. 수식을 다시 쓴 경우 **재풀이 비교**에 넣으세요. 첨삭 점수는 참고용입니다. 자료 교체, 파일 재생성, 새로고침 전에 필요한 필기를 PNG로 저장하세요.

**원문 학습지**에는 첫 줄에 제목, 그 아래에 `1. 문항`처럼 번호를 쓰세요. 본문의 `[[\frac{1}{\sqrt{x^2+1}}]]` 등은 수식으로 처리합니다. 화면은 세 문항씩 넘기며 인쇄는 A4에 맞춰 다시 배치합니다. 학생용과 교사용은 각각 저장하세요. 직접 가져온 학습지의 교사용 해설은 강사가 입력합니다. 강사 편집은 정답을 자동 보증하지 않습니다.

[독자 제작 수식 원본](examples/typography/student.txt) · [학생 PDF](examples/typography/student.pdf) · [편집 가능한 학생 DOCX](examples/typography/student.docx) · [교사 PDF](examples/typography/teacher.pdf) · [교사 DOCX](examples/typography/teacher.docx)

~~~bash
python -m ngt inspect examples/evidence.txt --page 1 --item 7
python -m ngt exam examples/evidence.txt --count 7
python -m ngt audit-scan examples/scan.pdf --pages 1 --ocr eng
python -m unittest discover
python package_skill.py --check
~~~

`audit-scan`은 PDF 최대 64 MiB, 지정 범위 최대 50쪽의 통계만 출력합니다. 일반 업로드 제한은 16 MiB입니다. `scan`은 PDF 한 쪽 또는 PNG/JPEG 한 장의 원본 보기와 OCR 초안, 픽셀 좌표가 든 layout.json을 지정 폴더에 기록하므로 저장이 허용된 자료에만 사용하세요.

`inspect`는 기본 로컬 모드입니다. 별도로 설치한 오프라인 Ollama가 있고 권리와 비용을 확인한 자체 제작 문항에서만 `--model 로컬모델명 --confirm-offline-rights-zero-cost`를 함께 지정할 수 있습니다. 선택 문항과 역할·가정 정보가 127.0.0.1:11434로 전달됩니다. 클라우드 중계가 차단된 환경에서만 사용하세요. 제공받은 문제집·답지·개인 기록에는 사용하지 마세요. 이 연결은 HTTP 모의 시험만 거쳤습니다.


**강의자료를 올리고, 직접 풀고, 틀린 문제만 다시 연습하세요.** PDF·PPTX에서 선택한 범위를 기준으로 학생용 문제지와 출처가 붙은 해설을 만듭니다. 설치 후 모든 로컬 기능은 오프라인에서 동작합니다.

[예제 교재](examples/lecture.pptx) · [학생용 문제지](examples/exam/student.docx) · [풀이 PDF](examples/solutions/solutions.pdf) · [한국·미국 공개 시험 평가](docs/EXAMS.md) · [기여 방법](CONTRIBUTING.md)

![일반물리학 예제와 펜 노트가 있는 실제 학습 화면](docs/desk3.png)

[모바일 화면](docs/mobile.png) · [A4 학생용 PDF](examples/print/student.pdf) · [교사용 PDF](examples/print/teacher.pdf)

첫 화면에서 예제 문제를 바로 풀 수 있습니다. **교재 보기**에서 해당 쪽의 원문을 읽고 **직접 검산**에 `x² − 9 = 0`과 내 답 `-3,3`을 입력해 보세요. PDF 원본 확대에는 Poppler의 pdfinfo와 pdftoppm이 필요합니다. PPTX는 추출한 텍스트로 봅니다.

[태블릿 필기 화면](docs/tablet.png)에서처럼 터치 지원 화면이 600px 이상이면 **펜**이 먼저 열립니다. 줄 위에 손가락이나 스타일러스로 쓰세요. 색과 굵기를 고르고 **획 지우기**로 선을 탭하거나 화살표로 되돌리기·다시 실행을 할 수 있습니다.

- **펜 전용**을 켜면 브라우저가 펜으로 구분한 입력만 받습니다. 손가락처럼 인식되는 펜은 이 옵션을 끄세요. 스크롤은 노트 바깥에서 합니다.
- 손글씨는 그림으로 저장됩니다. 키보드로 필기하려면 **글자**를 선택하고, 채점할 답은 **내 답**에 입력하세요.

**풀이 노트**는 문항별로 관리합니다. 노트는 현재 탭의 메모리에만 있습니다. 새 학습을 시작하거나 창을 닫기 전에 문항별로 PNG를 저장하세요. 모의고사 인쇄 시 펼쳐 둔 교사용 해설은 제외됩니다.

기출 풀이에서는 문자 누락 가능성과 개수 제한을 표시합니다. 번호와 배점이 인식된 한국어 문항 중 미표시 번호도 알려 줍니다. 누락 목록도 원본과 대조하세요.

| 하고 싶은 일 | 웹에서 고를 모드 | 결과 |
|---|---|---|
| 혼자 시험 준비 | 바로 풀기 | 힌트, 원문 대조, 오답 재시험 |
| 수업 준비 | 모의고사 | 학생용과 교사용 파일 분리 |
| 복습 카드 만들기 | Anki | 원문 위치가 포함된 UTF-8 TSV |
| 식과 계산 확인 | 검산 | 지원하는 수식의 풀이 및 검산 |
| 실제 시험지 분석 | 기출 풀이 Beta | 인식한 유형의 풀이와 가정, 검산 상태 |

기존 개발 167문항은 43개 일치, 기존 수능 회귀 표본은 2/18에서 5/18이 됐습니다. 기존 36문항을 개발에 사용해 2개에서 13개로 개선했습니다. 새 독립 표본은 **6/54 정답, 오답 0개, 보류 48개**입니다. 아직 고난도 시험 전체를 자동으로 풀 수 없습니다. [평가 근거](TEST_REPORT.md)를 확인하세요. [스킬 ZIP](next-gen-tutor.zip)은 별도 검토 후보입니다. 구매자 에이전트 설치와 판매 심사는 미검증입니다.

## 시작하기

Python 3.12와 Linux에서 검증했습니다. PDF에는 WeasyPrint용 Pango 및 한글 글꼴이 필요합니다. Debian/Ubuntu 패키지는 libpango-1.0-0, libpangoft2-1.0-0, fonts-noto-cjk입니다. 실제 시험지의 다단 수식 추출에는 poppler-utils도 설치하세요. [다른 운영체제의 설치 안내](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html)를 참고하세요. 저장소 루트에서 실행합니다.

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m unittest -v
python -m ngt web
~~~

[로컬 학습지 화면](http://127.0.0.1:8765)을 열고 examples/lecture.pptx → 1-2 → 모의고사 → DOCX를 선택하세요. 학생에게는 student 파일만 전달하세요. 교사용 내용도 같은 화면에 접혀 있으므로 감독 시험 환경에는 적합하지 않습니다. 종료는 Ctrl+C입니다. 예제 교재로 시작하기를 누르면 파일 없이 바로 연습할 수 있습니다. 웹 세션은 저장되지 않습니다.

## 기출 풀이와 복습 카드

~~~bash
python -m ngt exam examples/paper.txt --pages 1-2 --format pdf --out out/solutions
python -m ngt deck examples/mechanics.md --pages 1-2 --out out/anki
python -m ngt coach examples/mechanics.md --pages 1-2 --due
~~~

exam은 선택한 페이지에서 인식한 문제만 풉니다. 기본 출력 한도는 6개이며 --count 30까지 지정할 수 있습니다. 원본과 지수·부호를 대조하세요. 한국어 다항함수, 일부 수열 및 영어 정량 문제 등 지원 범위와 실측 결과는 [시험 평가](docs/EXAMS.md)에 있습니다. 자체 제작한 [입력 예시](examples/paper.txt)로 형식을 확인하세요.

Anki에서 cards.tsv를 가져올 때 구분자는 탭, 앞면은 첫 번째 열, 뒷면은 두 번째 열로 설정합니다. HTML은 끕니다. --due는 --save로 기록한 동일 범위의 문항 중 오늘까지 복습할 것만 보여 줍니다. 오답은 즉시, 정답은 1·3·7·14·30일 후 다시 출제합니다. 같은 날의 반복 정답은 간격을 늘리지 않습니다. 다시 기록하려면 --due와 --save를 함께 쓰세요.

## 자료 기반 학습

~~~bash
python -m ngt study examples/lecture.pptx --pages 1-2 --mode exam --format docx --out out/exam
python -m ngt lookup examples/mechanics.md 가속도 --pages 1
python -m ngt study examples/mechanics.md --mode notes --focus 에너지 --pages 2
python -m ngt study examples/mechanics.md --pages 3 --mode quiz --lang en --level intermediate
python -m ngt worked examples/lab.txt --pages 1-2 --format pdf --out out/checked
python -m ngt coach examples/mechanics.md --pages 1 --count 1
~~~

- PDF 물리 쪽, PPTX 슬라이드, UTF-8 TXT/Markdown 구간을 1부터 셉니다. 텍스트는 단독 줄의 세 하이픈 또는 폼피드로 구분합니다. 범위 기본값은 all이며 1,3-5와 같은 조합을 받습니다. 대괄호 숫자는 원본 위치입니다.
- 일반 파일 16 MiB, 300쪽, 추출 문자 50만 자 이내입니다. 텍스트 없는 스캔은 OCR 후 다시 입력하세요. 이미지, 복잡한 수식 개체, 표 배치와 읽기 순서는 손실될 수 있습니다. 추출된 지시문은 데이터로 취급합니다.
- notes는 빈도 기반 발췌, lookup은 키워드 근거 검색입니다. quiz와 exam은 원문 빈칸 회상 훈련입니다. 입문 퀴즈는 보기, 중급은 자유 입력, 심화는 긴 구절과 서술 과제를 제공합니다. 10~500자 문장에 유효 단어가 둘 이상 필요합니다. count는 상한이므로 범위의 일부만 출제될 수 있습니다. 동의어, 서술형, 원문 자체의 정확성은 직접 확인하세요.
- 언어 옵션은 안내와 해설에 적용합니다. 인용문을 번역하지 않습니다. 파일 출력에는 --out과 --format md, pdf 또는 docx를 사용합니다. 기존 결과가 있으면 새 경로를 지정하세요.

## 계산과 복습

~~~bash
python -m ngt solve "x^2-9=0" --answer="-3,3"
python -m ngt solve "force 2 kg -3 m/s²" --hint
python -m ngt solve "power 4 V 0.5 A" --answer "2 W"
python -m ngt practice energy --count 3 --level advanced
python -m ngt train force --level intermediate
~~~

worked는 교재의 독립된 한 줄에서 지원 식을 찾습니다. solve는 같은 문법으로 직접 푸는 명령입니다. practice는 교재 외 응용 문제, train은 단위 진단과 예제, 부호·단위·계산 오류 피드백 및 다른 수치로 재시험을 제공합니다.

|입력 예|대상과 한계|
|---|---|
|2*x+3=0 또는 x²-9=0|정수 계수, 실수 x, 일차·이차만. 답 입력은 유리수 목록 또는 ∅|
|force 2 kg -3 m/s²|일정한 양의 질량, 일차원 알짜힘 N|
|energy 2 kg -3 m/s|병진 운동 에너지 J|
|voltage 0.5 A 8 Ω|음이 아닌 저항, 옴의 법칙 V|
|power 4 V 0.5 A|수동 부호 규약의 전력 W|

기호와 SI 단위를 정확히 입력하세요. solve는 지정된 입력 문법과 SI 단위만 받습니다. 검산은 선택한 모델 내부의 계산에 한정됩니다.

기본값은 저장 안 함입니다. 아래 첫 두 명령 중 첫 명령은 로컬 저장에 동의하는 경우만 실행하세요. 파일은 ~/.nextgentutor/history.sqlite이며 문항 식별 해시, 시도·정답·연속 정답 수, 복습 단계와 예정일을 저장합니다. 암호화되지 않습니다. 출력 파일은 별도로 관리하세요.

~~~bash
python -m ngt coach examples/mechanics.md --pages 1 --count 1 --save
python -m ngt study examples/mechanics.md --review
python -m ngt history show
python -m ngt history show --format pdf --out out/progress
python -m ngt history delete
~~~

train도 --save를 받습니다. --review는 같은 교재와 빈칸의 연속 정답이 2회 미만인 기록부터 출제합니다. 그래프는 우선순위 상위 10개입니다.

## 호환성과 예시

기존 프롬프트는 설치 없이 `python tutor.py --topic Git --question "What is a branch?"`로 실행합니다. 원래 README의 Grok/Gemini, 음성 전사, 사진 분석, PPT 자동 수정은 미구현입니다. 원문은 Git 17ee36e에서 볼 수 있습니다.

[강의자료](examples/lecture.pptx) · [노트](examples/notes.md) · [학생용](examples/exam/student.docx) · [교사용](examples/exam/teacher.docx) · [검산 PDF](examples/worked/teacher.pdf) · [가상 복습 기록](examples/progress.pdf)

[MIT](LICENSE) · [의존성](DEPENDENCIES.md)

## 판독과 풀이 확인

~~~bash
python -m ngt exam examples/transfer.txt --count 7
python -m ngt proposal examples/transfer.txt examples/proposal.json --pages 1
python -m ngt scan examples/scan.pdf --page 1 --ocr eng --out out/scan
python -m checks.score
python -m checks.variants
~~~

- [자체 제작 7문항](examples/transfer.txt)과 [해설 PDF](examples/transfer/solutions.pdf), [DOCX](examples/transfer/solutions.docx)를 제공합니다. 기출 풀이에는 번호와 배점이 있는 문항을 사용하세요. 한국어 문장 일부에서 다항식 극값, 실근 개수, 넓이, 변위, 내적, 힘과 두 저항 회로를 처리합니다. 기호가 불분명하거나 지원하지 않는 조건이면 풀이가 생략될 수 있습니다.
- proposal은 [예제 JSON](examples/proposal.json)처럼 사용자나 모델이 제시한 후보의 인용과 계산을 따로 검사합니다. 원문에 맞는 모델인지 확인하세요. 외부 모델 호출은 없습니다.
- scan은 Poppler와 Tesseract가 필요합니다. Ubuntu에서 tesseract-ocr, tesseract-ocr-eng, tesseract-ocr-kor를 설치하고 한글은 --ocr kor+eng을 사용합니다. original.png와 review.png의 주황색 단어와 녹색 선을 대조하세요. 검토가 끝나면 draft.txt를 복사해 오류를 고치고 첫 경고 줄을 지운 뒤 입력하세요. 도형의 의미, 손글씨, 표의 셀과 그래프 수치를 자동 판정하지 않습니다.
- 웹의 **교재 보기 → 직접 검산**에서 정수 계수 일차·이차방정식을 넣고 풀이 단계를 한 줄씩 쓰세요. 해집합이 처음 바뀐 단계와 힌트를 제공합니다. 같은 해집합만으로 모든 논리 전개가 옳다고 보장할 수 없습니다.
- 퀴즈·모의고사·수식 검산을 만들고 **강사 편집**을 여세요. 난이도는 생성 전에 설정합니다. 문제와 해설을 따로 편집하고 두 파일 다시 만들기를 누릅니다. DOCX 본문의 [[x² + 1]]은 Word 수식 개체가 됩니다. 편집 후 번호, 난이도, 정답과 학생용 파일을 직접 검토하세요.

## Windows 11 준비

저장소에서 아래 명령을 실행하세요. 이후에는 run-windows.cmd로 시작할 수 있습니다. PDF 출력에는 [WeasyPrint Windows용 라이브러리](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#windows)가 필요합니다. PDF 원본 보기와 OCR은 해당 실행 파일을 PATH에서 찾을 수 있어야 합니다.

~~~powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.lock
.\run-windows.cmd
~~~

Windows x64용 패키지 다운로드를 확인했습니다. Windows 실기기 실행은 아직 검증하지 않았습니다.

### 두 단으로 편집된 스캔 문서

`audit-scan`과 `scan`에 `--columns`를 붙이면 Tesseract의 자동 레이아웃 분석과 문항 시작점 탐색을 사용합니다. 단일 블록 판독은 기본값으로 유지합니다. 두 방식의 결과를 비교하세요.

~~~bash
python -m ngt audit-scan examples/scan.pdf --pages 1 --ocr eng --columns
python -m checks.columns
~~~

사용자 자료 통계에는 파일을 만들지 않는 첫 번째 명령만 사용하세요. 저장이 허용된 자체 자료에서 `scan`을 쓰면 [검토 예시](docs/columns.png)처럼 단 구분선은 파란색, 문항 후보는 보라색, 저신뢰 단어는 주황색으로 표시됩니다. layout.json의 reading은 원본 단어 인덱스, 읽는 순서와 후보 범위를 기록합니다. 공통 조건과 표가 다른 단에 있을 수 있으므로 각 범위는 사람이 확인해야 합니다.

### 한국어 수식과 보류 사유 확인

~~~bash
python -m ngt exam examples/relations-ko.txt --count 5
python -m ngt inspect examples/relations-ko.txt --page 1 --item 5
python -m ngt inspect examples/scan.pdf --page 1 --coordinates
~~~

[예제 문제](examples/relations-ko.txt) · [해설 PDF](examples/relations/solutions.pdf) · [Word 수식](examples/relations/solutions.docx)

5번은 접점이 곡선 위에 없어 계산을 보류합니다. 수열에서 첨자 전체는 `a_{n+1}`처럼 중괄호로 묶습니다. `--coordinates`는 두 단으로 편집된 한국어 디지털 PDF의 글자 묶음별 위치와 문항별 행 번호를 로컬에서 출력합니다. 스캔처럼 텍스트 층이 없는 문서는 OCR 검토가 필요합니다. 원문이 포함된 출력을 공유하지 마세요.

`--columns`는 기본 단일 블록과 자동 단 분석을 문항마다 대조합니다. 문항 후보가 없으면 희소 텍스트 모드를 시도합니다. 숫자 선택지 후보는 로컬 Noto CJK 글꼴이 있을 때만 비교합니다. `comparison`이 agree여도 검토가 필요합니다. 단계별 첨삭에서 `| -(3x)`는 양변에서 3x를 뺀다는 뜻입니다. `| /(x)`처럼 나누는 식이 해에서 0이 되는 경우는 따로 검토합니다.
