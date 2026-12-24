# 검증 보고서

Linux x86_64, Python 3.12.14, Chromium, 한글 Noto CJK 글꼴이 있는 환경에서 실행했습니다. 기준 17ee36e에서 원본 테스트 4개가 통과했습니다. 별도 가상환경을 만들어 requirements.lock으로 재설치했습니다.

|실행|관찰 결과|
|---|---|
|python -m pip check|No broken requirements found|
|python -m unittest -v|기존 4개 및 신규 75개, 총 79개 통과. 마지막 재실행 3.576초|
|ruff check ngt checks test_product.py package_skill.py|통과. 개발 환경의 Ruff 0.17.8 사용|
|python -m ngt web 후 별도 터미널에서 python checks/browser.py|375×900, 1280×900 모두 통과. 테스트용 Playwright와 /usr/bin/chromium 사용|
|python package_skill.py 및 unzip -t next-gen-tutor.zip|6개 텍스트 파일 정상. 독립 임시 폴더에서 scripts/check.py 실행 통과|

웹 테스트는 자료 선택, 범위 초과 오류, 2쪽 내용 포함과 1쪽 내용 제외, 가로 넘침, PDF 다운로드 헤더, 별도 교재의 검산 결과와 교사용 접힘을 확인했습니다. 웹은 로컬 전용이며 테스트 서버는 종료했습니다.

CLI는 새 환경에서 tutor.py, study, lookup, worked, solve, practice, train 및 coach를 실행했습니다. 테스트용 홈으로 격리해 오답과 재시도 후 1/2, 50%, 연속 1회를 확인했고 history show로 PDF를 내보낸 뒤 delete로 DB 부재를 확인했습니다. 외부 도구는 모의 구현으로 스키마, 전송 거부, 지출 거부, 가격, 시간 초과와 인용 대조를 확인했습니다.

## 발견과 재검증

1. 첫 통합 실행 72개 중 오류 1건, 실패 1건. 기본 PPTX의 printerSettings 바이너리를 거부해 해당 경로의 번호 있는 설정 파일만 허용했습니다. Python Fraction과 SymPy Rational 집합 비교에서 -1/2를 오채점해 Rational로 통일했습니다. 72개 재통과 후 추가 7개도 통과했습니다.
2. PDF 출력에서 문항과 풀이가 쪽 경계로 분리되어 문항별 묶음을 적용했습니다. pdftoppm으로 재렌더링해 examples/worked/teacher.pdf 한 쪽에 네 문항과 단위·분수·근호가 표시되는 것을 확인했습니다. examples/progress.pdf의 한글, 표 및 33%, 75%, 100% 막대도 확인했습니다. DOCX는 python-docx로 본문, 표와 내장 그림을 읽었습니다. 실제 MS Word 인쇄는 확인하지 못했습니다.
3. 외부 문서로부터 실행하지 않는 입력 처리, 손상 PDF/PPTX, 스캔에 해당하는 무텍스트 PDF, UTF-8, 시간 초과, 잘못된 범위와 출처 대조를 검사했습니다. 네트워크 차단이나 완전한 악성 파일 안전성을 보증하는 검사는 아닙니다.

## 제출 후보

ZIP SHA-256은 379e0f3ba553f6c61827d884f5198f534c2d59367cfe3f7c97b9d48a42496e6f 입니다. 허용 목록으로만 구성하고 UTF-8, 단일 SKILL.md, frontmatter 시작, 원본 LICENSE, 파일별 20 KB 상한, 키·이메일 패턴 및 원본 바이트 일치를 확인했습니다. 자동 패턴 검사는 보조 수단입니다. 직접 작성한 예문만 포함했습니다.

공개 MCP tools/list 조회 성공, find_tools 로그인 요구. 판매자 도구 설정, 실제 제공자 요청 규격, 비용, 낭독·시각화와 검색 인용의 실서비스 품질, Agensi 보안 스캔과 사람 검토는 검증되지 않았습니다. 결제나 제출은 없었습니다.

## 후속 검증

기존 79개 이후 학습 일정, 검색, Anki, 수식 판독과 시험 풀이 회귀 검사를 추가했습니다. 최종 make check에서 106개 테스트, Ruff 검사와 포맷, 제출 후보와 소스 대조를 통과했습니다. 위 최초 실행의 79개는 중간 결과입니다. GitHub Actions는 PR 및 수동 실행용 설정이며 로컬 검사와 구분합니다.

375px 및 1280px Chromium에서 예제 교재 선택, 두 문제 중 한 문제 오답 처리, 해당 문제만 재시험, TSV 다운로드, 지정 쪽의 기출 풀이를 확인했습니다. 두 크기에서 원래의 PDF 다운로드와 DOCX 생성 흐름도 재검사했습니다. 실제 Anki 앱에서 가져오기는 미검증입니다.

[공개 시험 평가](docs/EXAMS.md)에 원본 PDF 30세트와 문항별 결과를 정리했습니다. 초기 시험지 일부는 시간 제한, 글꼴과 PDF 읽기 문제로 실패했습니다. 선택적 Poppler 판독과 구조별 문항 매칭 후 재실행했습니다. 공식 정답과 수치 일치 여부를 제품의 일반화 성능과 구분했습니다.

## 종이 학습지 개편 검증

- Python 3.12 가상환경에서 `make check`로 원래 4개를 포함한 116개 테스트, Ruff lint·format, 제출용 스킬 ZIP 대조를 통과했습니다. `python -m pip check`도 통과했습니다.
- Playwright 1.62.0과 Chromium으로 `make browser-check`를 실행했습니다. 375×900과 1280×900에서 펜 입력과 취소, 문항별 노트 분리, PNG 다운로드, 집중 모드, 원문 대조, PDF 래스터 보기, 직접 검산, 오답 재시험과 내보내기를 확인했습니다. 교사 패널을 열고 브라우저 인쇄 PDF를 생성해 학생용 제목이 있고 교사용 제목이 빠졌는지 확인했습니다. 모바일은 뷰포트 모사이며 실제 스타일러스와 Safari는 미검증입니다.
- Playwright 이벤트에 내장 append를 직접 등록하면 예외가 나서 콜백으로 감싼 뒤 재검사했습니다. Ruff에서 지적한 테스트 입력과 import 순서도 수정했습니다.
- `python -m ngt study examples/mechanics.md --pages 1-2 --mode exam --count 6 --format pdf --out new-print`로 만드는 [학생용](examples/print/student.pdf)과 [교사용](examples/print/teacher.pdf)은 각각 A4 한 쪽입니다. 한글 텍스트, 번호와 필기 여백을 검토했습니다.
- PDF 권한 검사 변경 후 로컬 원본 30세트에 checks.benchmark를 재실행해 이전 CSV와 바이트 단위로 일치함을 확인했습니다. [기존 평가](docs/EXAMS.md)는 개발 표본이며 정답률 상승이나 해설의 교육 효과를 보여 주지 않습니다. 미표시 후보는 번호와 배점을 읽은 일부 문항만 대상으로 합니다.

## 태블릿 필기

`make browser-check`에 checks/tablet.py를 연결했습니다. Chromium 터치 에뮬레이션에서 1024×768, 화면 배율 2로 입력하고 820×1180으로 회전했습니다. 빠르게 그은 직후 지우개 탭이 누락되던 현상을 캔버스의 기본 터치 동작을 차단해 수정했습니다.

- 대각선 입력 중 스크롤 고정, 회전 전후 가로·세로 비율, 지우기와 실행 취소·복구 후 픽셀을 확인했습니다.
- 펜 전용 모드에서 손가락 입력이 남지 않는지 검사했습니다. 같은 길이의 획에 모의 필압 0.12와 0.95를 넣고 높은 필압의 잉크 픽셀이 1.4배 넘는지 검사했습니다. 저장한 PNG에서 적색 잉크도 확인했습니다.
- [태블릿 예시](docs/tablet.png)는 브라우저에 터치 좌표를 입력해 캡처했습니다. iPadOS Safari, 실제 펜의 지연 시간과 손바닥 인식은 실기기 검증이 필요합니다.

## 정확도 개선판

- Linux Python 3.12에서 make check로 기존 116개와 추가 26개를 합한 142개를 통과했습니다. Ruff, 포맷과 스킬 ZIP 대조도 포함합니다. 고의로 잘못된 응답을 삽입한 채점기 테스트의 오답 로그는 실제 시험 성적과 구분합니다.
- make browser-check에서 모바일·데스크톱·태블릿 검사를 통과했습니다. 해가 누락된 풀이의 첫 오류를 확인하고 강사 편집 후 실제 학생용 DOCX 안의 수식 XML과 교사용 비밀 문구 제외를 확인했습니다. Word 앱에서의 상호작용은 미검증입니다.
- 자체 제작 스캔 PDF를 Poppler와 Tesseract eng로 판독했습니다. 그래프 일부를 텍스트로 잘못 인식해 원본과 검토용 표시를 분리하고 경고가 남아 있는 초안의 재입력을 차단했습니다. kor 언어팩과 손글씨는 검증하지 못했습니다.
- checks.benchmark로 기존 30세트와 미사용 2세트를 처리하고 python -m checks.score로 분리 채점했습니다. [평가 보고서](docs/EXAMS.md)를 참고하세요. python -m checks.variants에서 89개 수치 변형을 모두 통과했습니다.
- Windows CPython 3.12 x64용 패키지 다운로드 검사는 pip download --only-binary=:all: --platform win_amd64 --python-version 312 --implementation cp --abi cp312 -r requirements.lock로 통과했습니다. Windows 실행 전용 작업을 GitHub Actions에 추가했습니다. 실제 Windows와 외부 CI의 통과 여부는 확인하지 않았습니다.
- python package_skill.py로 ZIP을 7,397바이트에서 7,065바이트로 줄였습니다. 허용 파일과 MIT 원문 대조, 비밀 문자열 검사, 별도 폴더에서 스크립트 실행을 확인했습니다. Agensi 공개 목록 조회에 성공했지만 계정별 검색에는 인증이 필요합니다.
