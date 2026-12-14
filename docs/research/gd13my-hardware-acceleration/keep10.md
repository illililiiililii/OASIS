# 순정 RBMedia 보존 실험 · .061 전용

실기 HOLD. RC5 자체는 [첫 설치 16단절](fat9.md)로 계속 불합격이다. 이 실험은 RC5에서 테마가 변경된 RBMedia를 **순정으로 남기는** 별도 PC 대조군이다. RC6가 아니다. 순정 리소스 표, 샷 및 파일 길이가 같아도 모든 순정 AV UI의 동등성을 보장하지 않는다.

## 재현

1. D:/GD13MY-Dev-Interim/Repo에서 Ops 환경의 Python으로 tools/av10_keep.py를 실행한다. 실험 출력은 Workspace/accel10/KEEP-EXPERIMENT-NOT-FOR-USB로 한정한다. 기존 경로가 있으면 중단한다. 고정한 RC5 archive 2개를 해제하고 순정 .061의 RB와 길이, 테이블 및 두 해시를 대조한다. 한 멤버를 빼고 오프셋, 디렉터리 길이, 멤버 수, 총량, MD5 및 OEM 메타데이터를 다시 산출한다. 122개가 RC5와 일치하고 OEM ARM 검증과 44개 파일 읽기 대조가 성공해야 진행한다. USB라는 이름의 폴더는 가상 장치 입력이다.
2. tools/av10_gate.py MEDIA STOCK으로 [고정된 순정 119개](binding9.md)를 확인한다. 이번 최초 사전 대조는 CE 실행과 병행했고 매체 사용 직전 잠금은 없다. 이후 시험은 실행 전 먼저 검사한다. 다른 형상·배치·저널이 있는 실제 기기에 대한 허가 수단이 아니다.
3. tools/av9_observe.py ../Ops/oem-observe.py를 이용한다. [기존 관측 조건](fat9.md)에 --disk stock-guarded.img, --staged-usb 위 실험 폴더, --staged-usb-32k. 최초 저널 없이 --boot-clock-mhz 4.5 --attach-after-registration --assist-navigation --software-gl-app stock-GDdNavi.exe --ui-replay Workspace/rc5/run/approved-update-replay.json --stop-after prepared. 이어 준비 저널만 --update-journal로 로드해 부팅 보조와 UI 재생 없이 32 MHz --stop-after applied. 양쪽 모두 --volatile-writes 및 별도 --ram-journal. 두 단계 모두 guest_stopped와 requested_stage_passed 확인. 원본 설치기와 모델, CRC 및 MD5 경로 유지.
4. tools/verify_av9_order.py APPLIED/oem.allocation.jsonl EXPERIMENT/archive로 122개 생성 순서 및 117개 직전 삭제, 총 87,982,562바이트 기록 요청 확인. RB 경로의 생성·삭제 요청 없음. app_normal_format_test R0=0, marker_delete_return R0=1, apply_common_return_one R0=1.
5. tools/av10_gate.py MEDIA STOCK PREPARED/writes.bin APPLIED/writes.bin --save-bench로 순정 119개와 실험 122개의 합성 기대 집합을 검사한다. 아래 저널 해시와 결과를 대조한다. 저널은 최종 섹터 집합으로 요청 횟수나 중간 기록을 증명하지 않는다. 준비 단계 DiskA 4, 그 밖 10,544개. 적용은 DiskA 175,663개, 밖 0개. 양 단계 모두 RB 데이터 LBA 160216부터 152767개와 겹치지 않았다. 양 FAT 일치, 소유 324673, 미소유 0, 설치 마커 없음. 총 123개 중 순정 대비 14개 추가 또는 변경. RB 클러스터 14812–167578, 단절 0. 기록 대상은 새 로컬 사본뿐이다.

|파일|SHA-256|
|---|---|
|APP.hdr|d1bdb413008bec91bef2a1f1932a17ba6903bf4bc3c2535df21cfd4c904239de|
|APP.spd.000|7d418e659d1f06ab10bde6ed0bfd75a3f2034680bc5369fdfd092dbb67a3beea|
|준비|4fb70cc90b21a32b87938079ff8a0bc4c8e06c7cef55d8954aa21e4363982b43|
|적용|f1892408f21c8a91da26f1824582c4846afa396d564f088d7bb121826c58b103|
|합성 DiskA|9a67df9bd7c636897a4ca69274eafba03436b8128f9cabede3ed9e11a602ed5c|

이 방법은 이미 존재하는 단편화를 고치지 못한다. RB가 없거나 손상된 기기 및 이전 전체 복원으로 배치가 달라진 기기는 대상에서 제외한다. 전체 순정 복원 패키지는 여전히 해당 리소스를 교체한다. 독립 복구를 대신하지 못한다.

## LCD 및 저장장치 장애 대조

위 합성 DiskA에 기존 RC5 cold-rollback 검증 뒤 보관한 DiskA3 설정 10511섹터를 별도 이관하여 매번 새 CE를 부팅했다. 준비 단계 DiskA3를 그대로 사용한 부팅은 아니다. USB 없는 순정 경고에서 동의 후 DMB 입력. 첫 무장애 대조에서는 후진 프레임 208/223/236과 해제 후 DMB 화면을 확인했지만 처음 두 장의 자동 캡처가 누락돼 최초 지연은 미확인이다.

두 번째·세 번째 시험에서는 lcd9.py의 RearObserved에 다음과 같이 연결했다. 고정 LBA는 이 실험 이미지 전용이다. av8_sequence.EVENTS의 DMB는 유지하고 후진 on/off를 23300000/25500000틱으로 정했다. poll_devices의 상위 처리 후 22000000/22030000/23200000틱에서 last_frame을 각각 .scan0/1/2.png로 남겼다. 첫 두 시점은 저장 직후 pointer.put((400,434,True))와 같은 위치 False를 한 번씩 넣었다. 발행된 화면이 바뀔 때 최초 판독들의 크기 및 시각도 기록했다.

~~~python
v.WindowedRun = observe_lcd(inject(fixture(watch(RearObserved)), 160216, mode, 65536))
~~~

- [short](av10-short.json). 첫 LBA 160247의 512바이트 중 마지막 한 바이트를 대역에서 제외했다. DTO/ERRI 포함 0x108001, 같은 시작 섹터 재요청 미관측. 자동선국 위치 입력 전후 모두 지도였다. 후진 요청 72.477초간 UART 증가 0, IRQ 증가 134337, LCD 후방 판독 0. 호스트 전체가 멈춘 것은 아니다. 가상 컨트롤러의 요청 실패 후 DMA 완료 누락과 CE 대기를 분리해야 한다.
- [delay](av10-delay.json). 같은 읽기 요청을 타이머 65740틱 뒤 처리했다. 실제 명령 완료는 후진 전이다. DMB 자동선국 버튼 상태 변경 뒤 후진 직전 다시 DMB 메인 화면이며 UART의 FullScanProc 완료도 요청 전이다. 후진 큐부터 첫 판독 FRAME 005까지 호스트 4.400초/86519틱, 다음 FRAME 006까지 4.464초/86781틱. 오류 시험과 달리 표시가 확인됐으나 동시 선국 도중을 입증하지 않는다.
- tools/verify_av10_io.py Workspace/accel10/{short,delay}-run 에 각 폴더를 하나씩 주면 2와 0이다. 종료 코드 0은 서로 다른 두 프레임 확인에 한정한다. 순정 AV 코드와 실제 eMMC의 장애 처리 판정은 보류한다.

## 추가 대조와 검사 범위

- tools/av10_keep.py --rollback-experiment는 순정 APP.hdr 및 APP.spd.000 원본 SHA-256을 고정한 뒤 RB만 제외한다. Workspace/accel10/ROLLBACK-EXPERIMENT-NOT-FOR-USB의 헤더 7aca5ad4f158c1586fe0a175d312eb6c27a0620c2f3b6bd3d0e754a807fad556 및 데이터 5bd91cc75275281f541e811fcfadc1ebd0cdbe7834d14a4cb6f8ad2441673404. 나머지 118개는 순정과 동일하다. 이 시험용 변형은 공식 전체 복원이나 비상 복구에 쓸 수 없다. 본체에서 해당 순정 RB를 잃으면 고칠 수 없고 다른 추가 파일 정리 여부도 설치 뒤 전수 검사해야 한다. 기존 122개 시험 아카이브 재계산도 종전 두 해시와 일치했다.
- tools/av11_bind.py PROFILE ../Ops/oem-observe.py ... 로 기존 av9_observe.py 대신 실행한다. keep, return, official은 각각 122, 118, 순정 119 기준으로 고정한 별도 PC 매니페스트다. Windows 읽기 전용 공유로 매니페스트 및 기존 파일에 대한 새 쓰기·삭제 핸들을 막고 기존 쓰기 핸들이 있으면 거부한다. 같은 ExitStack 안에서 gd13my_usb_32k.staged_usb_32k의 기존 가상 FAT32 검사를 거친다. 세 프로필 모두 32KiB, FAT 2개, 파티션 하나, LBA 2048, 각 44개 읽기 대조. tests/test_av11_bind.py의 기존 작성자, 새 쓰기와 이름 변경, 다른 매니페스트, 파일 추가 4조건 통과. 파일 추가 검출은 종료 시점이다. 기존 쓰기 가능 매핑, 상위 경로 교체, 직접 섹터 변경과 물리 고장은 방어 범위 밖이다.
- ../Ops/oem-observe.py는 출력 상위 폴더가 정확히 cold-candidate일 때만 검사 색을 바꾼다. tools/av11_cold.py candidate 또는 rollback, 이어서 Workspace/rc5/run/cold-해당이름/oem.png, ../Ops/oem-observe.py 및 기존 --without-usb 인자를 준다. 기존 두 PNG를 고정하고 두 검사 좌표의 합집합 7점을 사용한다. 서로 바꾼 두 입력은 거부했다. UART 및 가상 LCD 검사만 하며 순정 메뉴 코드는 바꾸지 않는다.

## 보존 설치 뒤 USB 없는 최초 부팅

Workspace/accel10/keep-prepared, keep-applied 쓰기 저널만 순서대로 적용했다. 4.5MHz, 순정 경고 동의와 메뉴 명령, 기존 stock-GDdNavi.exe 소프트웨어 GL 보조를 썼다. coldkeep 시도는 메뉴 이벤트 후 화면은 바뀌었으나 기본 순정 색 검사를 통과하지 못하고 28476059틱에서 진행이 멎었다. 마지막 PNG는 사후 대조 7점 일치. 이 실행은 guest_idle이며 이후 상태를 재사용하지 않는다. 멈춘 원인이 화면 검사 자체라고 단정하지 않는다.

같은 시작 상태에서 av11_cold.py candidate를 사용한 cold11은 동의 6780917, 메뉴 6800842, 재시도 17134719, 메뉴 이벤트 17257151, 실제 LCD 표식 17842579틱, guest_stopped, USB 없음. 도구 av10_gate.py에서 prepare, apply에 cold11/writes.bin을 세 번째로 추가하면 DiskA 0섹터, DiskA3 893섹터, 설치본 SHA-256 9a67df9bd7c636897a4ca69274eafba03436b8128f9cabede3ed9e11a602ed5c, 123개 일치, 324673클러스터, RB 단절 0. 이 검사는 정상 부팅 뒤 장시간 안정성을 판정하지 않는다.

## 복원 A/B · 동일한 cold11 직후부터 별개로 시작

각 분기는 keep-prepared, keep-applied, cold11 저널을 순서대로 재사용하여 동일한 초기 상태를 만들었다. 이후 단계는 이전 쓰기 재생 없이 순정 UI 승인부터 다시 실행했다. 4.5 MHz prepare와 Workspace/rc5/restore-ui.json, 32 MHz apply, USB 없는 4.5 MHz av11_cold.py rollback. prepare와 apply에 각각 tools/av11_bind.py official 또는 return 적용. 아래 경로는 Workspace/accel10 기준이다.

1. restore-prepared, restore-applied, coldrestore. 순정 119개 APP에 기존 실험실용 6경로 정리 INI가 붙은 renew23-bench-stock-32k다. 순정 전체 USB 원본 그대로라는 의미는 아니다. API 17–20에서 추가 모듈 4개 삭제 요청, 243/244에서 RB 삭제·생성, 쓰기 75회, 152767개 해제 후 재할당. 첫 클러스터 270172, 끝 100524, 단절 10. 사용 정점 166449664/262144000바이트. 적용 저널에서 RB 이전 구간 152767섹터 모두 기록. 콜드 부팅 메뉴 20603765틱. 두 FAT 일치, 미소유 0, 소유 322419, 119개 정확. 배치 검사 종료 2. [감사 출력](av11-official.json)에 순서별 핀 포함.
2. ret-prepared, ret-applied, coldret. 118개 단순 생략 대조군은 메뉴 19083980틱, RB 데이터 영역 기록 0, 단절 0. 그런데 119개 검사 실패. 별도 기대 집합으로 119개 전부와 RC5의 i30aa.exe, i30ddraw.dll, i30nav.dll, i30usb.dll 네 개가 각각 그대로인 123개임을 확인했다. 이 매체에는 순정 설치기의 [del] 처리 요청이 없다. 순정 복귀 불합격.
3. tools/av10_keep.py --return-four는 위 118개 쌍을 SHA-256으로 제한한 뒤 위 네 파일만 기존 순정 [del]에 지정한다. 삭제 성공을 가정하지 않는다. 키·인증 자료나 다른 파일은 목록에 넣지 않는다. APP 외 구성요소 선택 없음, format=0 및 기존 CRC/MD5 검사 유지. ARM 게이트와 44개 파일 대조 통과. 일반 빌드 기본값은 그대로다.

tools/av11_cycle.py MEDIA STOCK 단계명=저널SHA256 ... 에 3개 또는 6개를 순서대로 넣으면 적용 직후와 콜드 부팅 후의 전체 파일·양쪽 FAT·단절 및 원래 RB 영역에 대한 최종 섹터 집합 교집합을 확인한다. 중간 쓰기를 완전히 관측하는 수단은 아니다.

## DMB 선국 중 가상 후진

- 보존 설치 DiskA와 기존 DiskA3 설정의 분리 시험. 이전 delay 시험과 동일한 lcd9.py 스택에서 inject(...,160216,'control',65536)으로 오류 주입을 끄고 tools/av11_scan.py의 arm(v.WindowedRun)으로 감싼다. 최초 관측기의 phase 속성이 기존 후크와 충돌하여 해당 실행은 폐기했다. scan_phase로 분리 후 새로 부팅했다.
- 동의 후 가상 DMB 19905065틱. 22000081틱 선국 터치. 첫 주파수 UART를 보고 후진을 요청했다. 도구는 늦어도 23300000틱에 후진을 요청하되 실제 중첩이 없으면 결과를 거부한다. 기존 delay 로그도 중첩 불합격.
- tools/av11_scan.py Workspace/accel10/scan-run [판독](av11-scan.json). 시작 594179, 첫 주파수 594236, 후진 큐 594304, 후진 수신 594338, 준비 599152, LCD 두 장 601541, 선국 종료 617669바이트. 후진 수신 뒤 주파수 로그 20개. 준비는 호스트 2.307–3.308초 구간, LCD 최초 판독 FRAME 008은 5.3399초/101987틱, FRAME 010은 5.4744초/102249틱이다. 해제 후 DMB TV 수신 가능 채널 없음 화면을 확인했다.
- 이 한 건은 미디어 전환과 동시 진행한 사례가 아니다. 후방 준비 시각을 첫 표시 시각으로 대체할 수 없다. 오류 발생 시 교착과 실기 표시 지연은 미해결.

## 네 파일 정리 대조

- four-prepared, four-applied, coldfour. 시작은 cold11 직후로 고정. av11_bind.py four와 RETURN-FOUR-NOT-FOR-USB를 사용했다. 실제 OEM 설치기의 LR 0x20e20에서 API 15–18로 네 경로를 각각 삭제 요청했다. DiskA 단계별 최종 섹터 수 4/173395/0. DiskA3 9889/0/913. 원래 RB 구간과 교집합은 세 단계 모두 0. 적용 시 사용량 최대 166449664바이트. 준비와 적용 모두 지정 단계에서 guest_stopped. USB 없는 메뉴 LCD 표식은 19085534틱이다.
- [감사 기록](av11-return.json). av11_cycle.py에 binding.journals 마지막 세 값을 각각 위 디렉터리 이름과 함께 전달했다. 적용 직후 및 콜드 부팅 뒤 모두 119개 순정 바이트 일치, 양쪽 FAT 일치, 미소유 0, RB 시작·끝과 체인 동일. 정상 파일이 온전히 남아 있는 이 PC 사례의 결과다. 수정한 설치 매체 자체는 공식 전체 복구 매체가 아니다.
- tools/av11_preflight.py MEDIA STOCK 뒤 저널 없이 [최초](av11-initial.json), 또는 binding 순서로 여섯 writes.bin을 주면 [복원 뒤](av11-reinstall.json)다. 각 입력에서 고정 해시와 연속 체인을 먼저 검사한다. 이 비교는 두 번째 설치를 시작한 뒤 별도로 검산했다. 데이터 클러스터 가용량 189582/189581. 기존 파일 삭제로 공간을 돌려받지 않는다고 산정해 122개 파일 각각 512바이트 단위 올림과 마커 1개로 171878개를 계산했다. 추가로 17704/17703개를 보류하면 잔량 0, 하나 더 보류하면 거부한다. 이 계산에는 디렉터리 증가량·캐시·불량 블록·설정 파티션이 없다. 가용량을 바꾼 행은 산술 대조이며 저장장치에 채움 파일을 쓴 시험이 아니다.

## 보존 복원 직후 재설치

앞선 여섯 저널로 시작했다. tools/av11_cycle.py의 four-prepared, four-applied, coldfour 3단계 검사를 먼저 통과한 뒤 av11_bind.py keep으로 실제 순정 메뉴 재진입, Workspace/rc5/run/approved-update-replay.json 패널 명령, 4.5 MHz 준비와 32 MHz 적용, USB 없는 av11_cold.py candidate 순서로 수행했다. 모두 일회용 PC 부팅이며 저장장치에 파일이나 클러스터를 직접 써 넣지 않았다.

[6단계 대조](av11-cycle.json)의 stages[].sha256을 four-prepared, four-applied, coldfour, again-prepared, again-applied, coldagain 순서로 도구에 전달한다. 재설치 시드 371305/381064섹터. 두 단계 guest_stopped 및 requested_stage_passed. DiskA는 단계별 4/175649/0섹터, DiskA3 9755/0/903섹터. 데이터 사용량 정점 166728192바이트. 콜드 부팅 메뉴 17185852틱. 적용 직후 및 콜드 부팅 뒤 모두 123개 해시 일치, 양 FAT 일치, 324673개 소유, 미소유 0, RB 단절 0. 이 상태에서 일반 설치·복원·재설치 각 한 번을 확인했다. 기존에 단편화된 RB를 복구하는 경로가 아니며 물리 USB·실기 저장소·전원 차단 시험을 대체하지 않는다.

## PC 입력 고정 추가 검증

av11_bind.bind 자체도 기존 매핑 검사에 앞서 읽기 공유를 잡은 상태에서 파일별 SHA-256을 검사한다. 시험 루트, USB 및 파일을 포함한 하위 디렉터리에 FILE_READ_ATTRIBUTES와 FILE_FLAG_BACKUP_SEMANTICS를 사용하고 FILE_SHARE_DELETE를 제외했다. USB 루트의 junction도 거부한다. tests/test_av11_bind.py 6건 통과. 같은 크기 교체는 진입 전에 거부했고, 중첩 폴더·USB·시험 루트의 rename은 사용 중 거부하고 종료 후 중첩 폴더 rename은 가능했다.

기존 로컬 패키지 각각에 with bind(folder,PINS[profile]) 진입과 정상 종료를 별도 검증했다. 각 44개, keep 2631119709, return 2634240657, four 2634240860, official 2641179388바이트. 여기에 OEM 재설치 시간은 포함되지 않는다. 앞의 실제 CE 설치는 이 추가 검사 도입 전 결과다. 루트 상위 경로, 기존 쓰기 가능 매핑, 디렉터리 안의 일시적 파일 추가, 물리 장치 재연결·읽기 고장은 여전히 통제하지 못한다. 실기 독립 복구용 검증으로 간주하지 않는다.

## Astra 13 · 전체 파일 체인과 기록 누락

tools/av13_layout.py MEDIA STOCK docs/research/gd13my-hardware-acceleration/av11-cycle.json으로 [전체 기록](av13-layout.json)을 재현한다. 이력 순서, 순정 입력, 보존 실험 아카이브, 9개 저널의 해시를 고정하고 모든 크기의 파일을 검사했다. 119개 최초 파일의 체인 단절은 없었다. 순정 메뉴에서 수행한 이전 세 단계 적용과 각각의 USB 없는 부팅을 오프라인에서 재검산한 결과다.

| 단계 | 전체 파일 | 단편 파일 | 총 단절 | NFDNaviGUI_lit.gcf 단절 |
|---|---:|---:|---:|---:|
| 설치 |123|1|21|21|
| 보존 복원 |119|8|29|19|
| 재설치 |123|4|14|8|

RB는 모두 0단절이다. 복원 뒤 GDdNavi.exe 4단절, 재설치 뒤 DHABigGUI_lit.gcf 4단절도 확인했다. 전 단계에 각 콜드 부팅 전후 DiskA 바이트까지 일치했다. 단편 수만으로 각 기능별 지연을 확정할 수 없다.

각 적용 단계의 폐기 가능한 메모리 사본에서 FAT 한 쪽 한 섹터 미반영, 양쪽 FAT는 정상이나 실행 파일 첫 섹터 미반영, 보존 RB 한 비트 읽기 불일치를 대조했다. 9건 모두 예상한 단계와 경로에서 거부했다. 저널은 최종 섹터 모음이며 이런 결과가 실제 전원 차단 순서나 복구 성공을 입증하지 않는다. 새 저장 형상이나 실기에서의 실행 허용 근거로 쓰지 않는다.

## 2026-12-15 Terra cc18906 대조

8058727의 Windows 공유 잠금만으로는 잠시 생성했다가 지운 파일이 보이지 않았다. tools/av11_bind.py가 USB 하위 변경 알림을 첫 열람 전에 걸고 해시 검사 직후, staged_usb_32k 진입·반환 및 컨텍스트 종료(SystemExit 포함)에 확인한다. 종료 시 감지된 변경은 해당 실행을 무효화할 뿐 이미 발생한 쓰기를 취소할 수 없다. 동일한 기존 파일 쓰기·삭제는 공유 모드로 계속 거부한다. 알림은 PC 로컬 관측용이다. 장치 교체나 블록 수준 변조 방지, 본체 독립 복구의 신뢰 근거로 쓰지 않는다. 종료 코드와 예외를 확인하고 중간 JSON만 채택하지 않는다.

Ops Python, PYTHONPATH=tools;src에서 python -B -m unittest discover -s tests -p test_av11_bind.py 9건, test_gd13my_oem_media.py 19건 통과. Terra의 임시 파일 추가·삭제와 기존 쓰기 매핑을 재현했다. 16GiB 파티션에서는 이전 가상 FAT 계산이 4095섹터에 524159개 데이터 클러스터와 예약 인덱스 두 개를 담지 못해 중단했다. 양쪽 FAT를 4096으로 계산하고 기존 33554368섹터 조건은 4095로 유지했다. PC 임시 MBR(0x0C, 시작 2048, 길이 33554432, 두 fstat의 파일 길이만 모의)에서 keep 핀과 bind → staged_usb_32k → 변경 재확인을 수행해 기존 44파일 전체 SHA-256 읽기 대조를 통과했다. 기존 복구용 gd13my-media-v2.img 자체는 이 가상 캐리어의 파티션 조건과 달라 거부했으며 변경하지 않았다. 새 OEM 적용 시험이나 물리 매체 시험은 아니다.

## 최대 연속 빈 공간과 경쟁 할당

[검사기](../../../tools/av13_space.py)에서 tools/av13_space.py MEDIA STOCK은 두 고정 입력과 [14개 시나리오](av13-space.json)를 계산한다. 최초 순정과 보존 복원 후를 각각 --require initial --reserve 1 및 --require restored --reserve 1로 선택하면 두 경우 모두 종료 코드 2다. 이때 다음 PC 설치를 진행하지 않는다. 물리 장치나 OEM 프로그램을 제어하는 기능은 없다. 매니페스트, 기존 원본 및 저널을 같은 스냅숏에 결합하는 기존 검사를 거친다.

- FAT32 512바이트 클러스터. 최초 189582개가 한 구간, 보존 복원 후 189581개가 12구간(최대 116309)이다. 122개 갱신 대상 중 NFDNaviGUI_lit.gcf가 96251개로 가장 크다. 기존 파일 회수 없이 클러스터 올림, 파일별 디렉터리 1개, 마커와 그 항목에 2개를 가정하면 172001개다. 새 폴더 트리나 임시 데이터·실제 OEM 할당 순서를 보장하는 상한은 아니다.
- 길이 n인 각각의 빈 구간에서 k개의 연속 공간을 모두 깨려면 최소 floor(n/k)개를 점유해야 한다. 서로 겹치지 않는 k개 묶음마다 하나가 필요하고 매 k번째를 점유하면 충분하다. 합이 경쟁 할당 수보다 큰 최대 k를 이분 탐색했다. [시험](../../../tests/test_av13_space.py)에서 8칸의 모든 초기 배치와 추가 할당 조합을 직접 열거해 대조했다.
- 두 입력 모두 총량은 충분하나 경쟁 할당 1개만 허용해도 최악의 최대 빈 길이가 94791/58154로 줄어든다. 이는 가능성 대조이고 실제로 두 입력이 불량이라는 뜻이 아니다. 경쟁 0에서도 순정 할당자가 빈 구간을 선택할 의무가 없다. 앞서 확인된 NFDNaviGUI 단편화가 그 한계다. 후속 순정 설치에는 사전 검사, 쓰기 경쟁 배제, 적용 후 파일별 검사 및 실제 기능 검증을 모두 요구한다. FAT 직접 수정이나 포맷은 수행하지 않았다.
