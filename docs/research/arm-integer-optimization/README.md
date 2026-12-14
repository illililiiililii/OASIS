# ARM 정수 및 제한적 NEON 변환 독립 실험

기준 연구 브랜치 9ef761a, Astra 기준 8058727. 전체 디코더나 표시 성능이 아니라 격리된 I420→UYVY 변환의 실행 가능성과 생성 명령을 조사했다. 순정 커널이나 설치기에 연결하지 않았다.

`src/ce/experiments/uyvy_integer_trial.c`는 한 행씩 변환하는 기준과 두 행의 색차를 재사용하는 정수 시험 코드다. 입력은 유효한 짝수 크기와 올바른 stride를 가정하므로 제품용 검증 루틴이 아니다. `tools/bench_uyvy_integer.py`는 ARMv7-A soft-float, `-O3 -fno-tree-vectorize`로 빌드하고 Unicorn에서 패딩을 포함한 4×2, 318×240, 800×480을 각 3회 비교한다. 800×480 결과는 두 구현 모두 SHA-256 `d6d6e116266a260e9c7d47ee437f8d70b67cee96808b6867a3757e523d91088c`. 생성 코드의 `ldrb`, `strb`, `ldrd`, `mla`, `mul` 등은 [objdump](RAW_LOGS/uyvy-armv7-objdump.txt)에 있다. 이 시험에서 ARM 병렬 미디어 명령을 이용한 개선은 입증하지 않았다.

| 800×480 변환 | Unicorn 번역 블록 명령 슬롯 근사치 | 호스트 경과 시간 3회(ms) |
|---|---:|---|
| 정수 행별 | 2,696,647 | 568.08, 489.47, 541.44 |
| 정수 두 행 | 3,077,049 | 328.45, 361.81, 348.87 |
| 연구용 D0–D3 NEON 행별 | 193,440 | 134.27, 120.62, 126.06 |

번역 블록 슬롯은 조건 불충족 명령과 블록 탈출의 영향이 있어 정확한 실제 명령 실행 횟수가 아니다. NEON은 480회 Python→Unicorn 호출, 정수는 1회 호출이며 호스트 부하와 계측 방식이 달라 시간 비율을 실제 CPU 성능이나 FPS로 해석할 수 없다. 두 행 방식은 코드상 색차 읽기를 384,000에서 192,000바이트로 줄이나 캐시 적중이나 실제 버스 트래픽은 측정하지 않았다. CPU 시간과 반복별 기록은 [정수 원본](RAW_LOGS/uyvy-armv7.json), [NEON 원본](RAW_LOGS/uyvy-neon-low.json)에 있다.

`src/ce/experiments/uyvy_neon_low_trial.S`는 폭 16의 배수인 한 행에 D0–D3만 사용하는 격리 실험이다. 테스트는 Unicorn의 가상 CPU에서만 기능을 명시적으로 켰으며 실제 CE의 CPACR이나 커널을 변경하지 않았다. 함수 호출 전후 D16–D31 센티널과 출력은 통과했지만 스레드 전환, 예외, 외부 호출, CE 기능 조회와 상태 보존은 검증하지 않았다. NEON 사용 안전성의 근거가 아니다.

재현 예시(새 출력 파일 사용, ARM GNU 툴체인과 Python Unicorn·Capstone·pyelftools 필요):

```powershell
$gcc='C:/Users/Admin/AppData/Local/i30-phase5-tools/arm-gnu-14.2/bin/arm-none-eabi-gcc.exe'
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
& $gcc -O3 -marm -march=armv7-a -mfloat-abi=soft -fno-tree-vectorize -ffreestanding -nostdlib '-Wl,-Ttext=0x10000,-e,uyvy_reference' src/ce/experiments/uyvy_integer_trial.c -o integer.elf
& $gcc -marm -march=armv7-a -mfpu=neon -mfloat-abi=softfp -nostdlib '-Wl,-Ttext=0x10000,-e,uyvy_neon_low_row' src/ce/experiments/uyvy_neon_low_trial.S -o low.elf
& $py -B tools/bench_uyvy_integer.py integer.elf --output integer.json
& $py -B tools/bench_uyvy_neon_low.py low.elf --output low.json
```

I420 직접 표시, H.264 역변환·보간·디블로킹, 전체 h264bsd/정수 FFmpeg/최적화 FFmpeg의 동등 스트림 비교, ACK·RAM·LCD 결과는 이번 시험에서 측정하지 못했다. 기존 전체 디코더 자료는 영상 연구 디렉터리를 참조한다. 함수 경계·복사량과 정상/손상 프레임 정확성을 확인한 뒤 CE 격리 환경에서 비교해야 한다.
