# 85 · ARM AAC 장시간 대조

PC Unicorn 2.1.4, Cortex-A8 기준 astra82/a8base 및 astra84/sat84 원본. [같은 양 비교](audio.json), [연속 입력](continuous.json).

- tests/check84_cycles.py --observe 125에서 108세션 56337개 완료 후 다음 세션 첫 AU의 sat84 호출 중 호스트 쓰기 접근 위반. 84에서는 같은 지점에서 기준 DLL 쪽이었다. 게스트 커밋 786432 B, 프로세스 private 2281066496 B. 두 코어가 보고한 TCG 용량은 각각 1073741824 B. 호스트 전체 private 실행 가능 영역이 25178112 → 2139398144 B로 증가. 이 지표에 TCG 이외 페이지도 포함된다.
- 동일 입력에 --interval 8을 추가해 양쪽 STOP과 used=0 확인 후에만 호스트 번역 블록 회수. 125세션 65206개 일치, 정렬과 가드 통과, 정상 detach. 공통 108회 실행 영역 최고 159408128 B. 여기서는 1867.69초 → 1913.71초로 처리 속도 개선 근거는 없다. 호스트 번역 캐시 압력이 유력하다. 별도 프로세스이므로 내부 오류 위치나 유일한 원인으로 확정하지 않는다.
- tests/check84_audio.py 24576에서 같은 DLL을 유지하고 4096개 단위로 **두 호출이 복귀하고 PCM 확인을 마친 후** PC 번역 캐시만 비운다. 128k raw, 256k ADTS, 320k raw 각 24577개 일치. 각 스트림 안에서 STOP이나 재시작 없음. 최고 힙 773520 B, 최고 커밋 786432 B, 마지막 detach 후 예약·커밋 0. 2464.57초는 인코딩 및 양쪽 에뮬레이션을 포함한 벽시계다.
- [Unicorn 2.1.4 번역 버퍼](https://github.com/unicorn-engine/unicorn/blob/2.1.4/qemu/accel/tcg/translate-all.c#L865-L903) 참조. CE 제품, 실폰 런타임, TLS, USB ACK, 보호 시간 변경 없음. 합성 입력만 사용. 실폰 음악 성능으로 해석하지 않는다.
