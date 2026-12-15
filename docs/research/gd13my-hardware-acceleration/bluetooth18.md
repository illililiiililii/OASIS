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

## 재현

GD13MY 개발 환경에서 다음을 실행한다.

```powershell
& $env:GD13MY_PYTHON -B -m unittest test_oasis_bt_home test_gd13my_home_arm test_media17 test_gd13my_guest_audio test_gd13my_reflow_pages test_gd13my_map_viewport_probe test_feedback17 test_ingress17
```

73건 통과. test_oasis_bt_home 7건은 세 PE를 별도 Unicorn 주소 공간에 적재하고 메시지 단계마다 매핑 바이트를 전달한다. CE API, 장치 상태와 일부 라이브러리는 대역이다. 실제 동시성이나 실시간 HMI 펌프를 재현하지 않는다. 순정 전송 함수 입구에서 멈춘다. VirtualParrot은 UART 시작만 모델링하므로 실제 폰 AVRCP, A2DP/HFP, AA 동시 음악 출력은 미판정이다.

`tools/media17_lab.py --bluetooth`는 경로가 비어 있는 경우에만 PC 전용 사본을 생성한다. 이 실행의 `Workspace/oasis17/bt-lab.img` SHA-256은 `77c84312e71a692f08500d8a76ea997081e6ce17e779ed4bc7453f08d02661c4`다. 123파일 중 NAV, AV, BT만 변경했다. 전체 파일 해시 대조와 두 FAT 및 할당 검사를 통과했다. OEM 설치본이 아니며 새 게스트 부팅은 하지 않았다. 기존 RC5 뷰어와 배포 패키지는 변경하지 않았다.
