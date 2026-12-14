# Astra 인계 및 재현

609b07f의 일시 변경 감지 재시험과 전체 연속 배치 보장의 반례는 [추가 검증](RECHECK_609.md)에 기록했다. 실기 쓰기와 복구 안전성은 여전히 별도 과제다.

8058727의 보존 방식과 제한 사항 및 독립 재검증은 [설치 배치 검토](INSTALL_8058727_INDEPENDENT.md)에 있다. 기존 시퀀스에서 RB 위치 보존이 확인됐지만 임의의 초기 배치나 중단·오류 안전성은 입증하지 못했다. Windows 바인딩은 순간적인 파일 추가·삭제를 놓칠 수 있다.

2026-12-14 후속 `43a0f44`: 이전 두 미탐은 보강된 검사기에서 거부됐고 48 EOC 조합 및 추가 오류 fixture를 재검증했다. 단일 RB 파일 대조의 일반 파일 체인 차이와 9구간 창도 확인했다. [최신 결과](RECHECK_43.md). 물리 MMC 비용과 실제 CE 실행시간은 미확인이다.

`fe25087`의 209초와 FAT 경계 7개는 기존 원본 로그를 독립 계산해 일치했다. 다만 RC5와 배치 대조에서 25개 파일 이상의 배치가 바뀌므로 RBMedia 하나의 단편화만이 유일한 원인이라는 결론은 보류한다. 실제 저장장치와 CE 단독 비용은 미확인이다. [전체 결과](README.md).

검사기의 두 미탐은 [CHECKER.md](CHECKER.md)에 재현 절차와 함께 기록했다. 특히 AV 연속 옵션을 켠 전체 감사에서도 발생했다. 먼저 FAT 유효 EOC·범위 및 크기 대조를 보강하고 정상 이미지·합성 오류·불변 스냅샷 시험을 다시 수행한다. 순정 복구, 설치기 및 후방카메라 코드는 건드리지 않았다. 실기 설치 HOLD, RC6 및 main 병합 금지.

```powershell
$repo='D:/GD13MY-Dev-Interim/Repo'
$root='D:/GD13MY-Dev-Interim/Workspace/pipeline-fat-validation'
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
& $py -B tools/independent_fat_layout.py "$root/stock.img" "$root/rc5.img" "$root/layout.img" --output NEW-layout.json
& $py -B tools/validate_fat_checker.py --astra-repo $repo --output NEW-components.json
& $py -B tools/validate_fat_whole.py --astra-repo $repo --av-resource --output NEW-whole.json
& $py -B tools/benchmark_fat_hooks.py --astra-repo $repo --firmware D:/i30_2013/GD13MY --output NEW-hooks.json
```

모든 출력은 새 파일이어야 한다. `independent_av8_timing.py`와 `validate_av8_log.py`의 입력은 `Workspace/accel8/{stock-run,rc5-run,layout-run,detail-run}`의 기존 관측 파일이다. 원본 전체 UART에는 개인 정보 가능성이 있으므로 저장소에는 선택한 구조화 이벤트와 해시만 보관했다. 저장장치 변경·반복 설치·실기 측정·MMC 추적은 미수행이다.

이 연구 후반에도 `python.exe`의 `av9_observe.py` OEM 시험이 실행 중인 것을 확인했다. `pythonw.exe`만 검사하면 해당 게스트를 놓친다. 새 WinCE를 시작하기 전에 전체 명령행과 다른 세션의 사용 여부를 확인한다.
