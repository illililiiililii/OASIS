# 47 · 무설치 조사 키트와 재현

[현장 체크리스트](../oasis40/FIELD.md)가 우선한다. 모든 자료는 PC 작업 폴더에만 있다. 주말 조사 준비와 현장 실행 승인은 구분한다. 설치·실물 USB 작성과 삽입·물리 제출 HOLD.

## 고정된 파일

앞 세 ZIP은 `Workspace/astra47/field47`에 있고 SW46은 `Workspace/astra46`에 있다. 개발용 영상 DLL은 이 경로에 포함되지 않는다. [크기·가져온 API와 해시](gates.json)

| 프로필 | EXE SHA-256 | ZIP SHA-256 |
|---|---|---|
| gate0_probe | `eb69e282da7b0bf57181a82a12622a4946abae31e0c14855e3e7fd09f155071b` | `6a125e88acdbe6bf04638c11cb17fb70d1c1459db9ddcd3a5dd5037a628af698` |
| ddraw_caps | `35f83c13cd654ef71807795d8fbadd146cbc4ba8d03a05c60bb09b141ba85857` | `9d9c1f51ae139f28e66bb8acb009cc96a5a438f5987161acc1fdf32599071672` |
| wave_caps | `ddbf2dcbbd1ddf96eb1f2d75f22e7675bd1438c026d430c5a70354fbefb48e94` | `e8e2eaa415c03701be8d8bc65c9551dc6262a8edc9e56a3a088da6aa236c1970` |
| sw_decode_bench | `69c4d245b9f47b4da0c505b058de03a96b8fab67d93ebe81f094a8fc5a00438f` | `cd71a8cee836c6d8be7b1234154691aa518cc02510739a6e4424c1cb192b433a` |

- [Gate 0](../../../../src/ce/gates/gate0_probe.c)에서 CPU·OS·시각·프로세스·드라이버·저장소에 RAMFS와 시스템 메모리 분할, BootVars·FAT 드라이버 설정, 조사 스레드 퀀텀과 QPC를 추가했다. CPU 클럭과 SoC는 노출된 식별 정보만 수집한다. 장치 핸들·원시 FAT 접근·IOCTL 없이 RBMedia의 물리 연속 배치와 세부 FAT 종류를 확인할 수 없다. `block`은 CeGetVolumeInfoW의 보고값으로 유지한다.
- 순정 APP 119개 중 111개가 Application, 7개는 Shared, 하나는 DiskA 루트의 model.bin이다. 지정한 두 트리와 model.bin만 읽는다. 인증 확장자와 기존 피어 지문 파일은 이름만 기록한다. 다른 위치와 이름을 임의로 탐색하거나 민감 파일 본문을 출력하지 않는다. [회수 로그 대조](../../../../tools/gates47_results.py)는 119개·합계·중복·누락·변경·추가와 주요 두 해시를 판정하며 설치 권한을 주지 않는다.
- [공통 경로](../../../../src/ce/gates/gate.c)는 실제 장치 구분과 새 티켓 확인 후 DiskB의 기존 로그만 갱신한다. `install.a` 부재 확인에 실패하면 두 번째 단계로 진입하지 않는다. 로그는 동기화 후 되읽는다. 내부 파일 생성, Temp·RAMFS 로그, 영구 레지스트리 쓰기, 미검증 IOCTL을 추가하지 않았다. 링크 시 일부 GNU 런타임 객체의 wchar_t·enum 형식 경고가 남았다. 해당 복사·초기화·비교 호출은 바이트 버퍼와 길이를 전달한다. CE 구조 크기와 동작은 별도로 검사했다.
- [DirectDraw](../../../../src/ce/gates/ddraw_caps.c)는 CE6 vtable 9·10·11, 128 B Caps와 108 B 표시 모드, 최대 64개 코드로 제한한다. [WaveOut](../../../../src/ce/gates/wave_caps.c)은 최대 16개 장치와 84 B Caps만 조회한다. 객체·드라이버가 초기화될 수 있어 두 EXE 모두 별도 승인 대상이다. 실제 표면이나 음향 스트림은 생성하지 않는다.

## 검증

1. [ARM/API 모형](../../../../tests/gates47_arm.py)에서 새 EXE 3종 각각 잘못된 실행 위치·비USB·별칭·티켓 없음·재사용·짧은 쓰기·동기화 실패·재독 실패·마커 존재·마커 불명을 거부했다. 혼합 대소문자 PEM 이름 제외, APP 읽기 실패, DirectDraw 생성 실패·과대 목록·정리와 WaveOut 과대 개수도 시험했다.
2. [매체 회귀](../../../../tests/gates47_results_test.py)는 ZIP 4개를 검사했고 설치 트리거·다른 EXE 등 15개 혼합 ZIP을 거부했다. 순정·A009·RBMedia 불일치·중복·절단 로그를 합성해 검증했다. 실물 APP 119개 일치 판정은 회수 뒤 가능하다.
3. .061 PC WinCE의 빈 APP Explorer에서 최종 Gate 0 EXE를 수동 실행에 해당하는 패널 입력으로 시작했다. `Workspace/astra47/probe3/4000.usb`에 마커 부재, RAMFS 가용 946,176 B, QPC 32,768 Hz, 최소 관측 간격 1틱, 조사 스레드 40 ms, BootVars의 system.hv·Flags 3이 기록됐다. 0개 파일로 `END PARTIAL`이 나왔고 대조기는 119개 미일치로 처리했다. 쓰기 오류 0, 내부 휘발성 오버레이 섹터 수는 DiskA 0, DiskA2 0, DiskA3 4다. 마지막 4개의 기록 주체를 특정하지 않았다. 게스트 OS 전체의 무기록을 주장하지 않는다. DD·Wave 조회는 ARM 모형에서만 실행했다.
4. [기존 저널](../../../../tools/gates47_manager.py)을 읽기 전용으로 합성했다. [기록](manager.json)에서 순정 관리자 495,104 B가 A009 적용 시 496,128 B로 교체되고 새 파일 969개 섹터 전부가 기록됐다. 다음 콜드 단계의 해당 파일 데이터 재기록은 0개다. [기존 시작 경로 편집본](../../../../tools/oasis32_wake.py)의 해시와 일치한다. 복구 수단을 판단할 때 관리자 고장 가능성을 포함한다. 정상 설치·복원 시험은 반복하지 않았다.

## PC 재현

기존 GD13MY 셸에서 저장소 루트를 사용하고 `tools`와 `tests`를 PYTHONPATH에 둔다. `python`은 프로젝트 가상 환경의 인터프리터다. 스크립트의 단언문을 활성화한다.

```powershell
python -B tests/gates47_arm.py field47
python -B tests/gates47_results_test.py
python -B tools/gates47_manager.py
python -B tests/oasis47_context.py
python -B tests/oasis47_planes.py
python -B tests/oasis47_video.py
python -B tests/oasis47_preempt.py
python -B tests/oasis47_compare.py
```

새 키트는 `python -B tools/gates47_media.py build <새영숫자ID>`로만 재생성한다. 가상 Explorer만 다시 확인하려면 별도 새 실행 ID로 `python -B -c "import gates43_guest as g, sys; sys.exit(g.main(gate47=True))" field47 <새실행ID>`를 사용한다. `END PARTIAL` 또는 `END OK`까지 로그를 확인한 뒤 해당 PC 실행의 `panel.txt`에 `stop` 한 줄을 추가한다.

AA 개발 빌드에는 [가상폰과 같은 플래그](../../../../tests/oasis35_identity.py)의 `build_enrolled`에 `integrated=True, a009=True, dev47=True`를 사용한다. PC 실폰용은 기존 비공개 `astra41/offline.json`을 사용했다. 출력 접두사를 `trial2`로 지정한 명령을 아래에 기록한다. 기존 출력이 있는 곳에서 재빌드하지 않는다. `--a009`는 코드 기반 선택이며 OEM 포장 단계가 없다. 기존 빌드의 호환 옵션과 별개로 세션은 소프트웨어 GDI로 고정한다.

```powershell
$deps = "$env:LOCALAPPDATA/i30-gd13my/aare-build"
python -B tools/build_ce_usb.py --compiler $env:GD13MY_HOME_CC --rom-exports $env:GD13MY_HOME_EXPORTS `
  --bearssl-source "$deps/bearssl-0.6" --h264-source "$deps/h264bsd" `
  --device-identity ../Workspace/astra41/offline.json --device-build --runtime-acceleration `
  --night-sensor --audio-playback --audio-capture --aoa-manufacturer Hyundai --directdraw-output `
  --neon-bgra-opt-in --video-worker --usb-guidance --playback-four --join-20 --bounded-exit `
  --ordered-return --pair-multiblock --media-burst --pcm-window --contact-release --media-rejoin `
  --prompt-gap --a009 --dev47 ../Workspace/astra47/trial2
```

승인된 PC 시험폰이 정상 USB 상태일 때만 `python -B tools/oasis47_phone.py --samsung`을 수동으로 실행한다. 이 도구는 최종 DLL과 코덱, ROM, 시계 모형을 해시 대조하며 실제 차량에 연결하지 않는다. 가상 이미지의 파일 변경은 RAM에만 적용한다. 기존 액세서리 모드를 강제 초기화하거나 자동 재삽입하지 않는다.
