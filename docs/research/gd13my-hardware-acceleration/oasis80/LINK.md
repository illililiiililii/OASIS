# .061 순정 통신 후보 · 정적 확인

`python -B tools/oasis78_usb.py D:/i30_2013/GD13MY --usb-tree`로 순정 kernel과 default.hv 해시를 고정한 채 Drivers/USB의 모든 키를 추가로 순회했다. 기본 8개 경로 결과는 9631264와 같다. [27개 키의 선택 속성](usb-tree.json)은 실행 중 실제 드라이버의 목록이 아니다.

|경로|확인한 구조|현장 판단|
|---|---|---|
|서비스 단자|BuiltIn/PDCI는 ISP1582Function.dll, UFN, EndpointCount 7이다. 이미지 내부 UfnPdd_Init과 scratch 검사 관련 진단 문자열, DefaultClientDriver 참조 후보가 있다. Serial_Class가 기본이고 USBSER_Class와 RNDIS는 별도다.|독립 장치 단자와 실제 열거가 우선이다. PC 직렬 연결만으로 CE에 상태 질의 서버가 생기지 않는다.|
|USB 이더넷|MUSB 호스트의 LoadClients는 이 하이브에서 USBHID.DLL 및 USBMSC.DLL 두 등록이다. rndisfn.dll은 FunctionDrivers 아래에 있다.|일반 USB LAN 어댑터에 맞는 호스트 드라이버 등록을 확인하지 못했다. 순정에서 소켓 수신기나 네트워크 전환을 실행하지 않는다.|
|FTDI|별도 UART 접점과 전기 규격, 송신 주체, 로그 규약이 필요하다.|외부에서 접근 가능한 UART는 미확인이다. 분해 없는 수집 후보로 확정하지 않는다.|
|AOA 중계|AA 세션의 USB 호스트는 본체다. 현재 AA 수신기와 별도 전화 앱·PC 회선·로그 공급자 사이의 계약이 없다.|기존 AA 통신을 동시에 점유하지 않는다. Gate 0은 독립 로그 회수 방식을 유지한다.|

순정 커널의 일반 파일을 메모리에서만 풀어 PE import와 UTF-16LE 문자열을 대조했다. USB_TEST.exe (35,328 B, SHA-256 5ff151d53e3ba04e65a4e34a9b88dc67f30e413647cb36391170c65bcdb0b150)는 HCD1과 OTG1, 전원·세션·호스트 suspend/resume·시험 모드를 언급한다. musb_sessreq.exe (5,120 B, 20254994af3ee7e64d833e6f0a5632742cb6f224ca7a57c90d3c553d0b9ce77b)는 OTG1을 언급한다. 두 파일 모두 COREDLL 168 CreateFileW와 179 DeviceIoControl을 가져온다. 시작 시 실행 분기는 미확인이라 둘 다 읽기 전용 후보에서 제외했다. 실행·레지스트리 변경·포트 개방은 하지 않았다.

현재 무분해 실시간 진단은 PC에서 기존 장치 열거와 상태 변화를 수동 관찰하는 범위다. 내장 앱의 실시간 화면이나 DSP 상태는 볼 수 없다. [현장 순서](FIELD.md)와 기존 진단 파일 비교를 사용한다.
