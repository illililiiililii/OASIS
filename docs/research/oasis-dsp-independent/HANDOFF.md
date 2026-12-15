# OASIS 순정 DSP 독립 검증 · 중간 인계

기준: Astra `01c74b2`, Terra `962483e`. 순정 ROM이나 Astra 작업 트리를 변경하지 않았다. WinCE는 Astra가 점유하고 있어 새 게스트를 실행하지 않았다. 재현 대역은 실제 DSP 응답이나 디코딩 성공이 아니다. 원본 SDK·펌웨어는 저장소에 포함하지 않는다.

## 새 반례: 성공 응답과 픽셀 완결은 다르다

`tools/oasis_stale_reply_probe.py`는 01c74b2의 `tools/verify_ce_vid1_video.py` ARM PE 실행기에 **성공 메타데이터를 돌려주되 출력 표면을 갱신하지 않는** 장치 대역을 붙인다. 대역 내부의 시험용 쓰기는 ARM으로 복귀하기 전에 원래 버퍼로 되돌려, 관측 가능한 출력 갱신이 없도록 한다. RC5 `release-worker/i30usb.dll` SHA-256 `7f5adec6d25d45ad926c5cf96465a1a44895dd56da7a62deb191aa28431e96d2`; 서로 다른 AU 3개에서 push 반환 1 세 번, 표시 표면 세 번 모두 SHA-256 `0c5cc90b079d0d9c1ded1376357d23a9782a704a83e01731f50ccd162e246492` (모두 0, 320×240×2)이다. [원본 결과](RAW_LOGS/stale-reply.json). 성공 메타데이터와 슬롯만으로 화면에 새 프레임이 완성됐다고 입증할 수 없다는 반례다. 실제 DSP가 거짓 성공을 낸다는 증거가 아니다.

코드 `src/ce/experiments/ce_dsp_video.c` 510–552는 BOOL, status, 슬롯 확인 후 프레젠터에 output.va를 넘긴다. `I30_VID1_KNOWN_STREAM`의 고정 벡터 검사는 별도 옵션이며 실기/임의 영상에 대한 일반 완료 증명이 아니다. 순정 bridge의 큐 미게시·이전 응답 합성 반례는 Astra `dsp15.md`에 별도 기록됐다. 권고: 픽셀 완결, 캐시 가시성, DSP·디스플레이 양쪽 반환을 확인할 때까지 해당 경로는 격리하고 소프트웨어 폴백. 정지 화면의 동일 픽셀을 무조건 장애로 판단하지 말고 입력 번호와 독립 참조 벡터 및 완료/fence를 함께 대조한다. 실기용 코드 변경 없음.

## 에뮬레이터 장치 경계

`tools/oasis_mmio_probe.py`는 Astra 코드의 `gd13my_mmio.boot_devices`를 부팅 없이 생성해 Mailbox와 IVA2 MMU가 각각 `ResetBank`임을 검증했다. 임의 워드에 두 값을 연속 기록하면 이후 두 번의 읽기 모두 두 번째 값이며, reset 완료 비트 외 FIFO 소비·DSP IRQ 인터페이스는 없다. [결과](RAW_LOGS/mmio.json), 해당 `gd13my_mmio.py` SHA-256 `d9cd49194b27345efca14feb2a203d2c436aad2bb8ca3f107e4ba9cd4f072476`. 이는 객체 수준 시험이지 특정 레지스터가 실제 FIFO 동작해야 한다는 하드웨어 시뮬레이션은 아니다. 소스에서 IVA RAM은 ARM Unicorn에 매핑되지만 별도 C64x+ 실행 루프는 확인되지 않았고, DSS `gd13my_display.py`는 메모리 UYVY를 호스트로 합성하며 GOLCD 즉시 반영, scanout IRQ 부재라고 명시한다. 성공 UI나 로드된 DSP 이미지와 실제 DSP 연산·DMA·캐시 완결을 구별해야 한다.

Astra guest15b 원본에서 DSP 전송 전 공유 포인터 부재는 실측이다. 그 원인을 동일 실행에서 독립적으로 다시 측정하지 않았으며, DSP 생존 handshake 무응답과 allocator 실패 등은 각각 가능한 조건이다. 에뮬레이터의 DSP 실행·IRQ·MMU 기능 부재는 실기에 그대로 적용되지 않는다. 단순히 AA에서 `VID_INIT`을 한 번 더 호출하거나 주소·응답을 강제로 삽입하는 것은 올바른 초기화나 소유권을 증명하지 않는다.

## 호출 계약과 공식 문서 대조

기존 순정 정적 주소 재검토: LibMMCodec DECINIT `0x115a88` → `videodev` `0x10009e00` → `0x1000af64`, 입력 556바이트·별도 출력 4바이트 → 내부 `0x0a00`, `0x0b00`, `0x0b01`, `0x0802`; videodev `0xa68c`에서 DSP1 `0x228080`, 12바이트 기술자로 전달. 순정 DSP 응답 포인터와 XDM의 ID 배열은 다른 ABI다. 파일명이 VID1인 스트림 드라이버와 DSS VID1/VID2 표시 plane도 다른 개념이다. 상세 기초 근거는 기준 커밋 `docs/research/gd13my-hardware-acceleration/dsp15.md` 및 `docs/hardware/hardware-acceleration/DSP_IOCTL_ABI.md`.

로컬 공식 `ti/xdais/dm/ividdec2.h:324–440, 465–492`에서 outputID는 표시 후보, freeBufID는 알고리즘 소유 해제이고 outBufsInUseFlag는 입력 outBuf 재사용에 영향을 준다. `process()` 완료와 표시 장치의 마지막 읽기 종료는 서로 다르다. 헤더는 비치명 오류 때도 유효한 출력을 반환할 수 있다고 명시하므로 모든 오류를 픽셀 없음으로 해석하지 않는다. 실험의 보수적 전체 격리는 안전 정책일 수 있지만 일반 XDM 동작 전체를 구현한 것은 아니다. `ivideo.h`의 framePitch 설명은 단위가 명확하지 않으며 `xdm.h`의 422ILE enum만으로 UYVY byte order를 증명하지 못한다.

800×480은 1500 MB/장, 30fps면 45000 MB/s다. Level 3.0 MaxMBPS 40500을 초과하며 3.1 MaxMBPS 108000에는 들어간다. 이는 규격 수치이지 DSP의 30fps 수용 증거가 아니다. 입력 I420 576000 B, packed 4:2:2는 프레임당 최소 768000 B; padding·참조·DPB·중간 버퍼와 동시 점유는 별도다. 순정 0x100087b0의 384000 픽셀 분기는 상한 거부가 아니라 다른 필드 값을 선택하는 분기이며, 코덱 내부의 Level 3.1 승인과 DSP 예약 영역 전체 용량은 미확정이다.

## 재현

PowerShell, 두 스크립트는 파일 읽기와 Unicorn RAM만 사용하며 Astra 폴더에 쓰지 않는다. 01c74b2의 helper 및 명시된 빌드와 Python 가상환경이 필요하다.

```powershell
$env:PYTHONPATH='D:/GD13MY-Dev-Interim/Repo/tools;D:/GD13MY-Dev-Interim/Repo/src'
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
& $py -B tools/oasis_mmio_probe.py --astra D:/GD13MY-Dev-Interim/Repo
& $py -B tools/oasis_stale_reply_probe.py --astra D:/GD13MY-Dev-Interim/Repo --build D:/GD13MY-Dev-Interim/Workspace/rc5/release-worker
```

## 미결

순정 DMB의 실제 전체 상위 진입, 공유 풀과 각 주소의 live 매핑, 캐시 및 DMA fence, 레벨 검사 위치, 실 DSP 첫 픽셀·버퍼 회수, AA/DMB/후방 자원 경쟁과 늦은 STOP/ACK·복귀는 미검증이다. TI 47MiB+4KiB 예제 배치는 아래의 별도 합집합 계산으로 재확인했다. 실기 설치 HOLD, 원본/RC5 보존, 8GiB 여유, NEON 강제 활성화·보호영역 쓰기·불량 USB 금지 및 OEM/TLS 검증 유지.

## 순정 TDMB가 AA 이전에 겪은 실패 · 원본 재계산

`guest15b` UART SHA-256 `89c96ba09f4461fe5d5cb5373e255ac5d0a86095e0491983aceedf97c3d6454f`: 생존 대기 실패 40행 → `StartUp TDMB` 158행 → `DSP Version FAILED` 179행 → AA 버퍼 격리 7820행 → FF10 열림 7821행. `tools/oasis_guest15b_evidence.py`가 동일 원본에서 재계산한다. [정규화 결과](RAW_LOGS/guest15b-evidence.json). 이는 같은 에뮬레이터에서 AA 전 순정 TDMB 버전 질의도 실패했다는 독립 증거이며, TDMB 실제 디코드 실패나 실기 원인을 확정하지 않는다. 로그 행 순서를 경과 시간으로 환산하지 않는다.

실행 중 포인터를 읽을 때 코드 alias 0·1은 set으로 나타나지만 실제 ARM 명령이 실행된 alias 2에서 null이 관찰됐다. 같은 주소 또는 같은 DLL 이름의 다른 매핑 하나만 조사하는 것은 잘못된 양성 추론을 낳는다. 별도 디스어셈블 [원본](RAW_LOGS/stock-arm.json): `dsp_bridge` RVA `0x25625c`에서 하위 시작 실패는 `0x25627c`에서 할당을 건너뛰며, `0x256304`의 null은 `0x256308`에서 전송 경로를 중단한다. `0x2576b4` 요청 기록 뒤 `0x2576c0` 대기와 `0x2576c8` 응답 읽기가 존재한다. 분석은 순정 PE 바이트를 읽는 정적 근거이며 로그의 하드웨어 성공을 의미하지 않는다.

## 크기 분기와 TI 예제 주소 재검산

별도 Unicorn 도구 `tools/oasis_arm_dimension_probe.py`가 해시 고정 순정 `videodev.dll`의 RVA `0x858c` 코드만 실행했다. 800×480에서 5, 800×481에서 3으로 기존 분기와 일치했다. 0×480 및 65536×65536에서도 5가 되며, 후자는 32비트 곱이 0으로 감긴다. [수치](RAW_LOGS/dimensions.json). `0x87b8 mul`과 `0x87c4 cmp`에서 확인한 국소 동작이지 전체 IOCTL이 잘못된 크기를 수용한다거나 공격 가능하다는 증거가 아니다. 호출자는 0, 범위 및 곱 오버플로를 미리 별도 검증해야 하며 5를 해상도 지원 또는 Level 승인으로 해석하지 않는다.

`tools/oasis_ti_memory_probe.py`는 해시 고정 공식 `ce.tar.gz`의 OMAP3530 예제 설정을 독립적으로 읽고 각 반열림 구간과 순정 OS 물리 `[0x84800000,0x8fc00000)` 간 교집합의 **합집합**을 계산했다. `[0x85000000,0x87f01000)` = 49,287,168 B, 즉 47MiB+4KiB로 기존 계산과 일치한다. [입력 구간과 결과](RAW_LOGS/ti-memory.json). 주소가 같다는 사실은 독립 주소 공간을 섞지 않고 실제 물리로 옮겼다는 가정에서 충돌이며, 예제 링크 주소를 장치에 그대로 주입하지 않는다. 별도 DSPLink 예제 영역을 다시 더하지 않았다. CMEM `PhysicalEnd`의 inclusive/exclusive 의미는 추가 확인이 필요하나 인접한 다음 구간과 겹쳐 이 합집합의 최종 경계는 달라지지 않는다. 순정 OS 범위는 기준 ROM OEM 주소 테이블과 `nk` ARM 추출값에 의존하며 실기 동적 소유량 측정이 아니다.

추가 재현:

```powershell
& $py -B tools/oasis_guest15b_evidence.py --guest D:/GD13MY-Dev-Interim/Workspace/accel10/av13/guest15b
& $py -B tools/oasis_arm_dimension_probe.py --rom D:/gd13my-h264-neon/build/ti-codec-static/rom
& $py -B tools/oasis_stock_arm_disasm.py --rom D:/gd13my-h264-neon/build/ti-codec-static/rom
& $py -B tools/oasis_ti_memory_probe.py --ce D:/GD13MY-Dev-Interim/Workspace/ti15/ce.tar.gz
```

최신 추가 시험에서는 순정 TDMB의 AA 시작 전 DSP 버전 질의 실패와 활성 alias 2의 null을 기존 UART/게스트 숫자 로그에서 재계산했다. 독립 ARM 크기 경계 시험에서 `0x87b8` 32비트 곱의 감김을 확인했지만 전체 드라이버 취약성이나 실기 수용은 입증하지 않았다. TI 예제 물리 주소를 순정 OS 물리로 그대로 적용하는 경우 47MiB+4KiB 충돌은 합집합 방식으로 재확인했다. 실제 DSP 지원·캐시·DMA·화면 완료는 미검증이고, 장치 사용 전 선행 계약 확보가 필요하다.

## 순정 OS 주소 원본 대조

기존 `tools/verify_gd13my_dsp_mapping.py`를 hash 확인된 순정 BSP 사본 `Workspace/work/renew-28-rc5-hold/USB/GD13MY`에 다시 실행해 OEM VA `0x84000000` → PA `0x80000000`, 추가 CE RAM 물리 `[0x84800000,0x8fc00000)`, 두 videodev 풀 `[0x82800000,0x83600000)`·`[0x83600000,0x83c00000)` 및 표시 메모리 `[0x84000000,0x84800000)`를 재확인했다. 이 시험은 이미 존재한 ARM 대조 코드의 재실행이며 독립적으로 새로 작성된 테스트는 아니다. [원본 출력](RAW_LOGS/stock-map-arm.txt). DSP 주소와 물리 주소로 같은 값을 요청한 것은 DSP MMU의 실제 번역 결과나 풀 전체가 사용 가능하다는 뜻이 아니다. 재현 시 해당 원본 스크립트는 해시가 고정된 `tools/vendor/wince-decompr/wincedecompr.py`가 있는 Astra 저장소에서 읽기 전용으로 실행한다.
