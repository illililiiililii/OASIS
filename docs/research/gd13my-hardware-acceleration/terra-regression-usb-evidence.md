# OASIS 독립 회귀 및 USB 재연결 증거 대조

2026-12-17. 대상 `integration/oasis-sol-lead`의 `68b1b9a`를 별도 `C:/Users/Admin/.codex/worktrees/oasis-terra-verify/Repo`에 detached로 고정했다. 실폰·USB·WinCE 게스트는 이 작업에서 사용하지 않았다. 실기 설치 HOLD, RC6 보류다.

## PC 회귀

`tools/build_phase2.py`를 현재 소스, protoc 36.2, 공개 aasdk `9bf6adf933665dee26532201719fac14a047ccf1`의 고정 스키마로 실행해 독립 zipapp SHA-256 `a1a09e53e148ce1f844cd0cd5ca81c10e3420b942f36f70f28ca61b57751f35a`, descriptor `98e82b9ce0509f1159a411d8d7b9cded58c9cf0fb05ede7b1e75a45cd475c81d`를 생성했다. ARM 테스트 APP 사본 `APP.hdr`은 `4aba348b225232b66342fe75262f0f1205b59694d4e48966f1467f8c1ce899f7`, `APP.spd.000`은 `d2adf83fb6e7d90c5fd21e83013c72d6a89f524ceda30ebb62efd29eabf90549`이다. `GD13MY_HOME_CC`는 i30-phase5-tools GNU ARM 14.2, `GD13MY_HOME_EXPORTS`는 `D:/GD13MY-Dev-Interim/Tools/phase1-rom.json`, `GD13MY_CLOCK_DLL`은 기존 연구 DLL `ca74d96f...`이고 `PYTHONPATH=src;tools;tests`다.

첫 `python -B -m unittest discover -s tests -v`는 682건, 오류 2, skip 33이었다. 두 오류는 독립 checkout에 `tools/vendor/wince-decompr/wincedecompr.py`가 없어서 생긴 FileNotFoundError였다. 정규화 SHA-256 `42693ba5e756f664d2405bdaa2f6f9bc5671b5956439aeed581c8e7e89f2e72d`인 기존 도구를 독립 worktree에 복사한 후 두 시험을 별도 재실행해 2/2 통과했다. 선택적 연구 DLL 6개와 Python 확장을 해당 HEAD의 소스로 새로 빌드한 뒤 최초 skip 18건을 따로 실행해 18/18 통과했다. 따라서 한 번의 전체 녹색 실행은 없었고 후속 대조까지 포함해 667건 확인, 15건 미실행이다. 원본: `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-68b1b9a-20261217.log`, `integration-retest-decoder-68b1b9a.log`, `integration-optional-native-68b1b9a.log`.

미실행 15건은 `test_gd13my_boot.Gd13myBootTests` 7개(게스트 실행 금지로 ROM 미준비), `test_gd13my_hmi_faces.NavigationFaceTests` 2개(별도 얼굴 APP), `test_gd13my_reflow_pages.SavedPlaceTests` 1개(Home qualification APP), `test_gd13my_retheme.ThemeTests` 1개(sealed 리소스), `test_oasis27_menu.Menu` 1개(비공개 LCD fixture), `test_phase1.WindowsCETests` 1개(Phase 0 extract), `test_phase5.Phase5Tests` 1개(선택 CE probe), `test_tls_peer_validation.ToolContractTests` 1개(임시 인증 fixture)다. 정확한 시험 이름과 skip 원인은 최초 원본에 있다. 실제 WinCE 및 실기 검증을 의미하지 않는다.

## GOODBYE → 모드·주소 → 다음 OUT의 원본 범위

| 기록 | 종료 교환 | 이후 USB 상태·주소 | 다음 최초 OUT | 판정 |
|---|---|---|---|---|
| [reconnect19c.json](reconnect19c.json), [수집 설명](oasis19.md) | 실폰·WinCE: guest `local_goodbye` 564028, `local_retired` 564039, `projection_exit 12 1` 564040 | host AOA 이벤트 존재, 주소 값과 양쪽 시계 동기화 없음 | host 121 세 건 | 한 세션의 주요 현상은 기록, 물리 주소 연속성과 정밀 순서는 원본 축약만으로 미확인 |
| [gap20.jsonl](gap20.jsonl), [조건](oasis20.md) | 실폰+ARM 대역 cycle 1 `local_goodbye` 3004, `projection_exit 12 1` 3013 | 30초 사이 `accessory,adb` 두 관찰은 문서의 별도 ADB 콘솔 요약, USB 주소는 미기록 | cycle 2 첫 OUT 121, TLS 전 | 종료 표식·다음 실패는 하나의 JSONL에 있으나 모드·주소의 전체 raw 체인은 없음 |
| `Workspace/oasis29/return29.out` | ARM 대역 `retired=true`; 해당 행에 GOODBYE 요청/응답 표식 없음 | 45.11초 AOA | 다음 OUT 없음 | Gate 종료와 AOA 유지 관측만으로 종료 교환 및 후속 연결을 증명하지 않음 |
| `Workspace/oasis29/cycles.out`, `resume.out` | 전자는 `retired=true`, 상세 교환 표식 없음 | 중간 상태·주소 raw가 이 두 파일에 없음 | 후자 첫 OUT 1544ms/121 | 서로 별도 실행; 단일 완결 추적으로 결합하지 않음 |
| [oasis29.md](oasis29.md) 12/17 요약 | 최초 성공 세션 및 종료 요약 | 같은 AOA 주소라고 기록 | 1501.549/1515.243/5005.453ms에 121 | 해당 수치의 독립 raw 파일 경로 미확인. 문서 요약과 위 원본들을 임의로 결합하지 않음 |

`phone20.Direct.EventModify`에서 `retired`는 대역 Gate 신호를 의미한다. `tools/oasis29_phone.py`의 현재 `run_cycles`는 성공 시 45초간 상태를 관찰하지만 45초 동안 일반 모드가 나오지 않으면 종료 코드 2로 끝나므로 같은 실행의 다음 OUT 기록이 없다. 실패 OUT 관찰은 선택 옵션이며 별도 이벤트다. 따라서 기존 원본 중 GOODBYE 송수신·모드와 주소 전이·후속 최초 OUT을 한 회차로 완전히 판별하는 기록은 확인되지 않았다. host와 guest 시계를 임의로 합치지 않으며 삼성 accessory reader 또는 Windows 스택 중 원인을 확정하지 않는다.
