# 가상 CE 영상의 색상 변환과 DirectDraw

2026-12-29 KST. PC 전용 시험이다. 사용자 실폰 창, 펌웨어 후보, 실제 차량과 DSP에는 적용하지 않았다. 인증과 마이크, 전경 창과 후방 영상 선점 검사는 기존 경로를 사용한다.

## 표시 경로

- 기존 SW88의 I420 크기는 576,000바이트다. [앞선 복사 실험](VIDEO92.md)은 복사 횟수를 줄여도 성능상 이득을 확인하지 못했다.
- PendingColor1은 GDI 대체 경로에서 BGRA 계산을 요청하게 했다. 가상 CE 직렬 기록에 FF10의 I420 수락과 DirectDraw의 UYVY 표시가 남았다. 영상 42, AAC 66, 안내 12까지 갔지만 마지막 색상 연산 적용 검사에서 실패했다. 이 실행에는 완전한 전송·표시 원장이 없다. 최초 오류는 변환 횟수를 따로 남기지 않아 GDI 대체 호출 건수까지 확정할 수 없다. 검사 실패는 유지하고 다음부터 시도 건수를 구분한다.
- [새 UYVY 후보](../../../../tests/uy92.inc)는 완료된 FF10의 최신 프레임만 사용한다. 화면 크기와 전경 상태를 확인하고 CE가 소유한 전용 버퍼에만 출력한다. DirectDraw의 표면 주소는 PC 장치에 넘기지 않는다. 기존 SendMessageW 호출이 반환될 때까지 버퍼 소유권을 유지한다. 성공하지 못하면 기존 I420와 GDI 경로의 판정이 남는다. 선점 신호가 있으면 재표시하지 않는다.
- Cb, Y0, Cr, Y1의 순서와 동기 전달 중 버퍼 보존은 [Microsoft의 YUV 형식 설명](https://learn.microsoft.com/en-us/windows/win32/medfound/recommended-8-bit-yuv-formats-for-video-rendering)과 [WM_COPYDATA 문서](https://learn.microsoft.com/en-us/windows/win32/dataxchg/wm-copydata)를 참조했다. 이 문서는 해당 차량의 실기 동작 증거가 아니다.
- [시험 장치](../../../../tests/host92_video.py)는 승인한 빌드의 해시, 진입점, 본문, 메일박스, 소유 스레드, 세션과 프레임 순서, RAM 범위와 물리적 중첩을 검사한다. 새 빌드의 요청은 가상폰 전용이다. 원래 PC 디코더 해시와 기본 뷰어 동작은 그대로다. 출력 파일은 일시적인 PC 작업 디렉터리에만 만든다. CE의 화면·음향 검사와 시계 값은 변경하지 않았다.

## 연산 단위 시험

- [전체 BGRA 대조](color92.json)에서 Y·U·V 조합 16,777,216개를 44장에 채워 SW88 ARM, 공간을 줄인 ARM의 정수 포화 처리, NumPy와 Win64 SSE2 출력을 바이트 단위로 비교했다. 양쪽 경계 및 입력 보존 포함 전부 일치했다. 초기 ARM 단독 시험은 테스트가 함수 앞에 배치된 보조 함수부터 실행해 실패했다. ELF 진입점과 실제 심벌 주소를 대조해 수정했다.
- 44장 중 첫 장을 제외한 함수별 중앙값은 초기 고정 입력에서 ARM 51.6341ms, NumPy 20.6141ms, x64 1.0089ms였다. 다른 작업이 진행되는 동안 최종 소형 ARM 대조를 포함한 별도 실행은 130.0820ms, 41.9625ms, 1.5848ms였다. 표에 해당하는 ARM 시간은 원래 SW88이다. 부하가 달라 측정 편차가 크다. **BGRA 결과를 AA의 실제 가속 효과로 환산하지 않는다.**
- [UYVY 독립 대조](uy92.json)에서 인코더 스레드를 7개로 지정한 기존 42장 모두 원래 H.264 해시와 일치했다. 별도 디코더 및 직접 계산한 UYVY 32,256,000바이트가 새 변환 코드와 모두 일치했다. 26개 단위 시험에서 잘못된 크기·주소, 겹침, 재사용, 해제 후 재요청 등을 확인했다.
- 초기 UYVY 드라이버는 기존 디스크보다 512바이트 컸다. 대체 BGRA 함수에만 크기 최적화를 적용했다. 기존 디스크에 맞는 258,560바이트로 줄인 뒤 앞의 전 색상 대조를 수행했다. 기존 빌드의 wchar_t 너비 경고가 남아 있다. 별도 CE 시험 PendingUY1은 진행 중이다.

## 재현

- 개발 셸에서 tests와 astra89/numeric89를 모듈 경로에 포함한다. PC 모델 빌드는 `pwsh -NoProfile -File tests/build92_walk.ps1 -Module color`다.
- `python -B -m unittest test_color92 test_host92 test_fault92 test_entry92 test_walk92` 후 `python -B -m check92_color`와 `python -B -m check92_uy`로 연산을 확인한다.
- 신규 관측만 `python -B -m check92_play mtls89p92videoPendingUYX`를 실행한다. 완료 후 같은 태그를 기존 check89_bus, check89_attenuation, check89_chain, check89_rounds, check89_credit에 전달한다. 마지막으로 `python -B -m check92_uy mtls89p92videoPendingUYX`로 이전 기준과 대조한다.
