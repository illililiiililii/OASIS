# Terra · 선택형 PC 화면 스냅샷 실행기

`tools/oasis_fast_viewer.py`는 기존 `view_gd13my.py`와 동일한 인자를 받는 Windows 전용 선택형 실행기다. 이미 개발 브랜치에 있는 `oasis_perf_snapshot.py`를 해당 뷰어의 각 `WindowedRun`에 설치한다. 일반 실행기와 기본 동작, USB 옵션 및 하드웨어 모델을 변경하지 않는다. 프로세스 내에서 뷰어가 종료하거나 예외를 내면 클래스 생성자를 원복한다. 이 기능은 실기 펌웨어가 아니다.

```powershell
$env:PYTHONPATH='tools;src'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_fast_viewer.py --help
```

Terra 독립 브랜치의 수정된 reader는 진단 보조·RTC·software GL 지도 3+3회에서 시작→메뉴 ACK 후 프레임 변화 중앙 173.62→165.39초, 최종 지도 6장의 시계 제외 픽셀 일치를 기록했다. 독립 원본은 `research/oasis-emulator-performance` 브랜치의 `docs/research/oasis-emulator-performance/SNAPSHOT-OPTIMIZATION.md`와 `RAW_LOGS/fixed-map/`에 있다. 같은 reader 구조의 Astra PC 비동기 DSP·후방 연구 결과는 `dsp25.md`에 있다. 비교 환경은 다른 full-screen UYVY 표시 분기를 포함하므로 이번 개발 브랜치의 전체 기능과 속도가 동일하다고 가정하지 않는다. 실제 이 실행기로 GUI·장시간·실폰을 실행한 검증은 아직 없고 기본 활성화하지 않는다.

이번 검증은 `--help`, wrapper 초기화·정상/예외 시 원복 및 기존 viewer 27개 단위 시험이다. 실제 게스트나 화면 출력 시험은 아니다. 성능·정확도 판정에는 단독 자원, 동일 이미지·입력, 세 번 이상의 기준/후보 시험과 GUI·DSP·후방 및 실제 LCD 버퍼 대조가 추가로 필요하다. 물리 LCD나 차량 속도에 적용하지 않는다.

## 개발 브랜치 WinCE 3+3회

개발 브랜치 `2f88983`의 동일 reader와 display를 Terra 독립 worktree의 `oasis_perf_boot.py`에서 각각 선택하여 교차 순서로 실행했다. 기존 R4 시작 보조, RTC, software GL, 동일 APP/kernel과 USB 없음 조건이다. 이 harness는 실행기의 reader 설치 경로를 사용하지만 `oasis_fast_viewer.py` GUI wrapper 자체는 실행하지 않았다. 시작→메뉴 ACK 뒤 프레임 변경은 기준 86.15 / 84.96 / 84.85초, 후보 81.47 / **동의 화면 전 idle** / 83.73초였다. 후보 2는 host RAM 가드 중단이 아니며 시작 보조 mode 로그도 생성되지 않았다. 이 현상이 reader에 의한 것인지 또는 기존 시작 경로의 비결정성인지는 알 수 없다. 실패를 성공으로 대체하거나 제외하여 세 표본의 성능 향상을 주장하지 않는다.

다섯 성공 회차의 [최종 PNG 10쌍 비교](terra-fast-viewer/pixel-comparison.json)는 시계 영역을 제외하고 일치했다. 실패 회차의 PNG와 [여섯 원본 probe](terra-fast-viewer/)도 보존한다. 후보의 성공 회차는 각각 hit 2,315 / 2,387, miss 40 / 37, fallback 0이다. 실행 중 최저 가용 RAM은 1,811–1,972MiB였으며 page fault는 소프트 fault를 포함한다. 메뉴 ACK 및 화면 변경은 실제 메뉴 진입 증거가 아니다. 비식별 요약만 저장소에 두고 원본 serial은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/main-snapshot-*.serial.log`에 보존한다. 이 결과로 기본 모드 승격이나 실차 안전을 승인하지 않는다.
