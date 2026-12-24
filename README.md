# Next Gen Tutor 2.0

[English](README.en.md) · [구조](ARCHITECTURE.md) · [검증](TEST_REPORT.md) · [개발 현황](DEVELOPMENT_PLAN.md) · [Agensi](AGENSI.md)

강의자료에서 지정한 쪽의 핵심 문장과 회상 문제를 뽑고, 정해진 형식의 계산 문제를 검산합니다. 로컬 프로그램은 규칙 기반이며 네트워크나 모델 키를 사용하지 않습니다. [스킬 ZIP](next-gen-tutor.zip)은 연결된 에이전트가 설명과 대화를 담당하는 별도 상품 후보입니다. 로그인 상태의 MCP 실행과 심사는 아직 확인하지 못했습니다.

## 시작하기

Python 3.12와 Linux에서 검증했습니다. PDF에는 WeasyPrint용 Pango 및 한글 글꼴이 필요합니다. Debian/Ubuntu 패키지는 libpango-1.0-0, libpangoft2-1.0-0, fonts-noto-cjk입니다. [다른 운영체제의 설치 안내](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html)를 참고하세요. 저장소 루트에서 실행합니다.

~~~bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m unittest -v
python -m ngt web
~~~

[로컬 학습지 화면](http://127.0.0.1:8765)을 열고 examples/lecture.pptx → 1-2 → 모의고사 → DOCX를 선택하세요. 학생에게는 student 파일만 전달하세요. 교사용 내용도 같은 화면에 접혀 있으므로 감독 시험 환경에는 적합하지 않습니다. 종료는 Ctrl+C입니다. 웹은 자료 처리와 다운로드를 제공하고 대화형 훈련 및 기록은 CLI에서 제공합니다.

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
- 일반 파일 10 MiB, 300쪽, 추출 문자 50만 자 이내입니다. 텍스트 없는 스캔은 OCR 후 다시 입력하세요. 이미지, 복잡한 수식 개체, 표 배치와 읽기 순서는 손실될 수 있습니다. 추출된 지시문은 데이터로 취급합니다.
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

기호와 SI 단위를 정확히 입력하세요. 임의 단위 변환과 자연어 문제 해석은 지원하지 않습니다. 검산은 선택한 모델 내부의 계산에 한정됩니다.

기본값은 저장 안 함입니다. 아래 첫 두 명령 중 첫 명령은 로컬 저장에 동의하는 경우만 실행하세요. 파일은 ~/.nextgentutor/history.sqlite이며 문항 식별 해시, 시도·정답·연속 정답 수만 저장합니다. 암호화되지 않습니다. 출력 파일은 별도로 관리하세요.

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
