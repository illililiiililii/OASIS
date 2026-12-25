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

paired83은 이미지 검사 전용이다. 실폰 화면 전환과 정상 종료는 보류한다. 29의 음향 이벤트 생성기를 실세션에 사용하지 않는다.
