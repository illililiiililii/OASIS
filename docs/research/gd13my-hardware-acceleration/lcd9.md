# Terra 9a2fe59 후속 단일 파일 대조 및 독립 검증 절차

실기 설치 HOLD. 동일한 RC5 123개와 시작 클러스터 337231을 유지하고 RBMedia_lit.gcf의 체인만 바꾼 폐기용 사본과 설치 원형을 순서대로 구동했다. [대조군 증명](rb9.md). 실기 FAT 수정이나 설치용 이미지가 아니다.

|가상 DMB 버튼 → 후진, 각 1회|[원래 OEM 배치](av9-lcd9.json)|[RB만 연속](av9-rb-only.json)|
|---|---:|---:|
|RB 연속 구간|17|1|
|후진 큐 → UART 수신 구간, 호스트 초|151.428–152.438|0–0.336|
|큐 → CamState=13 구간, 호스트 초|182.625–183.625|1.337–2.343|
|큐 → LCD FRAME 002, 호스트 초|184.6406|2.6178|
|동일 구간 게스트 타이머 틱|3951385|84686|
|큐 → LCD FRAME 003, 호스트 초|184.7242|2.7156|
|가장 긴 관측 송신 구간, 호스트 초|165.7844|2.1856|
|후진 중 끝난 100ms 이상 extent 기록|33|0|

두 조건에서 002끼리, 003끼리 각각 PNG SHA-256이 같다. 두 번호끼리는 다르다. 최초 판독 성공한 가상 LCD RGB scanout과 다음 번호를 잰다. 실물 LCD 발광, Tk 출력 시각, 첫 픽셀의 하한을 재지는 않는다. 번호 인식 전에 원형 5장, 대조 1장의 다른 LCD 변경이 있었다. 해제 신호도 두 조건 모두 수신했다. 원형에서 이후 동의 → DMB → 내비 메뉴와 AA 버튼을 별도 확인했다. 준비 신호와 영상은 서로 대체할 수 없다.

[원형 호출 분석](av9-lcd9-extents.json)에서 한 파일 객체의 긴 512 B 읽기 10건에 합계 194.81초, 내부 구간 순회에 180.20초가 관측됐다. 2442347 위치 1건은 관측 경계 안의 순회가 매칭되지 않았다. 합계에는 후진 큐 이전 및 동기 호출 이후도 포함되므로 후진 지연에서 빼지 않는다. 순정 ARM 함수의 [캐시 경계](cost9.md)와 반복 탐색, [공통 DDI 예외](ddi9.md)를 분리했다. AA 디코더를 실행하지 않고도 지연이 발생했다. AA 종료가 이 사례의 필수 조건은 아니다. 단일 실행, 스케줄링 차이, 가상 DMB, 저장소 모델 때문에 실기 시간이나 모든 자동선국 교착에 대한 인과관계로 일반화할 수 없다.

## Terra 재검증

- 작업 폴더는 D:/GD13MY-Dev-Interim/Workspace/accel9. 해당 폴더 rb-only-run, lcd9-run은 각각 원시 로그와 첫 두 장을 포함한다. 현 checkout의 tools를 PYTHONPATH에 추가한 뒤 python tools/verify_av9_lcd.py RUN 및 python tools/verify_av8_extent.py LCD9_RUN으로 재계산한다. python -m unittest discover -s tests -p "test_av9_*.py"로 정상·정지·역행·로그 불일치와 FAT 및 스냅샷을 검사한다.
- 독립 재실행은 단일 뷰어 잠금 하에 기존 accel8의 RC5 관측기를 복사하고 v.WindowedRun을 observe_lcd(fixture(watch(RearObserved)))로 감싼다. tools/av9_lcd.py 사용. 로컬 rb-only.ps1 또는 lcd9.ps1에 -Version 27 -OemInstalled -DmbConnected를 주며 둘을 동시에 띄우지 않는다. 입력은 tools/av8_sequence.py 고정 틱 19905000, 19912000, 20430000, 25700000. 초기 사용자 조작 없이 종료 신호까지 기다린다. 진단용 대조군은 RC5 장치에 배포하지 않는다.
- [검사기 결함 시험](binding9.md), [순정 복원 뒤 재설치 명령과 8개 저널](fat9.md), [검증 메모리 입력](av9-reinstall.json), [CE FFmpeg](runtime9.md)를 함께 확인한다. 재설치 13단절, 원형 16단절 모두 실패해야 한다. 배치 대조용 1구간 결과가 배포 승인 근거로 쓰여서는 안 된다.
