# 83 · 홈 빠른 복귀 및 이미지 구성

ARM의 실제 window_proc 호출에서 두 종료 경합을 주입했다. 기존 구현은 표시 여부를 읽는 동안 취소가 설정돼도 이전 live 값을 사용했다(115). 작업 스레드가 끝나고 종료 통지가 오지 않은 경우에도 복귀 요청을 수락했다(116). tests/ce_manual_disconnect.cpp, test_resume83_stop_during_visibility 참조.

OASIS_TRANSITION83에서는 가시성·영상·순정 안전 상태 확인을 먼저 하고 종료 상태와 작업 스레드·취소 핸들을 대기 시간 0으로 확인한다. 두 핸들 모두 WAIT_TIMEOUT인 경우만 허용한다. 실패 시 parked 상태를 유지한다. 취소와 종료 주입, 잘못된 소유자, 후방, 늦은 그림, 16회 정상 왕복 ARM 통과. 마지막 검사 이후 비동기 변화를 원자적으로 막는다는 뜻은 아니다.

초기 빌드에서 route62 미지정 시 기존 i30nav.dll이 그대로 생성됐다. 이제 transition83은 route62와 borrow83을 모두 요구한다. 최종 astra83/exit는 아래 조합이다.

```python
from pathlib import Path
import build_ff10 as b
b.OUT=Path('../Workspace/astra83/exit').resolve()
b.compile_test('stream23',strict57=Path('../Workspace/astra41/offline.json'),fusion58=True,trace58=True,reclaim59=True,prompt59=True,status61=True,observe61=True,stage64='late71',route77=True,lc78=True,prefix81=True,borrow83=True,transition83=True,route62=True)
```

i30nav.dll SHA-256 771c9d6724dcf84c20b1ef59f967edbe54ddcd560192a368bffe78314f639d04. i30usb.dll은 [borrow83](USB.md)과 같다. pre83d에서 개선형 28, 신규 복귀 처리, USB 후보, A8 및 PC DSP를 포함하는 일회용 가상 디스크를 만들어 해시와 리소스 재독 통과. 기본형의 UI 의존성 변경 없음.

```
python -B -u tools/oasis58_live.py --preflight --name pre83d --first dsp --prompt59 --probe60 --product61 home63 --enhanced --paired83 --trace-primary61 --manual-exit --controls --stage64 late71 --independent69 --lc78 --integer82 a8base --prefix81 --borrow83 --ddi76
```

## 30 · USB·iPod 미디어 요청

사용자가 일시정지를 요청한 후 다른 경로에서 먼저 멈춘 상태를 AvBridgeArmTests로 주입했다. 기존 USB 처리기는 0x200으로 전달된 요청을 실행해 토글 1회가 발생했다. 향후 조작을 뒤집을 수 있어 30에서는 GDdNavi와 GDdmedia 양쪽의 공통 home_source_context에 USB·iPod의 재생·일시정지·정지 상태를 포함했다. 기존 DOWN 이후 변경 감지와 수신측 비교를 재사용한다. 화면 열기·탐색도 상태가 바뀌었다면 다시 누르는 보수적인 동작이다. BT와 방송 컨텍스트는 변경하지 않았다. 같은 상태로 돌아온 경우까지 검출하는 세대 번호는 없다.

ARM에서 USB 0x220 요청 중 일시정지, 복귀 후 지연 재실행 없음, 새 재생 상태 요청 허용을 확인했다. iPod 0x320에서 일시정지 시 거부, 0x340 재입력은 허용했다. 소스의 임의 강제 전환은 없다.

최종 paired83은 같은 명령의 별도 pre83e 출력에서 30을 사용한다. GDdNavi c8ed00a1428492ad39eb484a4ac898901c8e08ec1d2902a91429a35413b57a21, GDdmedia 2b3e9dcf6777dfd1837d4b036a4cd3ccc3c6a81ea972985f602c25fe45e07f54. 28의 BT 바이너리를 유지한다. 파일 해시와 가상 볼륨 재독 통과. 28의 부팅 검증을 30의 실동작으로 합산하지 않는다.

paired83은 이미지 검사 전용이다. 실폰 화면 전환과 정상 종료는 보류한다. 29의 음향 이벤트 생성기를 실세션에 사용하지 않는다.

## 가상 CE 검증 범위

tools/oasis81_route.py guard83a 및 intent83a로 각각 28·30의 순정 내비와 미디어를 부팅했다. AA 실세션이나 장치 점유 대역 없이 기존 12쌍과 기준 영역 검사를 통과했다. 13~31번 LCD 19장을 두 후보 간 RGB 전수 비교해 모두 동일했다. [USB](../oasis81/usb.png)와 [BT](../oasis81/bt.png) 기준 화면에 각각 15·21번이 일치했다. 변경 영역 (146,424,402,445). USB 복원 후 설정 원장 [1,0,0,1], USB 블록 4개 확인. 실제 가청 출력이나 미디어 연결 시험과 구분한다.

## 수신 중 추가 경합

30에서도 첫 상태 확인 후 lUSBmmGetCurFileInfo가 반환되기 전 일시정지하면 토글 1회가 남았다. patch_av의 별도 recheck83=True는 intent83을 요구하며 재생 토글 실행 직전 상태, 소스, 주행, 전경, 1500ms 시효 및 순정 안전 조건을 다시 확인한다. 제목 조회 중 USB 일시정지와 iPod 분리는 토글 0회, 이후 새 유효 명령은 각각 1회. AvBridgeArmTests 19건 통과. 최종 검사와 순정 호출은 원자적이지 않다.

BT 포함·라디오 배열 적용 AV 파일 634368B로 동일. 30의 해시는 그대로이며 추가 후보 SHA-256은 1fefc76b7bcc401468b06f129daa0c16f7c1d3e51dee48cacdf8f5df37302244. 이 추가 후보는 ARM 시험과 PE 빌드까지이며 위 CE 30의 결과를 승계하지 않는다.
