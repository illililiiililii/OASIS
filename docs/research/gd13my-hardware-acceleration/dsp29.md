# OASIS DSP29 · 장치 차단 사유와 캐시 검사

기준 5d4f361. 총괄 187d106과 비교한 장치 차단 소스와 로그 분석기는 변경 전 동일했다. 실제 장치용 ce_dsp_blocked.c에서 소프트웨어 디코더 호출을 유지한다. VID, MMIO, 완료 이벤트, PC 관찰기 의존성을 추가하지 않았다. 실기 및 RC6 HOLD.

## 장치 진단

진단 연결이나 파일 열기 전에 push가 호출되면 이전 코드는 기록 없이 reported를 설정했다. 이제 진단 객체와 파일이 있어야 기록을 시도하며 다른 진단 객체에 연결하면 다시 시도한다. 같은 객체의 파일만 바뀌는 경우에는 재발행을 보장하지 않는다. 기존 기록 함수는 쓰기 성공을 반환하지 않으므로 누락된 로그로 성공을 추정할 수 없다.

기존 dsp_fallback 10 0에 이어 dsp_unverified 1 127을 한 번 기록한다. 버전 1의 비트 0부터 6은 아래 조건의 증거가 없음을 뜻한다. 값은 빌드 정책이며 하드웨어 실패 횟수가 아니다. gd13my_field_accel_log.py는 해당 행이 있을 때만 dsp_unverified_policy_counts를 추가한다. 0, 미지원 버전 및 범위 밖 비트는 unknown policy record로 집계한다.

1. 전역 소유자와 세대가 일치하고 DMB가 동시에 진입하지 못한다.
2. 최종 전송에 적용된 전체 고정 페이지와 캐시 속성 및 별칭이 검증됐다.
3. ARM 입력 쓰기가 DSP 읽기 전에 공개됐다.
4. 해당 세대의 DSP와 DMA 마지막 쓰기가 모두 끝났다.
5. 출력이 소비자에게 보이고 이전 캐시 내용이 재사용되지 않는다.
6. DSS가 이 표면을 더 읽지 않는다.
7. 입력·출력 매핑 해제와 풀 복귀가 각각 검증됐다.

PC 로그 요약에서 `vid1_completed_per_second`는 표시 함수 호출 전에 실험용 어댑터가 기록한 디코드 수를 시간으로 나눈 기존 값이다. `vid1_completed_per_second_basis`가 이 범위를 표시한다. 물리 DMA 완료와 LCD 스캔아웃은 요약에서 `UNKNOWN`으로 유지된다.

[직접 가져오기 검사](../../../tests/oasis_cache29.py)는 .061 원본 두 파일과 내보내기 자료 두 개의 해시를 고정한다. videodev.dll 39개 및 dsp_bridge.dll 45개 직접 가져오기에 CacheRangeFlush, CacheSync, FlushInstructionCache가 없다. 브리지의 CEDDK 8·9·22는 MmMapIoSpace, MmUnmapIoSpace, StallExecution이다. VID의 VirtualSetAttributes 실패 은폐는 [DSP24](dsp24-vid.md)에서 확인했다. 가져오기만으로 KernelIoControl 내부, 직접 명령, 실제 매핑 속성 및 DSP 자체 캐시 동작은 판정하지 않는다. [DSP28](dsp28.md)의 완료 차단을 유지한다.

## 재현

저장소 루트에서 PYTHONPATH에 tools와 src, GD13MY_HOME_CC에 ARM GCC를 지정한다.

- python -B tests/oasis_cache29.py
- python -B tests/oasis_device29_arm.py
- python -B -m unittest discover -s tests -p test_gd13my_field_log.py
- python -B tests/oasis_pages26_arm.py
- python -B tests/oasis_observe28_arm.py
- python -B tests/oasis_lease27_arm.py

전부 통과했다. ARM 시험은 실제 장치 플래그의 차단 C 소스를 진단 유무 두 가지로 컴파일하고 이벤트 인자만 RAM으로 수집했다. 소프트웨어 콜백 오류 -17 전달, 표시 콜백 0회, 늦은 연결 및 객체 교체, 잘린 로그와 미지원 레코드를 확인했다. 기존 로그 시험 7건, 페이지 205건, 관측 21건과 반환 정책 회귀도 통과했다. 완성 DLL 링크, 실제 파일 쓰기·캐시 동작, WinCE 및 실폰은 이번 시험 범위 밖이다.
