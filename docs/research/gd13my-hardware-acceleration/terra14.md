# Terra 962483e 독립 재계산

[검사기](../../../tools/verify_terra14.py)와 [재계산 결과](terra14.json)는 Terra 브랜치 962483e34cdae07a053271c3c8437e4f1c90c52b의 docs/research/aa-pipeline-profiling/RAW_LOGS/terra14*를 git archive로 메모리에 읽는다. 해당 세션은 WinCE 에뮬레이터의 합성 가상폰과 가상 후방 영상이다. 새 게스트와 물리 장치는 사용하지 않았다.

~~~powershell
git fetch origin research/aa-pipeline-profiling
. ../Ops/Enter-GD13MY.ps1
$env:PYTHONPATH="tools;src"
& $env:GD13MY_PYTHON -B tools/verify_terra14.py
& $env:GD13MY_PYTHON -B tests/test_terra14.py
~~~

[시험](../../../tests/test_terra14.py) 3건 통과. CSV 변경, DD 선택 불일치, INIT 성공으로 기록 변조, VID 제출 변조, 누락 계수, ACK 중첩, 포커스 구간 이동, 중복 이벤트와 전 경로에서 동일하게 바꾼 입력을 거부했다. 독립 검증에 쓰는 SHA-256 기준은 Astra 609b07f의 av13-compare.json에 있는 첫 36개 입력 해시의 결합 해시다. Terra의 세션별 패킷 요약을 다시 계산해 CSV 15행 전 열, 각 field.log에 기록된 요약 대상 구간 합계, rear.jsonl의 서로 다른 화면 번호 두 개와 대조했다. Terra가 원시 H.264 비트스트림과 전체 LCD 이미지를 전부 게시하지 않았으므로 패킷 기록의 원천과 각 픽셀은 독립 복원하지 못한다.

## 경로별 3회 평균

|경로|호스트 ACK ms|게스트 ACK ms|세 세션 드롭 계수 합계|
|---|---:|---:|---:|
|정수 FFmpeg I420 DD|824.666|477.913|4|
|정수 FFmpeg UYVY DD|1015.247|502.187|3|
|h264bsd DD|1270.842|557.740|3|
|h264bsd GDI|7292.356|5071.183|6|
|DSP 시도 후 소프트웨어 GDI|7324.399|5071.122|8|

ACK는 첫 36개 입력, 드롭은 복귀 꼬리를 포함한 전체 세션이다. 각 실행의 렌더 계수는 38이다. 출력 계수나 ACK는 물리 LCD 표시 프레임 수와 다르다. GDI 세션에서 gdi_ms를 렌더 계수로 나눈 값은 4036.61–4036.74ms다. src/ce/ce_aa_video.c 257행 부근의 계측 범위는 StretchDIBits다. I420 우선 실험을 뒷받침하되, 후방 안전성이나 하드웨어 출력 성능의 근거로 확대하지 않는다.

## 후진 중 계측 공백

별도 terra14trace1–3-field.log의 메시지 1–3은 조립만 기록됐고 4부터 처리·ACK를 기록했다. 119개 처리와 인접 116쌍의 순서 및 완료 계수를 검사했다. 962483e의 src/ce/ce_aa_tls.c TRACE_ASSEMBLY_BEGIN은 첫 조각 헤더를 해석한 뒤의 시점이다. ce_aa_projection.c의 TRACE_ACK_END는 wire->send가 반환된 시점이다. 버퍼링된 trace_*의 마지막 열과 ce_aa_field_diag.c i30_field_event의 video_focus 첫 열은 각각 이벤트 시점 GetTickCount를 쓴다. 두 기록을 같은 게스트 ms 단위로 대조했다.

|회차|앞 35쌍 중앙 / 최대|ACK36 → 포커스 2|포커스 2 → 1|포커스 1 → 조립37|전체 최대 공백|
|---|---:|---:|---:|---:|---:|
|1|36 / 340|2357|3170|39|5566|
|2|36 / 351|2416|3229|20|5665|
|3|36 / 338|2398|3232|24|5654|

세 번 모두 가장 긴 공백은 최초 36개 입력을 소진하고 후진 전환을 거친 구간에 있다. 포커스는 후진 입력 시각이나 첫 LCD 시각을 대신하지 않는다. 이 세션만으로 디코딩 실행 도중 작업자를 선점하는 시험을 통과했다고 볼 수 없다. 후속 시험은 실제 push_begin과 push_end 사이에 후진 입력이 기록된 시행만 따로 계수해야 한다.

tools/verify_gd13my_virtual_phone.py의 StreamingPhone.poll은 in_flight가 비어 있어야 보내며 video_ack가 이를 비운다. 단일 송신 조건에서 다음 조립은 모두 이전 ACK 뒤였다. 이 간격에는 송신기 대기와 조립 전 처리도 포함된다. USB 버스 유휴 시간이나 실폰 ACK 상한 증가 효과를 특정할 수 없다. ce_aa_projection.c는 작업자 버퍼 교환 또는 복사 후 pending을 설정하고, poll_worker 완료 뒤 ACK를 송신한다. 다음 데이터가 도착해도 pending이 남으면 기다린다. 단순 상한 증가는 다중 슬롯의 세션별 소유권, 후진 취소, 참조 순서, 실패 시 ACK 미발행을 보장하지 않는다. 현 ACK 정책을 유지한다.

## DSP 판정

terra14dspfix1–3은 VID_INIT 시도 각 1회, 성공과 VID 디코드 제출 모두 0이다. 첫 메시지 초기화 6ms, 뒤이은 fallback 5060–5061ms다. 별도 terra14dspdetail1-field.log에서 claim, 열기, 입력·출력 확보 성공 후 INIT BOOL 실패까지 1ms, 초기화 합계 7ms, fallback 5061ms다. 962483e의 tools/terra14_dsp_detail_build.py가 기록하는 init_ok는 src/ce/experiments/ce_dsp_video.c ioctl_call의 DeviceIoControl(0x220808) 반환값이다. 실패 후 명령이 이미 전달됐을 가능성을 고려한 격리를 유지한다. 실제 DSP 안에서 연산했는지 또는 무엇 때문에 실패했는지, 실제 후방 표시를 얼마나 막는지는 이 측정에서 알 수 없다.
