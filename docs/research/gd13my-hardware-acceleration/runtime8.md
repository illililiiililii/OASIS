# 7831397 후속 ARM AA 통합 실험

2026-12-14 · 실기 HOLD · 배포 APP 없음

## 실행 범위와 결과

동일 800×480 30Hz Baseline Annex B 12개 AU(131,254 B, SHA-256 2bb742952207486ba873f9b15bf781ef568e8d2835de84bb069664399c540b50)를 임시 인증서 기반 TLS로 보냈다. ARM i30usb.dll의 USB 수신, BearSSL, AAP 조립, i30_video_push, 출력, ACK까지 실행했다. 입력 시점부터 ACK까지 호스트 벽시계 구간의 합으로 12장을 나눴다. 물리 LCD FPS가 아니다. SHA-256 대조와 에뮬레이션 오버헤드를 포함한다. GDI는 StretchDIBits 직전까지, DirectDraw는 두 번째 Unicorn에서 i30nav.dll 패커와 i30ddraw.dll의 I30DdrawPresentStatus까지 실행했다. WM_COPYDATA 전달, 안전 콜백, CE API 및 COM 장치는 대역이다. 실제 GWES, 스케줄링, DMA 및 화면 주사 비용은 알 수 없다.

[원시 계측](final8.jsonl)에서 각 모드 3세션, 두 번째는 역순이다. 각 세션의 평균을 구한 뒤 중앙값을 냈다. CPU는 Windows 호스트 프로세스 시간이며 개별 프레임에서는 시계 해상도 영향이 크다. 메모리는 USB 프로세스 LocalAlloc 요청 최대 합계다. DLL·스택·COM 표면·다른 프로세스 및 시스템 캐시는 제외했다. FFmpeg 4 MiB 예약분은 포함했다. 비교 시점은 Bluetooth 수정 이후, 표시권 상실 시 GDI 변환 생략 변경 직전이다.

|경로|ACK fps|평균 ms|CPU ms/장|최대 B|디코드 ms|제공 DLL ms|
|---|---:|---:|---:|---:|---:|---:|
|h264bsd → I420 → DirectDraw NEON|4.19|238.92|223.96|2228202|153.21|40.44|
|FFmpeg NEON → UYVY → DirectDraw|5.11|195.72|180.99|5653924|70.50|33.85|
|FFmpeg NEON → I420 → DirectDraw NEON|6.47|154.62|147.14|5461924|64.93|39.37|
|VID1 열기 실패 → FFmpeg UYVY|5.67|176.46|162.76|5656640|64.09|29.64|
|h264bsd → NEON BGRA → GDI|3.40|293.69|285.16|3188178|162.92|0|
|h264bsd → GDI 작업 스레드|4.32|231.22|216.15|3220946|155.55|0|
|FFmpeg → 제공 DLL 없음 → GDI|6.66|150.07|149.74|6997900|70.51|0|

- 동일 DirectDraw 기준으로 FFmpeg I420은 ACK 처리량 약 54.4% 증가, 평균 지연 약 35.3% 감소, 요청 메모리 3,233,722 B 증가다. 세션별 fps는 기존 3.88/4.19/4.20, UYVY 5.11/5.89/4.72, I420 6.52/6.07/6.47이다. 30fps에는 크게 못 미친다. [격리 명령 수](arm7.md)의 감소율을 실기 속도로 해석하지 않는다.
- FFmpeg는 AU당 패딩을 위한 입력 복사 1회와 64 B 초기화를 수행한다. libavcodec 내부 복사와 커널 IPC는 별도다. UYVY는 출력 패킷에 바로 패킹(43.21 ms) 후 표면으로 복사한다. I420은 세 평면에서 유효 행만 576,000 B 패킷으로 모아 수신 측에서 768,000 B 표면으로 직접 패킹한다. 공통 헤더 24 B를 빼면 IPC 픽셀은 UYVY보다 192,000 B 감소한다. BGRA 중간본이 없다. I420 경로의 TLS 레코드 수신 완료 처리 28.47 ms, USB 읽기 함수 2.50 ms는 호스트 구간별 계측이다.
- 영상 바이트를 PyAV 디코딩 결과와 매 장 비교했다. 실제 SDK 제공 코드에 전달한 I420과 UYVY 및 패딩 없는 최종 모의 표면까지 비교했다. GDI 세 경로의 BGRA 누적 해시는 e56fa28f…bf6d로 동일했다. GDI 대역은 실제 LCD에 그리지 않는다.
- X는 VID1: 열기 1회 실패 후 복구 경로다. VID1에 UYVY를 역으로 주입하지 않았다. X와 UYVY의 속도 차이는 같은 소프트웨어 경로에서 생긴 변동으로 본다. [DSP 분석](dsp8.md)을 참조한다. 실제 DSP와 순정 DMB 공유는 미확인이다.

## PE 형식과 호환성

FFmpeg 7.1.1의 H.264만 활성화하고 단일 디코더로 실행했다. 초기 Thumb newlib의 주소 참조 오류 후 ARM v5te softfp 라이브러리를 명시했다. 이어 재배치된 PC 0x340e0160에서 원래 주소 0x1585f4를 읽는 오류를 확인했다. 시험 로더에서 ARM MOVW/MOVT 재배치 6쌍이 적용되지 않았다. ARM 전용 매크로의 리터럴 로드로 변경하고 HIGHLOW 이외 주소 재배치를 거부한다. [두 번째 주소와 장애 시험](final8-fault.jsonl)에서 0x34000000과 0x37000000 양쪽에서 같은 결과를 확인했다. decoder.bench 1,519,616 B SHA-256 bf6ab7a24754b679368e0839eb17aa043303db3697a399baa15468d86b754f76. 재링크 해시도 동일하다.

PE 형식의 두 DLL을 시험 로더가 연결한다. 0x02f00000의 호출표는 Unicorn 전용이다. SDK 로더가 실제 WinCE에서 바인딩한 결과가 아니다. 라이브러리는 단일 소유자와 전용 newlib 힙을 사용한다. 일반 앱에는 이 주소나 로더가 없다. -fno-short-enums와 사전 빌드 newlib의 enum 폭, wchar_t 경고, 시스템 호출 스텁, 스택 및 실제 CE NEON 문맥 보존이 남았다. 재정렬 프레임, AU 분할 및 비정상 SPS를 포함하는 일반 수신기는 추가 검증해야 한다. 이미 참조 상태가 있는 중간 실패는 신규 h264bsd에 P 프레임을 넘기지 않고 오류 종료한다.

[공식 라이선스 안내](https://ffmpeg.org/legal.html)와 config.h의 LGPL version 2.1 or later, CONFIG_GPL=0, CONFIG_NONFREE=0, CONFIG_VERSION3=0을 대조했다. 배포 전 수정 소스, 재빌드·재링크 조건, 고지 및 코덱 권리 검토가 필요하다. 제삼자 라이브러리나 폰 인증 자료는 커밋하지 않았다.

## 재현

[기존 도구 환경](arm7.md)에서 새로 푼 서명 확인 소스에 Git Bash로 bash tools/prepare_ffmpeg_pe.sh "$src" 실행. 이번에는 config8.sh 실행 후 어셈블리 변경 및 재컴파일 순서였다. 자동 스크립트의 생성 파일 두 개는 cmp로 대조했다. PowerShell의 환경 경로와 인자는 다음과 같다.

~~~powershell
. ../Ops/Enter-GD13MY.ps1
$py=$env:GD13MY_PYTHON
$rom=$env:GD13MY_HOME_EXPORTS
$cc=$env:GD13MY_HOME_CC
$w='D:/GD13MY-Dev-Interim/Workspace/work'
$deps="$w/renew-26-rear-nav-check/dependencies"
$j='D:/GD13MY-Dev-Interim/Workspace/accel8'
$u='D:/GD13MY-Dev-Interim/Workspace/accel7'
$ssl='C:/Program Files/Git/mingw64/bin/openssl.exe'
$provider='build/accel6-recheck/i30ddraw.dll'
$flags=@('--compiler',$cc,'--rom-exports',$rom,'--bearssl-source',"$deps/bearssl-0.6",'--h264-source',"$deps/h264bsd",'--night-sensor','--audio-playback','--audio-capture','--aoa-manufacturer','Hyundai','--runtime-acceleration','--directdraw-output','--neon-bgra-opt-in','--video-worker','--field-accel-detail','--worker-exchange','--video-batch-read')
# 새 출력 폴더를 사용한다. 기존 시험본을 덮어쓰지 않는다.
& $py tools/build_ce_ffmpeg_pe.py $cc $rom "$j/ffmpeg-7.1.1" "$j/word/decoder.bench"
& $py tools/build_ce_usb.py @flags "$j/post/base"
& $py tools/build_ce_ffmpeg_trial.py @flags "$j/post/unicorn-only"
& $py tools/build_ce_ffmpeg_trial.py --planar-trial @flags "$j/postplanar/unicorn-only"
$suffix='-field-diagnostic-exchange-worker-batch'
$inputs=@("$j/post/base$suffix","$j/post/unicorn-only$suffix","$u/decoder3.elf",$rom,$ssl,'--pe',"$j/word/decoder.bench",'--provider',$provider,'--planar',"$j/postplanar/unicorn-only$suffix")
& $py tools/measure_ce_ffmpeg.py @inputs --repeat 3 --modes dd ff planar vid neon gdi no-provider
& $py tools/measure_ce_ffmpeg.py @inputs --address 0x37000000 --modes vid ff planar no-neon lost no-arena revoke revoke-dd revoke-planar
~~~

## Terra 대조

별도 브랜치 768c230의 trace-sync-unicorn.csv와 trace-worker-unicorn.csv의 메시지 1–4에는 push/ACK가 없고 5–16에만 있다. 첫 ACK 33 ms, 마지막 21 ms는 emulate_ce_usb.py video_reply가 주입한 가상 시계 값과 일치한다. 이 값으로 호스트 처리 시간을 추정하지 않았다. 이번 시험은 각 ACK에서 표시 카운터를 대조하고, ARM 함수 진입·복귀를 호스트 시계로 계측했다. ACK 선발행, 전송 창 확대, 참조 프레임 폐기는 적용하지 않았다.

## 표시권 회수 검증과 수정

기존 시험 입력 8305e3c3…c0b41은 ROM import 검사에 통과했으나 6번째 프레임 Lock에서 표시권을 철회하면 UYVY 표면이 바뀌었다. 수정된 SDK 출력 DLL 321c530d53635c46fd2e9d4518835e45615aae0e417f361810eaaec366cd8513으로 교체해 표와 장애 시험을 수행했다. 구형 DLL을 사용한 초기 5.43 fps 비교는 제외했다. RC5를 포함해 이미 만들어진 패키지에 새 검사가 소급 적용되지는 않는다.

ab61444에서 ROM 분석과 해시에 같은 스냅샷을 쓴다. APP 조립과 가상폰의 별도 DLL 주입은 고정 입력 바이트로 ARM 제공자의 표시권 상실·표면 복원·해제 시험을 거친다. Python -O에서는 이 검사를 거절한다. 3476233은 송신 실패 뒤 표시권을 재확인한다. 콜백은 1 표시, 0 GDI 시도, -1 표시권 상실을 반환하며 -1을 성공이나 세션 장애로 해석하지 않는다. 최종 GDI 직전의 기존 검사도 유지한다. 처리 중인 동기 SendMessage를 취소하거나 무한 대기 시간을 제한하는 기능은 아니다.

[수정 전 I420 시험](before8.jsonl) 및 [기존 UYVY 시험](final8-fault.jsonl)을 [수정 후](after8.jsonl)와 대조했다. 5번째 표시 후 모의 Lock에서 소유권을 철회했다. 제공자가 표면을 변경하지 않고 객체를 해제했는지 검사하고 송신 측에는 6번째 ACK까지 카메라 활성 이벤트를 제공했다. 이후 새 표면에 7번째부터 출력했고 모든 모드에서 12 ACK, 11 표시 및 해당 프레임별 바이트 일치를 확인했다. 다음 표는 시간 비교가 아닌 최대 LocalAlloc 요청 합계(B)다.

|회수 시험|변경 전|변경 후|감소|
|---|---:|---:|---:|
|h264bsd I420|3764202|2228202|1536000|
|FFmpeg I420|7573924|5461924|2112000|
|FFmpeg UYVY|7765924|5653924|2112000|

표면 유실 후 재생성, NEON 사용 불가, 4 MiB 할당 거절, 제공자 부재도 대조했다. 일반 GDI 테스트는 프로세스 수명 RenderPending 이벤트 하나를 유지한다. 나머지 작업자 핸들·디코더 소유권·모의 LocalAlloc 잔량 및 decoder_close의 heap_used는 0이다. 별개의 VM에서 시작한 단기 실행이므로 장시간 재사용에 대한 근거로 확대하지 않는다.

~~~powershell
$env:PYTHONPATH="$pwd/tools;$pwd/src"
& $py tests/ce_overlay_gate.py $rom $provider "$w/renew-26-arm-input/i30ddraw.dll"
& $py tools/verify_ce_ddraw_output.py $provider --rom-exports $rom --staging-compiler $cc --neon-build "$j/post/base$suffix"
$r='docs/research/gd13my-hardware-acceleration'
& $py tools/summarize_ce_ffmpeg.py "$r/final8.jsonl" "$r/final8-fault.jsonl" "$r/before8.jsonl" "$r/after8.jsonl"
~~~

3476233 이후 세 ARM 송신 DLL의 SHA-256은 after8.jsonl의 dll 필드로 구분한다. 최초 3회 비교와 달리 후속 정상 경로는 각 1회이며 dd 3.43, planar 5.68, ff 4.67 fps였다. 표의 원래 소스는 ab61444 시점에서 시험 도구를 별도 적용한 것이다. 새 출력 폴더는 사전에 생성하며 이미 보존된 경로는 재사용하지 않는다. TLS 시험 키·USB 원본·RC5 바이너리는 결과 파일에 없다.

## 세션 중 손상 시험

위 변수로 다음 명령을 실행한다.

~~~powershell
& $py tests/ce_ffmpeg_abort.py "$j/post/unicorn-only$suffix" "$j/word/decoder.bench" $provider $rom $ssl
~~~

같은 12개 AU 중 0부터 센 1, 5, 11번을 각각 32바이트의 0으로 교체한 인증 세션 3개에서 정상 출력 해시 수, ACK, 디코드, 패킹 횟수가 각각 1, 5, 11이었다. 실패 AU까지 입력을 전달했으며 중간 GOP를 h264bsd로 넘기지 않았다. 종료 후 추적한 FFmpeg 할당, 게스트 할당과 표면 객체 잔량은 모두 0이다. graceful=false인 오류 종료다. 다음 IDR에서 복구하거나 동일 케이블로 재접속하는 시험은 아니다.

## 손상 감지 보강 후 최종 비교

위 초기 PE에서 두 번째 AU를 앞 절반만 전달하자 12장 모두 ACK됐지만 기준과 다른 UYVY가 2장이었다. 디코더가 오류를 은폐한 채 계속 진행할 수 있었다. 시험 PE에 AV_EF_EXPLODE를 설정하고 AV_FRAME_FLAG_CORRUPT와 decode_error_flags를 확인한다. 전체 AU 단위로 넣는 이 시험에서 실패시 오류 종료를 택했다. 유효한 다중 패킷 AU를 임의로 자르는 기능은 없다. 1, 5, 11번 각각 앞 절반만 전송하거나 32바이트 0으로 교체한 6건 모두 직전까지 일치, 오출력 0, 잔여 할당 0을 확인했다. 모든 손상을 검출할 수 있다는 보장은 없다.

동일 라이브러리와 위 빌드 명령에서 출력 폴더를 word 대신 strict로 바꾸고, inputs의 --pe 및 손상 시험의 경로도 같이 바꾼다. 새 decoder.bench는 1,519,616 B, SHA-256 7476ab8809fcab21445810b6f6aa33667c90f021594e04310ce77d694257b9e3이다. 이전 PE는 5cab18f의 프로브로 재현한다. [정상 21세션](strict8.jsonl)과 [재배치 및 장애 6세션](strict8-fault.jsonl)은 3476233 이후 표시권 재검사가 들어간 송신기를 썼다. 동일 PC에서 RC5 비교 뷰어가 부팅 중이었다. 각 행은 같은 호스트 조건의 3세션 중앙값이며 기존 단독 실행과 절대 시간 차이를 코드 변경 효과로 귀속하지 않는다.

|경로|ACK fps|평균 ms|CPU ms/장|최대 B|디코드 ms|
|---|---:|---:|---:|---:|---:|
|h264bsd I420 DirectDraw|3.57|279.83|263.02|2228202|179.85|
|FFmpeg UYVY DirectDraw|4.99|200.26|187.50|5653924|72.68|
|FFmpeg I420 DirectDraw|5.49|182.11|165.36|5461924|74.54|
|VID1 열기 실패 후 FFmpeg UYVY|5.01|199.71|187.50|5656640|71.38|
|h264bsd NEON BGRA GDI|3.19|313.45|298.18|3188178|175.17|
|h264bsd GDI 작업 스레드|3.63|275.62|255.21|3220946|185.38|
|FFmpeg 제공 DLL 없음 GDI|6.78|147.41|140.62|6997900|67.36|

최종 I420 DirectDraw는 동일 출력 대조 대비 ACK 처리량 약 54% 증가, 평균 시간 34.9% 감소, CPU 시간 37.1% 감소다. UYVY 송신 측 패킹 45.74 ms를 없애고 수신 측 제공 DLL 구간은 34.71에서 48.28 ms로 늘었다. 제공 DLL 없는 GDI는 두 번째 VM과 실제 출력 비용을 측정하지 않으므로 화면 성능 순위를 매기지 않는다. 0x37000000 장애 재시험은 --modes no-neon lost no-arena revoke revoke-dd revoke-planar로 실행했다. 마지막 세 조건에서 표시권 상실 1장만 제외하고 각각 11장이 표시됐으며 12 ACK와 구분했다.
