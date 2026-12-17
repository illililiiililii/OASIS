# OASIS PC RGB565 native 뷰어 후보

기준 `b1e6164`, 분리 worktree. `--native-rgb565-key [DLL]`은 기본 off이며 DLL·심벌이 없으면 기존 Python 경로다. 유효한 같은 크기의 RGB565 키 평면 두 개, 전체 길이가 확보된 안정된 viewer CPU snapshot 및 소유 스레드에서만 한 번의 native 호출로 packed 색상 키를 합성한다. UYVY·색 변환·global alpha·캐시 판정과 guest 메모리 읽기는 원래 경로다. 다른 thread·외부 reader·unsupported/short 레이아웃은 원래 경로로 되돌리고 read 오류는 그대로 전달한다. 원본·RC5·실기 설치와 무관한 PC 선택지다.

동일 프레임 캐시와 native를 함께 켜면 audit용 얕은 display 사본도 native 함수를 사용하던 문제가 생겨 독립 기준이 무효가 된다. audit 사본에서 native를 끄도록 했고 실제 Unicorn의 기본 read 및 외부 `__eq__` 위장 reader를 별도 확인했다. SnapshotReader와 새 native 경로는 bound method의 타입·owner identity·함수 identity를 검사해 외부 reader가 동등성을 가장해도 무시하지 않는다.

800×480의 fake CPU detached snapshot을 사용한 [전체 capture 3+3](terra-fast-viewer/rgb565-viewer-ab-2.json)은 완성 RGB PPM과 report가 byte 동일하며 cache hit에서 native 호출이 추가되지 않았다. 한 픽셀씩 변하는 키 없음/희소/혼합/전체의 host wall 중앙값은 각각 4.360→4.962, 13.517→4.895, 9.608→3.605, 4.004→3.860ms였다. 이 값에는 PC 합성 foreground/backdrop 읽기와 RGB 변환이 포함되지만 guest 실행·실제 창 표시·USB 및 실기 FPS는 포함되지 않는다. 비슷한 크기 입력의 native-key 단독 [3+3](terra-fast-viewer/rgb565-native-ab-2.json)은 기준 display 소스와 DLL 해시를 기록한다. 화면 종류별 실제 빈도, WinCE 전체 시간 및 후방 동작 개선은 아직 측정하지 않았다.

[회귀](../../../tests/test_oasis_rgb565_viewer.py)는 800×480 키 없음/전체/혼합, 앞·뒤 평면 변화, 동일 프레임, UYVY 카메라 평면·alpha, 지원 불가 레이아웃, 길이 부족, reader 오류·미설치 DLL·누락 심벌·다른 스레드, 위장 reader 및 실제 Unicorn snapshot audit을 대조한다. 완성 PPM/report·reader 호출 순서 및 native 호출 수를 비교한다. 관련 66건 모두 통과하고 skip은 0이다. 첫 시도에는 존재하지 않는 테스트 모듈을 지정해 로더 오류 1건이 났고 올바른 모듈로 다시 전체 실행했다. 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/rgb565-viewer-unit-{3,6}.log`. 이 대조는 ARM guest·실제 후방 또는 물리 장치 검증이 아니다. WinCE·USB·실폰을 사용하지 않았으며 기본 활성화 및 통합 전 별도 검토·실제 화면 회귀·성능 비교가 필요하다.

```powershell
& 'C:/Users/Admin/AppData/Local/i30-phase5-tools/zig/zig-x86_64-windows-0.15.2/zig.exe' cc -shared -O2 -o build/oasis-research/oasis-rgb565-key.dll tools/oasis_rgb565_key.c
$env:PYTHONPATH='src;tools;tests'
$env:GD13MY_CLOCK_DLL='<기존 native clock DLL>'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest test_oasis_rgb565_key test_oasis_rgb565_viewer test_oasis_calibration_fast test_gd13my_peripherals test_oasis_fast_viewer
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_rgb565_viewer_bench.py --dll build/oasis-research/oasis-rgb565-key.dll --out <새-JSON>
```

## 단독 WinCE 후보 1회: 보정 정체로 비교 불성립

2026-12-17 16:43 KST, `9a1787c`과 [별도 probe](../../../tools/oasis_perf_boot.py)의 `--native-rgb565-validation`을 사용해 기존 viewer를 정상 종료한 뒤 USB 없는 단독 guest를 180초 상한으로 실행했다. 순정 kernel SHA-256 `272b17f4...`, APP 사본 `a975ae59...`, software GL `9bd1cc48...`, RTC·R4 내비 시작 보조·자동 보정을 사용했다. 원본 매체는 읽기 전용이고 가상 카메라 모델은 켰지만 보정에서 멈춰 후진 입력은 제출되지 않았다. 시험 DLL SHA-256 `a1d6d341804191830530527bb5a1f95ee91cc6e0a2744c8cd7340d700846ad5a`.

[원본 probe](terra-fast-viewer/rgb-native-guest-1.probe.json)는 두 보정 입력 `(400,240)`, `(160,96)`을 각각 host 8.841초와 9.078초에 큐에 넣었고, 70개 SPI 샘플 소비 뒤 host 29.787초에 `guest_idle_without_consent`를 기록했다. 180.463초에 종료 코드 2, 프로세스 CPU 29.094초, 최저 가용 RAM 1,912,213,504B. 최종 [화면](terra-fast-viewer/rgb-native-guest-1.png)은 `(160,96)` 십자다. 기존 자연 정체와 의도적 유실 화면 각각과 픽셀이 모두 같지만 공통 원인·guest의 입력 수락 여부는 입증하지 않는다.

[guest 보고 요약](terra-fast-viewer/rgb-native-guest-1-summary.json)은 native DLL 사용 가능 및 native 합성 **0회**, 부팅 캡처 657회·변경 7회·누적 1.213초를 기록한다. 따라서 동의·지도·후방 고정 화면 대조는 0건이고 후보의 혼합 화면 출현·전체 속도·실제 후방 동치를 판정할 수 없다. 3+3 실행은 하지 않았다. 전체 guest JSON·serial·console은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/rgb-native-guest-1.{json,serial.log}`와 `rgb-native-guest-1-console.log`에 보존했다. 이 첫 probe 원본에는 새 옵션 해시 필드가 없으므로 위 DLL 해시는 실행에 사용한 DLL에서 별도 대조했으며, 재현용 probe에는 후속 기록 필드를 추가했다.

```powershell
$env:PYTHONPATH='src;tools;tests'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B tools/oasis_perf_boot.py --repo . --out <새-접두사> --seconds 180 --diagnostic-assist --through-menu --guest-rtc --software-gl-app 'D:/gd13my-h264-neon/build/gd13my-final-recovery/stock-GDdNavi.exe' --native-rgb565-validation (Resolve-Path build/oasis-research/oasis-rgb565-key.dll).Path
```

기존 자연 정체 `main-idlefix-cached-2` 및 의도적 유실 `cal-fault-drop-1`과 이번 원본을 대조하면 세 회 모두 종료 PC `0xa4018790`, LR `0xa40187a4`, CPSR `0x200001d3`, SPI 응답 `0xc000a060`, 소비/명령 70이다. 세 회의 guest tick은 각각 6,587,559 / 7,196,782 / 8,292,707, timer IRQ는 11,979 / 14,810 / 19,833, idle wake는 148 / 385 / 760으로 다르다. 마지막 SPI 값과 소비 횟수는 WinCE가 보정 입력을 수락했다는 증거가 아니며 세 회의 원인이 동일하다는 뜻도 아니다.

시험 후 기존 뷰어를 재기동했다. 먼저 FM1 94.5MHz 전체 화면을 확인했고 기존 F9 CLOCK 패널 입력으로 전환한 뒤 지도와 FM1 94.5MHz가 함께 보이는 통합 홈을 직접 확인했다. 화면 증거: `D:/GD13MY-Dev-Interim/Workspace/terra-perf/restore-rgb-native-clock.png`. 시험 guest는 종료됐고 복원된 뷰어만 유지한다.
