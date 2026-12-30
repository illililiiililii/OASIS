# OASIS 91 · 메모리 쓰기와 실행 엔진

## 후크와 쓰기 처리 함수의 인과관계

OASIS 90의 [74.013%](../oasis90/SPEED.md)는 ARM 담당 Python 스레드에서 수집한 유효 경과시간 표본의 분포다. 네이티브 CPU 비용으로 해석하지 않는다.

- [Unicorn 2.1.4의 x86 호스트 코드 생성](https://github.com/unicorn-engine/unicorn/blob/2.1.4/qemu/tcg/i386/tcg-target.inc.c#L1765-L1770)에서 [tcg_uc_has_hookmem](https://github.com/unicorn-engine/unicorn/blob/2.1.4/qemu/include/tcg/tcg.h#L1591-L1596)은 일반 READ·READ_AFTER·WRITE 등록을 조회한다. 단 하나의 좁은 주소 구간에 등록해도 생성할 때 모든 데이터 접근에 영향을 준다. INVALID는 이 조건에 없다.
- [GD13MY 생성자](../../../../tools/emulate_gd13my.py)는 실행 전 전역 잘못된 메모리 접근, 인터럽트와 유효하지 않은 명령 처리를 설치한다. 개별 CODE는 대기 복귀, 부팅·화면 체크포인트와 [USB DMA 지점](../../../../tools/gd13my_hcd_compat.py)에 사용한다. 가상 시계는 [네이티브 전역 BLOCK](../../../../tools/gd13my_block_clock.py) 또는 Python 대체 경로다. 주변장치는 은행별 MMIO다. MMC FIFO와 GPTIMER1은 조건에 따라 네이티브 MMIO를 쓴다. 이 경로를 일반 메모리 후크로 바꾸지 않았다.
- [합성 비교](store-smoke.json)에서 별도 주소의 4바이트에만 READ·READ_AFTER·WRITE를 하나씩 등록했다. 구간 밖 4,096회 읽기·수정·쓰기에서 등록 전후 읽기 처리 호출은 1→4,096회, 쓰기는 4,096→4,096회였다. 등록 구간에 들어간 콜백의 주소·개수도 대조했다.
- [PC50 기준](store24.json)의 쓰기 처리 715,840,119회에서 위 세 일반 후크가 활성화된 호출은 각각 0회였다. 함수 진입 당시 NOTDIRTY 태그 적중 707,521,498회, MMIO 적중 2,526,358회, 미스 5,792,263회다. 미스 재충전 뒤 경로와 겹치므로 아래 계수와 더할 수 없다. 이 시험은 실폰 창을 포함한 전체 구성의 후크 부재를 증명하지 않는다.
- [ram_addr.h](https://github.com/unicorn-engine/unicorn/blob/2.1.4/qemu/include/exec/ram_addr.h)의 cpu_physical_memory_is_clean은 항상 참을 돌려준다. [cputlb.c](https://github.com/unicorn-engine/unicorn/blob/2.1.4/qemu/accel/tcg/cputlb.c)에서는 쓰기 가능한 RAM에 NOTDIRTY를 붙이고 실행 가능한 TLB 항목은 계속 쓰기 감시를 받는다. 실제 notdirty_write 진입 712,187,583회가 모두 실행 가능 RAM이었다. 이전 TLB 크기 확대가 쓰기 호출을 줄이지 못했던 현상과 일치한다.

## 별도 PC50 실험

- [빌드 변경](../../../../tests/engine96_store.py)은 전용 단일 ARM 소유 스레드에서 매 접근마다 현재 물리 페이지를 조회한다. 번역 블록이 걸쳐 있거나 변경 감시 정보가 남아 있으면 기존 전체 처리를 유지한다. 일반 후크, 스냅숏, 미정렬과 경계 접근도 원래 경로다. TLB 태그를 강제로 지우지 않는다. 원래 권한·장치 처리·무효화 기준을 유지한다. 사용자가 실행 중인 창과 설치된 라이브러리는 변경하지 않았다.
- 원본 해시를 확인한 후 MSVC 최적화와 PDB·MAP 출력을 사용했다. 별도 디렉터리와 새 번호가 필요하다. 이 PC에서 store1은 보존한다. DLL 해시는 [허용 목록](../../../../tests/check92_engine.py)에 있다. 참고 명령은 pwsh -NoProfile -File tests/build92_engine.ps1 -Mode store -Number 1이다. 개발 환경에서 8~11번 논리 CPU에 한정하고 python -B -m check96_store smoke 후 check96_store 24 0, check96_store 25 1을 실행했다. 재실행은 별도 미사용 패널 번호를 사용한다.
- 한 번의 게스트 실행에서 같은 명령을 64번 다시 쓰고 분기했다. 63회 번역된 코드가 있던 경로를 유지했으며 매번 새 결과가 나왔다. 미리 번역된 코드가 남지 않는 분리 실행 방식은 검증으로 쓰지 않았다. 읽기 전용 거절, 해제 후 재매핑, MMIO 양방향 순서와 별도 타이머·IRQ 추적을 확인했다. 한 단어 100만 회 쓰기 ABBAABBA 경과 중앙값은 115.6402→102.3109ms였다.
- [같은 DLL 대조](store-pair.json)에서 [후보](store25.json)는 빈 페이지 자료구조 준비를 709,674,302회 생략했다. 하지만 쓰기 처리 호출은 717,923,252회였다. 첫 LCD 26.100→23.139초, 시작 포함 내비 준비 298.562→296.155초, 여섯 조작 합계 36.728→35.810초, 실행 스레드 CPU 340.375→337.656초, 창 실행 경과 362.716→358.618초였다. 입력 결과 한 곳은 8.221→8.958초로 느려졌다. 두 시험 중 별도 ARM 검사와 사용 중인 실폰 창의 부하가 달랐다. 한 쌍으로 효과를 확정하지 않는다.
- 두 패널 간 첫 FM의 (321,16)에서 가로 2픽셀이 달랐다. 나머지 6장 일치. panel2와 비교하면 두 패널 모두 첫 현위치에서 (249,21)~(262,45) 안 192픽셀이 추가로 달랐다. 시간 표시에 해당하는지와 무관하게 불일치로 유지한다. 배포 보류. 다음 대상은 반복 조회와 쓰기 처리 함수 진입 자체의 비용이다.

## QEMU System ARM 분리 비교 · 2026년 12월 30일

[실행기](../../../../tests/check96_qemu.py)와 [전체 표본](qemu96.json). 일반 사용자 권한, 별도 CPU 8~11, 낮은 우선순위, live18 사용 창을 유지했다. 시스템 QEMU 11.2.0의 RealView PB-A8, TCG 단일 vCPU와 기존 Unicorn 2.1.4 Cortex-A8에 같은 ARM 바이너리를 적재했다. 엔진마다 매번 새로 시작했다. UART A~B 사이만 재고 시작과 종료, 출력 대조 비용은 제외했다. ABBA 두 번, 각 4회 중앙값이다.

| 작업 | Unicorn ms | QEMU ms | 출력 검증 |
|---|---:|---:|---|
| 정수 덧셈과 분기 67,108,864회 | 392.787 | 245.238 | 최종 32비트 값 |
| 한 주소에서 읽고 17을 더해 다시 쓰기 33,554,432회 | 4,024.932 | 202.910 | 최종 32비트 값 |
| 800×480 32비트 64회 채우기 | 2,891.393 | 218.351 | 마지막 1,536,000바이트 전부 |

- QEMU의 두 파일 관측 간격 합이 경과 시간 5% 이상인 표본은 별도 보존한 뒤 동일 위치에서 다시 실행했다. 화면 시험 2회가 해당했다. Unicorn은 장치 콜백에서 시간을 읽었다. CPU 수치는 각각 프로세스 전체와 실행 스레드 범위여서 위 표의 비교에서 제외했다. 초기 탐색 때 짧은 측정 구간과 Windows 모니터 파이프 종료 시점이 문제가 되어 작업량을 늘리고 종료 응답까지 파이프를 유지했다.
- [MSYS2 배포 패키지](https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-qemu)의 mingw-w64-ucrt-x86_64-qemu-11.2.0-1-any.pkg.tar.zst SHA-256은 caee131308d9d18c943088ba883c34a86aadd06414e96c1ffc27c1c0dc4af885. ../Workspace/astra92/qemu96 아래 exe와 [의존 파일 목록](qemu96-packages.json)의 DLL만 사용한다. 목록은 DLL명, 패키지명, 패키지 해시, DLL 해시 순이다. local-packages.jsonl은 배열 각 원소에 Python json.dumps 기본 형식과 CRLF를 붙여 연결한다. 개발 환경에서 tests 경로를 추가하고 위 CPU 조건으로 python -B -m check96_qemu 실행. 원본 디스크, USB, 네트워크, 음향 장치 없이 [일반 로더](https://www.qemu.org/docs/master/system/generic-loader.html)로 기동한다.
- [보드 차이](https://www.qemu.org/docs/master/system/target-arm.html)와 [RealView 장치](https://www.qemu.org/docs/master/system/arm/realview.html)를 확인했다. 이 빌드에 GD13MY용 OMAP3 보드가 없다. 이번 루프는 MMU를 켠 CE나 실제 LCD 출력, 타이머·IRQ, 오디오 동시 작업을 포함하지 않는다. 속도비로 CE 배속을 추정하지 않는다. 다음은 독립 타이머와 인터럽트 시험이다. 이식에는 [주소 공간과 MMIO](https://www.qemu.org/docs/master/devel/memory.html) 구성, 부팅 상태와 장치별 예외 순서 대조가 필요하다. [IOThread](https://www.qemu.org/docs/master/devel/multiple-iothreads.html)는 독립 입출력과 복호 완료 전달 후보로 검토한다. 단일 ARM의 명령 순서와 장치 소유권은 유지한다. 전환 보류.
