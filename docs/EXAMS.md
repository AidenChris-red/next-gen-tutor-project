# 한국·미국 공개 시험 평가

**판정** 범위 지정과 반복 학습, 제한된 유형의 풀이에 사용할 수 있습니다. 고난도 종합 시험을 맡길 수준은 아닙니다. 특히 한국 공통 21·22번과 미적분 30번은 54개 중 1개만 풀었습니다.

[문항별 출력 및 원본 해시](exam-results.csv) · [검사 프로그램](../checks/benchmark.py) · [자체 제작 문제](../examples/paper.txt) · [예시 풀이 PDF](../examples/solutions/solutions.pdf)

## 범위와 결과

공개 문제지 30세트와 각 정답표 또는 채점 자료를 받았습니다. 각 문제지 PDF 전체를 로컬 판독기에 전달했습니다. 분모는 결과를 확인할 수 있도록 아래 번호로 정한 비교 표본입니다. 일부 유형은 실제 문항을 본 뒤 구현했으며 표본도 개발 중 선정했습니다. 따라서 **회귀 검사**로 해석해야 하며, 미공개 시험에 대한 예측값이나 공인 시험 점수로 쓰면 안 됩니다.

|구분|비교 문항|정답 또는 수치 일치|미풀이·부분 풀이 포함 나머지|
|---|---|---:|---:|
|2022~2027학년도 수능 수학 6회|공통 17·19·21·22 및 미적분 30|7/30|23|
|같은 학년도 6월 모의평가 6회|동일|7/30|23|
|같은 학년도 9월 모의평가 6회|동일|6/30|24|
|SAT Practice Test 4~10|Math Module 2의 21~27번|8/49|41|
|AP Calculus AB 2024~2026|공개 FRQ 전체, 매년 6개|0/18|18|
|AP Statistics 2025|공개 FRQ 6개|1/6|5|
|AP Physics 1 2025|공개 FRQ 4개|0/4|4|
|합계|167개|29/167 (17.4%)|138|

- 동일 수능의 홀짝 중복을 제거했습니다. 2022 수능은 공식 ZIP에서 홀수형 PDF를 꺼내 사용했습니다. 2025 수능도 홀수형을 사용했습니다. SAT 1~3 및 2023 AP Calculus AB는 시도한 주소에서 PDF를 얻지 못해 제외했습니다. ACT, 주별 시험, 국어·영어 독해 등 다른 과목과 비공개 문제는 평가하지 않았습니다.
- 30개 모두에서 페이지별 텍스트가 일부 추출됐습니다. 이는 수식·그림까지 정확히 복원했다는 뜻이 아닙니다. 6개 시험지에서는 풀 수 있는 문항을 찾지 못했습니다. CSV의 빈 문항은 해당 시험지 전체에서 인식한 풀이가 없음을 뜻합니다. 나머지 시험지도 출력된 문항만 수록했습니다. 비교 범위에서 누락된 문제는 모두 실패로 계산했습니다.
- 풀이기는 정답 파일과 해시를 입력받지 않습니다. 실행 후 출력값을 공식 자료와 대조했습니다. SAT 선택형은 정답 선택지 수치와 비교했습니다. AP는 정식 채점 점수를 산정하지 않았습니다. AP Statistics 4번은 단측 비율 검정의 통계량, p값(0.0233, 공식 근사 0.023), 결론이 일치했습니다. AP Calculus AB 2025 3번은 C의 사다리꼴 근사만 일치해 전체 정답에서 제외했습니다.
- 한국 18회 중 17번 16개, 19번 3개, 22번 1개가 일치했습니다. 21번과 미적분 30번은 성공이 없었습니다. 풀이 유형을 고정한 뒤 별도로 추가한 2022 수능, 2022·2023학년도 6·9월 및 2024학년도 6월의 6세트에서는 5/30으로 모두 17번이었습니다. 같은 출제 체계여서 완전히 독립된 외부 검증은 아닙니다.

## 설명 검토

|실제 실행|강점|보완할 점|
|---|---|---|
|2027학년도 6월 22번|인덱스의 세 분기와 초기항, 점화식, 중간 횟수 표, 경로 조합 검산이 32로 일치|조합식과 지시함수 표기가 입문자에게 어렵고 다른 점화식 구조는 미지원|
|2027학년도 수능 19번|접점 두 후보의 절편 31과 −77에서 양수 조건을 적용|그래프나 중근의 기하적 설명이 짧음|
|SAT 7 Module 2의 26·27번|단위 변환의 제곱과 역변환, 완전제곱과 판별식으로 각각 16.3과 14 확인|원본 지수와 PDF 추출값을 직접 대조해야 함|
|AP Statistics 4번|가설·표본 조건·표준화·단측 확률·판정 표시|모집단을 지칭한 서술과 표본 조건의 설명이 부족하고 별도 수치 검산 없음|
|AP Physics 1|미지원 표시|그림 해석과 자유물체도, 서술형 논증을 지원하지 않음|

이 검토는 개발 과정의 직접 비교입니다. 학생 사용자 실험이나 교사 블라인드 평가는 하지 않았습니다. 의미 있는 다음 평가는 문항 선정과 평가 기준을 먼저 확정한 후 새 시험지에서 진행해야 합니다.

## 재현

Linux에서 poppler-utils를 설치하고 [설치 안내](../README.md)를 따릅니다. 아래 명령은 자신의 로컬 문제지를 사용합니다. 원문은 저장소와 스킬에 포함하지 않았습니다.

~~~bash
python -m ngt exam examples/paper.txt --pages 1-2
python -m ngt exam /path/to/paper.pdf --pages 6-8 --count 30 --format pdf --out out/paper
python -m checks.benchmark /path/to/questions/*.pdf > predictions.csv
~~~

마지막 명령의 디렉터리에는 정답 파일을 넣지 마세요. 결과의 SHA-256으로 시험지를 식별하고 문항과 원문을 대조하세요. 한국 문항 번호는 자동 추출하고 영어 문제는 페이지와 유형을 이용해 문항 번호를 사람이 연결했습니다. PDF 버전과 글꼴에 따라 결과가 달라질 수 있습니다. 추출 문자의 �는 읽지 못한 기호입니다. 원문 확인 후 사용하세요.

## 공식 출처

- 한국교육과정평가원 [수능](https://www.suneung.re.kr/boardCnts/list.do?boardID=1500234&m=0403&s=suneung) · [모의평가](https://www.suneung.re.kr/boardCnts/list.do?boardID=1500236&m=0403&s=suneung)
- College Board [SAT practice](https://satsuite.collegeboard.org/practice/practice-tests/paper) · [7번 시험지](https://satsuite.collegeboard.org/media/pdf/sat-practice-test-7-digital.pdf) · [해설](https://satsuite.collegeboard.org/media/pdf/sat-practice-test-7-answers-digital.pdf)
- AP Central [Calculus AB](https://apcentral.collegeboard.org/courses/ap-calculus-ab/exam/past-exam-questions) · [Statistics](https://apcentral.collegeboard.org/courses/ap-statistics/exam/past-exam-questions) · [Physics 1](https://apcentral.collegeboard.org/courses/ap-physics-1/exam/past-exam-questions)
