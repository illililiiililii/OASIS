# OASIS 19 · DSP 실행 경계와 Android Auto 실험

기준 1df97f7. 실기 설치 HOLD. RC6, 배포 APP, 장치 쓰기 없음. 이 실험은 OEM 설치나 독립 복구를 입증하지 않는다. RC4·RC5와 상위 안전 조건을 유지한다. 홈 및 Bluetooth 컨트롤러 개발은 중단했다.

## 순정 DSP 실행 단계

1. [기존 ARM 적재 시험](oasis16.md)과 Terra d3531d3에 따르면 50개 구간 2,437,588바이트의 ARM 복사와 시작 요청은 존재한다. 현재 로컬 WinCE 보드는 ARM Unicorn만 실행한다. reset 저장소의 쓰기가 DSP 실행을 스케줄하지 않는다. IVA MMU 및 Mailbox는 ResetBank이며 IVA 메모리를 ARM이 읽을 수 있다는 사실만으로 IVA 변환, DSP IRQ 및 캐시 동기화가 성립하지 않는다.
2. Terra의 독립 브랜치 research/aa-pipeline-profiling 에서 tools/OasisBranchRun.java와 docs/research/oasis-dsp-independent/RAW_LOGS/ghidra-branch.log를 대조했다. Ghidra 12.2 + geepot aadef295에서 83c00000 MVK, +4 MVKH 결과 B0=1ac0, 83f21ac0. 9734e96의 +8 B.S2 B0는 목적지로 즉시 전이했고 복구된 depth 5에도 첫 슬롯 MVK 0,B0 효과가 없다. 3084be7의 별도 tools/OasisScheduleProbe.java는 원래 32바이트 범위를 함수로 지정해 패킷 컴파일을 시도했고 ghidra-schedule.log에 unresolved register branch B.S2 B0가 남았다. 따라서 분기 뒤 PC나 CSR 경고로 부트 진행을 주장할 수 없다. 이 두 구성에 한정한 결론이다.
3. 생존 응답, 공유 명령 게시 후 DSP의 소비, 디코딩 완료, 가시적인 새 YUV 프레임, LCD 표시와 버퍼 반환은 전부 별도 미검증이다. 순정 TDMB도 AA 시작 전에 실패한다. 초기화 0x220808의 공유 포인터 부재로 0x0A00부터 진행되지 않아 Level 3.1 거부 근거는 없다. TI 예제와 OS의 47MiB+4KiB 중첩 때문에 순정 풀과 이미지를 유지한다. XDM의 outputID/freeBufID를 순정 슬롯으로 가정하지 않는다. 현재 보드에서 완전 실행하려면 패킷·지연 분기·IRQ·MMU·캐시·주변장치 모델 또는 실물 계측이 필요하다. 값 강제 주입과 동일 실패 반복은 배제했다.
4. 082d309 [진단 시험](../../../tests/vid19_probe.py), [결과](tagged19.json). Baseline Level 3.1 800×480 1 reference, IDR+59P 두 GOP를 호스트에서 복호하고 ARM UYVY 판독기로 120장 대조, 패딩 2조건, 부정 대조 11조건. 실기에는 캐시 가시성과 읽기 소유권을 확인한 표면만 넘겨야 한다. 픽셀 일치도 DMA 완료나 DSS가 버퍼를 놓았다는 증거가 아니다. 일반 경로의 미검증 표면 차단 및 소프트웨어 폴백을 유지한다.

## 연결과 터치

기존 20261215-145700 실폰 사본의 종료에서 projection_exit 1 0, cleanup 384 2, usb_auth_end 0 2 뒤 재실행 시 버전 응답까지 온 경우에도 ClientHello 뒤 약 8초간 응답이 없었다. UI 취소가 곧바로 전송을 끊는 구현은 확인했으나 폰의 다음 TLS 실패 원인으로 확정할 수 없다.

c9b8948의 OASIS_GRACE19 격리 빌드는 명시적 사용자 종료 시 즉시 숨기고, 진행 중인 슬롯에 대한 기존 처리를 먼저 완료한 뒤 제어 채널로 USER_SELECTION 종료 요청을 한 번 보낸다. 송신 측 폴링 기한은 500ms, UI 취소 검사 기준은 600ms다. 블로킹된 OS나 지연된 타이머에 대한 실시간 상한은 아니다. 안전 상태 상실과 기존 취소 경로는 유예하지 않는다. 인증과 ACK 조건을 완화하지 않았다.

ARM USB DLL f919829680f36100917262d4aaf659270c52f4b2ca11924fd4344832caeb4175. 답신 대조와 501ms 경과·별도 핑 대조 각각 같은 주소공간에서 시험 도구가 재부착했다. 후자는 짧은 읽기 95건을 포함했다. 재부착 후 각각 6 ACK, 터치 6건, 픽셀 SHA-256 33ec1697f7c5327c0a2742c45a72218a3554b157604af04ce0bc0a1019b2215f. UI 자동/수동 진입 조건 6+6 통과. 폰이 스스로 AOA를 재열거했다는 뜻은 아니다.

6c48f68은 뷰어 idle 진입 시 SPI 한 칸이 아직 비지 않았거나 다음 표본 시각 전이면 큐를 소비하지 않고 게스트를 먼저 깨운다. 빠른 두 탭을 시간 기준으로 합치지 않는다. 25개 뷰어 단위 시험 통과. 실폰의 이중 UP 원인은 별도 확인 대상이다.

## 독립 복구

38c3491은 PyFat 검사 단계도 CheckedImage에 연결했다. 6개 단위 시험과 3,222,274,048바이트 로컬 rescue.img 전체 검사 통과. SHA-256 d23bfd6ff3976f6f53b0d834764beef3ea54919520899374866d5d3f0a79e60c, 검증 파일 56개, 순정 APP 119개. FAT 검사 후 동일한 잠금 핸들로 첫 섹터 55aa 재확인. [Launch25 보호 실패와 파티션 변경 위험](recovery14.md)은 별개다. 본체 APP 없이 먼저 실행하고 실패 때 쓰기를 막는 신뢰 가능한 진입점이 없어 독립 복구를 승인할 수 없다.

## 실측 비교와 채택 결정

[두 단독 실행 원자료 집계](pipeline19.json). USB·AA·DD 공급자 해시를 고정하고 NAV DLL만 바꿨다. 역방향 신호 이전 가상폰 36개 AU SHA-256 열의 해시가 같다. 상호 TLS, DirectDraw, 빨강→초록 피드백, 후진 터치 억제, 후진 해제 후 AA 표식과 순정 복귀를 모두 확인했다. 두 세션은 각각 1회이며 시간 변동을 제거한 결과가 아니다.

|지표|word19a|strip19a|
|---|---:|---:|
|게스트 ACK 평균 ms|450.739|421.892|
|호스트 ACK 평균 ms|733.665|788.930|
|게스트 조립 / 디코드 ms|13.42 / 198.33|13.50 / 198.44|
|I420 복사 / 출력 송신 ms|27.42 / 156.56|27.44 / 130.14|
|게스트 ACK 송신 / 다음 조립 공백 ms|13.03 / 42.66|13.22 / 41.60|
|첫 탭 큐→폰 DOWN 게스트 / 호스트 ms|561.71 / 1067.25|546.27 / 1219.24|
|첫 화면→녹색 피드백 게스트 ms|1240.14|1248.11|
|후진 해제→AA 화면 게스트 ms|2176.27|3144.56|
|전체 프레임 / 호스트 CPU초 / 경과초|39 / 47.469 / 49.621|40 / 51.375 / 53.261|
|전체 최소 게스트 가용 RAM 바이트|109473792|109465600|

전체 구간은 후진 해제 때 프레임 수가 다르다. 두 게스트 모두 busy가 표본 시간과 같아 CPU 절감 근거는 없다. 전체 수신 대기 5090→5520ms, TLS 427→429ms, AAP 6963→7258ms는 중첩되는 합계다. 첫 탭은 첫 화면과 같은 게스트 폴링에서 큐에 들어간다. 피드백은 3번째 프레임의 ACK 및 LCD 색 표본으로 확인한 시점이다. 실폰 터치 지연으로 일반화하지 않는다.

ARM 정수 strip은 인접 색차 4개를 두 행에 공유하고 32비트 단위로 UYVY를 저장한다. 정렬·크기 조건을 벗어나면 기존 처리로 돌아간다. 3개 변형별 7조건에서 바이트·가드 비교를 통과했다. 게스트 ACK 시간이 6.4% 줄었지만 호스트 지연은 7.5% 증가했다. 채택 보류. 가장 긴 구간은 정수 복호와 창간 출력이다. 이미 FFmpeg 평면에서 창간 I420 패킷으로 한 번 복사한다. 창간 포인터 공유 대체에는 가시성과 수명 증명이 필요하다. Max Unacked=1에서 두 번째 대기 슬롯은 다음 입력을 앞당기지 못한다. 슬롯 교환은 유지하며 조기 ACK와 프레임 폐기를 적용하지 않았다.

506c19f에서 PC 감시기가 12바이트 고정 길이만 받던 조건을 기존 버전·옵션 검사기로 통일했다. 64바이트 이내 옵션과 분할 입력을 처리한다. 오류시 CE에 원래 바이트를 그대로 전달한다. 기존 삼성폰은 1.7 12바이트 정상 응답이어서 이 결함에 귀속하지 않는다. 이번 실폰 프로세스는 이 PC 변경 전에 시작했다.

## 재현

저장소에서 ../Ops/Enter-GD13MY.ps1을 dot-source하고 아래 환경을 사용한다. 빌드와 게스트는 비어 있는 출력 경로가 필요하다. 기존 실험 파일을 덮어쓰지 않는다.

~~~powershell
$py=$env:GD13MY_PYTHON
$env:PYTHONPATH="$pwd/tools;$pwd/src;$pwd/tests"
$w='D:/GD13MY-Dev-Interim/Workspace'
& $py -B tests/vid19_probe.py
& $py -B tests/pack17.py
& $py -B tools/build_pack17.py strip
& $py -B tools/pack17_guest.py word word19a
& $py -B tools/pack17_guest.py strip strip19a
& $py -B tools/report17.py "$w/accel10/av13/word19a" "$w/accel10/av13/strip19a"
& $py -B tools/build_grace19.py "$w/oasis17/grace19b"
$m="$w/oasis17/grace19b-field-diagnostic-exchange-worker-batch"
$rom=$env:GD13MY_HOME_EXPORTS
$ssl='C:/Program Files/Git/mingw64/bin/openssl.exe'
& $py -B tests/usb16_pipeline.py $rom $ssl "$m/i30usb.dll" --local reply
& $py -B tests/usb16_pipeline.py $rom $ssl "$m/i30usb.dll" --local timeout --short
& $py -B tests/ce_native_gate9.py "$m/i30nav.dll" $rom
& $py -B -m unittest test_gd13my_preflight test_gd13my_projection test_gd13my_viewer
~~~

## 삼성폰 19a · 20261215-222055

[비식별 집계](phone19.json). 로컬 시험 이미지 317cdb5aa2a4b26027d3f1fd031a00ec9e449fe192062cd60a56e469e126352f, USB d136bae829f5680d8111dde6a1136cf5b4c7bda9caaf420ec4c6a9abe5e524e6, NAV b69fbb1ae7d32c2526ff2f570dd2a57389dc4f6216f04176358dd6f7bbdf4211. 128개 파일과 FAT/할당 대조를 통과한 사설 실험용 사본. 구동 중 실물 USB는 승인된 삼성폰만 사용했다. 새 컨트롤러 작업은 하지 않았다.

- 상호 인증, 서비스 탐색, FF10 정수 800×480 I420 수락. 6개 게스트 계측 구간 총 37139ms에서 DD 제출/수락 69/69, 최소 가용 RAM 109420544바이트. 첫 DD부터 마지막 보호된 영상 수신까지 호스트 290.021초. 두 시간 창을 섞어 FPS로 환산하지 않는다. PCM 수신과 마이크 송신은 0으로 실제 Bluetooth 음향이나 전화 공존을 입증하지 않는다.
- 호스트 클릭 0.30초 한 번에 AA 창 DOWN·UP 두 쌍과 전송 두 쌍. 첫 UP과 다음 DOWN의 관측 tick은 18570742로 같았다. 앱 아이콘 모양이 해제 뒤 32.759초에 9→1, 41.146초에 1→9로 돌아갔다. 1.35초 입력에서는 한 쌍, 31.539초에 9→1. 후진 해제 후 0.85초 입력은 19037697에 다시 UP/DOWN이 함께 기록됐고 두 쌍 전송, 60초 내 표본상 반대 아이콘은 없었다. 세션 첫 표식 이후 이중 전달 전에 route 또는 reset 기록이 없었다. 이 값은 UART 수집 시각이라 OS가 생성한 두 메시지의 시각이 같다는 보장은 없다. 시간값만 보고 조작을 제거하지 않는다.
- 실폰 AA 중 가상 후진→첫 LCD 10660.05ms 호스트 / 1003.69ms 게스트, 다음 프레임 10802.46 / 1009.86ms. 후진 해제 뒤 늦은 STOP projected → STOP after regrant → START empty → START on authorized surface → 새 DD 수락 → LCD 변화 16544.61 / 1489.11ms. 첫 복귀 알림은 이보다 앞섰다. 후진 안전 P0는 열려 있다.
- AA 앱 목록의 종료는 폰이 초점을 가져가고 영상 STOP을 보냈다. 최초 실험에서 이 경로는 직접 닫기와 달리 8초(게스트) 유예 뒤 게이트를 끊어 projection_exit 1 0, usb_auth_end 0 2가 됐다. 같은 케이블에서 메뉴 재실행 시 1.7 버전 응답 후 ClientHello를 전송했으나 tick 604140→612183에 usb_auth_end 3 1. 이는 열기부터 실패까지 8043ms이다. 후속 콜백은 별도 사용자 재시도로 세지 않았다.
- 19b에서는 8초 유예 중 재시작을 방해하지 않고, 이미 만료돼 닫히던 미디어 세션만 종료 교환에 포함한다. 장치 분리, 버스 오류, 카메라 선점은 기존 즉시 취소 경로를 유지한다. test_ce_audio_preemption ARM 16개 통과. 링크 시 GCC의 wchar_t 4/2바이트 차이 경고는 남아 있으며 시험에서 사용하는 libc 메모리 함수 결과만 확인했다.

## USB 묶음 수신 비교

[실험 수치](batch19.json). tools/build_grace19.py --batch 8192를 새 디렉터리에 실행하면 임시 소스의 상한만 변경한다. 같은 6 AU에 대해 tests/usb16_pipeline.py의 두 DLL 인수와 --local reply, --local timeout --short로 대조한다. 기본 4096에서 8192로 바꾸면 전체 요청 횟수 30→23, 513바이트 단위 짧은 완료에서는 118→118, 피크 3203610→3207706바이트. 픽셀과 ACK/터치, 슬롯 순서가 일치했다. FF10 실폰은 4KiB 묶음 수신과 동기 DD를 사용한다. 소프트웨어 GDI 작업자 실험의 슬롯 교환 결과를 FF10에 적용한 것으로 보지 않는다. 새 상한은 일반 후보에 미적용.

## 보완한 분기 실험

Terra 연구 브랜치 a2b91b9의 tools/oasis-dsp-experiment와 RAW_LOGS/ghidra-schedule-patched.log를 대조했다. 순정 reset 첫 12바이트 2a600d006af9410062030000을 한정 승인하는 외부 도구 패치다. Ghidra PcodeExecutor의 92개 연산에서 분기 시점 B0=83f21ac0을 캡처했고 이후 슬롯 1에서 B0=0, 슬롯 2에서 IER=0, 나머지 3 NOP를 지나 캡처값을 반환했다. 합성 조건부 작성 및 NOP 대조는 거절했다. 진입 시 미완료 명령이 없고 B0=deadbeef, IER=ffff로 가정했다. 이 단계는 목적지 진입 전에 끝난다.

후속 e4605c5에서 Terra의 tools/oasis-dsp-experiment/OasisFirstBlock.java, ghidra-first-block.log, ghidra-first-block-map.json을 교차 검토했다. 같은 BytesPcodeExecutorState와 첫 스케줄에서 캡처한 값을 이어 사용했다. 목적지 0x83f21ac0부터 0x83f21aec까지 정확히 12개 연속 주소인지 검사했다. B15 = (0x83d36930 + 0x3fffc) & ~7 = 0x83d76928, B14 = 0x83eff840, B3·IER·AMR=0을 명령 피연산자와 마지막 행에서 대조했다. B15는 다음 적재 구간 24바이트 전이고 B14는 앞 구간의 배타적 끝이다. 두 값 모두 적재 레코드 밖이라는 사실만으로 잘못된 주소라고 판단할 수 없다.

목적지 블록은 순차 p-code로 실행했고 일부 초기 레지스터는 합성값이다. 0x83f21af0 MVC B3,CSR은 이전 CSR과 필드별 쓰기 동작 근거가 없어 실행 전에 실험자가 중단했다. 실제 CPU가 이 명령에서 멈춘 것으로 해석하지 않는다. 이 이후에는 해당 변형의 리셋 상태·제어 레지스터 의미와 메모리 매핑을 확인해야 한다. 실기 DSP 생존, 명령 소비, 복호 완료는 각각 미확인이다. 순정 이미지와 에뮬레이터는 변경하지 않았다.

## 19b 실폰과 WinCE

23d80da의 grace19b 시험본과 [익명 수치](phone19b.json). USB SHA-256 d136bae829f5680d8111dde6a1136cf5b4c7bda9caaf420ec4c6a9abe5e524e6. OASIS19_TOUCH=fast는 호스트 표본 간격만 660에서 328틱으로 줄였다. 세 클릭의 DOWN/UP은 각 한 쌍이었다. 동일 조건 반복을 통한 중복 해소 증명은 아니다.

|호스트 초|release→wire UP|UP→첫 ACK|release→아이콘 변화|변화 전 영상 메시지 완성|
|---|---:|---:|---:|---:|
|d|4.078|4.561|44.731|7|
|e|4.036|5.040|39.841|6|
|f|1.321|3.505|35.119|8|

ACK와 해당 입력의 화면 효과를 일대일 대응시키지 않는다. 후진 입력부터 가상 LCD 후방 영상 1·2까지 11.675/11.798초, 해제부터 AA 화면 변화 11.355초, 이때 게스트 0.965초. 복귀 뒤 터치는 전달됐으나 P0 유지.

20261215-224429 원본 UART 게스트 ms 순서. 575082 local_goodbye, 575093 projection_exit 12 1, 575103 usb_auth_end 0 2, 575104 usb_accessory_end 1 2. 새 attach ready 전에 575115 usb_accessory_open 1 0, 575126 usb_gate_cancelled 2 0, 575127 usb_accessory_end 0 0. 다음 수동 실행은 전송 시간 초과. 버전 요청 중복을 확인했지만 폰이 다음 세션에 응답하지 않는 전체 원인으로 확정하지 않았다.

19c는 OASIS_GRACE19에서 직접 보낸 종료 요청에 인증된 응답이 왔을 때만 기존 수동 리셋 Gate를 signal한다. USB가 기존 핸들을 보유 중이다. 인터페이스 번호에 따라 차단하지 않는다. tools/build_grace19.py의 새 출력으로 tests/usb16_pipeline.py --local reply 및 --local timeout --short를 실행했다. 응답 시 재콜백의 전송·신호 증가 0, 새 리스너 연결 정상. 시간 초과 시 자체 차단 없음. 양쪽 6프레임 동일 픽셀. 실폰 전용 빌드는 tools/build_phone17.py 및 tools/stage_phone16.py grace19c. 128파일 대조, 이미지 9b5326c7074f1b0916037eb52619d393a684a36a4b26e4e6e22c9994ae0f0706. 기존 19b 스크립트는 23d80da 참조.

## FF10 입력 저장 공간

PYTHONPATH에 tools, tests, src를 두고 GD13MY 환경에서 tests/au19.py build로 빈 Workspace/oasis17/{fixed19,small19}에 두 ARM PE를 빌드한 뒤 tests/au19.py 실행. 동일한 정수 DLL과 TLS 시험 상대, DirectDraw 대역, 프레임 열 SHA-256 2bb742952207486ba873f9b15bf781ef568e8d2835de84bb069664399c540b50. i30usb.dll은 각각 11e4c490f4b8019bca5d5e8f5050148a96dbf2511d515778898b63598ccae9b1, 62f488a2ced5ae276246d4becef315785482763c03168f37757078f0f778c2f8.

OASIS_SMALL_AU19는 32KiB에서 512KiB까지 배증하며 64바이트 패딩과 첫 IDR 전 설정을 보존한다. 재할당 중 이전 버퍼와 새 버퍼가 동시에 남는 순간이 있어 최악의 점유량 감소는 보장하지 않는다. 기본값은 그대로다.

|ARM 조건|기존 피크 B|실험 피크 B|ACK / 표시|
|---|---:|---:|---:|
|12 AU|5461932|4970416|12 / 12|
|SPS·PPS 분리|5461932|4970416|14 / 12|
|분리 후 IDR 앞 filler 33000바이트 추가|5494700|5035952|14 / 12|
|첫 decode 실패 후 h264bsd|6945922|6454406|12 / 12|
|세 번째 AU 손상|미집계|미집계|2 / 2|

기준 픽셀 및 출력과 대조했고 두 경로 모두 해제 후 추적 할당 0개였다. 최초 grow 시험은 SEI 앞에 filler를 넣어 fixture의 고정 SEI 오프셋 전제에서 중단됐다. SEI를 보존하고 IDR 직전에 넣어 재검증했다. 에뮬레이터가 별도로 부팅 중이어서 시간은 비교하지 않았다. 메모리는 ARM 시험의 추적 할당량이며 실제 게스트 전체 RAM을 의미하지 않는다.

추가로 tests/au19.py oom에서 정상 두 장 뒤 3번째 AU 확장용 65536+64바이트 HeapAlloc만 1회 거절했다. ACK·표시는 각 2건, 첫 두 장의 양쪽 픽셀 일치, 콜드 폴백 없음, 미해제 할당과 DD 객체 0, 모듈 종료와 소유권 해제를 확인했다.

## 19c 삼성폰 실험 · 20261215-230813

336bb96의 USB SHA-256 d3521872ffca4826ab0ca6367f76e13388e48ddf9dd8048cdbc166f07bc3e399. tools/reconnect19.py에 해당 실험의 Run 폴더를 주면 로그의 허용된 표식과 원본 두 파일의 해시만 추출한다. [19b](reconnect19b.json) 및 [19c](reconnect19c.json) 대조는 tests/test_reconnect19.py에서 수행한다. 개별 로그의 순서를 유지하며 호스트와 게스트의 시각이 동기화됐다고 가정하지 않는다.

1. 새 AOA 진입 후 TLS 인증, AA 800×480, FF10 DD I420, 앱 목록 터치와 종료, STOP, 순정 지도 표시. 게스트 ms 기준 564028 local_goodbye → 564039 local_retired 성공 → 564040 projection_exit 12 1 → 564050 usb_accessory_end 1 2. 새 attach ready 전 추가 open은 19b 1회, 19c 0회였다. 이 한 세션에서 종료한 리스너의 중복 요청이 사라졌다.
2. 같은 케이블, 같은 WinCE 프로세스에서 다시 메뉴 실행. 기존 18d1:2d01에서 OUT 01 버전 요청이 native=121로 세 차례 시간 초과했다. 1차와 두 차례 가상 재연결 모두 TLS 전이다. 이 상태에서는 미승인 응답, 인증서 변경이나 일찍 보낸 영상 ACK로 해결할 수 없다. tools/gd13my_usb_pc.py의 recover_version과 src/i30_receiver/usb_winusb.py의 reset_bulk_endpoints는 가상 연결과 파이프를 다시 준비한다. 폰의 USB 기능 전환까지 보장하지 않는다.
3. 메뉴로 돌아가 벤치 전용 승인된 삼성폰의 USB 기능을 ADB로 초기화하고 ADB 서버를 해제했다. 같은 프로세스와 케이블에서 04e8:6860 → 18d1:2d01, 버전 응답, ClientHello, 인증된 서비스 탐색, 첫 800×480, DD accepted I420이 다시 나왔다. 재열거가 가능한 대조군이며 폰 내부의 미응답 원인이나 실제 헤드유닛 자동 재접속을 입증하지 못했다. 재실행 후 쌍으로 전달된 터치가 있었지만 마지막 앱 목록 탭의 화면 전환은 종료 전 확인하지 못했다. 정상 창 종료로 PC 읽기 작업과 핸들 반환을 확인하고 폰을 일반 모드로 복귀시켰다. ADB 경로를 앱에 추가하지 않았다.
