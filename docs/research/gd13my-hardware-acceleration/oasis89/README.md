# OASIS 89 · A010 PC 원인 분리

2026-12-28 18:05 KST 시작. 사용자의 연장 지시로 2026-12-29 07:45부터 신규 장기 시험을 멈추고 08:00 종료한다. 최초 기준은 845673cf36e2dd6265f20a11c31c2d82dcd2eaa2다. [이전 기준](../oasis88/README.md)은 비교용으로 보존한다. 실물 설치·복구 매체 작성, 실기 설치, 물리 DSP 및 원격 실행은 계속 금지한다.

## 진행 기록

- 18:06 · D 여유 17.91 GiB, 가용 RAM 약 8.9 GiB. 기본형과 개선형의 실제 순정 메뉴 복원 후속 시험을 별도 COW에 시작했다. 이전 모의 복원 결과는 연속 경로의 근거에서 제외한다.
- 복원 실행은 저장소에서 Enter-GD13MY 환경과 PYTHONPATH=tools;tests 적용 후 아래와 같이 시작했다. 기존 디렉터리는 재사용하지 않는다. Workspace/astra89/restoreB 및 restoreE의 out과 err, astra88 하위 두 실행 폴더의 단계별 JSON이 체크포인트다.

```text
python -B -W ignore -u -m check88_cycle enhanced enhanced88normal89 from-prepared 430759fb09d2704a2deb6b1dff0a83bfeafb0588f107464d95731787df9d8c6b
python -B -W ignore -u -m check88_cycle base base88normal89 from-cold
```

후방은 동일한 설정과 기어 시점에 카메라 DMA, 첫 영상, 경고·가이드 23,223픽셀, 반환을 분리한다. 첫 8쌍 판정은 유지한다. 기준 에뮬레이터와 실험 경로에서 가상 타이머와 판정 조건을 공유하고 속도와 실제 출력 일치를 함께 확인한다.

D 여유가 10 GiB 이하면 대용량 시험을 제한한다. 5 GiB 이하로 안전한 정리가 불가능하거나 시스템 안정성·저장장치·기존 자료에 위험이 감지되면 전체 중단한다. 개별 시험 실패는 해당 시험만 격리하고 기록한다.
