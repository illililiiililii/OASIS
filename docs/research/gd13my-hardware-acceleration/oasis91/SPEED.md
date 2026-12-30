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

## 네이티브 표본과 단일 ARM 스레드 CPU · panel26

[전체 분포와 조작 대조](native96.json) · [계측기](../../../../tests/self96.c) · [실행 조건](../../../../tests/check96_native.py) · [검산](../../../../tests/check96_native_report.py)

- 이 PC에서 WPR과 WPA는 확인했으나 현재 일반 토큰으로 시스템 CPU 추적 권한을 사용할 수 없었다. 시스템 전체를 기록하지 않고 전용 가상 CE의 실행 스레드만 조사했다. [Windows 시스템 추적 조건](https://learn.microsoft.com/en-us/windows/win32/etw/configuring-and-starting-a-systemtraceprovider-session)을 참고했다.
- MSVC x64 최적화와 MAP·PDB가 있는 store1의 기준 모드다. PC50 bt-guide, 실제 USB가 없는 독립 게스트, 논리 CPU 8~11, 낮은 우선순위, 사용 중인 live18 유지. 기준 panel2와 7장 모든 픽셀이 일치했다. FM1 94.5MHz 복귀도 확인했다. 실행기 시작부터 준비까지 327.203초, 창 기준 내비 준비 305.967초였다. 프로파일링 부하가 있어 기존 실행과 속도 대조에 쓰지 않는다.
- 가상 실행과 메뉴 조작 구간 경과 387.996초, 실행 스레드 CPU 364.641초. 이 차이에는 대기·선점과 측정 오차가 섞인다. 계측 시 정지부터 재개 전후의 호스트 시간 합계 3.976초, 수집기 실행과 캐시 영향은 따로 남는다. 스레드 표본은 함수별 CPU 초로 환산하지 않는다.
- 같은 프로세스에서 [호출 스레드](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getcurrentthread)만 대상으로 삼았다. 외부 대상 ID나 호출 스택, 메모리 내용을 수집하지 않는다. 전용 작업자가 3~8ms 간격으로 [중지](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-suspendthread), [명령 위치 읽기](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getthreadcontext), [즉시 재개](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-resumethread)를 수행한다. 중지 중에는 할당·로깅·언어 런타임·잠금을 피한다. 사용자용이나 연결된 창에서 실행하지 않는다.
- 사전 시험에서 수면 중에도 작은 [스레드 사이클 증가](https://learn.microsoft.com/en-us/windows/win32/api/realtimeapiset/nf-realtimeapiset-querythreadcycletime)가 있어 262,144사이클 미만을 별도로 보관했다. 전체 63,506회 중 첫 표본 하나와 작은 증가 2회 이외의 63,503회 분포다. 이전 74.013%는 실폰 Python 관측값이다. 이번에는 네이티브 명령의 실행 위치를 기록했고 동일 DLL 내부는 MAP에서 직전 심볼로 분류했다. 인라인·동일 코드 병합과 함수 사이 정렬 영역에는 오차가 가능하다.

| 관측 위치 | 표본 | 비중 |
|---|---:|---:|
| Python 3.15 런타임 | 30,043 | 47.310% |
| 큰 전용 실행 영역, 번역 코드 추정 | 4,095 | 6.449% |
| store_helper | 3,145 | 4.953% |
| ntdll | 2,553 | 4.020% |
| helper_check_exit_request_arm | 2,296 | 3.616% |
| _ctypes | 2,076 | 3.269% |
| address_space_translate_internal | 1,888 | 2.973% |
| gd13my-block-clock | 1,623 | 2.556% |
| vcruntime140 | 1,351 | 2.127% |
| notdirty_write | 1,241 | 1.954% |

- Unicorn DLL 19,866회(31.284%)에 전용 실행 영역은 합산하지 않았다. store_helper 진입 713,303,403회, NOTDIRTY 적중 704,904,046회, 일반 읽기·쓰기·읽기 후 후크 활성 0회다. store1 기준 모드에도 시험 카운터와 페이지 확인 비용이 있다. Python 런타임 내부의 의미별 분리는 [이전 부팅별 분석](../oasis90/SPEED.md)의 IRQ·예외·장치 비용과 대조한다. 반복 콜백과 쓰기 처리 진입을 구조적 개선 대상으로 유지한다.
- 재현은 전용 PowerShell 프로세스에서 pwsh -NoProfile -File tests/build96_self.ps1 -Number 1, 개발 환경 0xf00에서 python -B -m check96_native smoke, check96_native 26, check96_native_report 순이다. 저장된 빌드와 번호를 덮지 않는다. 새 번호로 재빌드할 때는 바이너리와 기호 대응을 다시 검토한다. 이번 회차에서 새로 만든 store1 빌드 파일 853개는 하드링크·재분석 지점이 없음을 확인한 후 NTFS 압축으로 약 28.7MiB를 회수했고 모든 해시가 일치했다.

## 페이지별 번역 코드 조회 실험 · pages1

[변경 방법](../../../../tests/engine96_pages.py) · [검증](../../../../tests/check96_pages.py) · [권한·후크 전환](../../../../tests/check96_page_guards.py) · [단독 관측](pages96-smoke.json)

- store1에서는 매 쓰기마다 물리 페이지의 번역 목록을 다시 살폈다. pages1은 같은 스레드가 소유한 단일 시험 CPU에서 번역 코드가 없음을 확인한 물리 페이지 번호만 최대 8,192개 기억한다. 번역 블록을 공개하기 전 두 번째 페이지까지 해당 기록을 무효화한다. 주소 공간 조회와 TLB, 메모리 권한을 바꾸지 않는다. 유효 후크, 장치, 스냅숏, 특수 접근, 비정렬, 쓰기·실행 권한이 없는 영역은 원 경로를 따른다. 접근 권한과 주소 포인터는 기록하지 않는다.
- 기준 0, 관찰 1, 후보 2로 분리했다. 관찰 모드는 모든 후보 접근에서 실제 페이지와 재대조하고 원 처리를 실행한다. 다중 소유자와 실폰 경로에는 사용하지 않는다. 고정된 2.1.4 소스에서만 원래의 dirty 표시 함수가 비어 있고 실행 매핑이 NOTDIRTY를 유지하는 조건을 이용한 실험이다.
- 별도 전용 실행 환경에서 python -B -m check96_pages smoke, check96_page_guards. 한 주소를 100만 번 쓰는 교차 순서 8회 중앙값 117.648 → 87.015ms. 실행 중 코드 재작성과 즉시 실행 각 64회, 동일 물리 페이지의 다른 가상 주소를 통한 실행까지 3모드 모두 결과가 맞았다. 후크 추가·삭제 3종, MMIO 읽기·쓰기 순서, 경계 비정렬, 읽기 전용과 매핑 해제 오류, 다시 매핑한 영역의 초기값까지 세 모드에서 일치했다. 단독 쓰기 결과로 전체 CE 성능을 추정하지 않는다.
- 압축된 전용 빌드 디렉터리를 사용했다. 추가로 이전에 검증된 전용 시험 빌드 6개에 NTFS 압축을 적용해 약 97MiB를 더 회수했다. 재분석 지점·하드링크를 제외하고 압축 뒤 파일별 해시를 대조했다.

## 관찰 모드 전 구간 대조 · panel28

- 이전 panel27은 절전 직전 중단해 성능 비교에서 제외했다. 별도 PC50 bt-guide에서 `check96_pages 28 1`과 [관찰 검산](../../../../tests/check96_pages_report.py)을 수행했다. 실폰 창은 별도로 남아 있었으나 AA 세션은 종료된 상태였다. 같은 PC에서 다른 코어를 사용한 ARM 안내음 시험이 일부 겹쳤다.
- [전 구간 수치와 단계별 합산](pages96-28.json)에서 store_helper 진입 720,181,245회 중 검사 후보 707,887,284회였다. 코드가 있는 4,701,128회는 원 경로로 돌아갔다. 나머지 703,186,156회는 실제 목록을 다시 읽어 대조했고 불일치 0회, 생략 0회였다. 번역 게시로 인한 무효화는 2,287회였다.
- 창 실행 구간 300.081초, ARM 스레드 CPU 282.797초, 실행기 시작 기준 내비 준비 243.891초, 창 기준 225.145초. 원 처리를 유지한 관찰 수치이므로 최적화 효과로 계산하지 않는다.
- 조작 7단계 중 panel2와 6장이 완전히 일치했다. 첫 현위치 지도의 시계가 9시 11분과 9시 12분으로 달랐고 192픽셀의 차이를 확인했다. 전체 대조 결과는 false다. 시간이나 비교 영역을 조정하지 않았다. 다른 조작과 FM1 94.5MHz 복귀는 일치했다.

## pages1 전체 CE 순서 교차 대조

[집계](order96.json) · [검산](../../../../tests/check96_order.py) · [기준 29](pages96-29.json) · [후보 30](pages96-30.json) · [후보 31](pages96-31.json) · [기준 33](pages96-33.json)

- PC50 bt-guide, 동일한 DLL 해시와 7단계, 동일 코어 8~11. 사용자 창은 유지했다. 29~31은 이동 전, 33은 절전 복귀 후이며 32는 도중 중단되어 집계에서 제외했다. 일부 실행은 다른 코어의 시험과 겹쳤다. 주파수와 전력 상태를 고정하지 않았으므로 효과의 방향까지 확인하려는 비교다.
- 기준 모드 0과 후보 모드 2에서 CE 창 경과 359.744→317.530초, 실행 순서를 바꾼 쌍은 286.102→332.403초였다. ARM 스레드 CPU도 각 쌍에서 337.563→297.766초와 266.844→310.719초로 방향이 다르다. 전체 경과 평균 322.923→324.966초, 실행기부터 내비 준비는 265.052→268.670초, 홈 → FM은 2.645→2.719초다.
- 후보에서 번역 코드가 없는 페이지의 기존 후속 처리를 716,404,308회와 702,208,890회 줄여도 쓰기 함수 진입 자체는 각각 734,200,146회와 719,154,348회 남았다. 사용자 기본 실행에는 채택하지 않는다.
- 29와 30의 7장 중 마지막 지도만 시계 9시 12분과 9시 13분으로 159픽셀 차이, 33과 31은 모든 픽셀이 같다. 고정 panel2 대비 전 실행에서 첫 라디오 2픽셀과 첫 현위치 192픽셀 차이가 남아 전체 판정은 실패다. 시간을 수정하거나 비교에서 시계 영역을 제외하지 않았다.

## Cortex-A8 타이머와 IRQ 진입·복귀 비교

[격리 시험](../../../../tests/check96_irq.py) · [ABBA 4회](irq96.json) · [RealView 배선](https://github.com/qemu/qemu/blob/master/hw/arm/realview.c) · [인터럽트 컨트롤러](https://github.com/qemu/qemu/blob/master/hw/intc/realview_gic.c) · [SP804 주파수](https://github.com/qemu/qemu/blob/master/hw/timer/arm_timer.c)

- OASIS는 원래 KernelRun의 블록 시계와 IRQ 전달, OmapIntc, GpTimer를 사용했다. RealView PB-A8은 QEMU의 SP804와 GIC를 사용했다. 두 보드의 MMIO와 IRQ 번호가 다르므로 초기화와 해제 명령을 각각 어셈블했다. 보드 자체가 다른 시험이다. QEMU의 장치 연결을 OASIS 호환으로 간주하지 않는다.
- 한 주기는 OMAP 512/32,768초, SP804 15,625/1,000,000초다. 각 32회 동안 타이머를 매번 다시 설정한다. IRQ 진입 시 활성 번호 37 또는 36, 해제 전후 상태 1→0, IRQ 모드와 인터럽트 마스크, 횟수와 복귀 후 SVC 모드·마스크를 매번 RAM에 저장했다. 실행별 768바이트 예상값과 모두 일치했다.
- 별도 CPU 6~7, 기존 창과 CE 후방 시험 병행. 정상 출력은 QEMU 593.557/602.953ms, OASIS 495.934/501.497ms이며 양쪽 목적 시간은 500ms다. 두 QEMU 측정의 UART 관측 간격 합은 각각 10.966ms와 19.319ms였다. OASIS 양쪽 종료 틱은 16,384였다. 이 실험은 연산 처리량, 전체 CE 배속이나 실제 차량 IRQ 지연을 의미하지 않는다.
- 다음 단계는 화면·입력 장치의 동시 이벤트를 다루는 실험이다. 기존 장치, 클록 및 후크를 유지한다.

## 19시 38분 제품 우선 전환과 실행 엔진 연구 보류

[예외와 전체 화면 비교](exceptions96.json) · [실행 환경](../../../../tests/check96_exceptions.py) · [ARM 단위 대조](../../../../tests/test_exceptions96.py)

- 이미 시작했던 PC50 독립 실험의 종료 기록만 정리했다. `check96_exceptions 34 verify`는 주소 및 명령 조회 365,830회 모두 기존 경로와 대조했고 490,107회 벡터 진입을 확인했다. `test_exceptions96 test_walk92 test_entry92 test_oasis89_snap` 총 12건 통과. 동시 실행하던 사용자 창에는 적용하지 않았다.
- 34번은 7장 중 첫 라디오 2픽셀, 첫 현위치 지도 192픽셀, 마지막 지도 159픽셀이 고정 기준과 달랐다. `check96_exceptions 35 base` 기존 경로 7장은 모두 일치했다. 가상 실행 스레드 CPU 270.156초와 294.234초는 전수 비교 부하, 다른 시각과 병행 작업, 다른 이벤트 수가 포함된 수치다. 단독 적용 조건을 충족하지 않았으며 속도 향상으로 집계하지 않는다.
- 사용자 지시에 따라 QEMU, Unicorn 자체 최적화, PC 그래픽 가속, 배속 연구 및 에뮬레이터 부가 기능은 보류한다. 검증을 막는 결함만 유지보수한다. 사용자 창, 콜드부팅 경로와 원래 대조 기준을 유지한다.
