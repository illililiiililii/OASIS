# 순정 .061 DSP 실행 및 WinCE 연결 · 2026-12-16

브랜치 `experiment/oasis-dsp`, 기준 `99f4d24`. 실기와 설치는 HOLD다. 일반 VID1의 `I30_DSP_NO_FENCE` 차단은 유지한다. 영상 복호 시험과 WinCE 부팅 시험의 범위가 다르다.

## 확인한 경로

- **전체 WinCE 게스트**. [부팅 시험](../../../tools/oasis_guest_core.py)은 읽기 전용 eMMC와 휘발성 쓰기, 기존 가상 보드, 순정 커널을 사용한다. 초기 TLB 6개와 요청 두 워드를 제외한 게스트 DDR 4 MiB 해시를 확인한다. 테스트에서 메일박스 0의 첫 값은 0x81750000이었다. 큐는 128 KiB 할당 중 초기 TLB에 매핑된 64 KiB만 공유했다. 179589틱에 0x83c00800의 요청 abcd5678에 대해 DSP PC 83d992a4의 저장 결과 5a5a7c7c를 게스트에 반영했다. TDMB가 0a00을 두 번 보냈다. 응답 4a00, 254 halfwords, ARM 큐 VA+2c00. IRQ26, 읽기, W1C가 각각 두 번이었다. 265962틱까지 UART에 `ProcessVersionRsp::DSP Version major:6 minor:2 point:61` 두 건이 기록됐다. 별도 150초 가상 시계 관찰에서는 TDMB 큐 생성 뒤 유효 앙상블을 찾지 못했다. 수신 영상 시험은 아래의 별도 경로에서 진행했다.
- **격리한 ARM과 C64x+**. [실행기](../../../tools/oasis_stock_core.py)는 Terra 37fcceb의 적재 테이블과 실행 기록을 대조 기준으로 삼는다. [외부 실행기](https://github.com/jason-liu-4980/tic6x-emu/tree/7a7d9c98d9eb20e15dfa8b6c2876d25b42a74ec5)를 C64x+ 모드로 실행한다. 초기 B0 분기, B4 간접분기, ADDKPC와 복귀, 병렬 패킷, ILC 루프를 지난다. CSR 초기값 10000100은 실행기 설정이며 IER 읽기는 1이었다. 요청 0과 abcd5679는 응답하지 않았다. 배치 실행은 사이클을 생략하지 않는다. 미지원 접근 시 해당 배치 이후 기록은 유효한 결과로 사용하지 않는다.
- **ARM 명령 처리**. 순정 videodev의 220808과 22080c가 만든 요청을 ARM 할당 및 송신 코드에 전달한다. 응답은 DSP가 쓴 링과 메일박스 1에서 얻는다. 별도 ARM 대기·복사 경로에서 실제 응답을 다시 처리한다. 0a00/0b00/0b01/0802/0803에 각각 4a00/4b00/4b01/4802/4803이 돌아왔다. 원시 응답의 둘째 halfword fe는 ARM 복사 뒤 0이다. WinCE 이벤트, IRQ 전달 시간, 주소 변환, 메모리 할당과 잠금 일부는 호스트 모델이다. TI XDM API를 이 명령으로 간주하지 않는다.
- **영상**. 800×480에서 0b00의 세 요청은 512, 5554844, 47104바이트다. 640×360은 640×368로 초기화한 뒤 보이는 360행을 대조했다. 높이 360을 그대로 넣은 기존 한 벡터는 83d94834에서 46500 읽기에 실패했다. 320×240, 352×288, 640×360, 720×480, 800×480의 각 4장과 TI15 Deep Research L3.0/25 및 L3.1/30 단일 IDR 두 건에서 내부 Y/U/V가 독립 기준과 일치했다. DMB용 352×240 카운트다운 300장도 내부 300장 일치, 첫 장 이후 UYVY 299장 일치였다. 800×480 L3.0/27 합성 4장과 L3.1/30 합성 64장도 같은 결과였다. 30은 입력 FPS이고 실행 속도 측정값이 아니다.
- **출력**. 내부 전송에서 관찰한 행 길이는 폭+48이다. Y는 +24, U는 +12, V는 행 길이의 절반+12부터 읽었다. 출력은 두 행에 같은 색차가 있는 UYVY였다. 첫 호출은 내부 복원 성공 후 10801080으로 화면을 채웠다. 요청 +38은 처리 바이트 수와 일치했다. +3c는 64장 시험에서 0, 30, 60번에 1이었다. 첫 장 판단이나 반환 조건으로 단독 사용하지 않는다. [표시 시험](../../../tests/oasis_stock_present.py)은 고정 4장 전용 WinCE ARM DLL에서 첫 장을 기존 소프트웨어로 표시하고 이후 DSP 3장을 스냅샷으로 표시했다. 오래된 화면과 짧은 소비량은 격리 후 정수 경로로 복귀했다. [DSS 모델](../../../tools/oasis_scanout.py)은 별도의 비어 있는 LCD에 동일한 DSP 출력 주소를 지정한다. 두 평면에서 후속 3장의 RGB 해시가 각각 일치했다. 가상 레지스터, 동기식 캡처와 호스트 색 변환을 사용한다. 실제 DirectDraw 플립, 무복사, VSync, DMA 반환을 증명하지 않는다.

## 모델의 한계와 실패 대조

[TI SPRU732J §7.9.4](https://www.ti.com/lit/ug/spru732j/spru732j.pdf)의 루프 종료 시점과 [SPRUF98Y](https://www.ti.com/lit/ug/spruf98y/spruf98y.pdf)의 IVA2.2 레지스터를 참고했다. 실행기 기본 PM_REFILL 6에서 루프 종료와 다음 명령이 겹쳐 10f08308에 계수 대신 포인터 하위 82e6이 쓰였다. 320×240 대조에서 6과 7은 휘도 불일치, 8과 9는 일치했다. 8은 이 이미지의 실험 설정이다. 원본 DSP 바이트는 변경하지 않았다.

캐시 유지 명령은 즉시 완료하며 전송은 확인된 QDMA CCNT 트리거와 AB 복사만 동기식으로 처리한다. 외부 영상 풀은 격리 시험에서만 82800000부터 20 MiB를 제공한다. 실제 게스트 부팅은 버전 질의까지만 연결한다. `--explore`는 01c40012의 초깃값을 0으로 가정한다. `--low`는 ARM 99e8에서 0으로 초기화한 송신 +48 필드에 따른 DSP PC 83f08058 및 83f08068의 주소 a와 c에 대한 16비트 0 쓰기만 무시한다. 이 주소는 예약 영역이다. 이 옵션은 격리한 영상 시험에만 사용한다. 차량에서 같은 동작이 허용된다고 가정하지 않는다.

실폰 헤더와 같은 합성 P 슬라이스의 I_PCM 대조에서 076e, 소비 0, IOCTL TRUE와 결과 1이 나왔다. 같은 SPS/PPS에 모두 skip인 P는 성공했다. 전체 I_PCM 지원 여부와 실제 폰 실패를 단정할 수 없다. 실폰 영상 원본은 확보되지 않았다.

## 순정 DMB 앱 대조

[300장 시험](../../../tests/oasis_stock_dmb.py)에서 GDDTDMB.exe의 ARM 코드를 실행했다. 수신기는 생성된 TS의 영상 패킷으로, DirectDraw는 메모리 표면으로 대체했다. Lock 뒤 입력 바이트를 확인하고 순정 영상 명령과 DSP 실행을 거쳐 표면으로 복사했다. Unlock 300회, 내부 복원 300장 일치, 첫 검은 화면 이후 화면 번호 1~299와 UYVY 전부 일치. 방송 튜너나 차량 LCD는 사용하지 않았다.

## 개발 PC에서 재현

저장소 루트 PowerShell에서 실행한다. 위 커밋의 외부 실행기 경로를 $e, Zig 실행 파일을 $zig로 설정한다. 원본 이미지, 시험 자료와 외부 실행기 DLL은 저장소에 포함하지 않는다. 기본 Python에는 PyAV, numpy, pefile, Unicorn이 필요하다. $py는 가상 보드용 환경이다. 최적화로 assert를 끄지 않는다.

~~~powershell
$a='D:/GD13MY-Dev-Interim/Workspace/astra-dsp'
$e="$a/tic6x-emu"
$b='D:/gd13my-h264-neon/build/ti-codec-static'

$env:GD13MY_CLOCK_DLL="D:/gd13my-h264-neon/build/gd13my-block-clock.dll"
$env:PYTHONPATH="$pwd/tools
$pwd/src"
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
$media='D:/gd13my-h264-neon/build/recovery/media/gd13my-media-v2.img'
$kernel='D:/gd13my-h264-neon/firmware/extracted/GD13MY/BSP/0002dfc7_kernel'

& ./tools/build_oasis_core.ps1 -Engine $e -Zig $zig
& $py -B tools/oasis_guest_core.py --disk $media --image $kernel --lib "$e/build/oasis8/libc6x.dll" --bridge "$b/rom/dsp_bridge.dll" --ticks 400000
python -B tests/oasis_stock_pixels.py --lib "$e/build/oasis8/libc6x.dll" --bridge "$b/rom/dsp_bridge.dll" --vectors "$b/../dsp-contract-c9fe165" --bundle "$a/../ti15/deep15.zip" --count 64 --sizes --dmb "D:/gd13my-h264-neon/build/gd13my-autonomous-stability/dmb-transport/gd13my-dmb-reference.ts" --dmb-count 300
& $py -B tests/oasis_stock_dmb.py --bridge "$b/rom/dsp_bridge.dll" --lib "$e/build/oasis8/libc6x.dll" --dmb "$b/../dsp-frame-contract/GDDTDMB.exe" --ts "D:/gd13my-h264-neon/build/gd13my-autonomous-stability/dmb-transport/gd13my-dmb-reference.ts"
python -B tests/oasis_stock_limits.py --bridge "$b/rom/dsp_bridge.dll" --lib "$e/build/oasis8/libc6x.dll" --stream "$b/../dsp-contract-c9fe165/800x480/input.h264"
~~~

## 실기 검증 전 남은 조건

1. 동의하에 확보한 실제 AA 스트림으로 원본 SPS/PPS, IDR, 연속 P, 해상도 변경과 중단 후 재개를 먼저 격리 재생한다. 내부 픽셀, 소비량, 표면 번호가 맞지 않으면 정수 FFmpeg를 유지한다.
2. 설치 HOLD 해제와 별도 실기 승인 이후에도 우선 순정 DMB 단독 동작에서 입력 슬롯, 응답 태그, DMA 완료, 캐시 동기화, 표면 주소와 표시 종료 시점을 대조한다. 220810은 이미 비어 있는 경우에도 TRUE였다. 반환이 입증되기 전에는 슬롯을 격리하고 재사용하지 않는다.
3. DMB와 후방카메라가 점유한 평면과 메모리는 사용하지 않는다. 전환 요청 시 신규 제출을 중단하고 기존 DMA와 화면 참조가 모두 끝나야 소유권을 넘긴다. 확인할 수 없으면 가속을 계속 차단한다. 정상 종료, 시간 초과, 후진 전환 후 순정 화면 복귀를 각각 확인한다.
4. 단독 실행으로 입력부터 실제 LCD 표시까지 시간, 누락·중복 프레임, 메모리 증가를 장시간 측정한다. 30fps 달성 판정에는 표시 완료 시각과 화면 번호를 함께 사용한다. 모델의 실행 시간은 실기 성능 추정에 쓰지 않는다.
