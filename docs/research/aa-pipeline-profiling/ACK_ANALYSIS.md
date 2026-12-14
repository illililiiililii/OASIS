# ACK와 크레딧

정적 분석 기준 `src/ce/ce_aa_projection.c`의 `media` → `paint_packet`에서 DATA/CODEC 완성 메시지를 처리한다. SETUP 응답 `config`(약 1610행)는 max unacked 1을 광고한다. 동기 경로는 `i30_video_push` 반환 후 ACK 전송, 작업자 경로는 `submit_worker` → `video_worker`의 `i30_video_push` → done 이벤트 → 소유자 `poll_worker` → `paint_packet` → `wire->send` 순서다. 오류 음수는 ACK 없이 실패한다. `rendered == 0`도 정상 반환이면 ACK한다. 따라서 ACK는 반드시 실제 LCD 스캔 완료를 뜻하지 않는다. 별도 메시지 조립은 TLS 수신 경로에 있고, 패킷 수신 완료와 프레임 완성의 독립 시간은 기존 집계로 복원할 수 없다.

`media`는 작업이 pending인 상태에서 다음 영상 메시지를 처리하기 전 poll과 Sleep(1)을 반복한다. 이것은 수신 측 단일 슬롯 직렬화의 소스 근거다. 실제 폰이 credit 1 때문에 언제 송신을 보류했는지, 전체 지연 중 그 비율은 아직 계측되지 않았다. 실험용 fixture는 선행 ACK 전 다음 영상을 보내지 않도록 구성되어 있다. 2·3 비교는 peer 규약, 각 메시지/디코더 버퍼의 소유권, ACK 순서와 메모리 상한 검증이 없어 실행하지 않았다.
