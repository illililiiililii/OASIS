# OASIS 18 · 통합 홈 Bluetooth 조작

2026-12-15 · a93833b · PC 격리 시험용. 실기 설치 HOLD. RC5 원본 유지.

## 순정 명령과 표시

- .061 LibSystem.dll의 0x103188 소스 선택과 0x1024cc 모드 시작을 IAT와 대조했다. 0xa1/0xa2는 모드 9로 lCDPModeStart, 0xad는 모드 0x14로 lUSBModeStart다. 기존 홈의 USB와 Bluetooth 분류를 수정했다. 0xc9는 모드 0x20으로 lSoundSetSoundAuthority에 도달한다. 이 값은 BT 후보 식별에만 쓰며 단독으로 스트리밍이나 재생을 승인하지 않는다.
- /Application/BT/btHAbigP.exe 원본 SHA-256 `a6dbaf2ed67a989ca0d11040b5752fa4824056102f9efb01833df66ef9e56aa4`만 허용한다. 0x11028에서 호출하는 0x70f64가 0xab900에 저장하는 소유 객체를 사용한다. 0x6de7c의 별도 콜백용 포인터는 0xab90c다.
- Terra 4670695의 분기 결과를 순정 0x31644 버튼 생성과 0x31b78 핸들러로 확장했다. 원래 화면과 새 홈 양쪽을 ARM으로 실행하고 0x67124를 거쳐 0x7d7e8 직전의 호출을 대조했다. 아래는 *PKEV 인자다. 표준 AVRCP 패킷 번호로 해석하지 않는다.

|홈 동작|순정 X, Y|순정 버튼|내부 action|selector 0x34의 키|
|---|---|---|---|---|
|이전|25, 409|1|5|4|
|재생|216, 409|3|1|5|
|일시정지|216, 409|3|2|6|
|다음|407, 409|2|4|8|

각 키는 1과 0을 한 번씩 보낸다. 순정 상태 객체 +0x404의 1, 2를 재생과 일시정지로 처리한다. 순정 함수 자체가 값을 기록할 수 있어 폰의 재생 성공이나 가청 출력을 증명하지 않는다. 0xff는 조작을 잠근다.

0x65b50은 속성 1, 2를 0x7c088, 0x7c168로 각각 전달한다. 0x328c8에서 첫 필드를 0x7c0f8로 가져오며 0x797dc는 코드페이지 65001을 사용한다. 실험본은 0x65bb4에서 이 두 값을 곡명과 가수로 해석한다. 한글·새 곡 전환·UTF-16 경계 시험은 합성 입력이다. 두 번째 속성의 의미와 실제 수신 순서는 기기 대조가 필요하다.

## 소유권과 한계

Home.Media.2 매핑으로 NAV → AV → BT에 전달한다. 이전 버전 프로세스와 혼용하지 않는다. AV가 소스·주행·표시 허용을 확인하고 BT는 0x111b8의 기존 HMI 디스패치 직후 처리한다. 새 UART 연결이나 전역 미디어 키를 만들지 않는다. 패널과 전경, 투영, 카메라, 장치 인덱스, 관측 세대, 재생 상태를 확인한다. 관측 1초, 요청 750ms를 초과하면 취소한다. 명령을 보낸 직후 기존 관측은 무효다. HMI가 유휴 상태에서 얼마나 자주 깨어나는지와 급속 재연결, 통화·안내 경합은 미검증이다. 화면 조작을 AA 투영 중에 전달하지 않는다.

순정 프로세스가 재생 상태를 유지하면서 현재 곡 표시를 무효화할 때도 명령의 관측 세대를 바꾼다. BT가 관측을 게시한 뒤 실제 전송 전에 같은 상태를 다시 확인한다. ARM 격리 시험에서 수정 전에는 기존 곡이 무효가 된 뒤에도 대기 중인 멈춤 키가 전송 함수 입구에 도달했다. 수정 후에는 게시 전·후의 무효화를 모두 거부하며, 새 곡이 게시된 뒤 새로 누른 키는 전송 함수 입구에 도달했다. Bluetooth, 통합 홈 및 미디어 관련 49건이 통과했다. 실제 전송·가청 출력은 미확인이다.

## 재현

GD13MY 개발 환경에서 다음을 실행한다.

```powershell
& $env:GD13MY_PYTHON -B -m unittest test_oasis_bt_home test_gd13my_home_arm test_media17 test_gd13my_guest_audio test_gd13my_reflow_pages test_gd13my_map_viewport_probe test_feedback17 test_ingress17
```

73건 통과. test_oasis_bt_home 7건은 세 PE를 별도 Unicorn 주소 공간에 적재하고 메시지 단계마다 매핑 바이트를 전달한다. CE API, 장치 상태와 일부 라이브러리는 대역이다. 실제 동시성이나 실시간 HMI 펌프를 재현하지 않는다. 순정 전송 함수 입구에서 멈춘다. VirtualParrot은 UART 시작만 모델링하므로 실제 폰 AVRCP, A2DP/HFP, AA 동시 음악 출력은 미판정이다.

`tools/media17_lab.py --bluetooth`는 경로가 비어 있는 경우에만 PC 전용 사본을 생성한다. 이 실행의 `Workspace/oasis17/bt-lab.img` SHA-256은 `77c84312e71a692f08500d8a76ea997081e6ce17e779ed4bc7453f08d02661c4`다. 123파일 중 NAV, AV, BT만 변경했다. 전체 파일 해시 대조와 두 FAT 및 할당 검사를 통과했다. OEM 설치본이 아니며 새 게스트 부팅은 하지 않았다. 기존 RC5 뷰어와 배포 패키지는 변경하지 않았다.

## 순정 오디오 권한 조회의 통화 식별 한계

핀된 `LibSound.dll` SHA-256 `fab98f28e1852ecd66930951f746075a663aa028c488fd3947ffc802200c9a79`의 export `lSoundGetSoundAuthority` VA `0x101118`은 literal `0x104060`을 사용해 `0x101600`에서 해당 객체 `+8`의 32비트를 읽고 그대로 반환한다. 이 함수에는 전화 상태 조회, IPC 호출 또는 실패 반환 분기가 없다. 같은 이미지 setter `0x101108→0x1015d8`은 unsigned 값 `0..0x22`를 저장·반환하고 범위 밖은 `0xffffffff`를 반환하며 값을 유지한다. 값 0이 아닌 경우 과거 값을 `+0xc`에 저장한다. [실제 ARM 명령의 격리 실행](sound-authority-offline.json)은 0, 1, 9, `0x20`, `0x22`, `0x23`, `0xffffffff`와 복귀값·값 유지를 대조했다. WinCE API나 통신 대역을 사용하지 않는다.

핀된 `btHAbigP.exe` SHA-256 `a6dbaf2ed67a989ca0d11040b5752fa4824056102f9efb01833df66ef9e56aa4`의 일반 PE import에는 `LibSound.dll`이 없다. 동적 로드나 다른 프로세스의 간접 경로는 배제하지 못한다. 순정 `LibCDP.dll`의 `0x101be0`, `0x101bf4`, `0x101c08`은 getter 결과를 각각 9, 10, 11과 비교한다. 이 비교는 통화 연결·시작·종료의 의미를 증명하지 않는다. 내부 객체는 writable `.data`에 있으나 CE 프로세스 간 동일성·설정 주체·전화 상태 전달은 미확인이다. 현재 근거로 안전한 통화 구분에 사용하지 않으며 기본 Bluetooth 경로는 변경하지 않았다.

재현: `python -B tools/oasis_sound_authority_probe.py <핀된-LibSound.dll> --out <새-JSON>` (`PYTHONPATH=src;tools;tests`). 실제 HFP·WaveIn/WaveOut·장치 권한 검증이 아니다.
