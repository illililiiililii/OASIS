# 81 · AAC 고정소수점 출력 후보

- clip79의 포화 및 반올림을 유지했다. FFmpeg 7.1.1의 임시 빌드에서만 채널 분기를 루프 밖으로 옮기고 스테레오 4회 전개를 요청한다. 원본과 기본 옵션은 보존한다.
- `tools/build_oasis50_fixed.py --unroll81 ../Workspace/accel9-ce/ffmpeg-7.1.1 ../Workspace/astra81/planes/i30lc50.dll ../Workspace/astra50/lc.elf` → SHA-256 bf71f3a23b8fa1ceb556eccd28ce155143ce43a2ddd2bb36594b6194cd962292. PC --lc78 --planes81 조합으로 pre81a 이미지 검사 통과. DLL 896,512 → 897,024 B, 매핑 913,408 B 유지.
- `tests/oasis79_pack.py` clip79와 planes81 비교, 정렬 ADTS와 비정렬 raw 각각 4장, 4,096 B PCM 및 양쪽 경계 일치. ARM 블록 크기 합/4 기준 기존 320144, 286049, 292077, 303174, 321594, 287455, 293578, 304615에서 장당 4,579 감소(1.42~1.60%). 실제 CPU 사이클이나 CE 처리율은 미측정.
- `tests/oasis50_compare.py` raw 및 ADTS 각 33장 최대 오차 0. `tests/check79_cycles.py` 32주기 오류 입력 거부, 최대 773,520 B, 커밋 786,432 B, 분리 후 0. Workspace/astra81의 planescheck, compare, cycles 로그 참조. 음악 중 실폰 성능과 장시간 자원 검증은 별도다.
