# 현장 PC 사용법

[먼저 읽기](FIELD.md). 차량 설치·물리 DSP·차량 원격 실행 HOLD. USB에서 PowerShell 파일을 실행하지 않는다. 아래는 기존 개발 PC의 로컬 D 드라이브와 오프라인 환경 전용이다. Gate 0 실물 검사·회수는 85의 검증된 원래 스크립트 두 개를 그대로 사용한다. USB 쓰기·포맷·드라이버 설치 기능은 없다.

## 1. 출발 전

개발 PC의 현장 자료 폴더에서 **00-CHECK.html**을 열면 한국어 입력 양식이 나온다. 인터넷이 없어도 동작한다. 네 탭은 각각 독립 기록이며 처음에는 모두 미확인이다. 한 항목씩 근거를 확인하고 ‘이 단계 기록 저장’을 누른다. 브라우저가 PC 내부 다운로드 폴더를 사용하는지 확인한다. 새로고침·닫기 전에 각 단계 파일을 따로 보존한다. 프로그램은 실물 사용 승인 또는 설치를 수행하지 않는다.

PowerShell에서 아래 명령을 실행한다. Set-Location의 경로가 다르면 작업을 중단하고 개발 PC를 확인한다. packages는 보존된 키트와 가상 설치·복구본을 다시 읽으므로 수십 초 이상 필요할 수 있다.

~~~powershell
Set-Location -LiteralPath 'D:\GD13MY-Dev-Interim\Workspace\astra86\Field86ready'
.\Review-OASIS86.ps1 -Stage packages
~~~

현장 폴더의 프로그램·설명·점검표 원본 전체를 개발 PC 저장소와 먼저 대조한다. 점검표 다운로드, 결과와 임의 파일은 이 폴더 바깥에 저장한다. 원본을 편집하거나 저장소가 달라지면 판독을 중단한다. 매체를 제작하거나 파일을 복사하는 명령이 아니다. Gate 0 3개, SW 4개, AAC 3개와 PC 전용 패키지 44개씩이다. 쓰기나 삽입은 별도 절차다. 잘못된 드라이브 또는 원장 불일치 시 중단한다.

모든 명령의 끝에 **-Brief**를 붙이면 현장용 한국어 요약이 나온다. 중단 코드와 설치 보류는 같다. 예를 들어 아래에서 첫 Gate 결과는 ` .\Review-OASIS86.ps1 -Stage install-pre -Copies $gate -Brief `로 확인한다. 표시된 CPU revision은 CE의 보고값이다. 실제 실리콘 리비전이나 현재 클럭으로 해석하지 않는다.

## 2. 복사본 입력

Gate85 수집기가 인쇄한 실제 로컬 폴더 전체 경로를 사용한다. 한 단계당 별도 폴더를 사용하고 Gate 0 티켓을 재사용하지 않는다. SW·AAC도 별도 단계와 매체가 필요하다. SW 결과 폴더 아래 A와 B에 각각 USB 원본에서 OASIS43 폴더 전체를 독립적으로 한 번씩 복사한다. AAC도 다른 결과 폴더에 같은 방식으로 복사한다. PC 복사본에서 실행 파일을 열지 않는다. 기기의 로그 원본은 그대로 둔다.

kit_files_verified가 true이면 두 복사본에서 실행 파일과 동봉 자료도 대조했다. 기존처럼 A와 B에 각각 sw_decode_bench.log 또는 aac_decode_bench.log 하나만 보관한 이력은 false다. 그 경우 실행본의 출처를 따로 확인한다. 두 방식의 혼용, 변경된 실행 파일, 추가 항목, 미사용 티켓은 거부한다. 수집 폴더 검사는 실물 매체 루트·상태·일련번호 검사를 대신하지 않는다. SW_combined_ms는 복호와 변환의 단일 프레임당 합계 추정치다. LCD·USB·AA 동시 부하는 포함되지 않는다.

~~~powershell
$gate = Read-Host 'Gate85 PC folder with A and B'
.\Review-OASIS86.ps1 -Stage install-pre -Copies $gate
~~~

이때 점검표를 넣지 않았으므로 worksheet_required가 정상이다. 카메라와 경고음 및 순정 복귀 확인 전 벤치마크로 넘어가지 않는다. 중단 사유가 해결되고 독립 시험이 승인되어 로그가 확보된 경우 아래와 같이 실행한다.

~~~powershell
$sw = Read-Host 'SW PC folder with A and B'
$aac = Read-Host 'AAC PC folder with A and B'
.\Review-OASIS86.ps1 -Stage SW -Copies $sw
.\Review-OASIS86.ps1 -Stage AAC -Copies $aac
$sheet = Read-Host 'Absolute local path of saved install-pre JSON'
.\Review-OASIS86.ps1 -Stage install-pre -Copies $gate -Sheet $sheet -SW $sw -AAC $aac
~~~

검토기는 로컬 고정 디스크 경로와 A/B 내용 일치, 완료·시간·해시·메모리 및 단계별 목록을 검사한다. **서로 다른 두 번의 실제 읽기인지, 동일 차량인지, 물리 배치·전원이나 관측값이 사실인지는 사람이 확인한다.** 임의 작성·재사용된 파일의 출처 인증 수단은 아니다. 로그나 연락처를 외부로 전송하지 않는다.

## 3. 점검표

각 JSON의 model은 순정 기반 버전을 직접 확인한 경우에만 GD13MY.KOR.SOP.00.061로 기입한다. observations는 PASS, FAIL, UNKNOWN 중 하나다. 미확인은 UNKNOWN 그대로 두며 누락하지 않는다. phase는 변경하지 않는다. 앞 단계 성공을 뒤 단계로 복사하지 않는다.

|기록명|확인할 상태|
|---|---|
|model_and_update_state|모델, 기반 버전, 마커 부재와 업데이트 해제|
|parked_supply|정차 및 전원 조건 확인|
|rear_entry_and_release / warning_priority|후방 진입·해제, 경고음·센서 우선|
|stock_media_calls / settings_recorded|순정 미디어·전화 및 사용자 설정 기준선 기록|
|service_entry / service_return / watchdog_and_cold_boot|자체 접근, 정상 복귀, 차량 기능·콜드 기동 확인|
|healthy_storage / rb_contiguous|매체 및 내부 저장 건강도와 기존 RB 연속 배치|
|independent_recovery / verified_separate_media|정상 APP 없이 가능한 정비 복구와 매체별 재독|
|no_active_faults / stock_reference_recorded|미해결 위험 없음 및 순정 비교 기록 존재|
|stock_navigation / radio_dmb_usb / bt_a2dp_hfp|순정 내비, 모든 미디어 및 통화 경로|
|reboot / user_settings_match|정상 재부팅, 기능별 사용자 설정 전후 일치|
|navigation_preferences / saved_locations|경로선·안내·지도 설정, 등록지·최근 목적지 전후 대조|
|radio_and_volume / paired_devices / display_and_clock|주파수·마지막 소스·음량, 동일 기기 재연결, 미등과 시각 설정 유지|
|aa_auth_display_touch / audio_guidance|인증·영상·터치와 음악·안내 동시성|
|aa_reverse_return / aa_radio_return / exit_reconnect|후방·라디오 왕복과 종료·재접속|
|stock_app_only / no_update_prompt / stock_recovery_verified|순정 APP 전수, 업데이트 해제 및 정상 복귀 실측|

설치 전 종합 검토에서는 SW와 AAC의 전체 실행 자료를 요구한다. 로그 단독은 개별 결과 확인까지만 허용한다. 각 도구의 QPC 주파수가 Gate와 다르거나 보고된 가용 RAM이 Gate 전체 물리 RAM을 초과하면 중단한다. 두 항목이 같아도 같은 단말에서 측정했다는 증거로 충분하지 않다.

향후 승인 후에만 해당 단계의 새 복사본과 점검표를 넣는다. install-post 및 return-pre는 A009 123개를, return-post는 순정 119개를 기대한다. 기능과 설정의 복원은 해시만으로 통과하지 않는다.

~~~powershell
$phase = Read-Host 'install-post, return-pre or return-post'
$copies = Read-Host 'New Gate85 PC folder for this phase'
$sheet = Read-Host 'Absolute local path of saved JSON for this phase'
.\Review-OASIS86.ps1 -Stage $phase -Copies $copies -Sheet $sheet
~~~

exit 0은 단일 매체·벤치 검사 성공, 2는 별도 기술 검토, 3은 중단이다. 나머지 오류·모순도 모두 중단한다. 승인·설치·마커 제거·차량 제어는 프로그램에 없다.

## 순정 복원 후 네 기록 대조

향후 별도 승인 아래 네 단계를 실제로 진행했을 때만 실행한다. PC 한 폴더 아래 install-pre, install-post, return-pre, return-post를 만들고 각 단계의 기존 A, B 하위 폴더에 해당 시점의 별개 티켓으로 수집한 gate0_probe.log 독립 재독본을 둔다. 실제 기록을 편집하거나 파일을 재사용하지 않는다.

~~~powershell
$historyRoot = Read-Host 'Local root containing four phase directories'
.\Review-OASIS86.ps1 -Stage chain -Copies $historyRoot
~~~

순정 119 → A009 123 → A009 123 → 순정 119의 정확한 해시 목록, 실행 중 시각 역행, 앞 기록 종료와 다음 시작의 순서, CPU·OS·화면·물리 RAM과 DiskA·2·3 블록 및 용량을 비교한다. USB와 가용 RAM, 남은 공간 등은 달라질 수 있다. 본체 시간은 미확인 값이며 별도 기준 시각과 함께 기록한다. 시간 재설정 등으로 순서가 모호해도 STOP으로 분리한다. 같은 사양의 다른 본체를 구분하는 일련번호 검사가 아니므로 실제 대상 및 이력은 직접 확인한다. 이 대조는 개별 점검표, 기능과 사용자 설정 검사, 별도 승인 절차를 대체하지 않는다.

### 점검표를 함께 검토하려면

기준선에서 내비설정의 경로 안내선 선택 표시와 미리보기, 안내 음량, 지도 설정, FM 프리셋, 소스, 등록 상태, 화면과 시간 설정을 확인한다. [Type 1](type1.png)과 [Type 2](type2.png)는 가상 CE 예시다. 현장에서 값을 변경할 필요는 없다. 개인정보는 기록하지 않는다. 자동 재생, 전화 연결과 경고음은 실제 동작까지 별도로 대조한다.

점검표는 총 76항목이다. 파일을 내려받은 뒤 이력별 PC 폴더를 복사해 보관하고, 선택한 네 점검표의 사본 이름만 install-pre.json, install-post.json, return-pre.json, return-post.json으로 정리한다. 원본과 시각이 붙은 이름을 그대로 보존한다. 점검표 폴더와 로그 폴더는 따로 지정한다. 예전 66항목 초안은 설정별 증빙이 없어 중단된다.

~~~powershell
$forms = Read-Host 'Local directory with four phase forms'
.\Review-OASIS86.ps1 -Stage chain -Copies $historyRoot -Sheet $forms -Brief
~~~

로그나 점검표 중 처음 불일치한 단계에서 중단한다. 모든 항목이 일치해도 기록을 남긴 실제 본체의 동일성, 별도 SW·AAC 성능, 실물 복귀 수단과 사용자 승인을 자동 판정하지 않는다.
