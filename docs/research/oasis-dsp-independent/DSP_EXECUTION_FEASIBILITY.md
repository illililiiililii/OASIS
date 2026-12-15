# OASIS · 순정 DSP 독립 실행 가능성 판정

2026-12-15. 기준 독립 브랜치 `8638a65`, Astra 코드 `270bcf8` 이후 사용자 작업 중인 실행 환경의 읽기 전용 소스. WinCE·실폰·USB 미사용, 별도 DSP 실행 및 대형 설치 없음. 이 문서는 기존 주소 재계산이 아니라 실행 엔진, 원본 이미지 복사와 실행 가능성을 조사한다. 결론: **현재 OASIS PC 에뮬레이터에는 C64x+ 실행 엔진이 없어 순정 DSP를 실행할 수 없다. 독립 ISA 실행은 후보가 있으나 실제로 성공한 도구나 실행 결과는 아직 없다.**

## PC 에뮬레이터의 경로

[기계적으로 재현한 AST 결과](RAW_LOGS/cpu-inventory.json): `tools/emulate_gd13my.py:110`은 `Uc(UC_ARCH_ARM, UC_MODE_ARM)` 하나를 만들고 `:437`은 그 ARM CPU만 `emu_start`한다. `:31,138` IVA의 3개 SRAM 구간은 동일 CPU 주소공간의 메모리 매핑이다. `tools/view_gd13my.py`의 실행 스레드는 게스트 작업용이며 두 번째 DSP CPU 생성이 아니다. 이 세 모듈의 정적 스캔이며 다른 저장소·미포함 플러그인 전체를 부정하는 증거는 아니다.

`gd13my_mmio.py:490–507`의 `ClockManager`는 IVA PLL 설정 7에 대해 lock 비트를 돌려준다. `:510–520` `PowerRegisters`는 `RegisterBank`의 write를 그대로 상속한다. `RegisterBank.write`는 바이트 배열에 값을 저장할 뿐 새 코어, 실행 스케줄러 또는 reset-release 콜백을 호출하지 않는다. 이는 순정 ARM이 reset 관련 레지스터 쓰기를 실행할 수 있어도 PC 모델이 그 쓰기에서 DSP 실행을 시작하지 않는다는 코드 근거다. `:1431,1437` mailbox와 IVA MMU는 단순 `ResetBank`; IRQ 라우터 `boot_devices`의 source 목록에는 이 두 인스턴스가 등록되지 않는다. `LcdDisplay`의 UYVY 합성은 별개이며 DSP, 하드웨어 DMA와 실제 LCD scanout 완료가 아니다.

## 순정 이미지와 실행 순서

[해시 고정 이미지 분석](RAW_LOGS/image-execution-evidence.json), [ARM 코드](RAW_LOGS/boot-arm.json): `.061 dsp_bridge.dll` SHA-256 `4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae`, 0으로 종결되는 50개 (목적지, 크기, PE 소스) 레코드, 총 2,437,588바이트, 목적 구간 `[83c00000,84000000)` 안에 있으며 서로 겹치지 않는다. 실제 테이블의 첫 512바이트 목적지 `83c00000`, 소스 VA `10001238`을 독립 파싱했다. GNU tic6x 역어셈블 결과 첫 명령들은 `83f21ac0`을 구성해 분기하고 이 주소는 별도 세그먼트에 존재한다. 이 결과는 **바이트 복원 및 역어셈블**이지 CPU 실행이 아니다.

순정 ARM `0x102577dc`부터 시계·리셋 초기화, `0x102577e8 → 0x10257530`의 테이블 순회, `0x1025759c → 0x10257154 → 0x10257194`의 각 복사 호출, `0x102577f4 → 0x10257200` 시작 경로, `0x102577f8 → 0x102575e8` alive 검사 순서다. `0x10257488–b0`은 객체가 가리키는 레지스터 `+0x50`의 비트 0·1·2를 순서대로 설정한다. 실제 레지스터 매핑/리셋 시퀀스 전체는 ARM과 OAL 매핑을 함께 추적해야 하며 위 사실만으로 reset 물리 주소나 DSP PC를 단정하지 않는다. 시작 코드가 쓰는 인터럽트 제어·스택, DSP MMU, cache, mailbox 및 공유 메모리 응답은 별도의 모델이 필요하다.

핸드셰이크 구간 `0x83d99280`의 32비트 명령 다음 `0x83d99282`에서 16비트 병렬 명령이 출력된다. 따라서 C64x+ compact fetch packet과 명령 지연·병렬 의미를 모르는 C64x 디코더로 실행 성공을 가정할 수 없다. `tic6x-dis.exe`는 역어셈블러이지 시뮬레이터가 아니다.

## 이용 가능한 외부 후보

| 후보 | 확인한 사실 | 이 프로젝트의 판정 |
|---|---|---|
| TI 레거시 CCS | [SPRU600I 표 1-1](https://www.ti.com/lit/ug/spru600i/spru600i.pdf)은 C64x+ CPU cycle-accurate 및 C6455/DM6446 device 구성을 열거한다. [CCSv4.2 릴리스 노트](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_ccstudio/CCSv4/CCS_4_2_3/ReleaseNote.htm)는 C64x+ simulator의 장치별 맵 선택과 watchpoint를 설명한다. | ISA 후보. **OMAP3530 전체 SoC 지원, 해당 버전의 현재 다운로드·라이선스·Windows 호환성, raw 분산 세그먼트의 지정 주소 주입과 재설정·주변장치 연결은 미검증.** 로컬의 제한된 검색에서 설치된 CCS는 찾지 못했다. 설치하지 않았으므로 다운로드 크기·실제 RAM·처리 속도는 미측정이다. |
| Ghidra `geepot/ghidra-c6000` | [프로젝트](https://github.com/geepot/ghidra-c6000)는 Apache-2.0, C64x+ compact fetch 및 p-code 의미를 표기한다. [제작자 릴리스 제한](https://github.com/geepot/ghidra-c6000/blob/main/docs/release.md)은 기본 lifting이 완전한 병렬 패킷 실행기가 아니며 timing은 opt-in, 인터럽트·예외 및 복잡한 호출에 한계가 있다고 설명한다. 버전별 Ghidra/JDK 요구도 다르다. | 소규모 코드의 보조 교차 분석 후보. 현재 버전과 소프트웨어 설치·실행을 시험하지 않았고, 기본 모델의 timing 불일치는 이 펌웨어 실행에서 중대한 한계다. IRQ나 DMA 결과를 대신할 수 없다. |
| `DragonL/YAC6xSim` | [프로젝트 설명](https://github.com/DragonL/YAC6xSim)은 C64x의 cycle-approximate simulator라고 한다. | C64x+ compact/pipeline 및 50구간 적재 지원 근거는 찾지 못했다. 소스 전체나 테스트를 수행한 것은 아니므로 절대 불가능이라고 단정하지 않는다. |
| 일반 QEMU | [QEMU 10.1의 지원 아키텍처 목록](https://qemu.readthedocs.io/en/stable-10.1/about/emulation.html)에 TI C6000이 없다. Qualcomm Hexagon은 다른 ISA다. | 해당 공식 지원 목록 기준 즉시 사용 가능한 C64x+ backend가 아니다. 별도 비공식 포크의 존재 가능성은 배제하지 않는다. |

## 최소 검증 제안과 비용

1. **ISA 문턱:** 격리 환경에 사용 가능한 C64x+ 시뮬레이터가 이미 있는지 확인하고, 같은 32비트·16비트 병렬 packet과 branch delay를 TI 또는 실칩의 신뢰 가능한 예상 레지스터 값과 대조한다. 컴파일러/시뮬레이터 버전·라이선스, 입력 해시, 정지 PC와 명령 수를 기록한다. 이 단계는 실제 DSP보다 ISA 모델 검증이다. 현재 실행 불가: 호환 simulator 미설치·미검증, 여유 RAM 약 1GiB, 대형 설치 금지.
2. **부팅 최소 시험:** 50개 레코드를 사설 메모리에 원래 주소로 복원하고 각 세그먼트 해시와 겹침을 검사한다. 실행 가능한 주소공간·스택·제어 레지스터 초기 조건을 확인한 뒤 원래 reset entry부터 제한된 명령 수로 진행한다. 처음에는 `83d99264` 및 `83c00800/804` watchpoint, 잘못된 명령·미매핑 접근에서 실패로 중단한다. 요청 `abcd5678`은 독립 ARM측 입력으로만 제공하고 `5a5a7c7c`가 **실제 DSP 명령 실행에 의한 쓰기인지** 추적한다. 미응답 대조와 잘못된 요청·비어 있는 이미지 대조는 응답이 없어야 한다. 강제 응답은 계약 테스트일 뿐 실행 성공이 아니다.
3. **명령 왕복:** 최소 queue·address translation·mailbox/interrupt 대역과 양쪽 스케줄링을 명세하고 0a00의 생성·전달·검증을 한 건씩 추적한다. 가짜 장치 측 완료와 실제 DSP 생성 응답을 구분하고 태그/순서/타임아웃/초과 쓰기를 대조한다. 이 단계는 가상 장치 프로토콜이며 실제 DSP 성능·DMA 동작의 근거가 아니다.
4. **영상:** codec 메모리·QDMA/iVLCD·캐시·버퍼 수명 및 디스플레이 fence를 별도로 구현·검증한 다음 여러 IDR/P 참조 벡터와 잘못된 성공, stale frame, delayed completion, 중단을 대조한다. 올바른 픽셀만으로 실기 시간이나 안전한 공유를 증명하지 않는다.

복원 원본 바이트는 약 2.33MiB이고 DSP 목적 주소 창은 4MiB지만, 이는 **데이터 크기**다. Ghidra/CCS JVM, 모델·컴파일러·OS의 실제 메모리, 구현 기간과 처리 속도는 측정되지 않았다. Ghidra/CCS를 동시에 Astra 게스트와 실행하거나 임의 대형 설치를 진행하지 않는다. 펌웨어 이미지 파일은 결과물에 포함하지 않는다.

## 재현

```powershell
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
$rom='D:/gd13my-h264-neon/build/ti-codec-static/rom/dsp_bridge.dll'
$dis='D:/gd13my-h264-neon/build/ti-codec-static/gnu/tic6x-dis.exe'
& $py -B tools/oasis_cpu_inventory.py --repo D:/GD13MY-Dev-Interim/Repo
& $py -B tools/oasis_dsp_image_evidence.py --bridge $rom --dis $dis
& $py -B tools/oasis_dsp_boot_arm.py --bridge $rom
```

실기 설치 HOLD, 순정·RC5 보존, NEON 강제 활성화·보호영역 쓰기·불량 USB 금지 및 OEM/TLS 검증 유지를 계속 적용한다.

## 순정 첫 두 패킷 제한적 명령 실행 (후속)

[재현 코드](../../../tools/oasis_dsp_first_packets.py)는 해시 고정 원본에서 시작 512바이트를 읽고 GNU tic6x 역어셈블 결과와 일치하는지 확인한 후, 별도 최소 명령 모델에서 첫 두 단일 명령 패킷을 실행한다. [원본 결과](RAW_LOGS/first-packets.json): 합성 초기 B0 `deadbeef`에서 `83c00000: 000d602a MVK .S2 6848,B0`은 B0=`00001ac0`, 다음 PC=`83c00004`; `83c00004: 0041f96a MVKH .S2 0x83f20000,B0`은 B0=`83f21ac0`, 다음 PC=`83c00008`이다. 이 두 값은 명령 의미로 계산한 결과이며 GNU는 명령 디코드 대조에 사용했다. 두 명령은 병렬 비트가 꺼진 각각의 단일 명령 패킷이다.

첫 미지원 명령은 `83c00008: 00000362 B .S2 B0`이다. 시험 모델은 분기 지연 슬롯 및 제어 흐름을 구현하지 않았으므로 실행 전에 중단한다. 이 제한은 C64x+ ISA 자체의 미지원이 아니라 **이 시험 모델의 미지원**이다. 초기 B0은 합성값이며 결과는 명령 모델의 실행이지 독립된 완전 C64x+ 에뮬레이터, 실제 DSP 부팅, 주변장치 또는 실기 성능의 증거가 아니다. 외부 독립 실행기와 교차 실행은 여전히 필요하다. [geepot 확장](https://github.com/geepot/ghidra-c6000/blob/main/docs/release.md)은 기본 lifting이 완전한 패킷 실행기가 아니라고 명시한다.

```powershell
& $py -B tools/oasis_dsp_first_packets.py --bridge $rom --dis $dis
```

## 첫 분기와 지연 슬롯 후속 검증

[TI SPRU732J 표 3-3과 B 명령](https://www.ti.com/lit/ug/spru732j/spru732j.pdf#page=64)의 5개 branch delay slot 및 레지스터 분기 의미를 원본 명령에 적용했다. [branch-delay.json](RAW_LOGS/branch-delay.json), [재현 코드](../../../tools/oasis_dsp_branch_trace.py)는 해시 고정된 8개 원본 명령어와 GNU 출력을 검증한다. 조건 없는 정상 실행과 올바른 주소 매핑을 가정한다.

`83c00008 B .S2 B0`은 앞선 두 명령이 만든 `83f21ac0`을 분기 목적지로 읽는다. 이어서 단일 명령 다섯 패킷은 `83c0000c MVK 0,B0`, `83c00010 MVC B0,IER`, `83c00014`, `18`, `1c`의 각각 `NOP 1`이다. B0가 첫 슬롯에서 0이 되어도 앞서 읽힌 목적지는 변경되지 않으며 다섯 슬롯 이후 다음 실행 주소는 `83f21ac0`이다. IER에 0을 쓰는 명령은 확인되지만 제어 레지스터 적용 시점·외부 IRQ는 모델링하지 않았다. 이는 명령 규칙을 적용한 **정적 제한 추적**이며 실제 독립 엔진 실행이나 DSP 시작 성공을 입증하지 않는다.

외부 엔진 대조를 위해 공개 [geepot/ghidra-c6000](https://github.com/geepot/ghidra-c6000) 소스 commit `aadef295d203f4e6eca894431b5ea0416880cd4d`를 별도 임시 폴더에 받아 README, build.gradle 및 release 제한을 읽었다. 요구 조건은 Ghidra 12.x와 해당 JDK이며 `build.gradle`은 `GHIDRA_INSTALL_DIR`의 Ghidra 빌드 스크립트를 요구한다. 이 환경에서 `GHIDRA_INSTALL_DIR` 미설정, `gradle`과 `analyzeHeadless` 명령 미발견이며 확인한 Ghidra 사용자 디렉터리에는 캐시만 있다. 따라서 빌드·외부 엔진 실행은 시도 가능한 준비 상태에 도달하지 못했다. 이는 시스템 전체에 설치가 없다는 증명은 아니다. 다운로드 코드를 실행하거나 펌웨어를 전송하지 않았다. Ghidra와 호환 JDK/Gradle이 준비되면 공개 소스의 테스트 하네스를 검토해 동일 원본 구간을 로컬에서 실행하고 레지스터·PC를 교차 검증해야 한다. 확장 자체도 기본 lifting이 완전한 패킷 에뮬레이터가 아니므로 분기 지연 지원을 따로 확인해야 한다.

```powershell
& $py -B tools/oasis_dsp_branch_trace.py --bridge $rom --dis $dis
```

## 공개 Ghidra C6000 엔진 교차 실행

앞서 기록한 외부 엔진 준비 차단은 Astra가 Ghidra/JDK/Gradle의 실제 위치를 알려주어 해소됐다. `geepot/ghidra-c6000` commit `aadef295d203f4e6eca894431b5ea0416880cd4d`, Ghidra 12.2, JDK 25, Gradle 9.4 offline으로 `c6000_le.slaspec`을 컴파일하고 확장을 빌드했다. 확장은 격리된 사용자 설정 폴더에만 설치했으며 기존 Ghidra 설치는 변경하지 않았다. JAVA_TOOL_OPTIONS 및 headless JVM 최대 힙은 256MiB, Gradle worker는 1이다. 첫 SLEIGH 컴파일의 Ghidra 런처는 USERPROFILE 변경에도 기존 사용자 AppData의 application.log를 사용했다. 이후 APPDATA와 LOCALAPPDATA도 격리했다.

해시 고정된 `.061 dsp_bridge.dll`의 원본 512바이트를 로컬 임시 파일로 추출하여 `0x83c00000`에 Raw Binary로 적재했다. [Ghidra 실행 스크립트](../../../tools/OasisFirstPackets.java)는 실제 확장의 C6000 p-code와 `EmulatorHelper.step`을 사용한다. [출력 발췌 로그](RAW_LOGS/ghidra-first-packets.log)에서 첫 명령 `MVK.S2 0x1ac0,B0`은 `deadbeef → 00001ac0`, PC `83c00000 → 83c00004`; 두 번째 `MVKH.S2 0x83f2,B0`은 `00001ac0 → 83f21ac0`, PC `83c00004 → 83c00008`로 실행됐다. 두 결과가 앞의 독립 제한 모델과 일치한다. 초기 B0는 합성값이다.

이것은 공개 외부 명령 의미 모델에서 **순정 두 명령의 실행**을 확인한 결과다. 분기와 지연 슬롯은 역어셈블만 했으며 외부 엔진에서 실행하지 않았다. Ghidra 확장 자체도 기본 lifting이 완전한 패킷 에뮬레이터가 아니라고 밝힌다. 실제 DSP 시작, IRQ, DMA, 영상 디코딩 및 실기 성능을 입증하지 않는다. 펌웨어는 저장소나 외부로 반출하지 않았다.

재현: 위 원본 해시를 먼저 확인하고 로컬 원본 PE RVA `0x1238`에서 512바이트를 사설 임시 파일 `stock-reset.bin`으로 추출한다. 공개 확장 소스의 `data/languages/c6000_le.slaspec`을 Ghidra `support/sleigh.bat`으로 컴파일하고, `GHIDRA_INSTALL_DIR`을 지정해 Gradle `--offline --no-daemon --max-workers=1 -Dorg.gradle.jvmargs=-Xmx256m buildExtension`으로 빌드한다. 생성 ZIP을 격리 사용자 AppData의 `ghidra/ghidra_12.2_PUBLIC/Extensions`에 푼다. `JAVA_HOME`, `USERPROFILE`, `APPDATA`, `LOCALAPPDATA`, `JAVA_TOOL_OPTIONS=-Xmx256m`, `GHIDRA_HEADLESS_MAXMEM=256M`을 격리 설정하고 headless를 다음 인자로 실행한다. `OasisFirstPackets.java`를 scriptPath에 둔다.

```text
analyzeHeadless.bat <private-project-dir> oasis -import <private-stock-reset.bin> -loader BinaryLoader -loader-baseAddr 0x83c00000 -processor C6000:LE:32:default -noanalysis -scriptPath <script-dir> -postScript OasisFirstPackets.java -deleteProject
```

## 외부 엔진의 분기 지연 한계

같은 확장의 `C6000PacketContext.prime`과 `C6000DelaySlots.recover`를 적용해 순정 `83c00008` 지연 윈도 5개를 복구했다는 결과를 얻었다. 그러나 Ghidra `EmulatorHelper.step`에서 분기를 실행하면 PC는 `83f21ac0`이 됐지만 B0는 `83f21ac0`으로 유지됐다. TI 규칙상 첫 지연 슬롯의 `MVK 0,B0` 효과가 관측되어야 한다. 따라서 이 headless 구성에서 분기 지연 실행은 **검증 실패**다. 자동 분석을 끈 직접 스크립트 설정과 공개 엔진의 해당 실행 경로 중 어디에 근본 원인이 있는지는 확정하지 않는다. recovery 전 대조에서도 동일했다.

순정 목적지 세그먼트 `83f21860` 길이 `0x440`, PE 소스 VA `102539d8`를 원 주소에 적재했고 PC를 재주입하지 않았다. 목적지 이후 탐색에서 `83f21af0 MVC B3,CSR`은 CSR 미초기화 경고가 났다. 후속 재현은 이 명령 실행 전에 멈춘다. 앞선 지연 슬롯이 누락되었으므로 이 탐색을 정상 부팅이나 정상 하드웨어 상태로 해석할 수 없다. 처음 시험에서는 `83ef8dd4`에서 미매핑으로 중단했지만, 그 전에 CSR 미초기화와 미검증 두 번째 분기를 지났으므로 실제 MMIO/최초 주변장치 접근이라고 판정할 수 없다. 미지원 명령과 미매핑/미초기화 상태는 구분해 기록한다.

[시험 코드](../../../tools/OasisBranchRun.java)와 [두 실행의 로그 발췌](RAW_LOGS/ghidra-branch.log)를 제공한다. 위 headless 재현 인자에서 `-postScript OasisBranchRun.java <stock-target.bin>`으로 바꾸고, 목적지 파일도 해시 고정 bridge의 레코드에서 로컬 추출한다. 두 세그먼트만 적재하며 실제 DSP 연산·IRQ·DMA를 재현하지 않는다.

## geepot 전용 패킷 스케줄러 시험

공개 소스 `aadef295d203f4e6eca894431b5ea0416880cd4d`의 `docs/pipeline-schedules.md`와 `src/main/java/c6000/C6000PipelineCompiler.java`를 확인했다. 전용 `C6000PipelineCompiler`는 패킷과 미완료 분기 등을 제한된 CFG/p-code로 컴파일하며, 일반 `EmulatorHelper.step`은 이를 자동 실행하지 않는다. 문서는 결과 `Result.code()`를 별도의 p-code executor에서 실행하도록 한다. 이 경로는 임의의 전체 DSP 실행기가 아니며 명시적인 진입 및 범위 근거가 필요하다.

순정 첫 32바이트를 원 주소에 읽고 8개 명령을 역어셈블해 임시 프로그램의 함수 범위로 지정한 뒤, packet context와 delay-window recovery를 적용하고 전용 컴파일러를 실제 호출했다. [시험 코드](../../../tools/OasisScheduleProbe.java), [원본 출력 발췌](RAW_LOGS/ghidra-schedule.log): `unresolved register branch B.S2 B0`로 거부됐다. 이는 도구의 `C6000PipelineCompiler.java:1294`에서 반환이나 알려진 호출이 아닌 레지스터 분기를 거부하는 코드와 일치한다. 소스 문서는 미해결 레지스터 분기 대상의 범위 제한을 명시한다. 합성 함수 경계는 분석용 메타데이터이며 원본 바이트를 바꾸지 않았다.

따라서 이 전용 경로로도 B0·IER 지연 슬롯 결과는 실행 검증하지 못했다. 원인 자체는 실제 컴파일 거부로 재현했으나, 해당 도구의 다른 API 또는 향후 수정 버전까지 불가능하다고 단정하지 않는다. 목표 주소, B0 결과나 CSR 상태를 주입하지 않았고, 펌웨어를 외부에 보내지 않았다. 위의 Ghidra 재현 명령에서 `-postScript OasisScheduleProbe.java`를 사용한다.

## 제한적 순정 reset 패킷 실행 확장

연구용 [geepot 패치](../../../tools/oasis-dsp-experiment/reset-schedule.patch)는 순정 진입점의 연속 12바이트 `MVK B0; MVKH B0; B B0` 정확한 opcode만 허용하고 다른 쓰기·조건부 명령·다른 입력 및 중간 진입 참조를 거부한다. 범용 상수 전파가 아닌 **특정 순정 패턴 증명**이다. 분기를 종료 경계로 취급해 스케줄러의 기존 return 경로를 재사용하며 목표값은 명령 실행 당시 B0에서 캡처한다. PC, 최종 B0, IER 또는 목적지 값을 주입하지 않는다. 이것은 실제 함수 복귀라는 주장이 아니라 분기 직후 관찰을 위한 경계다. drained entry와 순정 단일 진입을 가정하며 독립적 입증이 필요하다.

패치된 `C6000PipelineCompiler`가 생성한 92개 p-code를 Ghidra `PcodeExecutor`로 실제 실행했다. [원본 로그 발췌](RAW_LOGS/ghidra-schedule-patched.log): 합성 초기 B0 `deadbeef`, IER `ffff`; `83c00008` 분기 직전 B0 `83f21ac0`; 첫 슬롯 완료 후 B0 `0`; 둘째 슬롯 완료 후 IER `0`; 나머지 세 NOP 실행 후 캡처된 목적지 `83f21ac0`. 이는 원본 명령 실행 모델 결과이고 실제 DSP/IRQ/부팅 성공은 아니다. IER의 비트별 실기 하드웨어 동작은 모델로 검증할 수 없다.

부정 대조는 원본의 사설 512바이트 복사본에만 적용했다. 첫 MVK의 조건 필드를 바꾼 경우와 첫 작성 명령을 NOP로 바꾼 경우 모두 `unresolved register branch B.S2 B0`로 거부됐다. 중간 쓰기 삽입은 최초 두 명령과 분기가 바로 연속된 정확한 패턴 조건 때문에 허용되지 않지만 별도 삽입 시험은 수행하지 않았다. 원본 및 펌웨어는 바꾸지 않았다.

재현: [입력 생성기](../../../tools/oasis-dsp-experiment/make-inputs.py)는 bridge 해시를 확인한 뒤 격리 디렉터리에 원본 첫 세그먼트와 두 합성 대조군을 만든다. geepot commit `aadef295d203f4e6eca894431b5ea0416880cd4d` 사본에 패치를 적용하고, 앞 절의 Ghidra 12.2/JDK25 경로에서 수정된 `C6000PipelineCompiler.java`를 전체 Ghidra `lib/*` 및 원본 C6000.jar classpath로 `javac -J-Xmx256m` 컴파일한다. 생성된 `C6000PipelineCompiler*.class`를 **격리 사용자 폴더의 C6000.jar 사본에만** 교체한다. 위 headless 재현 명령을 [실행 스크립트](../../../tools/oasis-dsp-experiment/OasisScheduleProbe.java)와 각 입력에 대해 수행한다. `stock-reset`은 92 p-code 실행 결과를, 두 대조군은 컴파일 거부를 출력한다. 실험 확장을 제품이나 순정 Ghidra에 설치하지 않는다.

## 첫 분기 목적지의 상태 인계와 CSR 차단

[a2b91b9의 제한적 스케줄 실행](RAW_LOGS/ghidra-schedule-patched.log)에서 반환된 목적지와 **같은 `BytesPcodeExecutorState`**를 이용해 첫 순정 블록의 각 명령 p-code를 순서대로 실행했다. [코드](../../../tools/oasis-dsp-experiment/OasisFirstBlock.java), [실행 로그 발췌](RAW_LOGS/ghidra-first-block.log). 실행기가 캡처한 주소 `83f21ac0`에서 시작했으며 목적지나 계산 결과를 레지스터에 따로 넣지 않았다. 결과: `B15=83d76928`, `B14=83eff840`, `B3=0`, `IER=0`, `AMR=0`. IER은 지연 슬롯의 0과 첫 블록의 재설정이 이어진 것이다.

입력 레지스터 저장소는 시험을 위해 초기화됐으며 B0 `deadbeef`, IER `ffff`도 합성 시작값이다. B15/B14/B3/AMR의 의미 있는 값은 블록의 해당 쓰기 이후만 주장한다. 블록은 원문에 일치하는 12개 명령을 확인하고 memory load/store·외부 흐름 등을 거부하며 각 명령 p-code를 순차 실행했다. 따라서 **값 의미의 모델 시험**이며 이 구간의 파이프라인 타이밍이나 병렬성은 검증하지 않는다. 명령 실행 후 메모리/MMIO 접근은 없었고 `83f21af0 MVC B3,CSR`의 기존 CSR 상태가 미확정이므로 실행 전에 중단했다. 별도 예비 Ghidra 실행에서 이 명령은 CSR 미초기화 경고를 낸 바 있다. 이는 이 시험의 첫 검증 차단점이지 실제 기기 부팅 실패의 증거가 아니다.

[원본 50개 로드 레코드 대조](RAW_LOGS/ghidra-first-block-map.json): 코드 `83f21ac0`은 `[83f21860,83f21ca0)` 안, `B15=83d76928`은 `[83d76940,83dad5a0)` 시작보다 24바이트 앞, `B14=83eff840`은 `[83efcde0,83eff840)`의 배타적 끝 주소다. 적재 레코드에 속하지 않는다는 사실은 예약되지 않은 RAM이나 잘못된 스택을 의미하지 않는다. 실제 RAM 맵·예약·사용 가능 여부는 미검증이다. [세그먼트 추출기](../../../tools/oasis-dsp-experiment/extract-target.py)는 원본 bridge와 해당 세그먼트 해시를 검증한다. 위 headless 명령에서 `-postScript OasisFirstBlock.java <stock-target.bin>`을 사용한다. 실기 DSP, 장치, WinCE 및 USB는 사용하지 않았다.

## CSR 합성 상태와 다음 분기 조사

[TI SPRU732J 2.9.3](https://www.ti.com/lit/ug/spru732j/spru732j.pdf#page=38)은 CSR의 CPU ID·revision이 MVC로 쓰이지 않으며 EN은 reset 후 불확정이고 일부 필드는 supervisor 권한을 요구한다고 설명한다. geepot `data/languages/c6000_manual.sinc:29–32`도 이전 CSR을 읽어 보존하는 필드가 있다. 따라서 앞 시험에서 0으로 초기화된 미확인 CSR을 실제 기기 상태로 취급해서는 안 된다.

[별도 CSR 대조 시험](../../../tools/oasis-dsp-experiment/OasisCsrProbe.java)은 순정 B3=0을 쓰기 전에 CSR `10000100`을 **합성 가정**으로 지정했다. Ghidra p-code는 CSR `10000100`을 유지했고 이어 원문 MVK/MVKH로 B4 `83ef8dd4`를 만들었다. [로그 발췌](RAW_LOGS/ghidra-csr-probe.log). 이는 선택된 하나의 입력에 대한 ISA 모델 실험이며 실제 OMAP CSR·권한·reset 값 또는 순정 부팅을 증명하지 않는다. 원래 조건이 불명인 상태의 실행은 이전처럼 CSR에서 차단된다. 두 번째 `83f21afc B.S2 B4`는 첫 번째 B0 전용 제한 패치의 허용 대상이 아니고 분기 지연 실행 및 도착 후 주변장치 모델이 없어 **실행 전** 중단했다.

[원본 바이트 GNU 역어셈블](RAW_LOGS/dsp-next-windows.json): 분기 주소와 다음 대상 `83ef8dd4`는 각각 로드 세그먼트 `[83f21860,83f21ca0)`, `[83ef67e0,83ef9b40)` 안이다. 정적 목록에는 `addkpc`와 compact/병렬 명령 및 `01840000` 기반 store/load가 나온다. 명령을 실행하지 않았고 해당 주소의 장치 의미, 접근 허가·순서·DMA/MMIO 효과는 입증하지 못했다. branch delay, compact packet, 메모리 매핑과 실제 외부 상태 모델이 선행되어야 한다. 현재 실제 DSP 부팅·alive 응답·Mailbox/shared-memory 명령 처리 및 실제 코덱 실행은 확인하지 못했으며 강제 성공 응답도 만들지 않았다. 전체 에뮬레이터 구현과 별개로 TI의 C64x+ cycle simulator 또는 적합한 검증된 실행 엔진이 필요하다.

재현은 앞 절의 headless 명령에서 `-postScript OasisCsrProbe.java <stock-target.bin>`을 사용한다. 정적 창은 `python -B tools/oasis-dsp-experiment/inspect-next.py --bridge <dsp_bridge.dll> --dis <tic6x-dis.exe>`로 얻는다. 고정된 합성 CSR은 시험 코드에서 명시적으로 확인할 수 있다. WinCE·기기 미사용, D: 여유 약 57GiB, 순정 원본 불변.
