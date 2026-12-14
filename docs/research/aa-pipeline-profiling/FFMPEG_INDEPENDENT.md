# FFmpeg 독립 재실행

2026-12-14. Astra `fe25087`의 기존 ARM 테스트 도구와 빌드를 수정 없이 사용했다. 입력 SHA-256 `2bb742952207486ba873f9b15bf781ef568e8d2835de84bb069664399c540b50`, 800×480 12개 AU, 임시 TLS. strict PE SHA-256 `7476ab8809fcab21445810b6f6aa33667c90f021594e04310ce77d694257b9e3`, DirectDraw 제공자 SHA-256 `321c530d53635c46fd2e9d4518835e45615aae0e417f361810eaaec366cd8513`. 세션당 12 ACK와 12 대역 출력을 확인했다. DirectDraw 대역은 기준과 프레임별 픽셀을, GDI는 12장 누적 해시를 확인했다. 각 3회, 두 번째 역순이다. [원본](RAW_LOGS/independent-ffmpeg.jsonl), [실행별 요약](RAW_LOGS/independent-ffmpeg-summary.csv).

|경로|ACK 처리율 중앙값/초|프레임당 호스트 CPU 평균의 세션 중앙값 ms|최대 추적 LocalAlloc B|
|---|---:|---:|---:|
|h264bsd I420 DirectDraw|2.16|432.29|2,228,202|
|FFmpeg UYVY DirectDraw|2.68|356.77|5,653,924|
|FFmpeg I420 DirectDraw|4.17|225.26|5,461,924|
|VID1 열기 실패→FFmpeg UYVY|2.84|333.33|5,656,640|
|h264bsd GDI 작업자|2.78|330.73|3,220,946|

ACK 처리율은 입력→ACK 시간 합으로 계산했고 화면 FPS가 아니다. CE API·윈도 전달·표면·VID1은 대역이며 다른 WinCE가 실행 중인 비독점 호스트다. 값은 Astra의 절대치보다 낮지만 FFmpeg I420이 해당 h264bsd DirectDraw 대역보다 높았다는 관측 방향은 일치한다. 기기 성능, 실제 화면 주사 및 실제 DSP의 근거가 아니다. GDI는 작업자 경로다. 추적 LocalAlloc은 전체 프로세스 RSS가 아니다.

FFmpeg 경로의 추적 입력 복사는 세션당 각 131,254 B다. I420 IPC 픽셀 576,000 B/장, UYVY 768,000 B/장은 구현 구조상의 크기이며 내부·커널 복사 총량 실측이 아니다. VID1은 열기 실패 1회 후 FFmpeg 경로이며 DSP 연산 0건이다. 시험의 해당 세션 종료 시 추적 heap 잔량 0이지만 장시간 누수 부재를 뜻하지 않는다.

별도 800×480 4개 AU의 [ARM 명령 훅 재실행](RAW_LOGS/independent-arm-count.jsonl)은 h264bsd 72,940,205, FFmpeg 30,949,615, NEON 진입 64,277이다. 이는 다른 입력과 ELF 기반 격리 디코더 시험으로 PE 통합 경로 전체의 명령 수가 아니며 실제 CPU cycle이 아니다. 6개 손상 시험의 [원시 로그](RAW_LOGS/independent-ffmpeg-corruption.jsonl)는 절반 잘림/32 B 영 데이터 각각 위치 1,5,11에서 이전 정상 프레임까지만 1,5,11 ACK, 오출력 0, 추적 잔량 0으로 오류 종료했다. 모든 손상을 감지하거나 재동기화할 수 있다는 뜻은 아니다.

재현은 Astra `fe25087`의 `tools/measure_ce_ffmpeg.py`를 `runtime8.md`의 strict PE/동일 입력/제공자 인수로 `--repeat 3 --modes dd ff planar vid gdi` 실행한다. `tests/ce_ffmpeg_abort.py`는 같은 strict PE와 제공자를 쓴다. 원본 전체 도구 및 인증 검증은 변경하지 않았다. 세션별 평균·중앙값·nearest-rank P95·최대 ACK 지연은 CSV에 있다.

```powershell
Set-Location D:/GD13MY-Dev-Interim/Repo
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
$j='D:/GD13MY-Dev-Interim/Workspace/accel8'
$suffix='-field-diagnostic-exchange-worker-batch'
$rom='D:/GD13MY-Dev-Interim/Tools/phase1-rom.json'
$ssl='C:/Program Files/Git/mingw64/bin/openssl.exe'
$provider='D:/GD13MY-Dev-Interim/Repo/build/accel6-recheck/i30ddraw.dll'
& $py -B tools/measure_ce_ffmpeg.py "$j/post/base$suffix" "$j/post/unicorn-only$suffix" D:/GD13MY-Dev-Interim/Workspace/accel7/decoder3.elf $rom $ssl --pe "$j/strict/decoder.bench" --provider $provider --planar "$j/postplanar/unicorn-only$suffix" --repeat 3 --modes dd ff planar vid gdi
$env:PYTHONPATH="$PWD/tools;$PWD/src"
& $py -B tests/ce_ffmpeg_abort.py "$j/post/unicorn-only$suffix" "$j/strict/decoder.bench" $provider $rom $ssl
& $py -B tools/verify_ce_arm_decoders.py D:/GD13MY-Dev-Interim/Workspace/accel7/decoder3.elf D:/GD13MY-Dev-Interim/Workspace/accel6/mapcheck-worker --rom-exports $rom --count
```
