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
