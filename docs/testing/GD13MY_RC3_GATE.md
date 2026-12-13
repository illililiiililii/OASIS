# GD13MY .061 renew-28-rc3 PC 시험 판정

2026-12-13 KST. **본체 쓰기와 물리 매체 제작 HOLD**. 시험 기준은 b67e8bf이고 장치 코드 변경은 bbef253과 dc690d6이다. renew-27, RC2와 순정 파일을 보존했다.

## 식별과 시험 경계

- 설치 폴더 `D:/GD13MY-Dev-Interim/Workspace/work/renew-28-rc3-hold/USB/GD13MY`. 44개 전량 재독, 상위 manifest.json SHA-256 `9e51230aba9523587b3087be5d69f06c4356910e8d44c6741272f363c9db1c40`.
- APP.hdr `086f89680cc7e5a2216a1d7522dcecd49f51a5a193e7f00ab10812ea87ae318b`. APP.spd.000 `dc6919e4f83ac48e249afce6052ad6fe4c5119dfb0f2fde3a03df73bd979ad87`.
- i30usb.dll `48a51f126a27b0cfef2b45ebfcdec41fbe39a22e897c552432d7516631bb02fa`. 장치 빌드에 개인 시험 키, 시계 주입, 강제 자동 복구를 넣지 않았다. AA 자동 실행 OFF, 소프트웨어와 GDI가 기본이다. TLS를 유지한다. 배포용 CA, 피어 핀, 수신기 인증서, 키가 없어 gd13my_release_preflight.py가 네 사유로 배포를 거부한다. 이 APP 단독으로 인증된 실폰 투영은 불가능하다.
- 일반 복원 `D:/GD13MY-Dev-Interim/Workspace/work/renew23-bench-stock-32k/USB/GD13MY`. 44개 재독, manifest.json SHA-256 `817f8e727c245fa673c2cb896b5576301b090d39e9d445adf6c946ed5c591838`. 비상 매체는 PC 연구용만 있다.
- PC 자료는 `C:/Users/Admin/astra27/rc3` 아래에 둔다. `installed-sha256.json`은 설치된 파일별 해시다. `storage-final.json`에 양쪽 파일 목록, 저널, FAT와 경계 검사가 있다. `candidate.img` SHA-256 `eb5458e29dc03580795ce3b128bcd0e3a8ce1e36e86668f37fb1ead31b033f57`.

## OEM 순정 설치와 일반 복원

순정 119개, 설치 마커 없음, 선행 저널 없음에서 시작했다. 화면 입력 시점만 재사용했다. 가상 USB 44개, 단일 파티션 LBA 2048, FAT32 두 사본, 32KiB 클러스터를 확인했다. 순정 메뉴 승인과 CRC, 모의 MICOM 인계, 재부팅 후 헤더 MD5 및 APP 적용을 거쳤다. 최초 콜드 부팅 쓰기도 다음 부팅에 포함했다. 아래 값은 각 단계의 고유 변경 섹터 수다.

|단계|DiskA|지도|DiskA3|판정|
|---|---:|---:|---:|---|
|설치 준비|4|0|10553|119개와 마커|
|설치 적용|330814|0|0|123개와 SHA-256 일치, 마커 제거|
|USB 없는 첫 부팅|0|0|1137|메뉴 표시|
|일반 복원 준비|4|0|9984|123개와 마커|
|복원 적용|328548|0|0|119개 일치, 마커 제거|
|USB 없는 복원 부팅|0|0|911|메뉴 표시|

두 적용 단계의 DiskA 최소 여유 91.00 / 91.26MiB, DiskA3 62.74MiB. 순정 삭제 요청 6개 중 4개 성공, 2개 실패를 기록했다. 복원 후 추가 경로는 없었다. 두 FAT와 할당 소유권 대조에서 미소유 0개다. 원래 Application 디렉터리는 4번 클러스터였고 설치 후 322421번이 추가돼 복원 뒤에도 남았다. 순정 내용 일치와 배치 차이를 구분한다.

일반 복원에서 MBR, 보호용 예약 구간과 지도에 대한 저널 쓰기는 관측되지 않았다. Part00/02 열기 실패와 준비 단계 UART 잘림이 있어 실물 보호, 드라이버 속성, 전원 단절 내성을 입증할 수 없다. [저장장치 평가](GD13MY_RC3_STORAGE.md)와 [형상 차이](GD13MY_GEOMETRY_AUDIT.md)를 참조한다. RC2의 5회 일반 복원은 반복하지 않았다.

`tools/verify_gd13my_rc3_storage.py`에 같은 장치용 두 APP 해시와 `--expected-evidence 68501ec93dca856ded261ddf09db9c537a8e32111b9892aafc39dd7f6994fff7`를 주고 6단계 자료를 재검사했다. 두 번의 JSON이 바이트 단위로 같았다. 이는 합성 FAT32 대조군에 대한 용량 등록 근거다. 실물 호환 판정은 별도다.
