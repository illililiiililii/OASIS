# OASIS 40 · A008 통합 검증

2026-12-20 · **PC-ONLY-HOLD** · [후보 해시](candidate.json) · [첫 실기 조건](FIELD.md) · [A007](../oasis36/README.md) · [순정 DSP 관찰](../oasis39-stock.md)

기준 ed34924. A007과 이전 후보는 그대로 둔다. 전용 작업 폴더는 `D:/GD13MY-Dev-Interim/Workspace/astra40`이다. `A008-PC-ONLY-HOLD`에는 PC용 OEM 설치 트리, 매니페스트와 설치 후 기대값을 둔다. 바이너리·실폰 자료·개인키·화면은 Git에서 제외한다.

## 변경 범위

- A007의 122개 APP 공급 파일 중 i30usb.dll, i30nav.dll, i30ddraw.dll 세 개만 대체했다. 원래 연속 할당된 RBMedia_lit.gcf를 그대로 두어 설치 후 123개가 된다. OEM 트리 44개, 2,631,126,415바이트. 순정 대비 app.hdr, app.spd.000, install.ini, install.crc, i30_2013.ver만 달라진다. 인식 버전 .061을 유지한다. 내부 후보명은 .A008이다.
- 영상은 h264bsd, 선택형 D는 순정 DirectDraw의 UYVY 3중 버퍼다. 표시권 회수 때 쓰기와 flip을 억제한다. busy·lost·DC·브러시·표면 반환 경로를 ARM 모의 API로 검사했다. 기존 단일 표면 검사기와 체인 검사기는 각각 해시가 고정된 구현을 검사한다. 재진입 전에 손가락이 떨어지기를 기다린다. PC 입력기의 중복 DOWN 재생 수정은 PC에만 적용했다.
- USB 음악은 4개 패킷과 4개 WaveOut 슬롯, 최대 4096바이트 읽기, 8192바이트 음악의 부분 블록 처리를 쓴다. 음악·16 kHz 모노 안내 혼합, 안내 중 음악 25% 감쇠, 20/40/80 ms 패킷 대응, 출력 정체 시 제한 시간과 포커스 반환을 유지한다. 후방 해제 뒤에는 재승인과 새 영상, 순서 확인 뒤에만 이전 세션의 새 음악을 허용한다. 옛 PCM 재생과 진단 전용 반환 프로브는 제외했다.
- 현행 순정 스타일 설정 화면과 수동·자동 실행, Bluetooth·USB 선택, 가속 선택을 유지한다. X 선호값 저장은 물리 DSP 활성화 권한이 없다. 재부팅 뒤에도 소프트웨어 복호를 유지한다. 별도 관찰 헤더 ce_vid_trial.h는 배포 DLL에 연결하지 않았다. 실제 드라이버 공급자와 캐시·버스·반환 증거가 없다. 임의 주소를 사용하지 않는다.
- 시험용 키와 지문, 가상 응답, PC 시간 공급은 후보에 없다. 이 매체만 설치하면 실폰 AA가 준비되는 구조가 아니다. 별도 전용 인증 자료와 장치 UTC 확인이 필요하다.

## 음향 분석

순정 .061 saf7730wav.dll 실행 영역 SHA-256 `7a8a06127e5dcd687520f4183c8d07e3898e30b213946502dee7018871b84c67`. ROM 사본에 Capstone과 Unicorn을 사용했다. +58f4의 WODM 수락, +7f88에서 +26e4 믹서 호출, +7f8c의 채운 구간, +8218 경로와 McBSP 출력을 분리했다. +4628, +4820, +4894, +4914에서 본 이득 변화는 정체 후 감쇠가 반복된다는 가설과 맞는다. 단일 원인으로 확정하지 않았다.

OASIS 39의 동시 시작 실패와 안내를 늦춘 대조군을 재사용했다. 아래 세 경우는 A007 설치 상태에 세 DLL을 RAM으로 치환한 가상 폰 시험이다. 숫자는 400 Hz와 1200 Hz가 함께 나타난 10 ms 분석 창 수다. 창은 50% 겹치므로 프레임 수나 청취 시간을 뜻하지 않는다.

| 시험 | Wave | McBSP | 호스트 캡처 | 판정 |
|---|---:|---:|---:|---|
| clean40, 개선 전 | 51 | 0 | 0 | 드라이버 수락 뒤 신호 소실 |
| gap40, A008과 동일한 DLL | 53 | 32 | 38 | 혼합 일부 전달, 처음 네 구간 미해결 |
| warm40, 첫 포커스 때 무음 1회 추가 | 52 | 9 | 10 | 악화되어 제외 |

gap40은 두 채널이 스트리밍 중이고 실제 안내 블록을 처리한 뒤 최대 400 ms만 빈 구간을 연결한다. 대기 중인 PCM·헤더·재시도가 없을 때만 20 ms당 최대 한 번 무음을 제출한다. 추가 ACK, 늦춘 안내, 밀린 무음 재생은 없다. 포커스 상실·STOP 때 취소한다. 첫 12개 유음 쓰기의 양의 피크는 2762였으나 뒤따른 믹서 채움의 첫 네 구간은 0~1이고 이후 구간은 2760에 도달했다. 구간별 피크는 리샘플링과 링 버퍼를 거쳐 같은 프레임임을 보증하지 않는다. 23회 영상 ACK, 안내 12회, 후방 복귀, 터치, 정상 종료와 지도 복귀를 확인했다. 호스트 Realtek 출력이 음소거라 재생을 건너뛰었다. 스피커 출력과 첫 음절은 미검증이다.

| 로컬 로그 | SHA-256 |
|---|---|
| fill.log | b0c91d583060636b9e80ef05327e756f02b1d6251b8f7b6d755c4c980255bf44 |
| gaprun.log | c2ea39bcadb634f033cddfb1095ed4d2c6283dae0eb41aad194f09fabf4063fc |
| warmrun.log | fae9522e324f535382b0d2501953e5bc55d967adaeb9f5f3f8f0334ce77b093b |

## ARM과 API 모형

- 관련 회귀 51건 통과. 별도 DSP 관찰 모형은 단일, 300프레임, 합성 30분, 정체·세대·시간 역행·tick 래핑·메모리 하한·후방 회수를 검사했다. 완료 통지가 없어도 독립 호출로 시간 초과를 검출한다. 측정값은 제출부터 독립 복사까지이며 실제 표시 FPS와 구분한다.
- 동일한 링크 DLL에 임시 TLS와 모의 WinMM을 사용한 두 실행에서 각각 영상 12개, 유음 블록 46개와 무음 7개, GOODBYE를 확인했다. 8192바이트 음악 15개는 일반 읽기 60회와 강제 단축 255회에서 같은 결과였다. 전체 읽기 356/636회, 추적 최고 3,383,078바이트, 추적 잔량 0. 별도 C 모형 1000회에서 32,000블록, 640초 분량을 검증했다. 실시간 장기 청취와 구분한다.
- Bluetooth 모의 8세션은 각각 영상 12개, 터치 6개, USB 포커스 요청 거절 4회, WaveOut 0회, 입력 형식 질의 1회였다. 세션 할당 잔량 0, 최고 3,270,146바이트. 설정 모형은 버튼 10개, 경로 2개, 가속값 4개, 자동 실행 및 쓰기·flush·재독 실패를 검사했다. 실차 A2DP·HFP, 별도 알림 혼합과 차량 경고 우선권은 열려 있다.
- 동일한 800×480 Baseline L3.1 4프레임의 I420 결과가 일치했다. 정수 FFmpeg는 ARM 명령 훅 30,949,615회, 프레임 후 최대 3,171,888바이트, NEON 진입 64,277회였다. h264bsd는 72,940,189회, 1,489,538바이트였다. 두 구현 모두 추적 잔량 0이다. 실제 CPU 부하와 목표 30 FPS 달성 여부는 알 수 없다.
- 일회성 등록 빌드에서 지문 3종 불일치와 만료 1초 초과, 핸드셰이크 중 UTC 변화 −1/+3600/+86401초를 거부했다. 만료 시각과 같은 초는 허용했다. 별도 CE 6 ARM 사전 검사기 SHA-256 `9b535eb0ac7abd703d19acae406c8e2dfa209eb196dc5f30249d930fabb7a31f`. 원본 119개 조사 전후 UTC와 GetTickCount를 비교한다. 2026~2044 달력, 2초~30분, 편차 ±2초, DiskA 여유 하한 88,018,944바이트다. 시간 경계 19건 중 정상 4건·거절 15건을 검증했다. 일부 GNU 런타임 객체에서 wchar_t 폭 4/2 링크 경고가 있었다. 실기 ABI와 RTC 지속성은 미확인이다.

## 재현

Windows의 저장소 루트에서 기존 Ops 환경을 사용한다. 아래 경로의 검증본은 덮어쓰지 않는다. 빌드는 새 출력 이름으로 수행한다. 패키지와 OEM 주기는 빈 전용 작업 위치에서만 한 번 실행한다. 이미 생성된 결과는 읽기 전용 감사로 확인한다.

```powershell
. ../Ops/Enter-GD13MY.ps1
$env:PYTHONPATH+=";$PWD/tests"
$py=$env:GD13MY_PYTHON
$work="D:/GD13MY-Dev-Interim/Workspace/astra40"
$deps="$env:LOCALAPPDATA/i30-gd13my/aare-build"
& $py -B tools/build_ce_usb.py --compiler $env:GD13MY_HOME_CC --rom-exports $env:GD13MY_HOME_EXPORTS --bearssl-source "$deps/bearssl-0.6" --h264-source "$deps/h264bsd" --device-build --runtime-acceleration --night-sensor --audio-playback --audio-capture --aoa-manufacturer Hyundai --directdraw-output --neon-bgra-opt-in --video-worker --usb-guidance --playback-four --join-20 --bounded-exit --ordered-return --pair-multiblock --media-burst --pcm-window --contact-release --media-rejoin --prompt-gap "$work/rebuild"
& $py -B tests/oasis40_worker.py
& $py -B tests/oasis40_clock.py
& $py -B tests/oasis35_identity.py $deps --gap40
& $py -B -m unittest test_ce_audio_preemption test_terra_ce_mix_wire test_terra_duck_wire test_terra_rear_wave test_terra_pc_pcm_oracle test_terra_shared_pcm_oracle test_guidance_build_guard test_guidance_services
& $py -B tests/oasis39_chain_arm.py build/oasis39-chain/i30ddraw.dll build/astra30-fix/i30ddraw.dll
& $py -B tools/verify_ce_arm_decoders.py ../Workspace/accel7/decoder3.elf "$work/gap-worker" --rom-exports $env:GD13MY_HOME_EXPORTS --count
& $py -B tools/oasis40_cycle.py --verify
```

패키지 생성기는 tools/oasis40_package.py, 새 가상 설치·복원은 tools/oasis40_cycle.py --cycle, 기존 기록 감사는 --audit이다. 호스트 캡처는 검토된 합성 WAV만 허용한다. 시험용 PC 프로그램을 설치 트리에 넣지 않는다.

## OEM 설치 기록을 재생한 가상 폰

설치 준비·적용·무매체 부팅 저널을 tools/oasis40_cycle.py의 JOURNALS 순서대로 검증한다. 설치한 세 DLL의 바이트를 다시 확인한다. 실행 파일을 교체하지 않는다. 시험 인증 자료와 경로 설정은 휘발성 RAM에만 넣는다. 순정 GL과 NAVI 시작 보조, 터치 보정, 가상 카메라·라디오·Bluetooth를 쓰는 PC 환경이다. 실제 차의 기동 시간 또는 카메라 전환 시간을 추정하지 않는다.

| astra40 로그 | 조건 | 관찰 | SHA-256 |
|---|---|---|---|
| usb1.log | 수동, USB, D, PC 시각 | 영상 23/23 ACK, 안내 12, 터치·후방, 재생 재개, 연결 유지 중 GOODBYE와 지도 복귀 | 908798621a68bb98694cbdd103f0bb63f74a40d0f63488e0213675e113dda86d |
| bt1.log | 자동, 순정 BT, PC 시각, 메뉴 조작 없음 | 영상 19/19 ACK, 채널 6 미공고, USB 음악 0, 터치·후방과 분리 후 지도 복귀 | d9d8f4022a531505764cde466afd059d9e16e0253a3dabc905f4f11e5ac43e82 |
| clock1.log | CE 기본 시각, PC 시각 미공급 | UTC 일수 584754, 잘못된 UTC 거부, 서비스 탐색·영상·음악 0 | f89d3ca248a32eb0c89f05c54766c82aebdc530b32ad7f649c9b7962fe22d2e4 |

usb1은 800×480 UYVY 합성 평면 1개를 확인했다. 동시 혼합 창 53/32/38, 호스트 400/450/1200/800 Hz 검출 5/13/4/12. 초기 유음 12개 구간에서 믹서 채움 85건을 관찰했고 매핑 오류는 없었다. 첫 네 구간의 최대 양의 샘플은 1, 다음 여덟 구간은 2760이었다. 따라서 전체 클립에서 혼합이 검출되어도 첫 안내 검사는 **미통과**다. 영상 ACK는 표시 FPS가 아니다.

기존 결과는 유지하고 재현이 꼭 필요할 때 새 이름을 쓴다.

```powershell
& $py -B tools/oasis32_guest.py virtual-usb-new --a008 --dd-chain --active-rear --goodbye
& $py -B tools/oasis32_guest.py virtual-bt-new --a008 --auto-bt --strict
& $py -B tools/oasis32_guest.py virtual-clock-new --a008 --ce-clock
```

## 등록형 빌드와 Samsung 연결

등록형 빌드에 한해 인증서 지문 출력과 평문 핸드셰이크 추적을 제외했다. 경고 처리에 필요한 TLS 레코드 경계와 암호화 여부, BearSSL의 체인·유효기간·리프 지문 검증은 그대로 유지한다. tests/oasis35_identity.py의 같은 CA가 발급한 다른 리프 시험은 파일의 등록 지문이 원래 값인 상태에서 거부됐다. 정상과 거부를 합쳐 10건을 확인했다. 미등록 PC용 A008의 i30usb와 i30nav를 새 폴더에 재빌드해 기존 해시와 일치함을 확인했다.

기존 비공개 PC 시험 자료의 원본을 보존했다. 실제 Samsung을 연결한 첫 시도에서는 인증 전에 실패 화면을 보고 순정 메뉴로 복귀했다. 두 번째에는 04e8:6860에서 18d1:2d01로 전환하고 TLS 1.2 응답을 받은 후 BearSSL 62로 거부했다. 기존 성공 기록에서 확인한 수신 리프와 이번 수신 리프의 지문이 다르다. 오류 번호만으로 CA 체인 성공을 단정할 수 없다. 실패 뒤 연결 중 화면에서 돌아가기를 눌러 순정 메뉴로 복귀했다. 실폰에서 인증서가 달라진 원인은 미확인이다. 로그 원문과 실제 지문은 공유하지 않는다.
