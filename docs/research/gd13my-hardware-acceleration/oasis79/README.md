# OASIS 79 · PC 후보와 현장 전환

기준 e997ce6, experiment/native-navy. [현장 준비](../oasis78/START.md) · [중단 기준](../oasis40/FIELD.md) · [35개 기능](FEATURES.md). 키트 변경·USB 작성·차량 연결 없음. 설치·물리 DSP·차량 원격 실행 HOLD. A009 보존, A010 동결, 엄격한 TLS와 ACK·보호 시간 유지. PC DSP만 사용했다.

- [DSP](DSP.md) 동일 메모리 공간 중복 사용, 잘못된 큐로 게시, 세대 전환 중 늦은 결과와 IRQ 표식 문제를 수정했다. 부팅 실패 시 잔류 참조도 수정하고 PC 모형 4회 56장을 모두 반환했다. 응답 읽기 이후 IRQ 해제 전 경합을 수정하고 ARM MMIO 대조 26/26을 확인했다. 물리 TLB·EDMA 종료나 DMB 배타 점유는 증명하지 못했다.
- [카메라](REAR.md) key79a는 설정 화면에서 DDI의 검정 채우기와 뒤늦은 키 복사를 관찰했다. 해제 후 마지막 쓰기와 IRQ까지 별도 검증했다. src79a에서 설정 종료 및 553회 쓰기·IRQ 해제와 세 표면 반환을 확인했다. 20번은 순정 674번과 전경 23,223픽셀 일치. copy79b에서 첫 다섯 프레임 검정 후 번호 확인. paint79a에서는 6번째 프레임에서 키 부분 반영으로 실패했다. media79b는 초기 표시 분기와 실제 키 복사 순서를 확인하고 8쌍 검사를 통과하지 못했다. 최초 검정 P0 미해결.
- [음향](AUDIO.md) pack79 및 clip79를 기존 DLL과 분리했다. 4개 정렬 표본의 ARM 명령량 4.17% 절감은 최종 clip79 기준이다. 절전 전 ADB 조회 시간 초과, 재개 후 Samsung·AOA USB 장치 미검출로 실폰·A2DP·동일 START 재합류 근거는 없다.
- **12번** map65=18 가상 CE 실행. 후방 요청 전, 해제 후 재진입, 하단 새로고침 직후 화면이 [기준 대기 화면](../oasis78/idle.png)과 일치했다. Workspace/astra62/key79a의 before15, before21, lcd RGB SHA-256 bdc605250580b0aee1785d635692381882155375eeaee90e2e8399572f65ea07. 블루투스·스피커를 실제로 들은 결과가 아니다.
- **22번** ARM에서 DOWN 후 두 번째 창 검색 시 대상 교체를 주입해 실패 코드 1024를 확인했다. 조회와 복귀 단계에서 대상 HWND를 확인하도록 바꿨다. map65=19 개선형 GDdNavi.exe 6203392 B, SHA-256 9eff261133eddbc0cf23ae4d1cd9b087c8106f8e36d207f0b5c436cdfff51527. 18은 같은 크기이며 원래 d2bc61ca… 해시가 유지됐다. 새 19번 PE의 가상 CE 비연결 부팅에서 12번 화면 4장과 기준의 RGB가 일치했다. 22번은 실제 창 프로시저의 ARM 실행과 CE API 대역으로 16회 왕복했다. 잘못된 소유자, 배경에서 45초 경과 및 늦은 첫 영상, 후방 중 복귀, 대기 취소 실패, 중복 복귀를 구분했다. 새 첫 화면 이벤트 전 숨김과 동일 작업자·취소 핸들 유지도 검사했다. 같은 숫자의 HWND 재사용 및 실폰 복귀는 남았다.

## 3번 · 미디어 열기와 기기 분리

기존 홈은 AV 리스너의 명령 처리 시점에 iPod가 분리돼도 같은 장치 ID가 남으면 `lSystemRequestDispChange(3)` 호출이 가능했다. ARM에서 실제 명령 큐에 열기를 넣고 리스너 처리 전에 연결 상태만 바꿨을 때 대역 호출 [3]이 기록됐다. 이전 강제 iPod 후방 사례의 원인으로 확대하지 않는다.

격리된 map65=20 프로필의 AV에서 iPod/AUX는 연결 확인이 있어야 열기 권한을 발행한다. 서비스 오류 −1도 iPod 연결로 보지 않는다. AV가 열기 명령을 소비할 때 소스·정차·화면 우선권을 한 번 더 확인한다. 연결 복귀로 오래된 명령을 살리지 않는다. DMB 무신호와 기기 분리는 다르므로 튜너는 그대로 열 수 있다. 홈 19와 BT의 해시를 유지했다. USB의 정지·일시 정지와 분리는 구분해야 하므로 단순 재생 여부만으로 파일 탐색을 잠그지 않았다.

`python -B -m unittest test_gd13my_home_arm.AvBridgeArmTests` 17건 통과. 실제 ARM PE와 대역 API에서 iPod 도중 분리·미연결 AUX·장치 전환 순간 요청 거부, iPod 재연결 후 새 명령과 DMB 무신호 열기 대조. media_lab 단독 ARM 시험과 별도로 BT 포함 20번의 3개 파일을 통합 빌드하고 해시 대조했다. AV 634368 B, SHA-256 12e5d7f26f74b8b4710de916ff08e863e0435bac88a49e2a61fabb3ef5b403f9. 20번 개선형은 가상 CE에서 부팅·설정 변경·후방 해제 후 재진입·저장·종료를 확인했다. iPod 분리 경쟁은 ARM 대역 검증이다. 실제 순정 타 소스 직접 선택은 미확인.

## 회귀와 환경

Repo에서 기존 Enter-GD13MY.ps1 적용 후 tools와 tests를 PYTHONPATH에 포함한다. 중복 집계 없이 아래 160건 통과. ARM 기존 wchar_t 링크 경고가 남았다. 생성한 임시 PE 캐시 2개가 순정의 메모리 매핑과 바이트 단위로 일치하며 단일 링크임을 확인하고 13580288 B를 정리했다. 사용자 자료·현장 키트 변경 없음. D 여유 약 25.37 GiB. 가상 CE·실폰 장시간 자원 회수 결과로 확대하지 않는다.

```text
python -B -m unittest test_oasis_async test_oasis_surface test_oasis71_credit test_oasis71_display test_oasis72_bus test_oasis72_owner test_oasis74_bt test_oasis74_camera test_oasis75_camera test_oasis75_resume test_oasis76 test_oasis77_bridge test_oasis77_field test_oasis77_retire test_oasis77_windows test_oasis78_budget test_oasis78_composite test_oasis78_pool test_oasis78_returns test_oasis79_mmu test_settings63 test_ce_audio_preemption.AudioPreemption.test_clip79_signed_boundaries test_ce_audio_preemption.AudioPreemption.test_lc78_bounds test_ce_audio_preemption.AudioPreemption.test_reclaim59_late_driver_completion test_ce_audio_preemption.AudioPreemption.test_oasis38_rejoin test_ce_audio_preemption.AudioPreemption.test_home79_window_route_and_camera test_ce_audio_preemption.AudioPreemption.test_stop_claim56_both_orderings test_gd13my_home_arm.AvBridgeArmTests test_oasis79_guidance test_oasis79_mail
```
