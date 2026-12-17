# OASIS 29 · 저장장치 및 재복구 감사

187d106 이후 PC 전용. 실기 HOLD. RC6 미제작. 보호 영역 및 FAT 직접 수리 없음.

## 판정 변경

- [명령별 근거](oasis29/proof.json)에서 27C 설치의 쓰기 3902와 3903이 DiskA 기준 3072, 7680 섹터의 첫 항목을 0x0ffffff8에서 210132로 바꾸었다. 이 값은 마지막으로 체인에 연결됐지만 자기 FAT 값이 0이었던 클러스터 번호와 같다. 일치만으로 상위 할당 함수의 원인을 확정할 수 없다. 복원 중 전원 차단보다 앞선 **공간 부족 설치 중의 별도 손상**이다.
- [두 반환](oasis29/pc27.json) 모두 일반 OEM 완료 및 USB 없는 부팅 뒤에도 이 값이 남았다. 이전 해시와 화면 검증은 유효하지만 저장장치 전체 정상이라는 판정은 철회한다. [PC26 정상 여섯 단계](oasis29/pc26.jsonl)는 기존 저널을 강화한 기준으로 다시 판독했다. 새 설치 시험이 아니다.
- PC26 설치 3147과 27C 반환 8에서 각각 디렉터리 짧은 이름 첫 바이트가 0xe5로 바뀌었다. 3555와 8에서 자른 별도 사본을 분석했다. 미소유 68505개 및 69809개가 각각 해당 초기 체인에 포함되며 재시도 뒤 클러스터 집합과 번호를 포함한 전체 섹터 해시가 같다. 체인 귀속은 초기 슬롯과 할당 사본 대조다. 파일 내용 복원 가능성이나 다른 위치에 복사해도 안전하다는 의미는 없다.
- PC 감사 및 [ARM 사전 검사 26조건](oasis29/fat.json)에 예약 항목·부트 섹터 사본·FSInfo 서명 및 범위 검사를 추가했다. .061 기준 프로필에만 적용하며 힌트를 실제 공간으로 사용하지 않는다. ARM의 반환 9는 순회 전 거부다. 미소유 수치는 별도 진단에서 계산했다. [복구 매체 재해시](recovery29.md)의 축소 ARM 14건도 총괄에서 대조했다. wchar_t 링크 경고 유지. 실행기 재열기 및 독립 진입 미해결.
- Terra c6ed791의 CMD25 모델은 가상 명령 단위 휘발성 가시성만 제공한다. 실제 MMC의 일부 쓰기 및 영속화를 입증하지 않는다. 순정 커널을 수정하지 않는다.

## 재현

기존 가상 자료 전용. Ops/Enter-GD13MY.ps1 및 PYTHONPATH=tools;src;tests 설정 뒤 프로젝트 Python으로 tools/oasis29_provenance.py, tests/oasis_fat27_arm.py, tools/oasis26_results.py, tools/oasis27_results.py 순서로 실행한다. 마지막 명령은 알려진 손상의 거부를 확인하는 음성 대조이며 프로세스 종료 0은 복원 승인이 아니다. unittest 모듈은 tests.test_oasis29_metadata, tests.test_av9_raw, tests.test_gd13my_oem_media, tests.test_oasis27_trace, tests.test_oasis27_menu를 실행한다.

## 가상 MMC 쓰기 전 중단

[PC 관찰기](../../../tools/oasis27_trace.py)는 ordered 시험에서 첫 요청의 디스크와 시드 섹터를 검사하고, 각 명령 마지막 FIFO 조각을 포함하여 [잔여량과 예약 항목](../../../tools/oasis29_interlock.py)을 확인한 뒤에만 원래 컨트롤러에 최종 조각을 전달한다. 거부는 PC 실험 예외로 종료한다. 이전 요청을 취소하거나 게스트에 성공을 반환하지 않는다. 기존 손상 주입 재현은 보존된 로그에서 읽기 전용으로 수행한다. 거부된 시드로 종전 중단 재실행을 자동으로 허용하지 않는다.

- tests/oasis_interlock29.py [검사](oasis29/interlock.json)에서 관측 구간 두 사본 각각 65536개 여유를 기준으로 PC26 최저 67577개, 27C 명령 2719 예상 65464개로 차단됐다. 이 수치는 전체 공간 또는 실제 컨트롤러 한계가 아니다. 정상 연결과 파일 소유권은 최종 검사에서 별도로 대조한다.
- tests/oasis_fifo29.py [가상 컨트롤러 재전달](oasis29/fifo.json)에서 실제 AppPartitionOverlay와 ReadOnlyHsMmc를 사용했다. 명령과 본문은 기존 로그, FIFO 호출 분할은 시험기로 구성했다. PC26 6780건 기록은 전체 SHA가 같았다. 27C는 2718건까지만 TC 완료, 2719번째 변경 없음. 두 번째 섹터의 FAT[0] 오류를 합성한 두 시험에서 overlay·로그·TC 게시가 없었다. ARM 게스트를 다시 실행한 결과가 아니다.
- 순정 디스크의 exfat.dll 베이스 0xc02c0000, RVA 0xd8c0 및 0xd95c 사이에는 인덱스 4배로 위치 획득 후 상태에 따라 상위 4비트를 제외하고 값을 기록하는 ARM 경로가 있다. 직접 호출 지점 0xcb04, 0xdb3c, 0xdc24. 해당 실행에서 어느 호출자가 이 기록을 유발했는지는 미확인이다. 순정 변경 없음.
- 가상 USB 생성기의 FSInfo 끝 표식이 496에 있던 문제를 508로 수정했다. 496–507은 0이고 기본·백업 섹터가 일치하는지 재검사한다. 이전 OEM 실행과 새로운 USB 메타데이터는 구별한다. 이 오류와 DiskA의 FAT[0] 변경 사이의 인과관계는 확인되지 않았다.

## OASIS 29 · OEM 단계 전후 검사

[실행 코드](../../../tools/oasis26_oem.py)와 [입력 고정](../../../tools/oasis29_admission.py)을 연결했다. 순정 DiskA, 전체 가상 매체와 각 입력 저널은 자식이 끝날 때까지 Windows 읽기 공유로 잡고, 단계별 진입 직전과 종료 직후 DiskA를 다시 판정한다. applied 단계는 별도 옵션이 없어도 명령별 사전 검사를 거친다. 거부된 출력은 증거로 남기되 다음 입력에 추가하지 않는다.

[대조 시험](../../../tests/oasis_admission29.py)과 [결과](oasis29/admission.txt)는 자식 실행만 기존 기록으로 대체했다. PC26 여섯 단계가 통과했다. 해시 변경, 27C FAT 예약 항목 손상, 3555 중단의 미소유 68505개, 복원 중 재중단 기록은 자식 실행 전에 거부됐다. 3555 기록을 자식 출력으로 사용해도 다음 단계에서 제외됐다. 실제 OEM 재실행이나 기기 보호를 입증하지 않는다.

최초 구현은 393216 이상 할당이 있으면 거부했다. PC26 순정 반환과 콜드 부팅의 nfdNaviGui_lit.gcf 94610개 중 968개는 394624~395692 사이에 정상적으로 연결됐다. 따라서 물리 인덱스 검사는 2~512001 전체에 적용하고, 모든 사용량을 기존 393214개 예산에서 차감한다. 예산을 늘리거나 높은 클러스터를 추가 여유로 사용하지 않는다. 경계 밖 참조, 패딩 기록, 32MiB 미만을 거부한다. 기존 설치 계획의 사전 공간 필터도 유지한다. tests/oasis_fifo29.py 재실행에서 정상 6780개 해시가 일치했고 27C는 2719에서 중단했다.

## OASIS 29 · 읽기 실패가 후속 성공에 가려지는 문제

가상 MMC CMD17·18에서 호스트 seek/read 예외는 기존처럼 호스트 시험을 중단하고 재발생시킨다. 단축 읽기의 기존 모의 오류 응답은 유지한다. 두 경우 모두 이전 수신 버퍼와 DMA 진행 상태를 비우고, 최초 실패는 같은 인스턴스에서 리셋 및 정상 재시도 이후에도 유지한다. OEM 관찰기는 실패가 있으면 정상 설치·복구 판정과 RAM 저널 저장을 차단한다. 물리 쓰기 보호 오류와 구분한다.

가상 CE 10의 CSRE=0은 Terra의 b0755a5·e12cb7f와 [TI SPRUFD2 §1.7.2.3 및 STAT](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/968/OMAP35xx_2D00_MMC_2D00_SD_2D00_SDIO_2D00_Interface.pdf)의 조건을 대조했다. 이 관측에서 CERR를 강제로 세울 근거는 없다. CSRE가 설정된 다른 경우와 BWE=0에서의 DATA 접근은 별도 모델 과제다. 탐색기 대기 원인으로 확정하지 않는다.

GD13MY_CLOCK_DLL에 검증된 gd13my-block-clock.dll(de47267a…65e5)을 지정한 뒤 python -m unittest로 tests.test_oasis29_fault, tests.test_av10_io, tests.test_gd13my_oem_media, tests.test_oasis29_metadata, tests.test_av9_raw, tests.test_oasis27_trace, tests.test_oasis27_menu, tests.test_gd13my_peripherals, tests.test_gd13my_viewer, tests.test_gd13my_native_timer 111건 모두 통과했다. 이 관찰기 수정은 앞의 탐색기 실행 이후 적용했다.

후속 수정에서 명시적인 R1/R1b 보호 거절의 WP_VIOLATION과 CSRE bit26·IE bit28이 모두 설정된 경우에 한해 CERR를 반영했다. BWE=0에서 32비트 DATA 쓰기는 저장하지 않고 IE bit29가 설정된 경우 BADA를 반영한다. ERRI는 32비트 STAT W1C 후 남은 상위 오류에서 계산한다. ISE가 꺼진 경우 인터럽트를 내지 않는 조건도 확인했다. 위와 같은 10개 모듈 112건 통과. 정상 CMD24 거부 관측 조건인 CSRE=0은 그대로 유지한다. 모든 SD 프로토콜 및 타임아웃 구현으로 확대하지 않는다. 후속 검증은 새로운 실제 접근 관측에 따라 결정한다.

## OASIS 29 · 27D의 헤더와 본문 결속 실험

[실험용 슬롯](../../../src/ce/experiments/oasis_delta_pair29.h)은 헤더 44바이트에 성공하면 세대 번호를 반환한다. 본문 열기와 중도 취소에 같은 소유자·세대·읽기 객체를 요구한다. 다른 요청이 읽는 동안 닫기나 취소를 허용하지 않는다. 새 방식은 전용 인터페이스다. 바이트 수를 반환하는 기존 헤더 방식과 혼용하지 않는다.

- [ARM](oasis29/pair.json)에서 tests/oasis_delta_handle27_arm.py --pair 21개, [기존 경로](oasis29/old-handle.json)에서 인자 없이 34개 검증. Unicorn의 원자 연산은 직렬 대역이고 압축 해제에는 순정 ARM 코드를 사용했다.
- [Windows x64](oasis29/race.json)에서 MSVC 개발자 환경으로 cl.exe /O2 /W4 /WX /std:c11 /Isrc/ce/experiments tests/oasis_pair29_host.c 명령으로 별도 빌드했다. 두 실제 스레드, 합성 입력, Win32 InterlockedCompareExchange와 이벤트 대조로 1000회 열기·읽기·닫기, 점유 중 7000회 거부를 확인했다. 읽는 동안 소유자와 동일한 ID까지 전달해 잠금 자체를 시험했다.
- 메모리 주소가 같아도 내용을 바꾸거나 객체를 재사용할 수 있다. 실제 파일 및 모듈 수명 고정, WinCE 원자 연산과 로더의 마지막 닫기, 스레드 종료 이후 처리 검증 전에는 제품에 연결하지 않는다.

## OASIS 29 · 실폰 표시권과 재연결 분리

[측정 원본](oasis29/handset.json)과 tests.test_oasis29_phone을 사용한다. 개인 시험 삼성폰, ARM Unicorn, 가상 CE API, WinUSB, 정수 h264bsd의 D 선택이다. 실제 녹음·화면 저장 없음. TLS 검증 유지. 카메라는 표시권 변수만 모사했다. present는 가상 표시 함수가 성공한 시점이다. 실제 광학 변화나 새 프레임임을 보장하지 않는다. 두 게스트가 별도로 구동 중이라 성능 비교에는 쓰지 않는다.

- phone은 세 장 대기 조건에서 4회 복귀 뒤 두 장만 제출하고 45초 게이트 종료. cycles는 매번 한 장 이상과 900ms를 기다렸다. grace27-worker 01be8c5c…의 6번째 반환 후 새 제출이 없었고 35초 종료 조건에서 정상 종료했다. 정지 화면과 STOP 경합의 원인 구분은 이 대조만으로 불가능하다.
- 종료 뒤 별도 45.18초 관측 내내 AOA였다. 같은 포트에서 초기화 없이 --resume-aoa로 한 번만 열자 첫 OUT 1544ms에 오류 121이 발생했다. TLS 진입 전 실패. 2초 대기만으로 설명할 수 없다.
- tools/oasis27_grace.py --return29 Workspace/oasis29/return29로 기존 5초 한정 START 처리와 진단을 격리 빌드했다. DLL e22f329510b02675eb9a0b364cc954bb397637eb9810e3c3fc050514e8f01cd4. tools/oasis29_phone.py --return29 실행에서 첫 반환 3502ms, 제출 3690ms, STOP projected 3702ms, START empty 3722ms, 재승인 3731ms, 다음 제출 4196ms 순서. 한 TLS 세션에서 가상 양보 10회와 복귀 직후 제출 10회, 최소 188ms, 중앙 653.5ms, 최대 923ms. 전체 20장, 서로 다른 해시 14개. worker_created=false로 비동기 작업자는 미검증이다. 종료 후 45.11초 동안 AOA만 관측하여 시험 종료 코드 2. 독립 시험 사이와 마지막 일반 모드 복원에만 승인된 PC 초기화 사용. 자동 재접속 성공 0회.
- 대조와 실험은 폰의 입력·시점이 달라 개선률을 산출하지 않는다. 실제 LCD와 터치, 긴 정지 화면과 이전 START가 섞이는 경우, 통화·DMB 및 실제 카메라 선점은 별도 조건이다. 일반 빌드와 RC5는 변경하지 않았다.

### 12월 17일 실폰 동일 주소 대조

일반 모드 `04e8:6860`의 삼성폰 한 대를 기존 포트에서 격리 ARM 벤치에 연결했다. 승인된 return29 DLL과 비공개 시험 입력의 SHA-256을 확인했으며, TLS 검증을 유지했다. 기존 홈 뷰어를 그대로 두었고 별도 WinCE 게스트는 실행하지 않았다. 아래에서 횟수는 ARM 표시 함수 제출이며 실제 LCD 계측은 아니다.

|대조|관측|
|---|---|
|최초 AOA 세션|버전 응답, TLS 및 서비스 검색 성공, 표시 제출 11회, 리스너 정상 종료. `WinUsb_Free`와 `CloseHandle` 모두 성공 보고.|
|같은 AOA 주소를 약 3초 후 다시 개방|동일 WinUSB 인터페이스와 bulk 파이프 개방 성공. 첫 bulk OUT 1,501.549ms에 native 121. 버전 응답·TLS 없음. 두 반환 API는 모두 성공 보고.|
|동일 AOA 상태에서 표준 USB 상태 조회|장치 및 IN·OUT 엔드포인트에서 각 2바이트 응답, 각 약 1.1–1.3ms. 두 엔드포인트 HALT 비트는 0. 그 뒤 bulk IN은 200ms 제한에서 209.282ms에 121, 첫 bulk OUT은 1,515.243ms에 121.|
|OUT 제한을 5초로 늘린 별도 대조|첫 bulk OUT 5,005.453ms에 native 121. 두 반환 API 성공 보고.|

일시적인 별도 ADB 서버로 읽기 전용 상태만 확인했다. Android는 accessory 기능과 USB 서비스의 accessory 항목을 계속 보고했다. Android Auto 패키지는 설치돼 있었고 전체 프로세스 목록을 확인한 회차에서 이름 또는 하위 프로세스가 4개 보였다. accessory 파일을 열고 읽는 프로세스·스레드와 Windows 전송 완료 조건은 직접 추적하지 않았다. ADB 서버는 종료했다. USB 모드 초기화, 포트·파이프 리셋, 폰 앱 중지, 실기 설치를 수행하지 않았다. 종료 직전 일반 모드로 돌아오는 것은 관측되지 않았으며 호스트 링크는 반환했다.

실패는 인터페이스 개방과 파이프 타임아웃 설정 후, TLS 진입 전의 bulk write에서 발생했다. 같은 AOA 상태에서 EP0 응답과 HALT 비트 0도 확인했다. 5초로 늘려도 전송이 끝나지 않았다. 이 자료로 폰 쪽 accessory reader와 호스트 bulk 스택의 책임을 단정할 수 없다. 기존 [핸들 유지 대조](oasis20.md)에서도 두 번째 OUT 뒤 버전 응답이 없었으므로 핸들 유지 자체를 재연결 해결책으로 사용하지 않는다.

PC 벤치의 `oasis27_phone.Device.trial()`이 하위 bulk 경로의 `last_failure`를 결과에 돌려주지 않아, `oasis29_phone`의 종료 후 관찰이 `KeyError`로 중단되던 결함을 수정했다. 실제 Cycling의 trial과 가짜 ARM attach·WinUSB로 첫 OUT 121을 주입했다. 수정 후 오류와 핸들 반환을 보존하고 후속 관찰을 호출한 뒤 기존 실패 코드로 종료했다. 관련 PC 시험 17건 통과.

연결된 삼성폰은 Windows에서 AOA+ADB(`18d1:2d01`)였다. 일반 ADB 권한으로 읽은 커널은 Linux 5.4.242, 보안 패치 수준은 2026-01-01이다. Google은 2026년 12월 Android common 커널에서 파일 디스크립터 하나의 종료가 다른 열려 있는 accessory 디스크립터의 읽기까지 끊을 수 있는 공유 상태를 분리했다. 유사한 실패 형태지만, 삼성폰에 해당 구현이나 수정이 들어갔는지와 실제 실패에서 이 경로가 실행됐는지는 확인할 수 없었다. 삼성 소스 포털은 조회 요청에 403을 반환했다. 재측정에서 주소·모드·GOODBYE 교환·첫 OUT을 같은 원본으로 결속해야 한다. [Android common 수정](https://android.googlesource.com/kernel/common/+/19ea4639ec024607c8506b2db20dc11488940b31) · [AOA 연결 사양](https://source.android.com/docs/core/interaction/accessories/aoa).

같은 AOA 상태에서 읽기 전용 확인을 추가했다. Android Auto 프로세스 4개와 서비스 레코드 2개가 있었고, 패키지 검색에서 USB accessory attach 활동도 확인했다. 네 프로세스의 파일 디스크립터 목록은 모두 권한 오류로 조회할 수 없었다. 따라서 `/dev/usb_accessory`의 개방 여부와 읽기 대기 여부는 미확인이다. 패키지 검색은 등록된 활동을 확인하며 실제 실행이나 accessory 개방을 의미하지 않는다. 활동 실행, 앱 종료, 새 USB 전송, 재열거 요청은 수행하지 않았다. 진단용 ADB 서버는 종료했다.

공개 Android common 커널의 이 버전에서는 사용자 공간의 `acc_read()` 경로가 bulk OUT 수신 요청을 큐에 넣으며, `acc_release()`는 `online`을 유지한 채 `disconnected`를 설정한다. 공개 프레임워크의 `openAccessory()`도 현재 accessory와 일치하는지 및 호출자 권한을 확인한 뒤 별도로 디스크립터를 연다. 이 코드에 따르면 호스트의 EP0 응답과 HALT 비트 0은 수신 앱의 읽기 준비 여부를 보여주지 않는다. 삼성폰이 같은 구현을 사용하거나 해당 실패에서 같은 순서로 실행됐는지는 미확인이다. 다음 원인 분리에는 정상 권한으로 수집한 폰 측 accessory 개방·읽기 수명과 같은 시각의 호스트 첫 OUT을 연결해야 한다. [Android common 커널](https://android.googlesource.com/kernel/common/%2B/ca53b8f1b44ac5a5a9eec34e4c88c2cba0d49d/drivers/usb/gadget/function/f_accessory.c#693) · [Android USB 프레임워크](https://android.googlesource.com/platform/frameworks/base/%2B/1f14eab551c8c0d32b5b922618c41ac3e72d85e3/services/usb/java/com/android/server/usb/UsbDeviceManager.java#1959).

### 12월 17일 · 한 번 물리 연결한 뒤의 실폰 재접속 시험

사용자가 케이블을 한 번 다시 연결한 직후 일반 삼성 USB 모드를 확인했다. 핀된 return29 ARM 벤치에서 정상 AOA 시작, 버전 응답, TLS와 서비스 검색, 서로 다른 가상 프레임 3개, 로컬 리스너 retire, WinUSB 인터페이스와 파일 핸들 반환 성공을 관측했다. 첫 계측기는 PE 파일 진단을 수집하지 않고 디버그 출력에서만 GOODBYE를 찾았기 때문에 종료 왕복 표식과 최초 AOA 주소를 기록하지 못했다. 케이블을 유지한 별도 프로세스에서 기존 AOA 인터페이스를 다시 열었고 첫 10바이트 bulk OUT은 1507.948ms에 121을 반환했다. 버전 응답·새 TLS는 없었다. 같은 전화의 Android 로그에 투사 해제 관련 이벤트 두 건이 있었지만 accessory 수신기 종료나 USB 전송 책임을 판별할 정보는 없었다.

같은 AOA 상태에서 OUT 약 60ms 전에 IN 호출을 시작한 별도 대조도 둘 다 121이었다. 캡처 도구를 시작하기 전 Windows USB 헤더 추적 권한이 거부됐다. 연결 중 케이블 조작, 포트·파이프 리셋, AOA 상태에서 START, 전화 프로세스 제어 또는 인증 변경은 없었다. AOA 유지와 첫 OUT 실패의 원인이 호스트 bulk 경계인지 전화의 accessory 읽기 수명인지는 미확정이다. 원본은 `Workspace/sol-usb-same-cable-20261217/cycle-1.jsonl`, `android-log-summary.json`, `preposted-in-control.jsonl`에 보존했다. `cycle-1.jsonl`은 두 프로세스의 상대 시계를 쓰며 GOODBYE부터의 연속 기록은 아니다.

PC 전용 `tools/oasis29_phone.py --return29 --same-cable-pair`는 한 프로세스에서 PE 진단 파일의 GOODBYE 송신·로컬 retire·종료 이유와 WinUSB 반환, 동일 포트의 AOA 주소 관계 및 다음 OUT 시작·완료를 기록한다. 기존 정상 GOODBYE 응답 또는 교차 종료 확인 없이 다음 회차를 시작하지 않는다. 20개 PC 시험에서 121, GOODBYE 응답 누락, 진단 필드 제한을 확인했다. 수정된 실행기는 현재 AOA 상태를 실제 읽기 전용 열거로 확인하고 새 세션을 시작하기 전에 종료했다. 전체 새 회차와 실제 재연결 문제는 해결되지 않았다.
