# DiskA 감사 결과와 오프라인 입력의 결합

실기 설치 HOLD. 이 경로는 PC 파일 전용이다. MBR·저널·원본·APP를 전혀 수정하지 않는다.

## 재검증

Terra `9a2fe59:tools/validate_fat_whole.py`에서 검사기 로딩부만 교체해 `--av-resource`로 실행했다. 재현할 때는 임시 복사본에서 `source = subprocess.check_output`부터 `exec(compile(...`까지를 `import audit_gd13my_oem_app as audit`로 교체하고 `--astra-repo`에 현재 checkout을 준다. Terra 브랜치와 실제 WinCE 실행 환경을 변경하지 않았다. 기존 스크립트 그대로 실행하면 이전 `fe25087`만 시험한다.

|40 MiB FAT32, AV 1바이트|이번 결과|
|---|---|
|정상|소유 4, AV 1, 불연속 0 통과|
|두 번째 클러스터 추가|필요 1, 실제 2 거부|
|체인 순환|클러스터 5 중복 거부|
|테이블 외부|16777214 거부|
|한쪽 FAT만 변경|엔트리 5 불일치 거부|
|스냅샷 직후 변경|재독 불일치 거부|

위 결함 재검사는 `56a5b3f`의 사전 순회와 재독이 포함된 결과다. 재독만으로는 감사가 끝난 후 파일 경로를 다시 여는 소비자를 보장하지 못한다.

## 사용 계약

1. `tools/audit_gd13my_oem_app.py MEDIA DISK ARCHIVE --require-contiguous-av`로 검사한다. 갱신 저널은 발생 순서대로 각각 `--journal PATH`를 추가한다. 종료 코드 0과 함께 나온 `binding_sha256`을 신뢰 가능한 별도 기록에 보관한다. 실패 시 출력된 식별자를 승인 근거로 쓰지 않는다.
2. 사용 시 `tools/gd13my_release_preflight.py ARCHIVE --media MEDIA --disk DISK --binding-sha256 PIN`에 같은 순서의 저널을 지정한다. 검사 시점의 PIN을 사용한다. 사용 직전에 새 PIN을 자동 생성하면 과거 입력과의 동일성을 검증할 수 없다. 기존 ARCHIVE 단독 모드는 패키지 자체 진단만 제공한다.
3. `bound_snapshot`은 두 MBR, 원래 DiskA 전체, 파일별 저널 전 레코드의 순서 있는 해시 목록, 적용 후 DiskA 전체, APP.hdr와 APP.spd.000 이름별 해시를 scope `GD13MY-PC-DiskA-v1`과 함께 고정한다. 키 정렬·공백 없는 JSON의 SHA-256을 대조한다. 저널은 정렬·고유성이 검증된 LBA와 데이터로 재구성해 해시하고 실제 파일을 재독해 대조한다. APP·MBR·원래 DiskA 역시 재독한다. 마커, FAT, 소유권, APP 내용, AV 연속성 검사를 다시 수행한다.
4. 성공한 경우에만 불변 `bytes`인 적용 후 DiskA와 APP 원본 쌍을 반환한다. 사전 검사는 이 APP 쌍을 직접 소비한다. 그 이후 원본 경로가 바뀌어도 이 검사 입력은 바뀌지 않는다. 새 경로 접근 시마다 PIN을 다시 대조해야 한다.

`python -B -m unittest discover -s tests -p "test_av9_*.py"` 3개 통과. `test_av9_binding.py`는 임시 FAT32와 실제 MBR/저널 파서를 사용하고 APP 압축 해제만 합성한다. 크기·수정시각을 유지한 두 MBR, 후속 저널로 가려지는 원본 섹터 및 앞 저널, APP 두 파일 변경을 각 거부했다. 저널 파싱 직후 변경도 재독에서 거부했다. 사용 직전 APP를 교체하면 사전 검사는 이미 검증된 바이트를 사용하고 다음 호출은 거부한다. `test_gd13my_device.py` 3개도 통과했다.

## 보관 이미지 대조

`gd13my-media-v2.img`에 저널 없이 아래 이미지를 조합했다. 두 경우 모두 양 FAT 일치, AV 152767 클러스터였다.

|로컬 이미지|APP|AV 불연속|binding_sha256|소비 결과|
|---|---:|---:|---|---|
|geometry/stock-guarded.img|119|0|`34809b620fb01854991f2ae7592d9307b6b16593856d78b9e04786d460c400ba`|불변 입력 생성 성공. 개조본용 사전 검사에서는 AA 인증 자료 부재 등으로 HOLD|
|rc5/candidate.img|123|16|`c433ad37ebf8fe63bd1185505cd32ba838e99b9a130a964a79aa235a1515241d`|불변 입력 반환 거부|

기존 패키지별 단편화 이력과 현 이미지 배치는 별개다. 순정 초기 이미지가 연속이어도 같은 순정 APP를 OEM으로 복원한 다른 이미지가 단편화될 수 있다. 이 검사는 DiskA 외 실제 파티션 내용, 지도, 물리 매체 오류, 이후 WinCE 경로 재개방, 실기 독립 복구를 보장하지 않는다. PIN은 서명이 아니므로 별도 신뢰 기록이 필요하다. 256 MiB DiskA 스냅샷과 APP 원본을 메모리에 유지하는 PC 분석 도구이며 256 MiB 본체에 탑재할 구현이 아니다.

자동 대조는 python tools/verify_terra9.py. 9a2fe59의 git blob baa9f1617f00738839dcd4df185c9ecae854b2e4를 확인하고 해당 시험의 감사 모듈 로딩 부분만 현 checkout으로 바꾼다. 기본 검사와 AV 검사 모두 정상 1건 통과, 의도한 오류 메시지로 5건 거부. FAT 끝 16개 값과 상위 니블 3가지 조합 48건은 tests/test_av9_raw.py로 별도 시험했다.
