# OASIS 외부 ARM 실행 엔진 조사: CERF

2026-12-16에 발견한 [CERF](https://github.com/gweslab/cerf)는 [Windows CE 하드웨어 에뮬레이터](https://cerf.cx/)이며, 별도 [libCerfEngine](https://github.com/gweslab/libCerfEngine) 동적 변환기와 [libCerfCore](https://github.com/gweslab/libCerfCore) 장치 모델로 구성된다. 프로젝트는 [OMAP35x EVM Gen1/Gen2](https://cerf.cx/devices/)를 목록에 두고 있다. Gen1은 bootable/full, Gen2는 bootable/shared hardware, OneNAND 모듈은 unbootable로 각각 표시한다. 이는 해당 EVM과 프로젝트가 정의한 커버리지의 주장이지 GD13MY 순정 이미지의 부팅이나 당사 장치 동작 검증이 아니다. SpeedNavi 영상 제작자와 이 프로젝트 사이의 연결도 확인되지 않았다.

## 읽기 전용 코드 대조

엔진 `73ad69cb18714793f8d64694f6c41da86b2bda36`, 코어 `fc640837a26ff15ea94b284eaa71dc5e77e86540`을 고정했다. 공개 엔진은 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/external/cerf-engine`에 얕게 내려받았고 코어는 같은 `external/cerf-core`에 체크아웃 없이 Git 객체만 확보했다. 코드를 실행하거나 OASIS에 복사하지 않았다. 엔진 README는 ARMv4–ARMv7-A, Thumb/Thumb-2, VFP/NEON과 TLB를 제시하면서 미완성 부분과 에뮬레이터 결합 가능성도 명시한다. [고정 README](https://github.com/gweslab/libCerfEngine/blob/73ad69cb18714793f8d64694f6c41da86b2bda36/README.md).

고정 commit과 선택 파일의 SHA-256, 경로 탐색 및 정적 조건은 [재현 코드](../../../tools/oasis_perf_cerf_inventory.py)와 [결과](RAW_LOGS/cerf-inventory.json)에 있다. 외부 저장소를 로컬에 별도로 받은 뒤 `python tools/oasis_perf_cerf_inventory.py <engine-checkout> <core-git-directory>`로 실행한다. 코어의 blob 일부는 Git이 필요 시 네트워크에서 가져올 수 있다.

- 코어 트리에는 OMAP3530의 DSS, MMCHS, SDMA, MUSB, INTC, 타이머와 클록 관련 소스가 있다. [Gen1 보드 선언](https://github.com/gweslab/libCerfCore/blob/fc640837a26ff15ea94b284eaa71dc5e77e86540/db/boards/omap_3530_evm.json)은 EVM 보드 지원 수준을 나타낸다.
- [MUSB 구현](https://github.com/gweslab/libCerfCore/blob/fc640837a26ff15ea94b284eaa71dc5e77e86540/src/socs/omap3530/omap3530_musb.cpp)은 일부 endpoint CSR 읽기를 0으로 돌려주는 스텁을 포함한다. [PRM_IVA2 구현](https://github.com/gweslab/libCerfCore/blob/fc640837a26ff15ea94b284eaa71dc5e77e86540/src/socs/omap3530/omap3530_prm_iva2.cpp)은 PRCM 레지스터 스텁 계열이다. 파일명 탐색에서 OMAP C64x+ 실행기나 mailbox 구현은 확인되지 않았다. 파일명만으로 구현의 완전한 부재를 증명하는 것은 아니다. 현 근거는 OASIS의 실폰 USB 및 실제 DSP 연산을 이 모델로 대체하기에 부족하며 스텁 응답을 하드웨어 성공으로 취급하면 안 된다.
- [고정 CMake 설정](https://github.com/gweslab/libCerfEngine/blob/73ad69cb18714793f8d64694f6c41da86b2bda36/CMakeLists.txt)은 Windows에서 `MSVC` 및 컴파일러 아키텍처 `x86`일 때 Win32 실행 backend를 켠다. x64에서는 해당 조건이 거짓이고 다른 Linux/macOS backend에도 해당하지 않아 `host_platform_no_backend.cpp`가 선택된다. [`Engine::Start`](https://github.com/gweslab/libCerfEngine/blob/73ad69cb18714793f8d64694f6c41da86b2bda36/src/engine.cpp)는 실행 backend가 없는 빌드를 거부한다. 현재 OASIS Python은 AMD64 64비트이므로 이 소스 설정의 32비트 Windows 엔진을 같은 프로세스 DLL로 바로 넣을 수 없다. 이는 소스 분기 분석이며 실제 Windows 빌드·성능 시험은 하지 않았다.
- 엔진은 `EngineHost`, ARM 시스템 호스트, 메모리/MMIO 및 클록을 C++ 인터페이스로 받는다. OASIS의 기존 Unicorn CPU API, 예외·페이지 테이블·코드 무효화·WFI와 타이머, 주변장치·IRQ·DSP 순서 및 공유 메모리를 연결하고 차등 검증해야 한다. 별도 32비트 프로세스나 Win64 backend 이식은 각각 IPC 또는 실행 backend 개발 비용이 든다. 엔진 교체가 더 빠를지는 미측정이다. OASIS는 이미 Unicorn의 QEMU 기반 DBT를 쓰며 실측 Python 경계 비용도 존재한다.

## 사용 조건과 다음 시험

공개 소스는 [CERF License 1.1](https://github.com/gweslab/libCerfEngine/blob/73ad69cb18714793f8d64694f6c41da86b2bda36/LICENSE)이고 비상업 목적을 허용하며, 수정 배포와 UI 표시 등에 별도 조건이 있다. 프로젝트도 [상업 사용 제한](https://cerf.cx/license-details/)을 명시한다. 이는 일반적인 무제한 오픈소스 라이선스라고 가정할 수 없으며, OASIS의 배포·상업적 사용 조건과 충돌하지 않는지 권리자 조건을 확인하기 전 코드 통합을 권고하지 않는다. 본 연구는 코드 인용·복사 없이 사실과 링크만 기록한다.

코드 사용 조건이 맞는 별도 연구라면 단일 게스트 점유 시간에만 다음 순서가 합리적이다: 엔진의 자체 ARM 명령·예외·MMU 시험, 고정된 순정 코드 조각을 Unicorn과 레지스터·메모리·예외로 차등 실행, EVM 이미지와 GD13MY 보드 차이 목록, 그리고 동일한 저장장치·DSS·USB·IRQ와 host/guest 시간 조건의 부팅 A/B. C64x+·USB 경로를 스텁으로 통과시킨 결과는 실제 AA 또는 DSP 성공으로 보고하지 않는다. 전체 CERF 빌드는 외부 프로젝트 문서상 의존성 및 최초 빌드 비용이 크고, 현재 Astra가 게스트를 사용하므로 실행·빌드하지 않았다.
