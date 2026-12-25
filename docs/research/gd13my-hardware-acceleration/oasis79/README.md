# OASIS 79 · PC 후보와 현장 전환

기준 e997ce6, experiment/native-navy. [현장 준비](../oasis78/START.md) · [중단 기준](../oasis40/FIELD.md) · [35개 기능](FEATURES.md). 키트 변경·USB 작성·차량 연결 없음. 설치·물리 DSP·차량 원격 실행 HOLD. A009 보존, A010 동결, 엄격한 TLS와 ACK·보호 시간 유지. PC DSP만 사용했다.

- [DSP](DSP.md) 동일 메모리 공간 중복 사용, 잘못된 큐로 게시, 세대 전환 중 늦은 결과와 IRQ 표식 문제를 수정했다. 14장 반환은 PC 모형에서 확인했다. 물리 TLB·EDMA 종료나 DMB 배타 점유는 증명하지 못했다.
- [카메라](REAR.md) key79a는 설정 화면에서 DDI의 검정 채우기와 뒤늦은 키 복사를 관찰했다. 해제 후 마지막 쓰기와 IRQ까지 별도 검증했다. 최초 검정 P0와 전체 종료 미통과를 유지한다.
- [음향](AUDIO.md) pack79 및 clip79를 기존 DLL과 분리했다. 4개 정렬 표본의 ARM 명령량 4.17% 절감은 최종 clip79 기준이다. ADB 조회 시간 초과로 실폰·A2DP·동일 START 재합류 근거는 없다.
- **12번** map65=18 가상 CE 실행. 후방 요청 전, 해제 후 재진입, 하단 새로고침 직후 화면이 [기준 대기 화면](../oasis78/idle.png)과 일치했다. Workspace/astra62/key79a의 before15, before21, lcd RGB SHA-256 bdc605250580b0aee1785d635692381882155375eeaee90e2e8399572f65ea07. 블루투스·스피커를 실제로 들은 결과가 아니다.
- **22번** ARM에서 DOWN 후 두 번째 창 검색 시 대상 교체를 주입해 실패 코드 1024를 확인했다. 조회와 복귀 단계에서 대상 HWND를 확인하도록 바꿨다. map65=19 개선형 GDdNavi.exe 6203392 B, SHA-256 9eff261133eddbc0cf23ae4d1cd9b087c8106f8e36d207f0b5c436cdfff51527. 18은 같은 크기이며 원래 d2bc61ca… 해시가 유지됐다. 같은 숫자의 HWND 재사용 및 실폰 복귀는 남았다.

## 회귀와 환경

Repo에서 기존 Enter-GD13MY.ps1 적용 후 tools와 tests를 PYTHONPATH에 포함한다. 중복 집계 없이 아래 130건 통과. ARM 기존 wchar_t 링크 경고가 남았다. 아카이브·사용자 파일 정리 없이 D 여유 약 25.42 GiB. 가상 CE·실폰 장시간 자원 회수 결과로 확대하지 않는다.

```text
python -B -m unittest test_oasis_async test_oasis_surface test_oasis71_credit test_oasis71_display test_oasis72_bus test_oasis72_owner test_oasis74_bt test_oasis74_camera test_oasis75_camera test_oasis75_resume test_oasis76 test_oasis77_bridge test_oasis77_field test_oasis77_retire test_oasis77_windows test_oasis78_budget test_oasis78_composite test_oasis78_pool test_oasis78_returns test_oasis79_mmu test_settings63 test_ce_audio_preemption.AudioPreemption.test_clip79_signed_boundaries test_ce_audio_preemption.AudioPreemption.test_lc78_bounds test_ce_audio_preemption.AudioPreemption.test_reclaim59_late_driver_completion test_ce_audio_preemption.AudioPreemption.test_oasis38_rejoin
```
