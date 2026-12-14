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
