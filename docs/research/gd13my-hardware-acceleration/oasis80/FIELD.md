# 순정 상태에서 확보할 정보

[기존 77 키트와 78 현장 순서](../oasis78/START.md)를 유지한다. `Workspace/astra77/Field77`의 Gate0 3개와 SW 4개를 사전 검사했고 재작성하지 않았다. 실제 연결과 매체 작성은 별도 확인 후, 설치·물리 DSP·차량 원격 실행은 계속 HOLD다. PC 시험 이미지와 설치·복구 매체를 진단 USB에 섞지 않는다.

1. 정차·주차 브레이크·안정 전원에서 현재 순정 버전과 독립 Explorer 진입·정상 복귀부터 확인한다. 차를 움직이지 않고 관측 가능한 경우에 한해 동승자가 시동 초기와 지도 준비 후의 후방 요청, 최초 유효 화면, 안내 표시, 해제와 복귀를 같은 영상에 기록한다. 지연·화면 잔류·경고·입력 이상 시 중단한다. 시험 프로그램 실행 중에는 후진 조작을 하지 않는다.
2. 승인된 진단 매체만 단독 사용한다. Explorer의 `\DiskB\OASIS43\gate0_probe.exe`가 실제 경로와 일치하는 경우 1회 실행한다. 업데이트 안내가 보이면 진행하지 않는다. 이미 기록 중인 장치는 분리하지 않는다. 종료 후 USB 로그를 두 번 독립 복사하여 77 review로 비교한다.
3. RAM 총량·가용량, RAMFS, 저장소별 여유, APP 119개와 추가 파일, install.a, USB 드라이버 및 장치 상태를 비교한다. CPU.revision은 CE의 GetSystemInfo 값이다. 레지스트리 Identifier·HardwareVersion·ClockSpeed·~MHz의 출처와 단위를 남긴다. 명시적 실리콘 ID·리비전 및 동작 주파수 증거가 없으면 미상이다. DSP 클럭을 ARM 클럭이나 카탈로그 최대치로 대체하지 않는다. 미확인 IOCTL·물리 주소 접근 금지.
4. 첫 결과 검토 후 별도 SW 매체와 승인으로 sw_decode_bench.exe를 실행한다. review-sw에서 두 복호기의 출력 CRC·메모리·종료, 순수 복호와 RGB/UYVY 포함 시간을 분리한다. 로그만으로 LCD 표시·후방 동시 동작을 승인하지 않는다.
5. 복구 진입과 전원 조건, 기존 파일·영역 보존, 실제 저장 여유, P0가 미확인인 동안 설치는 HOLD다. [DSP](DSP.md)의 #196 해제 되읽기, #170 절전 경계, 실제 TLB·캐시 인계·버퍼 보존은 Gate 0이 시험하지 않는다.

## PC 연결

`tools/oasis80_link.ps1`은 현 PC의 장치 개수만 읽는다. 재열거·시리얼 Open·페어링·파일 전송을 하지 않는다. 기존 순정 045E:00CE/0079/0301 후보, ActiveSync 서비스, FTDI 루트/VCP, 삼성 및 AOA bulk, 이동식 볼륨 모두 0개였다. 프로필 존재나 VID만으로 장치 신원을 판정하지 않는다.

* 순정 서비스 경로는 [78의 default.hv](../oasis78/START.md)에서 ISP1582 UFN의 기본 Serial_Class와 별도 MUSB 호스트가 구분된다. 실제 장치용 단자·배선·역할 확인 전 A–A 직결 금지.
* FTDI는 별도 UART와 PC 쪽 VCP가 갖춰져야 한다. 단자·핀·전기 규격·통신 규약이 미확인인 상태로 연결하거나 송신하지 않는다. [FTDI 케이블 자료](https://ftdichip.com/Support/Documents/DataSheets/Cables/DS_TTL-232RG_CABLES.pdf)
* AOA에서 헤드유닛이 호스트이며 폰은 액세서리 데이터를 앱에 전달한다. 현재 PC로 넘기는 별도 통신로와 승인된 양쪽 앱이 없으므로 일반 AOA 연결만으로 PC에서 CE 로그를 받을 수 없다. AA 인터페이스를 가로채거나 중복 점유하지 않는다. [Android USB accessory](https://developer.android.com/develop/connectivity/usb/accessory)
