# ARMv7 디코더와 UYVY 출력 실험

2026-12-14 · 168a8bf 후속 · 격리 시험 전용. [실측값과 입력 해시](arm7.json)

## 구현과 재현

[FFmpeg 원본](https://ffmpeg.org/releases/ffmpeg-7.1.1.tar.xz) SHA-256 733984395e0dbbe5c046abda2dc49a5544e7e0e1e2366bba849222ae9e3a03b1. [릴리스 키](https://ffmpeg.org/ffmpeg-devel.asc) FCF986EA15E6E293A5644F10B4322F04D67658D8로 asc 서명 확인. 키 소유권에 대한 별도 신뢰 사슬은 확인하지 못했다. MSYS2 GNU Make 4.4.1-3 및 arm-none-eabi-gcc. 새 소스 트리에서 Git Bash로 다음 절차를 사용한다. 실행했던 configure와 재빌드 명령을 스크립트로 모은 뒤 bash -n까지 확인했다. 스크립트 전체를 처음부터 재빌드한 결과는 미확인이다.

```
bash tools/build_ffmpeg_arm_probe.sh "$src" "$new_elf"
python tools/verify_ce_arm_decoders.py "$elf" "$accel6/mapcheck-worker" --rom-exports "$rom" --all
python tools/verify_ce_arm_decoders.py "$elf" "$accel6/mapcheck-worker" --rom-exports "$rom" --count
python tools/verify_ce_arm_decoders.py "$elf" "$accel6/mapcheck-worker" --rom-exports "$rom" --restart
```

[ARM 시험 코드](../../../tests/ffmpeg_arm_probe.c)는 H.264 디코더를 열고 압축 패킷을 넣은 뒤 AVFrame의 세 평면을 소유한 동안 [NEON 변환기](../../../src/ce/experiments/ce_uyvy_planes.h)에 전달한다. 두 행이 같은 U/V를 사용한다. 800×480의 논리 입력은 576,000 B이고 UYVY 쓰기는 768,000 B다. RGB 중간 프레임과 연속 I420 재복사를 생략한다. 디코더 내부의 패킷 복사와 참조 프레임 이동은 별도다. 실제 DSS 표면 잠금, 표시와 회수, DMA 동기화는 연결하지 않았다.

## 동일 입력 결과

각 크기에서 Baseline·Main·High 각 4장 × 재시작 2회. FFmpeg 120장과 h264bsd Baseline 40장이 PyAV 참조 평면과 일치했다. PyAV는 FFmpeg 계열이라 Main·High 참조의 독립성은 제한된다. 120장의 UYVY를 별도 샘플 계산과 비교하고 패딩·경계와 1 B 부족한 출력도 시험했다. 세션 종료 후 추적 잔량 0. 별도 32 B 영 패킷 오류 후 닫고 다시 열어 800×480 정상 입력을 확인했다. 연속 손상 스트림 중 자동 동기화 시험은 남아 있다.

|Baseline|FFmpeg ms|h264bsd ms|FFmpeg 후 UYVY ms|FF 힙 B|bsd 힙 B|
|---|---:|---:|---:|---:|---:|
|320×240|30.55|59.17|14.88|1708920|303938|
|352×288|44.68|83.81|15.14|1813160|398786|
|640×360|90.22|166.86|29.53|2503744|916498|
|720×480|143.21|249.50|44.56|3010160|1341338|
|800×480|150.77|322.00|44.55|3171888|1489538|

시간은 Unicorn 호스트 중앙값이다. FFmpeg는 패킷 기록 후 send/receive, bsd는 패킷 기록과 CE 대역을 포함해 평면 콜백 진입까지다. 힙은 프레임 직후 표본 중 최대이며 각각 mallinfo.uordblks와 추적 요청량이다. 측정 경계와 할당기가 달라 절대 CPU 시간·RSS·LCD FPS로 환산할 수 없다.

800×480 Baseline 첫 4장 한 세션에서 UC_HOOK_CODE 호출은 72,940,205 → 30,949,559로 57.57% 감소했다. FFmpeg NEON 이름 심볼 진입 64,277건. 열기·종료·힙 조회를 포함하고 패킹을 제외한다. 실제 Cortex-A8 사이클과 캐시 미스는 미측정이다.

## 선택

다음 포팅 실험은 FFmpeg를 우선한다. 현재 ELF는 고정 NEON, newlib 힙과 단일 스레드다. CE PE/ARM 호출 규약, 힙과 TLS, 동시 진입 보호, NEON 감지와 미지원 경로, [배포 조건](https://ffmpeg.org/legal.html), 후방 선점 시 표면 회수를 확인하기 전에는 RC5의 기본 경로를 유지한다. 실제 DSP의 입력·출력 대응은 [별도 시험](dsp7.md)이다.

## AA 반복 시험

```
python tools/verify_ce_repeat_sessions.py "$build" --rom-exports "$rom" --openssl "$ssl" --sessions 8 --cycles 20
python tools/verify_ce_bt_channels.py --rom-exports "$rom" --openssl "$ssl" --sessions 100 "$build"
```

[priority 작업자 빌드](bt7.md)를 매번 새 ARM VM에서 240장씩 8회 실행했다. 730.77초 동안 영상·ACK 각 1,920건, 터치 48건, 단축 읽기 16,960건, 출력 해시 동일, 추적 힙 최고 3,220,946 B다. 이 시험은 실시간 WinCE 60분과 실폰 30분을 대체하지 않는다.

## 잘못된 입력 뒤 이전 영상 재사용 방지

첫 ELF에서 정상 화면 다음에 길이 0인 입력을 주면 decoder_step은 실패했지만 decoder_pack이 이전 프레임을 다시 패킹했다. 신규 회귀 시험은 AssertionError 0으로 실패했다. AVFrame 참조 해제를 입력 길이 검사 앞으로 옮기고 컨텍스트·포인터를 확인했다. 수정 ELF 75dbf263…2207a에서 길이 0, 524289, 손상된 32 B 직후 출력 거부 및 각각 재시작 성공. 15조합 입력·평면 해시 동일, 출력 및 잔량 재검사 통과. 수정 후 30,949,615 대 72,940,205회. arm7.json에서 after_guard가 수정 후다. 앞의 시간 표는 수정 전이며 측정 부하가 다른 실행 간 시간 비교는 피한다. 이 시험에서 재현한 오류는 신규 벤치 전용이다. 순정 VID1의 이전 프레임 문제는 미해결이다.

재링크에서 libnosys의 시스템 호출 스텁·실행 스택 경고와 newlib의 가변 길이 enum 및 디코더의 고정 32비트 enum 경고가 있었다. 임베디드 라이브러리 간 ABI를 검토하기 전 이 ELF의 배포를 금한다.
