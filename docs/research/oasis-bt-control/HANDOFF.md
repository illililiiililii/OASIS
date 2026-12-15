# OASIS · 순정 Bluetooth 명령 경로 독립 분석

RC5 APP에서 추출한 `btHAbigP.exe` SHA-256 `a6dbaf2ed67a989ca0d11040b5752fa4824056102f9efb01833df66ef9e56aa4`. WinCE, 장치, 연결된 Bluetooth·휴대폰, USB와 Astra 작업 트리는 변경하거나 실행하지 않았다. 결론: **재생·이전·다음의 안전한 발행 규약은 아직 확정하지 못했다.** 아래 내부 C9 바이트를 추정해 홈에서 보내면 안 된다.

## 순정 프로그램의 전송 경계

해시 고정 ARM PE `btHAbigP`의 `0x61358`, `0x61444`, `0x61490`을 실행하고 초기화·문자열 길이만 사설 대역으로 제공했다. 각 경로는 각각 `c9 01 41`, `c9 01 a0`, `c9 01 a1` 세 바이트를 구성하여 `0x738e0`까지 도달했다. 0x738e0은 객체 내부 경로가 존재할 때 0x87fa8을 호출한다. `0x5a400`은 문자열 길이 계산용 COREDLL ordinal 1068 (`strlen`)이며 자체 송신 함수가 아니다. [ARM 실행 결과](RAW_LOGS/dispatch.json). **이 세 값이 재생, 이전, 다음이라는 근거는 없다.** 해당 함수 진입 전의 조건, 연결 상태·상대·press/release·전송 결과를 아직 확인하지 않았다. 대역으로 만든 통과 결과는 실제 통신 결과가 아니다.

`0x61358` 호출자 `0x63bb0`은 앞선 상태 분기에서 호출되며 같은 범위에 별도 항목 `0x31`, `0x9f` 처리도 있다. `0x61444` 호출자 `0x646f8` 및 `0x61490` 호출자 `0x643d4`는 모두 `0x751a0` 결과를 검사한 뒤 실행한다. 이 guard의 역할을 확인하기 전에는 값을 AVRCP 조작으로 명명하지 않는다.

## 수신 디스패치와 경로 구분

순정 ARM `0x87048`에서 수신 버퍼 첫 바이트가 C9면 세 번째 바이트를 opcode로 확인한다. 일반 opcode는 객체 callback +0x28, `5e`는 +0x2c, `fc/fd/fe`는 +0x34로 나뉜다. callback이 없으면 호출하지 않는다. 격리 시험은 C9의 `41/a0/a1/5e/fc/fd/fe`, 대조군 `e0/d0/d4/99`의 11개 클래스·opcode를 사설 콜백에 보내 분기를 검증했다. 이 값들은 단지 **수신 분기 시험 입력**이다. 송신 경로에서 구성한 바이트와 방향·의미가 같다고 가정하지 않는다.

순정 `btHAbigP`의 `0x33a10–1c`는 `FindWindowW(L"PComH",NULL)`을 호출한다. `GDDPComH.exe`에도 같은 문자열이 있다. 반환 창의 역할과 홈 제어 메시지의 수신 위치는 아직 확인하지 못했으며, 창 이름 일치만으로 외부 사용자 제어 메시지를 보내서는 안 된다. 별도 `HMI.dll`의 `hmiPostMessage`는 COREDLL `PostMessageW` thunk(ordinal 865)다. HMI의 실행 스레드, 창 소유권 및 메시지 식별자의 실제 의미는 별도이다.

## 안전 조건과 후속 검증

- Astra가 순정 `LibSystem`에서 `0xad`를 USB 측 경로, `0xc9`를 Bluetooth 후보로 추적했다. 기존 home 분류의 `0xad=BT`를 근거로 새 제어를 추가하면 안 된다. 해당 수정·홈 구현은 Astra 소관이다.
- 사용 가능한 AVRCP 제어를 확정하려면 순정 Bluetooth 화면의 정상 사용자 재생·정지·이전·다음 조작 각각에 대해 실제 입력 메시지 → 해당 `btHAbigP` 함수 → 내부 C9 전송 → 모듈 응답을 같은 세션에서 대조해야 한다. 연결 끊김, HFP 통화, 비활성 AVRCP, 상대 장치 변경, 버튼 release 누락 및 지연된 이전 세션 응답을 별도 확인한다. 화면 표시나 전송 성공만으로 스마트폰이 명령을 수행했다고 판정하지 않는다.
- 상대의 재생 상태를 확인하지 못할 때 play/pause를 toggle로 추정하지 않는다. 지정 프로세스와 연결·프로필·사용자 승인 상태를 확인하고 장치가 사라지면 명령을 취소해야 한다. 통화·후방·안내 소유권과 순정 UI 동작을 유지한다. 실제 본체에서는 승인된 검증 전 실행 금지.

## 재현

```powershell
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
& $py -B tools/oasis_bt_dispatch_arm.py --exe D:/GD13MY-Dev-Interim/Temp/oasis-bt/btHAbigP.exe
```

원본 EXE는 `Workspace/rc5/archive`의 `APP.hdr`·`APP.spd.000`에서 `build_gd13my_diska.app_files`로 추출해 임시 경로에 두었다. 스크립트는 해시 확인 후 Unicorn 사설 RAM에서만 실행하며 통신 콜백을 대체한다. 펌웨어를 저장소에 포함하지 않는다. 실기 설치 HOLD, 순정 및 RC5 보존, OEM/TLS 검증 유지, 보호영역 쓰기·불량 USB·강제 NEON 금지.

## 곡 이동 입력과 내부 PKEV 대조

`0x31b78`은 `0x73e24`의 결과가 0이면 조작 호출을 생략한다. 결과가 0이 아닌 경우 입력 `r1=1`은 `0x67124`의 `r2=5`, 입력 2는 `r2=4`로 이어진다. 별도 `0x743e0`은 입력 데이터 `[r2+3]=0`을 action 5로, 1을 action 4로 변환한다. 입력 2는 그 호출을 거치지 않는다. 각 분기와 guard 대조는 [inputs.json](RAW_LOGS/inputs.json)의 합성 상태 ARM 격리 실행으로 확인했다. guard 반환값은 시험에서 직접 제공했으므로 그 실체와 운영 조건은 확인되지 않았다.

`0x67238`의 실제 ARM switch에서 action 4는 `0x674d8`을 거쳐 `0x7d7e8`에 selector `0x34`, 개수 2, 값 `(8,1)`과 `(8,0)`을 차례로 보낸다. action 5는 `0x67578`에서 `(4,1)`, `(4,0)`을 보낸다. 숫자 1과 0의 순서를 press/release 후보로 기록하되 외부 Bluetooth 전송 성공은 확인하지 못했다. [keys.json](RAW_LOGS/keys.json)에서 호출을 차단해 관찰했다.

**action 4와 5 중 어느 쪽이 이전 또는 다음 곡인지는 미확정이다.** UI 입력 번호와 PKEV 숫자만으로 방향을 결정할 수 없고, 표준 AVRCP opcode라고 가정할 근거도 없다. 순정 화면의 실제 버튼과 입력 번호를 연결하거나 PKEV 수신 측에서 표준 AVRCP 전송값을 추적해야 한다. 본 시험은 장치·게스트를 사용하지 않았다.

```powershell
& $py -B tools/oasis_bt_input_arm.py --exe D:/GD13MY-Dev-Interim/Temp/oasis-bt/btHAbigP.exe
& $py -B tools/oasis_bt_key_arm.py --exe D:/GD13MY-Dev-Interim/Temp/oasis-bt/btHAbigP.exe
```
