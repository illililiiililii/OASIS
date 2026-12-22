# OASIS 59 · 개선형 가상 CE 통합

기준 8d283ca012525d7dac0931476181e8f552126c4f. [후방과 iPod](REVERSE.md) · [실폰 전송과 음향](PHONE.md) · [DSP와 화면 전환](DSP.md) · [35개 기능](FEATURES.md) · [실행 집계](results.json) · [현장 조건](../oasis40/FIELD.md).

### 핵심 결과

동일 SW 세션에서 음악 1,580개를 처리하는 동안 영상 DATA 간격이 116.215초로 늘었다. 음악 STOP 459ms 뒤 영상이 재개됐다. [pauseK 대조 기록](PHONE.md). 음악을 계속 재생하면서 영상을 유지하는 문제는 미해결이다. 음악 정지 상태에서는 exitI의 SW→DSP→SW, 무신호 DMB와 후방 복귀, 정상 종료가 통과했다.

### 후보 경계

- `--enhanced`는 기존 가상 A009 저널 위의 COW에 GDdNavi, GDdMedia, btHAbigP 총 5,922,816바이트와 개선형 AV 646개 비트맵, FF10·C64x+·focus57 AAC를 결합한다. 원본 해시와 최종 재판독을 검사한다. GDdNavi 4,642,304바이트, SHA-256 `29fc632c2116be959290fea7419bda4581808c5ce953fe23c5d21551e4ef29a0`. 초기 musicA만 이전 home58이다.
- 기존 RBMedia_lit.gcf 길이와 클러스터 체인은 그대로다. 95,948개 섹터를 가상으로 대체한다. 49,125,376바이트의 수정 범위와 순증가량은 다르다. 실물 OEM 설치 중 최대 임시 공간을 측정한 결과가 아니다. [무료 기본형과 개선형](../oasis56/PACKAGES.md)의 경계를 유지한다. `--enhanced`를 빼면 런타임이 앱과 AV 교체를 요구하지 않는다.
- 권장 **PC 실험**은 `--prompt59`다. 기존 USB 수신, WaveOut 반환 재확인, 안내 큐를 함께 쓴다. i30usb.dll 257,024바이트, SHA-256 `260ac108726d31a10a5cd8183af841fc2ed5b2fe151d0f96d056091f27ecfc6f`. 안내 큐 변경 전 return59는 256,512바이트다. tail59 및 이를 포함한 reclaim59는 실폰 실행을 중지했다.
- PC용 바이너리는 `build_ff10.OUT=build_ff10.WORK/'astra59/prompt'`로 분리하고 `compile_test('stream23',strict57=WORK/'astra41/offline.json',fusion58=True,trace58=True,reclaim59=True,prompt59=True)`로 만들었다. 머신별 사설 자료는 내보내지 않는다. 시계 관측 지점은 ARM에서 0x3b04, 호출 대상 0x10d0으로 확인했다.

### 실행

저장소 개발 셸에서 고유한 시험 이름을 쓴다. 실폰 명령은 등록된 삼성폰 한 대, 호스트 일반 모드, 사설 검증 자료, PC 모형에 한정한다. 운영 중 같은 전화기에 중복 실행하지 않는다. 세션 사이에는 기존 `tools/return_oasis56_phone.ps1 -ReturnToMtp`를 먼저 쓴다. 가상 후방·DMB 동작과 실제 차량 기능을 구분한다.

```
python -B tools/oasis50_live.py --home59 uiLocal
python -B tools/oasis58_live.py --preflight --enhanced --prompt59 --name checkLocal
python -B tools/oasis58_live.py --samsung --enhanced --prompt59 --first dsp --swap --controls --after-music 64 --name musicLocal
python -B tools/oasis58_live.py --samsung --enhanced --prompt59 --first sw --swap --dmb --controls --manual-exit --name returnLocal
```

첫 줄은 별도의 오프라인 UI 실행이다. 음악 시험은 같은 음악 구간에서 새 복호 64개와 비영 제출을 요구한다. 마지막 줄은 수동 종료 전 마지막 복귀에서 최소 4장 표시를 요구한다. 앱 목록의 실제 종료를 눌러 로컬 요청·인증된 응답·표시 해제를 확인한다. `--inspect-dmb`는 필요할 때만 PC의 비공개 controls 아래에 두 화면을 보관한다. 전화기 화면은 Git에 추가하지 않는다.

### 범위

실차 설치와 물리 DSP 제출은 HOLD다. 원본, A009, 기존 후보, Gate 0 준비, 엄격한 TLS 인증과 8초 보호를 유지한다. A010, 배포기, NEON 연구는 진행하지 않았다. 같은 증상에 대해 순정 관리자, 커널, MICOM, 부트로더를 수정하지 않았다.

### 개선형 연결 관리 · uiJ

[미선택](connection.png) · [시스템 정보](system.png) · [FM 사용 중](manager-fm.png) · [DMB 사용 중](manager-dmb.png). 등록 폰을 분리한 별도 가상 CE에서 얻은 800×480 원본이다. 실폰 시험과 같은 home59·AV·BT를 쓰며 오프라인 AA 런타임 버전은 다르다.

* 홈 → 연결 관리 → 시스템 정보(59, 110MiB) → 연결 관리에서 후방 21과 53 확인 → 해제 후 홈으로 복귀했다. 기존 패널을 자동으로 다시 열지는 않았다.
* FM 94.5 → NAVI → 전체 지도 홈 버튼 → 연결 관리 → 라디오 화면 열기로 같은 주파수에 돌아왔다. DMB에서도 같은 순서로 무신호 화면을 다시 열었다. DMB는 수신 성공이 아닌 화면을 열 권한만 표시했다. 새 소스명과 동작 가능 여부를 구분하고, 터치를 놓을 때 소스와 공유 창을 재검사한다.
* 홈 진입·이탈 각각 5회, 순정 선점 5회, release failed와 CE FAULT 표식 0회. 진입 직후 가용 116,211,712바이트, 마지막 DMB 113,704,960바이트였다. 서로 다른 장치와 화면의 값이라 누수량으로 환산하지 않는다. 이번 정상 전환으로 과거의 부분 지도와 CE 유휴 정지를 모두 해결했다고 보지 않는다.
* 미디어 전체 재디자인과 실시간 AA 준비 아이콘은 미완이다. 기본형에 개선형 리소스를 요구하지 않는다. 순정 AV 하단 버튼과 전화·공조 팝업의 변경도 남아 있다.

### 회귀 확인

저장소 개발 셸에서 tests와 tools를 PYTHONPATH에 두고 `python -B -m unittest test_oasis57 test_oasis58 test_oasis59 test_ce_audio_preemption`으로 85개 통과(205.618초). 후속 START/STOP 구간 집계 시험 추가 뒤 `test_oasis58 test_oasis59` 22개 통과. 중복 합산하지 않는다. 합성 장시간 음원과 ARM 시험은 실폰 장시간 동시 실행의 대체 근거가 아니다. 기존 wchar_t 링크 경고 및 별도 빌드의 h264bsd 경고는 남아 있다.
