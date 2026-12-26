# 85 · USB 수신 후보

PC borrow83은 start_video에서 batch 할당 성공 후 별도로 IN 작업과 이벤트를 만든다. 후자만 실패해도 submit65는 폴링 전송을 할 수 있다. 그러나 read_pcm 끝에서 다음 batch를 선요청하면, 다음 read_link(4)에서 finish가 512를 정상 반환한 후 508 B를 보존할 때 알림 소유자가 없어 -1이 된다. 이 현상은 실폰 정체의 원인으로 확인된 것이 아니다.

borrow85는 이벤트 소유자 없는 경우에만 선요청을 생략한다. 기존 요청 시점 수신과 staged 잔여분, 알림 경로의 차용 및 취소 격리는 유지. tests/ce_borrow85.c에서 알림 없이 batch 있음/없음 각각 8주기. 512 → 4+508 분할, 제출·닫기 32쌍, 모든 바이트 비교. 수정 전 4 B 단계 반환 코드 3, 수정 후 통과. 128주기 초기 설정은 ARM 시험 명령 한계에 걸려 결과 제외. 별도 정상 알림·단축·취소 및 큰 요청 대조도 포함해 [회귀 목록](regression.txt) 253건 통과.

```python
from pathlib import Path
import build_ff10 as b
b.OUT=Path('../Workspace/astra85/borrow').resolve()
assert not b.OUT.exists()
b.compile_test('stream23',strict57=Path('../Workspace/astra41/offline.json'),fusion58=True,trace58=True,reclaim59=True,prompt59=True,status61=True,observe61=True,stage64='late71',route77=True,lc78=True,prefix81=True,borrow83=True,transition83=True,route62=True,borrow85=True)
```

i30usb.dll 266240 B · 1246170a6acf1ae87d1cabe9b0b74f55329bd8fc334f2309ac73b808e4fff67f. 계측 시계 호출은 0x41f4 → 0x4204, BL 대상 0x10e0과 대상 64 B, 복귀 후 48 B 일치. 기존 wchar_t 링크 경고 유지. 별도 해시 고정, 실폰 실행 차단. 다음 두 명령에서 앱 및 DLL 재독 통과. CE 부팅과 스트리밍 증거는 별도 관리한다.

```
python -B tools/oasis58_live.py --preflight --name pre85bbase --first dsp --prompt59 --probe60 --product61 base --trace-primary61 --manual-exit --controls --stage64 late71 --independent69 --lc78 --sat84 --prefix81 --borrow83 --borrow85 --ddi76
python -B tools/oasis58_live.py --preflight --name pre85bhome63 --first dsp --prompt59 --probe60 --product61 home63 --enhanced --paired84 --trace-primary61 --manual-exit --controls --stage64 late71 --independent69 --lc78 --sat84 --prefix81 --borrow83 --borrow85 --ddi76
```

PC38은 위 개선형 명령에 --join85와 새 이름 pre85final38을 사용했다. paired84·borrow85·preflight를 함께 요구한다. AV 덮개 646개, UI 파일 3개 7,486,464 B 재독, PC VID1 확인. 이 결합은 이미지 준비 검사이고 후방 CE 세션에 실제 폰을 결합한 결과가 아니다.
