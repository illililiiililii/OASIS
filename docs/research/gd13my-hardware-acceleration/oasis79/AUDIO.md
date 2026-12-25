# 79 · AAC 출력 검증

`build_oasis50_fixed.py --pack79`는 78 PC 후보의 디코더만 별도 생성한다. FFmpeg 7.1.1 고정 아카이브와 기존 lc.elf 표를 사용한다. ARM little endian의 4바이트 정렬인 경우에만 두 채널의 상위 16비트를 묶어 쓴다. 비정렬 halfword 출력은 기존 경로를 사용한다. AAC 입력의 소유권 복사와 패딩은 비동기 슬롯 수명을 위해 남겼다. ADTS 검사, 손상 검사, ACK와 재합류는 그대로다.

- `tests/oasis79_pack.py` 두 실제 PE의 같은 4개 메모리 내 테스트 단위. 출력 4096 B와 양 끝 16 B 불변 확인. ADTS 정렬 전후 ARM 블록 바이트 합/4는 333202→330385, 299107→296290, 305135→302318, 316232→313415. 출력 정렬이 2인 raw 네 건은 각 4 증가. 분기 실행 비용을 반영한 CPU 시간으로 환산할 수 없다.
- `tests/oasis50_compare.py` 후보 단독 ADTS 33, raw 33. 최대 오차 0. 호스트 Unicorn 평균 각각 31.853, 29.673 ms/AU. 동시 CE 실행 중 수치다. 피크 힙 773520 B, commit 786432 → 0 B. DLL 파일 896512 → 897024 B, PE 매핑 913408 B 동일. 기존 newlib 가변 enum 링크 경고 잔존.
- `Workspace/astra79/i30lc50.dll` SHA-256 `48ae4004ed1f1f41e17306ed03c14efe8325877f3858c46b86eefa0ba4c3b2f9`. 78 USB 후보에만 `--lc78 --pack79` 명시. PC DSP 사전검사 통과. 기본 라이브러리는 변경하지 않았다.
- 재생 전 확인에서 ADB 시간 초과. A2DP 수신, 실폰의 동일 START, 영상 전송, GOODBYE 개선으로 인정하지 않는다.
