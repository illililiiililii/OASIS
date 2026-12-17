# OASIS 복구 모형: 중복 checkpoint 음성 대조

기존 [27C 재시작 결과](oasis29/restart.json)의 `full27C`와 `recut8`을 각각 기존 읽기 전용 원본과 핀된 기록에서 사설 메모리로 구성했다. 두 경우의 손상 상태 SHA-256은 각각 `2463fb101735f66f62d40e4ef5317e6f0fd218c3e46caf48c05643741029f945`, `6c7c973d5614396edb4479d950217f41111a7a995a9edde1d90dac5276d71656`으로 기존 자료와 같았다. 두 FAT의 첫 엔트리는 각각 `000334d4`로 손상 상태였다. 순정 DiskA 볼륨은 `f9adfafa29ceb4b35027e522b1919ffcaba3ddf75942b374096f6b440464b022`다.

기존 순정 전체 사본으로 생성한 checkpoint의 끝부분에 직전 섹터 레코드를 중복 삽입했다. **구조 검사를 분리하기 위한 합성 음성 조건**으로 잘못된 checkpoint 자체의 SHA-256을 다시 계산해 모델에 제공했다. 실기에서 외부 신뢰 해시를 임의로 다시 만들 수 있다는 뜻이 아니다. 첫 섹터 적용 전 중단을 요청했을 때도 전체 계획을 먼저 검사해 두 입력 모두 `Unexpected checkpoint address`로 거부했다. 순정 및 손상 입력은 불변 바이트열이며 실행 전후 해시를 확인했다. 이 시험은 중복의 한 위치와 두 입력에 한정하며 새로운 제품 결함을 발견한 것은 아니다.

[결과 원본](oasis29/terra-duplicate.json)의 SHA-256은 `f279893aac52c46a7e5cf980d71583a09388f8d8a0249a4a51615ef1b72b9fa9`이다. 전체 원본 로그는 `D:/GD13MY-Dev-Interim/Workspace/terra-recovery-negative-20261217/result.json`, 오류 스트림은 같은 폴더의 `stderr.log`에 있다. 기존 case13은 [기존 기록](oasis29/verified.json) 그대로 APP 없는 **가상** CE에서 수동 Explorer와 복구 자료 읽기 검사를 확인한 것이며, 독립 물리 기동이나 복구 쓰기 성공이 아니다.

재현은 기존 원본과 핀된 trace를 보존한 PC에서 `PYTHONPATH=src;tools;tests` 후 `python -B tests/oasis_duplicate29.py`다. 원본 `C:/Users/Admin/astra27/geometry/stock-guarded.img`의 SHA-256 `a975ae598b23b0d9071b303fe5c323e4fc13816d4a08597c63badb1cfc1aa197`, 참조 `Workspace/oasis26/cycle`의 기록은 스크립트가 읽기 전후 해시를 확인한다. 생성·변형·복구는 RAM에서만 하며 이미지와 장치에 기록하지 않는다.

실제 장치별 신뢰점, 물리 MMC의 flush·전원 차단 영속성, 독립 진입, 복구 중 실제 재중단 및 보호 영역의 하드웨어 보장은 계속 미확인이다. 이 결과는 실기 설치 HOLD를 해제하지 않는다.
