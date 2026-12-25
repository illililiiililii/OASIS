# OASIS 84 · PC 개발 결과

기준 efd074a, experiment/native-navy. [현장 조건](FIELD.md) 및 [기능별 진행표](FEATURES.md). 새 USB는 읽기 일관성만 확인했다. 차량에 그대로 사용하지 않는다.

## 확인한 변경과 한계

1. [USB 매체](MEDIA-USB.md) · 새 15.73 GB 장치는 지난 불량 장치와 구분된다. 파일 185개 세 번 및 전체 FAT32 볼륨 두 번의 SHA-256 일치. BPB의 숨김 섹터와 실제 파티션 위치 불일치. 승인 전 쓰기 검증·수리·포맷 없음.
2. [후방 P0](REAR.md) · 영상 번호는 맞지만 기본면 반영 중 다섯 번째 DMA·W1C에서 LCD 미확인. 나중의 완성 전경 23223픽셀 및 다른 실행의 해시 32회 일치로 이 실패를 덮지 않았다. 창 배치와 IME 호출, 그 전 문자 처리 비용을 분리했다.
3. [DSP](DSP.md) · PC 매핑과 버퍼 반환, IRQ 관측, 부적절한 리셋 및 이전 큐 접근 차단. 장시간 관측과 결함 주입은 별도 실행이다. 물리 메모리·IRQ·캐시 동작은 미검증이다.
4. [AAC와 USB 수신](AUDIO.md) · Cortex-A8 sat84 선택 후보와 차용 버퍼 경계 시험. 합성 입력의 정수 출력 일치. 호스트 예외가 있어 무중단 동작·음악 중 영상 개선은 미판정이다.
5. [미디어](MEDIA.md) · 개선형에서 설정과 실제 장치 점유를 구분하고 조회 중 분리·일시정지 뒤 남은 명령을 차단했다. [가상 CE 설정](bluetooth.png) 및 [장치 점유 대역](held.png).
6. [순정 안내](GUIDANCE.md) · 지도에서 실제 중지와 재개를 확인했다. 17번째 터치 누락은 순정 복귀 이후로 좁혔다. 전체 35개 중 기존 범위 한정 완료 5개 유지. 설정이나 한 경로의 성공을 신규 완료로 집계하지 않았다.

## 재현

프로젝트 PowerShell 환경에서 tools와 tests를 PYTHONPATH에 포함하고 기존 .061 로컬 자료를 사용한다. [선별 회귀 목록](regression.txt)은 최종 242건 통과, 60.196초. ARM 링크의 libc memset.o wchar_t 4/2 경고는 남아 있다. PC 회귀 및 합성 입력 수치로 실기 성능을 추정하지 않는다.

```powershell
$cases = Get-Content docs/research/gd13my-hardware-acceleration/oasis84/regression.txt
& $env:GD13MY_PYTHON -B -m unittest @cases
```

원자료는 로컬 Workspace/astra84 및 Workspace/astra62의 개별 시험 폴더에 있다. 사용자 파일 지문과 실폰 식별자는 저장소에 포함하지 않는다. 순정 원본, A009, Gate 0, SW 키트 보존. A010 동결, 엄격한 TLS·ACK·8초 보호 유지, NEON 비활성. 실기 설치·물리 DSP 제출·차량 원격 실행 HOLD.
