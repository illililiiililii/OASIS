# OASIS · USB 수신과 영상 슬롯 소유권 검증

2026-12-15. 기준 01c74b2. [시험 코드](../../../tests/usb16_pipeline.py)는 같은 ARM32 PE 주소 공간에서 연결 실패 세 번, 인증된 스트림, 선택적 후속 재접속을 수행한다. 실기 설치 HOLD. USB 장치, WinCE 게스트, 물리 전화기 또는 차량에는 접근하지 않았다. 새 펌웨어를 만들거나 기본값을 변경하지 않았다.

## 동일 입력 비교

[기존 예측 프레임 생성기](../../../tests/verify_fallback15.py)의 첫 여섯 AU는 800×480 Baseline, IDR 한 장과 P 다섯 장이며 크기는 20619, 7259, 8403, 7311, 7224, 7108바이트다. 합계 57924바이트의 SHA-256은 952f037d6ab8c4e11838a97379970b14433a5b0c7cf02a10418ccd2a51d946c8이다. 세 경로의 전체 GDI 표본 해시가 33ec1697f7c5327c0a2742c45a72218a3554b157604af04ce0bc0a1019b2215f로 일치했다.

|소프트웨어 h264bsd 작업자 조건|영상 구간 IN 요청 수|최고 동시 할당 바이트|작업자 메시지 버퍼|ACK / GDI|
|---|---:|---:|---|---|
|일반 읽기와 복사|118|3248666|65536 재사용|6 / 6|
|묶음 읽기와 교환|30|3203610|32768, 16384 교대|6 / 6|
|묶음과 교환, 513바이트 짧은 수신 95회|118|3203610|32768, 16384 교대|6 / 6|

묶음 정상 요청은 512×15, 2048×1, 2560×3, 3584×4, 4096×7이었다. 수신 요청 수 감소율 74.58%는 짧은 전송을 주입할 때 사라졌다. 관측 최고 할당 차이 45056바이트에는 버퍼 용량과 4096바이트 묶음 임시 버퍼가 포함된다. 이는 호스트 대역이 집계한 동시 할당이며 프로세스 전체 RAM과 다르다. 두 옵션을 함께 바꾼 비교이므로 독립적인 FPS 향상으로 쓰지 않는다.

- [교환](../../../src/ce/ce_aa_tls.c)의 exchange_media 진입에서 R1의 인증 완료 메시지와 R3가 가리키는 이전 작업자 버퍼를 대조했다. [작업자](../../../src/ce/ce_aa_projection.c)의 VideoWorker +28, +32, +36, +44(교환 시)를 읽어 ready 시점에 수신 주소가 작업자로 이동하고 payload_offset이 10인지 확인했다. 별도 AU 복사 57924바이트를 피한 조건이다. USB와 TLS 내부의 추가 스테이징은 존재한다.
- 각 AU 직후 오디오 포커스 요청을 넣고 응답이 올 때까지 호스트에서 작업자 실행을 지연했다. 포커스 응답 전후의 작업자 입력은 원본과 일치했고 그 시점의 ACK 및 표시 누계는 각각 0부터 5까지였다. done 이후에만 소유자가 해당 ACK를 보냈다. h264bsd_byte_stream.c 193–230은 emulation prevention 바이트를 제자리에서 제거하므로 복호 이후에는 주소·용량·길이와 결과 화면을 비교했다. 초기의 복호 후 압축 바이트 불변 검사는 이 정상 변경을 오탐했다.
- 단일 전송 창에서 다음 영상은 이전 ACK에 종속된다. 제어 요청 처리 가능성과 영상 병렬 디코딩은 별개다. 이 시험은 WinCE 스케줄링·실제 표시·2~3개 미확인 메시지를 검증하지 않는다. start_worker가 소프트웨어 모드만 허용하므로 FF10 DirectDraw에 이 교환 비용 절감을 적용하지 않는다.

## 자동 실행, Bluetooth와 재접속

- 전용 로컬 시험 인증서로만 인증했다. 두 번째 파이프 실패, 버전 읽기 시간 초과, ClientHello 이후 무응답을 순서대로 겪고 같은 ARM DLL에서 재인증했다. 각 모의 경과는 0/3000/8000ms다. 인증 오류는 AuthFailed로 끝나며 허위 미디어 진입이 없었다.
- 손상 조건은 세 번째 AU의 두 번째 암호화 조각 끝을 1비트 변경했다. 두 빌드 모두 2장까지만 done·ACK·표시가 있었다. 작업자가 종료했고 추적한 할당·파이프·전송이 모두 반환됐다. 같은 ARM 이미지, 전역 변수와 모의 시계를 유지하고 시험 상대와 종료된 작업자의 호스트 상태를 새로 만든 뒤 USBDeviceAttach를 다시 호출했다. 새 TLS 연결에서 6장과 6개 터치 보고가 복귀했다. 호스트가 Attach를 넣었으므로 같은 케이블 자동 재열거나 실제 AOA 복귀의 증거는 없다.
- 채널 3,1,2,4,5를 광고하면서 WaveOut 열기나 질의가 없었고 WaveIn 형식 질의는 세션당 한 번이었다. 포커스 응답은 거절이었다. 실제 Bluetooth 라우팅, 음악·통화 재생, 마이크 사용은 확인하지 않았다.
- 같은 묶음 빌드에서 설정 PE 23개 장애 차단과 정상 인계, 자동/수동 진입 각각 6개 조건을 확인했다. ARM 수신기 16개 자동 인계 조건과 남은 등록 키 대조도 통과했다. 자동 실행 기본값은 건드리지 않았다. 연결 해제 및 재연결은 게스트에서 별도로 검증해야 한다.

## 재현

저장소에서 빈 출력 폴더를 선택한다. 기존 ARM 컴파일러의 libc wchar_t 폭 및 h264bsd POC 지역 변수 경고가 남아 있다. 시험은 소프트웨어 모드를 지정하며 NEON을 강제하지 않는다.

~~~powershell
. ../Ops/Enter-GD13MY.ps1
$py=$env:GD13MY_PYTHON
$env:PYTHONPATH="$pwd/tools;$pwd/src;$pwd/tests"
$rom=$env:GD13MY_HOME_EXPORTS
$ssl='C:/Program Files/Git/mingw64/bin/openssl.exe'
$deps='../Workspace/work/renew-26-rear-nav-check/dependencies'
$here='../Workspace/usb16'
$flags=@('--compiler',$env:GD13MY_HOME_CC,'--rom-exports',$rom,'--bearssl-source',"$deps/bearssl-0.6",'--h264-source',"$deps/h264bsd",'--night-sensor','--audio-playback','--audio-capture','--aoa-manufacturer','Hyundai','--runtime-acceleration','--directdraw-output','--neon-bgra-opt-in','--video-worker','--field-accel-detail')
& $py -B tools/build_ce_usb.py @flags --worker-exchange --video-batch-read "$here/mix"
& $py -B tools/build_ce_usb.py @flags "$here/base"
$m="$here/mix-field-diagnostic-exchange-worker-batch"
$b="$here/base-field-diagnostic-worker"
& $py -B tests/usb16_pipeline.py $rom $ssl "$b/i30usb.dll" "$m/i30usb.dll"
& $py -B tests/usb16_pipeline.py $rom $ssl "$b/i30usb.dll" "$m/i30usb.dll" --damage
& $py -B tests/usb16_pipeline.py $rom $ssl "$b/i30usb.dll" "$m/i30usb.dll" --damage --short
& $py -B tests/test_ce_usb_bt13.py
& $py -B tests/test_ce_usb_handoff9.py
& $py -B tests/ce_native_gate9.py "$m/i30nav.dll" $rom
& $py -B tests/ce_settings_bt13.py "$m/i30aa.exe" $rom
~~~

|파일|SHA-256|
|---|---|
|base i30usb.dll|57713d85c661946619941d2f69ec35f426b4e7ba983281824f08f8816fd2fd9b|
|mix i30usb.dll|81e2e4002df208e72abc034def5705d53030e4890ee09c700a092ad42e632790|
|mix i30nav.dll|7883c8be3f4468e6d174f7b99fac5cbdba7dd69f1f71ca1bb489f4384c09120d|
|mix i30aa.exe|b07488068be50cf9042c58db2209b0523980893bb74a358301a0ac88da43ff65|
