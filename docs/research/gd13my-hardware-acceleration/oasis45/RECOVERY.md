# OASIS 45 · .061 설치 전후 검수

실기 설치와 매체 작성 HOLD. 판정 범위는 PC에서 보존한 파일과 가상 본체다. 순정 설치기와 원본·기존 후보·개인 인증 자료를 변경하지 않았다.

| 구분 | 원문 | 원본 대비 변경 | 용도 |
|---|---|---|---|
| 순정 배포 원본 | [factory.ini](factory.ini) | 기준 44개 | BSP·APP·ACC·MAP·MICOM 및 APP·ACC·MAP 포맷 포함. 전체 업데이트용 |
| OASIS A009 | [A009.ini](A009.ini) | [전체 설정과 CRC·버전표 Diff](A009.diff) | 기존 PC 설치 검증본. APP만 선택 |
| APP 복원 편집본 45 | [APP-return45.ini](APP-return45.ini) | [전체 설정과 CRC·버전표 Diff](APP-return45.diff) | 무포맷 정상 복원용 PC 검수안. 실기 승인 없음 |

[모든 매체·APP의 길이와 SHA-256, 원본 대비 파일별 변경, ARM 분기](inventory.json)에서 before 또는 after가 null이면 추가 또는 제외다. 3개 INI는 원래 개행까지 보존했다. 바이너리 차이는 파일과 압축 해제 멤버 단위로 공개한다. 펌웨어 내용은 저장소에 넣지 않는다.

- `factory` · `install` · `rollback`은 각각 44개 전수 목록이다. `A009_media_diff`는 APP.hdr, APP.spd.000과 메타데이터 3개다. `rollback_media_diff`는 메타데이터 3개뿐이다. install.exe와 install.md5도 원본 그대로다. 두 편집본 모두 APP 설치 1, BSP·ACC·MAP·MICOM·BT 설치 0, format·partitioning·reset mode·new ui 0이다. reset mode 0에서도 재시작 인계가 있을 수 있다.
- `A009_archive_diff`에서 119개 중 변경 10개, 추가 4개, 아카이브 제외 1개다. 기존 RBMedia_lit.gcf는 무포맷 적용 때 유지된다. 따라서 A009 디스크 기준 123개다. `A009_disk_diff`와 `rollback_disk_diff`는 적용 방향별 14개 변화다. 복원은 순정 119개를 사용한다.
- [이전 6개 삭제 구성](../oasis44/restore.diff)의 PEM 이름은 `tools/build_gd13my_app_archive.py`의 과거 client_identity 옵션에서 NAVI에 추가하던 본체 인증서·키와 일치한다. 순정 119개나 A009에는 없다. 실물에 같은 이름이 있어도 소유자를 추정하지 않는다. 새 복원 설정은 i30aa.exe·i30ddraw.dll·i30nav.dll·i30usb.dll만 정확히 지정한다. 외부 검사가 맞지 않으면 미디어 사용 금지다. OEM의 del 자체는 해시 조건 없이 작동한다.
- PEM·DER·개인키·사용자 옵션과 하이브는 정리 대상이 아니다. 등록 정보·음량·블루투스·지도·설정 복구를 보장하지 않는다. 추가 파일이 있으면 별도 소유권 검토 전 중단한다. 실기 인증 자료 공급 문제도 남아 있다.

## 재현과 표적 검증

`python tools/gates45_package.py <새ID>`가 원본의 APP 두 파일을 고정 해시로 검증하고 OASIS 42 매니페스트, 압축 해제 멤버, 두 버전표와 CRC를 대조한다. `..\Workspace\astra45\review2\overlay`는 원본 41개와 조합할 변경 파일 3개만 보관한다. 단독 USB가 아니다. A009와 기존 44 복원본을 덮어쓰지 않는다. 새 출력의 inventory.json을 저장소 파일과 바이트 대조한다.

- 순정 ARM INI 읽기, APP 전용 선택, 수정 CRC 정상·음성 대조, INI 일치·공백 추가 불일치, 단계 3·4의 무포맷 0x14404를 검사했다. 비상 단계 1은 설정 읽기 전 0x143e8로 진입한다. moviDISK 대역은 DiskA 분리·파티션 삭제·재생성을 요청했다. [기존 비상 실험 저널](../../../testing/GD13MY_RENEW27_RECOVERY_FOLLOWUP.md)에서 MBR과 DiskA를 변경하고 길이가 524288 → 524287 → 524286 섹터로 감소했다. 비상 모드·TFAT16·57개 구성은 현장 복구 후보에서 제외한다.
- [A009 기존 기록](../oasis42/audit.json)의 파티션 0/1/2별 변경 섹터는 설치 준비 4/0/10539, 적용 175697/0/0, 콜드 0/0/900이다. 이전 APP 복원은 4/0/10005, 173395/0/0, 0/0/903이었다. 새 편집본은 같은 적용 범위를 예상한다. 정확한 변경량을 실측하거나 설치를 반복하지 않았다. 준비·콜드 시 DiskA3도 기록될 수 있다.
- [마커 실패 대조](../oasis44/RECOVERY.md)의 일반 open/write/flush 오류는 실패, 성공 응답과 0바이트 조합·닫기 실패는 성공, 비상 open 실패는 성공이다. 삭제 결과도 무시한다. [표적 부팅](marker.json)은 같은 A009 준비 저널을 읽기 전용으로 고정하고 두 독립 세션으로 비교했다. `python tools/gates45_marker.py absent <새ID>`와 `diagnostic <새ID>`를 사용한다. 없는 상태는 부팅 전 분리이며 쓰기 도중 제거하지 않았다.
- USB 없음은 약 7초에 0x11 FAULT로 전환됐다. 설치기 없는 가상 kit43 연결은 DiskB 확인, 복사 실패 R0=0, Temp 실행 요청까지 갔고 160초 관측 제한에서 종료됐다. 설치 실행 성공이나 영구 정지를 의미하지 않는다. 두 경우 내부 파티션 신규 오버레이는 모두 0섹터였다. 정상 설치 USB와 마커 조합은 기존 42 결과를 재사용한다. 마커 잔존·불명·업데이트 대기라면 진단 USB조차 연결하지 않는다.

## 외부 검사

`python tools/gates45_check.py <단계> <복사한Gate0로그> <관측JSON>`은 오프라인 자료만 비교한다. `install-pre`와 `return-post`는 순정, `install-post`와 `return-pre`는 A009 기준이다. `tests/gates45_check.py`의 합성 네 상태가 일치했고 48개 오류 상태와 금지 삭제 변경 4종을 거부했다.

최상위 관측 필드는 phase, log_sha256, model, marker, update_state, boot, shared_and_model이다. model은 GD13MY.KOR.SOP.00.061, marker는 absent, update_state는 normal, boot는 cold_without_update_media여야 한다. 직접 확인한 경우에만 기록한다. shared_and_model은 별도 읽기 사본의 /model.bin과 /shared 아래 7개를 소문자 절대 경로로 색인하고 각 파일의 bytes, sha256을 넣는다. 기준 JSON을 관측값으로 복사하지 않는다. 기존 Gate 0 로그는 Application만 읽는다. 8개 파일이나 마커를 확인할 수 없으면 판정 보류다. DiskA 32 MiB, DiskA3 8 MiB는 기존 PC 검수 하한이며 실기 충분조건이 아니다.

이 도구는 설치기 내부 오류를 고치거나 진행 중 쓰기를 차단할 수 없다. 관측자 기록을 독립적으로 인증하지도 않는다. 중간에 마커를 고치거나 USB를 교체하지 않는다. 불일치는 증거 보존과 정비 이관 사유다.
