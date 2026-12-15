# OASIS · 가상 터치 중복 독립 검증

기준 `b1e1700` 이후 Astra 실폰17의 “단일 PC 클릭에서 5회 중 2회 AAP DOWN/UP 두 쌍, UP 간격 guest 24~32ms, 60/400ms 모두” 전달을 **미검증 입력 사실**로 사용한다. 원본 USB/폰 캡처는 분석하지 않았으며 실제 화면, 실폰, WinCE 또는 터치 드라이버는 이번 시험에 참여하지 않았다. 개발 브랜치·UI는 변경하지 않았다.

## 장치 모델 계측

[controller.json](RAW_LOGS/controller.json)과 `tools/oasis_touch_gpio_probe.py`는 해시 고정 `gd13my_mmio.py`의 실제 `TouchController` 및 `OmapGpio`만 호출한다. GPIO118 falling-edge interrupt 활성화, 동일 좌표 DOWN을 제출하고 각 번의 IRQ를 확인·ack 후 SPI `0x80000000`으로 읽는 절차를 반복한다.

- DOWN 한 번 + UP 한 번은 각각 한 IRQ, 2회 SPI 결과.
- **동일 DOWN 여섯 번 + UP**은 DOWN 표본이 모두 같아도 각각 low→high, falling IRQ 6회와 UP IRQ 1회를 만든다. `view_gd13my.py:1554–1558`의 stock 경로에서는 호스트 ACTION_DOWN에 6개 표본을 큐에 넣고, `:614–620`은 660 guest tick 약 20ms마다 입력이 없으면 `held_contact`도 재전송한다. 따라서 장치 IRQ 수는 호스트 클릭 수가 아니다. 이는 의도된 표본 전달일 수도 있으며, 그것만으로 WinCE가 2개의 접촉 쌍을 만들었다고 증명하지 않는다.
- `TouchController.submit`은 pending 존재 검사를 하지 않으므로 SPI가 소비하기 전에 DOWN과 UP을 직접 연속 제출하면 DOWN이 사라지고 UP만 반환된다. 일반 폴링 경로 `:614`는 pending=None일 때만 호출하지만 `run_window`의 guest idle 루프 `:722–729`는 같은 검사를 하지 않는다. **idle이 아직 소비되지 않은 sample을 남긴 채 다시 진입해 다음 sample을 제출하는지 실제 게스트에서 미관측**이다. 이 반례는 잠재적 유실이며 이번 이중 DOWN/UP의 원인으로 입증되지 않았다.

GPIO는 sample transfer 뒤 high가 되지만 접촉 자체가 해제됐다는 뜻은 아니다. CE 터치 드라이버가 GPIO만 보고 release로 판단하는지, SPI response의 down bit 및 중간 timeout/debounce와 결합하는지 ARM 드라이버 또는 기존 trace로 확인해야 한다.

## CE 큐와 라우팅

[arm-queue.json](RAW_LOGS/arm-queue.json)과 `tools/oasis_touch_queue_arm.py`는 `b1e1700`의 `queue_touch` **본문을 그대로** 추출하여 독립 C++ shim과 Cortex-A8 ARM 코드로 컴파일하고 Unicorn에서 실행했다. 입력은 합성 CE 메시지다.

| CE 메시지 순서 | 큐에서 나온 action |
|---|---|
| DOWN, DOWN, UP, UP | DOWN, UP |
| DOWN, UP, DOWN, UP | DOWN, UP, DOWN, UP |
| DOWN, UP | DOWN, UP |

같은 DOWN이 연속 전달될 때 `touch_pressed`가 중복을 거부한다. 그러나 두 경로에서 완결된 쌍이 직렬로 들어오거나 중간에 UP이 끼면 두 쌍이 전달된다. 이 결과는 어느 경로가 그러한 메시지를 실제로 생성했는지 증명하지 않는다. source별 ID는 큐에 보존되지 않는다.

`gd13my_aa_menu.S`의 popup 대상은 `DispatchMessage`를 한 번 호출하고 map 대상은 `I30RouteProjectionTouch`로 보낸 후 성공 시 순정 처리를 소비한다. `ce_aa_native_display.cpp:935–962`는 map/자식 좌표 변환 및 hit 검사를 거쳐 `handle_touch`를 부른다. 두 경로가 한 물리 터치에 대해 실제로 둘 다 완결된 메시지를 받는지 확인 전에는 중복 라우팅을 원인으로 단정할 수 없다.

`WM_CANCELMODE`, 비영 capture 변경, 비가시·비안전 상태, 큐 overflow 및 enable/disable은 `reset_touch`로 큐와 눌림 상태를 초기화한다. `ce_aa_projection.c:poll_touch`는 `I30_TOUCH_RESET` 수신 중 wire pointer가 눌려 있다면 UP을 보낸다. 이후 아직 눌린 입력이 다시 DOWN으로 해석될 경우 한 접촉이 두 쌍처럼 보일 가능성은 있다. **실제 실폰17에 reset/capture/후속 DOWN이 발생했는지는 미측정**이다.

## 다음 계측과 권고

- 단일 클릭에 host monotonic 식별자·press/release 및 sample 순번을 부여한다. `submit_input`, SPI 소비 시각·down bit·GPIO IRQ 상태, stock WinCE의 WM_DOWN/UP/MOVE와 HWND/경로, queue push/reset·read, `send_touch` 결과를 **같은 guest tick**으로 기록한다. 좌표는 저장하지 않아도 된다. guest tick과 host 경과 시간은 따로 보고한다.
- 6개 샘플에 한해 WinCE 접촉 신호·UP이 실제로 발생하는지, held repeat, pending overwrite, popup/map route와 capture/reset을 각각 분리한다. 60/400ms의 동일 조건 3회 이상과 2개의 독립 클릭이 24~32ms 안에 발생하는 대조군을 함께 확인한다. 가짜 UP이나 타이밍을 조작해 성공을 만들지 않는다.
- idle 경로에서 pending overwrite가 관측되면 이전 표본을 SPI가 소비할 때까지 새로운 입력을 보존하는 수정은 Astra가 별도 검토한다. 빠른 press/release, 이동, 큐 종료·포커스 해제, 순정 터치 보정 및 후방 우선권 회귀를 검증해야 한다. 한 칸을 무조건 버리거나 간격만으로 DOWN/UP을 제거하면 정상 연속 탭이나 release를 잃을 수 있다.
- 반복 IRQ를 변경하기 전 순정 touch driver의 계약을 확인한다. 위 CE 큐 단편 결과만으로 중복 제거 정책이나 실기 수정 근거를 만들지 않는다.

## 재현

```powershell
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
$repo='D:/GD13MY-Dev-Interim/Repo'
& $py -B tools/oasis_touch_gpio_probe.py --repo $repo
& $py -B tools/oasis_touch_queue_arm.py --repo $repo --cc C:/Users/Admin/AppData/Local/i30-phase5-tools/arm-gnu-14.2/bin/arm-none-eabi-g++.exe
```

두 시험은 파일 읽기·임시 ARM 빌드·Unicorn 사설 메모리만 사용한다. 입력 소스는 커밋/해시로 검사하며 원본 앱이나 게스트에는 쓰지 않는다. 실기 설치 HOLD, 원본/RC5 보존, 보호영역 쓰기·불량 USB·강제 NEON 금지 및 OEM/TLS 검증 유지.
