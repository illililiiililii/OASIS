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
