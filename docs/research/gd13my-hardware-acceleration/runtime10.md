# FF10 정수 FFmpeg 및 CE Android Auto 시험본

2026-12-14, 43a0f44 기준. [이전 CE 시험](runtime9.md)의 4프레임 확인용 EXE는 사용하지 않는다. 개인 시험 이미지의 기존 AA 실행기를 유지하고 실제 `i30usb.dll`이 스칼라 PE를 열도록 했다. 연구용 에뮬레이터 전용이며 OEM 설치, RC6, 실기 승인 대상에서 제외한다.

## 처리 경로

- `tools/build_ff10.py`는 매번 새 임시 소스에만 `tests/ff10_ce.inc`를 삽입한다. `D` 선택에서만 `i30_video_push → software_fallback → ff10_decode`로 들어간다. USB 수신 묶음, TLS 인증 및 기존 AAP 흐름 제어를 유지했다. 별도 영상 작업 스레드를 끄고 하나의 동기 소유자만 허용한다. USB 쪽의 NEON BGRA 및 DSP 선택을 막고 NAVI의 NEON 패커도 끈다. 일반 빌드의 모드 선택과 설정 화면은 그대로 두었다.
- FF10은 고정 주소 호출표를 읽지 않는다. `InterlockedCompareExchange`로 같은 드라이버 안의 재진입을 막고, 절대 경로 `\DiskA\Application\NAVI\i30sf9.dll`에서 LoadLibraryW, GetProcAddressW로 open/step/pack/close를 가져온다. 종료 때 decoder_close, FreeLibrary, 입력 메모리 반환을 수행한다. 잔류 힙 또는 해제 오류 시 이 드라이버 인스턴스의 다음 FFmpeg 진입을 차단한다. `abi.json`의 VID1·NEON 필드는 범용 빌더에서 생성된 링크 가능 기능 목록이므로 실제 실행 판정에는 사용하지 않는다.
- 최초 Annex B SPS/PPS만 먼저 오면 합계 16 KiB까지 다음 AU와 합쳐 전달한다. 입력은 512 KiB 한도에 64 B 제로 패딩을 둔다. 출력은 800×480 I420에 한정한다. `planar`는 stride를 검증해 WM_COPYDATA 패킷에 직접 평면을 복사하고 `packed`는 FFmpeg 측 정수 변환으로 패킷에 UYVY를 쓴다. DD에 넣은 최종 표면은 두 경우 모두 UYVY다. 원본 프레임의 포인터는 프로세스 경계를 넘지 않는다. DD가 없으면 기존 표시권 검사를 거쳐 GDI로 보낸다.
- DLL을 열 수 없거나 선점 상태이거나 첫 디코딩에서 오류가 나면 원래 데이터를 h264bsd로 보낸다. 첫 출력 이후 참조 상태를 잃으면 `lost reference`를 남기고 현재 투영 세션에 실패를 반환한다. 의존 프레임만 새 디코더에 보내거나 성공 ACK를 앞당기지 않는다. B 프레임과 일반적인 지연 출력에 대한 지원은 검증하지 않았다.
- configure의 다중 스레드 환경 경고, newlib ABI·시스템 호출 제한, LGPL 관련 배포 검토는 [runtime9](runtime9.md)와 동일하다. 단일 소유권은 이 시험의 제한이다. WinCE 호스트 프로세스 전체에서의 안전성까지 보증할 수 없다. 별도 라이브러리의 직접 호출이나 파일 교체를 방지하는 기기 보안 장치도 아니다.

## 오프라인 ARM 시험

`tests/verify_ff10.py`가 실제 ARM PE 드라이버와 코덱을 실행한다. CE 로더 API, 단말과 디스플레이 장치에 대역을 썼다. 두 CPU의 CP10/11과 FPEXC를 끄고 USB 드라이버가 기능을 질의하면 실패 처리했다. DD는 WM_COPYDATA 패킷과 ARM provider 함수 사이의 순정 윈도우 호출을 대역으로 처리했다. packed의 행 복사는 NAVI 코드에서 실행한다. 전체 NAVI UI, 실제 USB와 LCD, CE 로더, 실폰 결과는 이 표에 포함되지 않는다.

`Workspace/accel10-ce/final10.log`의 12건 모두 통과했다. 입력은 [runtime9](runtime9.md)의 동일한 800×480 Baseline 12 AU다. 임시 시험 인증서 기반 TLS, 입력 바인딩, 터치 이벤트 순서, ACK, 프레임별 SHA-256, 소유권 해제, 종료 및 잔류 할당을 검증했다.

| 경우 | ACK / 출력 | 관측 |
|---|---:|---|
| planar | 12 / 12 | I420 패킷과 UYVY 출력 일치, 최대 할당 5,461,932 B |
| ff | 12 / 12 | UYVY 패킷과 출력 일치, 최대 할당 5,653,932 B |
| no-arena, missing, symbol, busy | 각 12 / 12 | 4 MiB 할당 거부, DLL 부재, close 누락, 소유자 경합 시 h264bsd, 최대 2,228,218 B |
| revoke-planar, revoke | 각 12 / 11 | 여섯째 프레임 Lock 도중 표시권 회수, 이전 표면 불변과 이후 표면 일치 |
| split | 14 / 12 | SPS 27 B 및 PPS 8 B 분할 전송, 별도 영상으로 계산하지 않음 |
| gdi-control, no-provider | 각 12 / 12 | DD 부재 시 h264bsd 및 FFmpeg의 GDI 입력 전체 해시 일치 |
| bad-first | 12 / 12 | 첫 step 오류 주입, h264bsd로 12장 일치, 양쪽 힙이 겹치는 최대 6,945,922 B |

GDI 공통 SHA-256은 `e56fa28f83f7bf6f4d125021da396a8f4d8ed216ad85ce8d2344f3056371bf6d`이다. 마지막 실행의 ACK 구간 합은 planar 2,251 ms, packed 2,530 ms였다. 앞선 실행은 각각 2,559 ms와 3,762 ms였다. 호스트 부하와 계측 비용이 섞인 관측이며 실기 처리율을 추정하지 않는다. 초기 검증기의 busy 주입은 하네스의 기존 owner 변수와 이름이 겹쳐 잘못된 메모리를 확인했다. DLL 영역의 원자 연산과 FF10 소유자 변수만 추적하도록 고친 뒤 전체 재실행했다.

## 개인 시험 사본

`tools/stage_ff10.py`는 `Workspace/rc5/phone.img`의 기존 127개 파일을 기준으로 사용한다. 원본 해시 `b3bc43c7ad8b43e0905d9385baa7f10a614cb8026712f1a429310b44238089da`를 확인했다. 원래의 시험용 신뢰 자료는 기존 4개 파일 그대로 유지한다. TLS 키나 이미지를 저장소에 포함하지 않는다. 각 사본에서 USB, NAVI, DD DLL 세 개를 교체하고 스칼라 DLL만 추가했다. `ce9_stage_probe.inventory`로 FAT 양쪽 일치, 할당 검사 및 예상 128개 전체 파일 해시를 확인했다. 시험 이미지의 디렉터리 시각은 생성마다 달라질 수 있다.

| 항목 | SHA-256 |
|---|---|
| planar i30usb.dll | 14f768a93cc15c43ca918bd58c9d3042a64903703d9a665cb275062ee5892e5e |
| packed i30usb.dll | 16e02085fd6bc57eb4c2a665ad6328ede1a360e4fa2341b12bdf34791905ba5a |
| i30nav.dll | aacc4f128408713ef0d91a2388bb0a92a53ed8074bbebb3a0e083fe094ef62ac |
| i30ddraw.dll | 321c530d53635c46fd2e9d4518835e45615aae0e417f361810eaaec366cd8513 |
| i30sf9.dll | 7195abcaf2ba82e7b1680b2d8632a4a02cdf8b1d67ad112231633bc3ae2fade0 |
| planar/phone.img | 7ce9780df69af6a7e84fde1aba4f9f48b64b304736be32487b4e92d2af95e9b1 |
| packed/phone.img | 5b5e4bc49fdde80695b10053cc7544911fc563d3a565b7d83f5b1481f068eb53 |

두 사본의 실행 스크립트를 PowerShell 파서로 확인했다. 별도의 폐기용 저널 각각에서 기존 DiskA3의 10,511개 섹터를 재현하고 D 설정, 진단 마커 존재와 USB 오디오 마커 부재를 다시 읽었다. Bluetooth 우선 설정이며 음악·마이크 서비스 협상을 유지한다. 순정 A2DP/HFP 음향은 미확인이다.

## 재현 순서

기존 결과를 덮어쓰지 않는다. 빌드·사본 생성은 새 전용 작업 폴더에서만 수행한다. 기존 개인 사본을 다시 시험할 때는 해시 확인 후 검증기나 단일 뷰어만 사용한다.

```powershell
. ../Ops/Enter-GD13MY.ps1
$env:PYTHONPATH="$pwd/tools;$pwd/src"
$py=$env:GD13MY_PYTHON
& $py tools/build_ff10.py planar
& $py tools/build_ff10.py packed
& $py tests/verify_ff10.py
& $py tools/stage_ff10.py planar
& $py tools/stage_ff10.py packed
```

아래 명령은 개인 시험폰이 기존 1-1 포트에 연결되고 이전 뷰어가 정상 종료된 경우에만 사용한다. `-Version 26`은 기존 런처의 진단 분기 선택값이다. 실제 APP은 위에서 고정한 RC5 개인 사본에서 파생된다. `packed`를 시험하려면 이전 뷰어를 닫은 후 디렉터리만 바꾼다.

```powershell
& 'D:/GD13MY-Dev-Interim/Workspace/accel10-ce/planar/launch.ps1' -Version 26 -UsbPort '1-1' -FieldDiagnostics
```

통합 홈의 AA 메뉴로 진입한다. `FF10: opened scalar`, `first 800x480`, `DD accepted I420` 또는 `DD accepted UYVY`, `closed`를 구분한다. `GDI fallback`, `open fallback`, `first fallback` 및 `quarantined`도 함께 본다. DD 성공은 새 LCD 표시와 다르므로 실제 영상 변화, 터치와 후진 복귀는 별도 검증한다. 종료된 저널의 진단 로그는 같은 하위 폴더의 `rc-settings.py`에서 `--read-log`로 추출한다. 본체·물리 설치 USB에는 사용하지 않는다.

## 첫 실폰 관측 · 18시대

개인 인증 사본과 기존 TLS 검증, 실제 삼성폰 및 PC WinCE를 사용했다. 최초 연결은 AOA 전환 직후 장치가 사라져 수동으로 분리·재연결했다. 이후 순정 Bluetooth 경로 선택, TLS 인증, 영상 및 PCM 재생·마이크 채널 열림, FF10 opened scalar → buffered params → first 800x480 → DirectDraw UYVY output presented → DD accepted I420 순서와 AA 지도 및 음악 카드가 나타나는 LCD를 확인했다. 물리 LCD, 하드웨어 오버레이 및 DSP는 검증하지 않았다. 코덱 종료 표식은 없다.

음악은 버즈에서 들리지 않았다는 사용자 관측이다. AA 카드의 재생 버튼을 누른 뒤 폰의 MediaFocusControl에서 18:07:05.661 USAGE_MEDIA 요청, 18:07:10.700 Android Auto의 USAGE_UNKNOWN 요청과 포커스 손실 전파가 보였다. 미디어 세션은 PLAYING을 거쳐 PAUSED, 위치 10505→15671ms였다. 5.039초 간격이라는 사실만으로 AA 포커스 거부 메시지가 원인이라고 확정할 수 없다. ce_aa_projection.c의 audio_focus는 BT 우선 모드에서 WaveOut을 얻지 않고 응답 3을 보낸다. 세션 종료 후 폰 USB를 분리하니 사용자가 버즈 정상 재생을 확인했다. 이는 실차 A2DP/HFP 검증이 아니다.

첫 영상 채널을 포함하는 AAP USB IN 31개 집계 창을 같은 방법으로 뽑아 비교했다. RC5 보관 로그 212.901초/76개/623913바이트, FF10 177.024초/61개/606213바이트. 모두 invalid_headers 0. 초당 보호 메시지는 각각 약 0.357 및 0.345였다. 입력 콘텐츠가 다르고 한 메시지와 한 프레임 대응이 보장되지 않아 이 값은 FPS도 속도 향상 증거도 아니다. FF10 별도 126.674초 표본에서 서로 다른 화면 PNG 해시 52개, 뷰어 프로세스 CPU 128.969초, 작업 집합 377532416–549519360바이트, 핸들 346–354개, 스레드 19–22개. WinCE 게스트의 동일 26918개 여유 페이지 표본은 105.15MiB다. 장시간 누수 판정 불가.

첫 세션은 약 3분 후 USB 핸들을 반환한 채 CE 진행이 멈췄다. 최종 게스트 보고서와 DiskA3 필드 로그가 없었고 뷰어에 권한 오류 및 이미지 경로가 나타났다는 사용자 관측이 있다. 외부 해시 판독과 동시 PNG 기록 충돌은 가설이다. 기존 코드의 PermissionError 전파를 tests/test_av10_live_png.py에서 재현했다. 8346a97 이후 선택적 실시간 PNG만 경고·누락 횟수를 기록하며 다음 화면에서 재시도한다. 마지막 단독 캡처 및 저장 공간 오류는 계속 실패한다. 기존 첫 세션 실패를 정상 종료로 집계하지 않는다.

## 음악 수신 서비스만 제외한 실폰 대조

동일한 planar 실험에서 tools/build_ff10.py mic와 tools/stage_ff10.py mic로 Bluetooth 우선일 때만 PCM 재생 서비스를 빼고 마이크 서비스 질의, USB 오디오 선택, 포커스 응답 및 인증을 그대로 뒀다. tests/verify_ff10_mic.py는 마이크 사용 가능/불가 각각 채널 [3,1,2,5]와 [3,1,2], WaveOut 조회 0, 마이크 형식 조회 1 및 영상·ACK 12/12를 통과한다. 실행은 개인 실험 사본 전용이다.

- i30usb.dll ba7e4a808d34c5b0ad86e1b8d77b3855f22dfdba8a79ae2ac60579fcae53406b
- phone.img 69990bad61a4bfd9dba2aa59666285791bf720b3ea7ccf7dd018dacdb296664e
- PC에서 시험용 ADB가 일반 USB 인터페이스를 점유해 libusb -3이 발생했다. 해당 서버 종료 후 케이블 추가 조작 없이 AOA로 전환했다. TLS 1.2 인증 및 서비스 탐색 완료 직후 폰의 CAR.SERVICE에서 18:23:56.322 오류 2, 상세 72, "No audio playback service"를 확인했다. Startup complete는 false였다. 폰에는 사용자 알림이 보이지 않았다.
- CE 진단의 route_stock_bt 0 1, video_mode 68, perf_ms_frames 3600 0, decode_calls_ms 0 0, video_bytes_ack_ms 0 0. 이후 USB 제출 실패 및 투영 해제. 재생 상태 PLAYING은 보였지만 AA 영상과 동시 출력은 아니다. 해당 폰은 적어도 재생 서비스가 필요하다. 마이크까지 필수인지, 안내 전용 채널로도 동작할지는 이 대조로 확정하지 않는다. 이 모드는 일반 빌드에 사용하지 않는다.

## 실폰 UYVY 장시간 대조와 재시작 실패

- cbf1903 시점 packed 개인 이미지 5b5e4bc49fdde80695b10053cc7544911fc563d3a565b7d83f5b1481f068eb53, i30usb.dll 16e02085fd6bc57eb4c2a665ad6328ede1a360e4fa2341b12bdf34791905ba5a. 두 오디오 서비스 광고, route_stock_bt 1 1, NEON off. 단일 CE와 삼성폰. 첫 TLS 및 AA 화면, 터치 후 앱 목록과 종료, 지도 복귀, DLL closed, projection_cleanup 698 2. 지도 전환 후에도 투영 해제까지 추가 시간이 걸렸고 중간에 가상 포트 조작도 했으므로 무개입 종료 판정 보류.
- Workspace/accel10/packed-stats.csv에서 호스트 1820.569초에 채널 3 보호 메시지 730개. 첫 52.599초 이후 80표본의 뷰어 작업 집합 202645504–449859584바이트, 핸들 345–354, 스레드 19–25. 첫 표본 이후 CPU 1792.797초 / 벽시계 1767.970초. 전화 내용과 인증 자료, 원본 로그 및 화면은 저장소에 포함하지 않는다.
- tools/gd13my_field_accel_log.py Workspace/accel10/packed-diag.log 집계. 종료 시점까지 전체 42구간 CE 224537ms, 표시 698개(게스트 초당 3.109), DD 698/698 제출 성공. LCD 각 프레임의 갱신이나 호스트 FPS는 이 수치로 판정하지 않는다. CE 시스템 busy 224536ms, RAM 여유 110071808–115662848바이트. USB 대기 56971ms, TLS 24891ms, AAP 82205ms, 표시 표본 131968ms, DD 복사/송신 25366/14366ms, 영상 ACK 8068ms. 중첩 가능. PCM 송수신 0. 버즈와 차량 A2DP/HFP 동시 청취 성공 근거 없음.
- 같은 케이블에서 버전 교환 후 916220–924255, 924275–932310 두 차례 USB IN TLS 단계 기한 만료, 각각 usb_auth_end 3 1. usb_accessory_end 1은 버전 협상 성공만 나타낸다. 11ms 뒤 다시 열린 원인이 복합 인터페이스별 attach인지 추가 추적 필요. ADB 인터페이스 콜백부터 시작하는 기존 ARM 조건을 고려해 단순 차단은 보류한다.
- 이 실행의 decode_calls_ms 0 0은 FF10 경로 계측 누락이다. 후속 tests/ff10_ce.inc에 decoder_step 전후를 h264bsd와 동일한 게스트 타이머로 포함했다. 이전 표본에 소급하지 않는다. 새 출력 루트 Workspace/accel11-ce에 build_ff10.OUT을 지정하고 planar, packed 각각 별도 프로세스에서 compile_test 호출, 동일 OUT에서 tests/verify_ff10.py 12조건 통과. 새 DLL SHA-256 각각 1df37f3383f780f778d98f2e03054f8d646ea42088d29365733b350f652c24b7, d84e278e0466276abdf1b45ea11df0cc89cdaaee2d048dc87c0b715ab18593c7. ARM 대역 시험이며 새 계측값의 실폰 확인은 남아 있다.

## 복합 인터페이스 대조

- 6353_11521의 LoadClients는 255 클래스로 등록된다. 기존 USBDeviceAttach는 interface_owned로 구성 소속만 본다. accessory_interface가 ADB 서브클래스를 건너뛰지만 전달받은 콜백과 선택된 데이터 인터페이스가 달라도 같은 AOA 파이프를 사용한다. 두 콜백을 모두 합성한 ARM 대조에서 각각 버전 전송이 발생했다. USB 전송 실패 뒤의 실제 11ms 간격을 이것만으로 설명할 수 없다.
- 진단 옵션을 켜면 usb_accessory_open 두 인자가 이제 콜백 번호와 데이터 인터페이스 번호다. 0,0은 기존 로그와 구분하려면 빌드 확인이 필요하다. 일반 코드의 허용 정책은 그대로다. build_ff10.py single만 두 포인터가 다르면 세션을 시작하지 않는다. ADB만 콜백되면 연결 자체가 안 되는 위험 때문에 이 방식을 일반화하지 않았다.
- build_ff10.py의 새 출력은 Workspace/accel11-usb다. 이전 accel10-ce 실폰 실험 해시를 재현하려면 cbf1903 소스를 별도 작업 경로에서 사용한다. 새 packed와 single의 isolated-field-diagnostic-batch/i30usb.dll을 이 순서로 tests/verify_av11_attach.py에 준다. ADB 번호 0 및 1, 콜백 순서 양방향 4조합 모두 버전 쓰기 2→1. 가상 USBD로 콜백을 직접 호출해 파이프 선택을 확인한 범위다.
- tests/verify_ff10.py 12조건 및 verify_ff10_mic.py 2조건 재통과. single은 verify_ff10.run에 planar, revoke-planar, bad-first를 각각 적용해 ACK 12, 표시 12/11/12개, 터치와 해제, 첫 프레임 폴백을 확인했다. stage_ff10.py single로 해시 고정 개인 사본 128개 확인. 이미지 27dd7f5a3a22f766b2dc6e6483a44792fa549a369d6c9d576a22f2215202b075, DLL 2a50dfaa30be8674dea9fcb9f5e5199d30f534a4ce19ddaaa0c525474345ab67. 휴대폰 재연결 및 인증 재시도 개선 미확인.

## 실폰 후진 대조 · single

실폰을 연결한 채 AA를 다시 열었다. 기존 AOA 상태에서 usb_accessory_open(0,0) 1건, usb_deadline(1,1), usb_auth_end(3,1). 단일 콜백도 TLS 응답 지연을 해결하지 못했다. 격리한 PC ADB로 이미 승인된 삼성폰의 accessory,adb 세션만 일시 해제하고 MTP → AOA 재열거로 영상 재개. 앞 session의 진단 파일은 남았으나 재열거 뒤 진단 값은 파일에서 확인할 수 없었다. 아래는 별도 UART와 호스트 집계 및 LCD 표본으로 검증했다. 소리·통화·폰 앱 조작은 하지 않았다.

- Workspace/accel10/single-phone/*.serial.log와 ffcam11.jsonl을 tools/av12_phone_lcd.py에 순서대로 준다. [결과](av12-single.json)의 각 host_button_s를 --interval 네 값으로 두 번 지정. 350ms 간격으로 갱신된 LCD PNG의 해시와 av9_lcd.camera_number, UART 길이 및 호스트 시각을 기록했다. first_sample_s는 버튼 조작 전후 시각을 기준으로 한 최초 **식별 표본**까지의 차이다. 게스트 처리 시간, 첫 스캔아웃이나 실기 지연을 의미하지 않는다.
- 152767 클러스터, 16단절. 36.914–37.510초에 155/159, 35.052–35.711초에 000/003 확인. 첫 회 순정 ShowCameraInput 상태 로그가 FF10 종료보다 먼저, 둘째는 그 반대였다. 두 번째 첫 표본의 UART 크기 632274는 상태 로그 위치 633340보다 작다. 버퍼 flush 차이도 있어 로그만으로 대기 관계를 추정할 수 없다. 두 번 모두 표시권 양보, 해제 후 복귀, 스칼라 재개, 첫 800×480, GDI 임시 출력과 DD 수락, 이후 LCD 변화 확인. DD 뒤 해시 변화는 화면 내용의 정확성을 입증하지 않는다.
- tests/test_av12_phone_lcd.py는 부팅 초기 후진 해제를 구분하고 동일 프레임 반복, 순서 오류, 표시 변화 누락, 새 디코딩 누락을 거부한다. PC 보관 증거의 공개 범위는 집계와 SHA-256으로 한정했다.

## 실폰 후진 대조 · 순정 리소스 보존

- Workspace/accel10/retained-test-only.img의 av10_gate.IMAGE를 검증하고 폐기용 개인 시험 사본을 만들었다. 위 single 원본과 비교한 NAVI의 8개 차이만 별도 사본에 파일 API로 반영했다. 시험용 인증 자료를 포함하므로 외부 반출·설치 금지. ce9_stage_probe.inventory의 FAT 두 벌, 할당 검사와 verify_raw_chains를 확인했다. 소유 328042개. 최종 개인 시험 사본 a3628e5840215b24ce104cd932ded76ae2eda59ea7439144583db6eb10754a06. 128개 중 127개 내용은 single과 같다. 순정 RB는 14812–167578, 0단절. 두 실폰 이미지에서 RB 내용도 달라 단편화만을 바꾼 인과 대조가 아니다. AA 시험은 별도 사본이며 앞선 순정 메뉴 설치 결과와 구분한다.
- 기존 AOA 상태를 PC에서 한 번 초기화한 뒤 새 뷰어에서 실폰 연결, 인증 및 800×480 출력. 후진 두 번의 [결과](av12-contiguous.json)를 같은 도구로 확인했다. 입력은 accel10/contiguous-phone/*.serial.log와 accel10/ffcam12.jsonl이다. 새 측정은 tools/av12_sample.py RUN NEW.jsonl로 수집 가능하다. 첫 영상까지 13.766–14.332초, 14.506–15.125초. 001/005 및 002/005. 첫 표본 UART 크기 500998/524775, FF10 종료 로그는 503618/527194. 해제 후 새 디코딩 → DD 수락 → LCD 변화 9/105회. 후진 구간과 이후 측정 길이가 달라 변화 횟수로 FPS를 비교할 수 없다.
- 네 구간에서 모두 표시권 양보와 복귀를 확인했다. 순정 자원 보존만으로 AA 동시 사용 시의 지연을 해소하지 못했다. 호스트 부하와 부팅 시각, 전화 화면 내용, 리소스 바이트와 배치가 모두 영향을 줄 수 있다. 디코더 강제 종료, 순정 경고 생략, 조기 ACK를 적용하지 않았다. USB 없는 RC5 OEM 기준 화면을 확인할 때는 개인 시험 뷰어를 먼저 정상 종료한다.
