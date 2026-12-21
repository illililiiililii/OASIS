# OASIS 43 · 무설치 진단과 A009 지연 분리

2026-12-21 · GD13MY.KOR.SOP.00.061 · 기준 cfc6a92 · 도구 831e7ae · PC 시험 cc50fa8

A009와 기존 이미지·저널을 보존했다. A010 동결, 물리 USB 쓰기·실기 실행·설치·DSP 제출은 승인되지 않았다. [단계별 현장 절차](../oasis40/FIELD.md)와 [수치 및 SHA-256](audit.json)을 함께 본다.

## 산출물과 동작

로컬 `D:\GD13MY-Dev-Interim\Workspace\astra43` 아래 `kit43\USB\OASIS43` 및 `OASIS43-PC-HOLD.zip`. ZIP SHA-256 `ae3076e7bb66eaf161842668c8cf8eb99ec9ce6d0a01b741a07d2239003e1e99`. 자체 제작 진단 3개, 일회용 로그 3개와 라이선스 3개만 있다. 자동 실행, 설치기, 인증 자료, 외부 통신, 드라이버 IOCTL은 없다. 개인 PC 시험용이며 원본 펌웨어와 빌드 바이너리는 저장소에 올리지 않았다.

| ARM EXE | 바이트 | SHA-256 |
|---|---:|---|
| gate0_probe.exe | 67,584 | `60700dc827f6669cfb3745d3f6f8708d9c44aa3baeca445857d3abc9e581cebc` |
| sw_decode_bench.exe | 2,798,080 | `3db0751c01753811f20e2ffb586af033437ad2f10933e11d767c910fe169ddff` |
| stock_dmb_dsp_probe.exe | 832,512 | `260eec1a47bd6f22629b6a7a56fcd0497ec53f29cd5c8d257a79d45cae24b5fb` |

[공통 코드](../../../../src/ce/gates/gate.c)는 현재 실행 경로 `\DiskB\OASIS43\<이름>.exe`, DiskA와 분리된 Store, USB 비트, 내장·시스템·부트 등 제외 조건을 확인한다. 장치 이름·논리명과 StoreMgr 결과를 함께 쓴다. 세션 중 매체 교체 금지. 새 로그의 원문과 길이가 일치할 때만 해당 기존 파일을 독점 개방해 뒤에 쓴다. 구간마다 WriteFile 길이, FlushFileBuffers, 같은 핸들 재독을 확인한다. 전원 장애 내구성은 보장하지 않는다. 종료 코드 80 위치·볼륨, 81 개방, 82 사용한 로그, 91 쓰기·동기화·재독, 92 닫기, 20 검사 실패, 1 불완전, 0 수행 완료. 화면이나 UART에 결과를 남기지 않는다.

- [Gate 0](../../../../src/ce/gates/gate0_probe.c)는 OS·CPU·NEON OS 보고, 가용 RAM, 두 번의 로컬/UTC·시간대, Launch 항목, Toolhelp 프로세스와 창 클래스, BuiltIn·Active 드라이버, 저장소·파티션 수·장착명·용량, `\DiskA\Application` 파일별 SHA-256을 수집한다. 경로 260자, 깊이 10, 방문 2,048개, 512 MiB, 검사 시점 기준 10분 제한이다. 읽지 못한 항목은 별도 확인한다. 파일이 열려 있거나 변경 중이면 불완전할 수 있다. 공백·비ASCII 등은 %와 UTF-16 네 자리로 표기한다. 미장착 파티션 내용과 실제 부트 순서를 조회하지 않는다.
- 실칩 식별·클럭·VRAM·픽셀 형식은 공개된 레지스트리 단서까지만 기록한다. 동작 클럭, NEON 실리콘 유무, DirectDraw 런타임 지원, RTC 레지스터·GPS 동기화를 직접 확인하지 않는다. `utc=unverified`는 달력 연도만 통과했다. 근거가 없으면 미확인이다. 드라이버 개방이나 하드웨어 명령으로 보완하지 않는다.
- [SW](../../../../src/ce/gates/sw_decode_bench.c)는 고정 H.264 800×480 12 AU를 h264bsd와 정수 FFmpeg 7.1.1로 ABBA 순서에 따라 비교한다. ARM926EJ-S, soft float, NEON·VFP 미사용. I420 및 UYVY의 독립 기준 CRC를 매 프레임 확인한다. 첫 쌍의 프레임별 시간, 모든 GOP의 총 복호·변환 틱, 스레드 시간·idle·할당량·최소 가용 메모리를 기록한다. 8 MiB 디코더 힙 한도는 전체 프로세스 RAM과 다르다. 12장마다 열고 닫아 해제 누락을 검사한다. 연속 단일 세션과 차량 발열 한계는 별도 과제다.
- [DSP](DSP.md)는 순정 부품 확인과 OASIS의 일반 RAM 검사만 한다. `END OK`는 dry-run 성공이다.

## PC 검증

[Unicorn 시험](../../../../tests/gates43_arm.py)에서 최종 PE 3개를 .061 ordinal과 맞춰 실행했다. 내부 경로, 비USB·별칭, 로그 없음·재사용, 짧은 쓰기, flush 실패, 재독 불일치에서 중단했다. 모의 APP의 `abc` 해시와 잘린 읽기, 두 도구의 저메모리, LONG.RUN과 STOP 동시 지정도 검사했다. 장시간 완주 결과는 없다. ARM 링크 시 newlib enum/wchar 폭 및 libnosys 미구현 시스템 호출 경고가 남는다. 파일·시간은 CE API를 쓰고 기본 벡터가 실행된 범위만 검증했다.

[WinCE 게스트](../../../../tools/gates43_guest.py)는 OASIS 29의 빈 APP 이미지로 Explorer에 진입했다. 첫 시도는 가상 MUSB의 미지원 mode 1 TX에서 CSW 시간 초과가 났다. 새 시험기에서만 한정된 WRITE10을 실제 게스트 RAM의 512 B 패킷으로 복사하고 해당 LBA를 RAM으로 재독했다. 원래 USB 모델과 A009는 유지했다. `guest2`에서 세 PE 진입, 가상 USB에 남은 문자열과 종료 표식을 확인했다. 섹터 관찰본이며 물리 매체 재장착 검증은 아니다.

- Gate 0는 Explorer 포함 프로세스 7개, DSP1·VID1·DMB1, DiskA 3개 볼륨, USB DSK2 512 B 섹터와 32 KiB 블록, 1601년 시각을 기록했다. APP 0개여서 PARTIAL이다. 실제 APP 및 무설치 진입은 미확인이다. 게스트 부팅·보정이 포함된 설정 파티션의 휘발성 변경 4섹터, APP·지도 각각 0, 디스크 오류 0이다. 보정 파일 쓰기는 첫 EXE 진입 전에 보였다. 4섹터 전부의 주체는 특정하지 않았다. 진단 코드의 내부 쓰기 API 경로는 없다.
- SW는 48/48 프레임의 두 CRC 통과, 네 번 모두 종료 후 heap 0이었다. 아래 값은 32M 가상 시간 단위를 쓰는 에뮬레이터의 QPC 32768 Hz 기준이다. CPU 비율에는 CRC가 포함된다. 복호·변환 FPS에는 CRC, LCD, USB, TLS가 빠진다.

| 게스트 | 복호 ms/장 | 변환 ms/장 | 복호 FPS | 변환 포함 FPS | 관측 힙 최대 B | 스레드 % |
|---|---:|---:|---:|---:|---:|---:|
| h264bsd | 303.274 | 116.943 | 3.297 | 2.380 | 1,486,184 | 95.77 |
| FFmpeg | 167.442 | 85.965 | 5.972 | 3.946 | 3,208,056 | 98.17 |

첫 h264bsd 변환에 큰 초기 비용이 포함됐다. 실차 30 FPS 달성 여부와 디코더 선택은 Gate 1A 실측까지 미정이다.

## A009의 PCM과 PHONE

[기존 실폰 로그](../oasis42/metrics.json)와 [새 합성 시험](../../../../tests/gates43_flow.py)을 분리했다. 삼성폰을 새로 연결하지 않았다.

- `soak42`의 405개는 **후방이 없던 FM 전환 세션**이다. 48 kHz 16비트 스테레오, 8,202 B에서 헤더 10 B를 빼면 2,048 샘플 쌍이다. 총 3,317,760 B, 17.280초다. 첫 DATA부터 끝 DATA까지 게스트 51.413초, 호스트 169.663초다. 404개 PTS 차이의 합은 µs 환산 117.760초, 중앙값 298.954 ms, 390개가 80 ms 이상이다. 하나의 연속 실시간 PCM 큐로 가정할 근거가 없다.
- 32768 Hz 기준 포커스 요청 1이 8회, 채널 4 START 18457700, 첫 음악 18488014, FM 19607213, 포커스 반납 19645489→19646875, 화면 양보 19647617, 마지막 DATA 20172709, 음악 STOP 20173236 순서다. 양보 뒤 146개, STOP까지 16.041초, 추가 Wave 쓰기 0이다. 이 구간에는 영상 메시지가 없어 영상 ACK 대기만으로 설명되지 않는다. 성공한 호스트 읽기 대부분은 즉시 끝났다. 폰 내부 송신·호스트 선행 큐 깊이와 실제 송신 ACK 시각은 당시 계측하지 않았다.
- 별도 후방 실패 중 `early42`는 음악 STOP 뒤 이전 영상 DATA 3개를 처리한 뒤 영상 STOP이 복귀 승인 5.597초 후에 도착했다. [기존 5초 재승인 및 8초 제한](../oasis42/README.md)을 유지했다.
- 합성 시험은 고정된 A009 PC worker, 임시 상호 인증, 실제 ARM 수신·TLS·AAP를 사용했다. 이미 포커스를 회수한 음악 세션에 같은 405개를 공급하고 32번째에 영상 1장, 50개마다 포커스 요청, 끝에 음악 STOP과 ping을 넣었다. 호스트 수신 요청에 맞춰 기한을 지키는 단일 공급자다. 늦어지면 순서를 유지하고 따라잡는다. 게스트 ms는 이 시험에서 호스트 경과와 연결한 모형이다.

| 목표 배속 | 호스트 시작→pong s | 최대 공급 지각 ms | 영상 공급→ACK ms | STOP 공급→pong ms |
|---|---:|---:|---:|---:|
| 0.25 | 68.970 | 69.82 | 228.242 | 20.731 |
| 0.5 | 34.498 | 196.73 | 267.794 | 22.934 |
| 1 | 17.288 | 274.41 | 300.698 | 36.776 |

각각 IN 1,657건, 채널 3 ACK 1회, 포커스 상실 응답 9회, 회수된 채널 4의 신규 크레딧 0건이다. [late_audio](../../../../src/ce/ce_aa_projection.c)는 회수된 이전 세션 DATA를 검사한 뒤 출력·추가 크레딧을 주지 않는다. 정상 스트림은 별도다. 1배속 추가 계측에서 화면이 가려져도 영상 1장에 h264bsdDecode 9호출 후 ACK가 왔다. 이 호출 수는 프레임 수와 다르다. 동기식 시험 스케줄러에서 영상 처리가 공급 지각을 만들었지만 영구 정지나 ACK 상호 대기는 재현되지 않았다.

영상 투입 없이 출력 회수 후에는 405개·IN 1,621회·대기 API 확인 5,791회·추가 복호와 Wave 출력 0회, 8.106초에 409,281 B/s였다. 별도 12개 명령 훅 시험은 패킷 간 ARM 명령 슬롯 중앙값 657,475, 훅 포함 호스트 초당 632,456슬롯이었다. 훅 비용이 크다. 전체 WinCE의 스케줄러 전환율이나 실제 CPU 속도로 변환하지 않는다. 기존 게스트에서는 타이머, 수신 카운터, 화면과 STOP이 진행했다. 수신 경로 단독으로는 1배속을 감당했다. 전체 게스트 처리량과 지연된 제어가 주요 단서다. 실제 폰 역압·스레드별 대기 기여는 미확정이다. 스트림, ACK, 장치 코드와 시간 제한은 변경하지 않았다.

[PHONE 순정 대조](../../../../tools/gates43_phone.py)는 A009·AA·USB 없이 가상 BT를 썼다. 부팅 초기에는 대조군 FM도 늦어져, 내비 초기화 이후 17016001틱부터 PHONE→FM→PHONE→MEDIA를 14 게스트 초 간격으로 실행했다. 두 PHONE 요청 모두 SysMag의 `BT NOT BT Complete`로 거절됐고 화면 해시가 유지됐다. FM과 미디어는 각각 바뀌었다. MICOM 요청은 도착했다. GDDPComH 0x11e68은 btHAbigP를 시작한다. 순정 btHAbigP에서 먼저 Data Abort가 있었다(복귀 0x33b60, BVA 0). UART 시작 1회, RX 9 B, TX 0 B로 [가상 Parrot](../../../../tools/gd13my_bluetooth.py)은 페어링·HFP를 재현하지 않는다. [이전 예외 없는 대조](../../../testing/GD13MY_NATIVE_ICONS.md)도 같은 초기화 조건에서 거부됐다. 순정 BT 준비 실패가 직접 원인이다. 예외가 유일한 원인이라는 증거와 A009 당시 동일 예외의 증거는 없다. 실물에서 초기화·연결·통화와 화면 복귀를 확인한다.

## 재현

기존 Repo PowerShell 환경에서 `. ../Ops/Enter-GD13MY.ps1` 후 PYTHONPATH에 tools, src, tests를 포함한다. 아래 이름은 매번 새 작업 폴더로 바꾼다. 기존 사본을 덮어쓰지 않는다.

```powershell
$py = $env:GD13MY_PYTHON
$w = '../Workspace/astra43'
& $py -B tools/build_gates43.py kitNew
& $py -B tools/gates43_verify.py "$w/kitNew"
& $py -B tests/gates43_arm.py "$w/kitNew/USB/OASIS43"
& $py -B tools/gates43_guest.py kitNew guestNew
& $py -B tools/gates43_phone.py stockNew
& $py -B tools/gates43_verify.py --recovery
& $py -B tests/gates43_flow.py "$w/ratesNew"
& $py -B tests/gates43_flow.py "$w/slotsNew" --slots
& $py -B tests/gates43_flow.py "$w/capacityNew" --capacity
& $py -B tools/gates43_metrics.py ../Workspace/astra42/soak42.log "$w/ratesNew/0.25.json" "$w/ratesNew/0.5.json" "$w/ratesNew/1.json" "$w/slotsNew/0.json" "$w/capacityNew/0.json"
```

게스트 시험은 별도 터미널에서 `guestNew/oem.live.png`와 `*.usb`를 확인한다. 자동 Gate 0 종료 후 해당 화면에서만 `panel.txt` 끝에 ASCII 명령을 한 줄씩 추가한다. DSP는 `tap 411 71`, `tap 18 12`, `tap 35 34` 순서다. dry-run 종료 후 SW는 첫 좌표를 `560 71`로 바꾼다. 각 동작 사이에 화면 변화를 확인한다. 최종 로그 뒤 `stop`을 추가한다. 숫자 좌표는 이 가상 화면에만 적용한다. `tools/gates43_results.py`에 개별 로그 사본 경로를 인자로 주면 종료·CRC·힙 및 평균값을 확인한다. `--ack`는 1배속 영상 ACK 시점의 복호 호출 수 전용이다. `audit.json`의 합성 마지막 행이 그 대조다.
