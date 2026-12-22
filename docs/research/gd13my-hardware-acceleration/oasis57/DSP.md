# OASIS 57 · PC DSP 시험

GD13MY .061 가상 보드에서만 사용한다. 실기 제출, USB 배포, A010 제작은 HOLD다. 새 시험이 쓴 X 설정과 VID23.PC 표식은 메모리 오버레이에만 있다. 실제 차량의 DSP를 여는 경로는 추가하지 않았다.

## 실행 단위

- 프로젝트 개발 셸에서 `python -B tools/oasis57_guest.py --decoder sw --preflight`로 기존 retire56 경로, `--decoder dsp --preflight`로 별도 stream23 경로를 검사한다. SW가 기본이다. 승인된 로컬 시험폰으로 실행할 때만 preflight를 `--samsung`으로 바꾼다. DSP에는 `--name run57A --frames 16`처럼 새 영문·숫자 이름을 쓴다. 기존 디렉터리는 덮어쓰지 않는다. SW 제어는 [실폰 시험](PHONE.md) 참조.
- DSP용 빌드는 tools/build_ff10.py의 OUT을 비어 있는 로컬 Workspace/astra57/dsp로 정하고, compile_test('stream23', strict57=승인된 offline.json 경로)를 호출했다. TLS 번역 단위만 기존 장치 등록값을 검증해 사용한다. PC VID1 제한, CE 캡슐화, CA·용도·유효기간 검증을 유지한다. PC 시험 시각은 호스트 보조다. 로컬 입력·키·빌드 결과는 커밋하지 않는다. 기존 CODEC, DD, ROM, Bridge, C64x+ 엔진 및 두 DLL 해시는 실행기에서 검사한다.
- 동일 빌더에서 strict57을 지정하지 않은 가상폰 전용 생성물은 Workspace/astra57/sim/stream23/isolated-field-diagnostic-batch에 격리했다. 가상폰과 실폰 인증 환경을 교환하지 않는다. `tools/oasis_stream_guest.py --chain39 --ce-build <가상폰 경로> --lib <oasis23/libc6x.dll> --output <새 폴더> --independent-dsp --count 12 --gop 4 --reverse-at 5`로 후방 선점을 재현한다. 누락 시험은 reverse-at 대신 `--count 8 --gop 4 --drop-fence 4`를 쓴다. 두 옵션을 합치지 않는다.
- `python -B tools/oasis57_switch.py --length 12 --order sw dsp sw dsp sw dsp sw`는 같은 H.264 스트림의 각 IDR부터 새 디코더를 연다. 호스트 libavcodec과 ARM VID + 순정 C64x+ 격리 리플레이다. CE 실폰 세션 중간에 코덱을 바꾸는 명령은 없다.

## 확인 범위

|시험|관찰과 한계|
|---|---|
|삼성 실폰 dspB|전체 CE 부팅, 엄격한 인증 후 800×480 16장. C64x+ UYVY와 VID2 평면, LCD RGB 일치. 초기 검정 채움 재시도 포함 17개 반환. IRQ26·수신·확인 각 23회. 외부 분리와 장치 해제 확인. 사용자 정상 종료나 SW와 동일 음향 조건은 아니다.|
|6회 전환|84장 연속 SW 기준과 UYVY 해시 일치. DSP 3회 시작 및 종료, 각 12장 + 검정 채움 1개 반환. IDR마다 별도 인스턴스이므로 단일 CE 세션 누수 시험과 구분한다.|
|ARM + 독립 DSP AA→DMB→AA|60장 + DMB 2요청 + 60장. 두 시작 채움 포함 124개 반환. .061 DMB 요청 생성기와 슬롯 인계 및 AA 재시작 픽셀 대조. DMB 두 출력은 상수였다. 방송 수신과 DMB 정상 화질은 검증하지 않았다.|
|가상폰 rearB|5번째 AU, 13,568 B QDMA의 6,784 B 지점에서 후진을 요청하고 응답 전 ARM UART 소비 확인. 카메라 14개 번호, 초점 1→2→1. 12 ACK 중 11장 AA 일치, 1장은 카메라 전 검은 화면. 13개 반환, IRQ26·수신·확인 각 19회. 복귀 후 영상, 분리 및 감사 통과.|
|실패한 조합|초기 실폰 dspA의 구형 출력 DLL은 별도 허가 회수 시험에서 컬러키 그리기를 차단하지 못했다. 이후 A009 출력 DLL만 사용했다. 별개로 과거 가상폰 stream23 DLL은 선점 시 2장 변환과 드롭이 발생했다. packed 표시 억제가 있는 현 소스 재빌드로 교체했다. 감사 조건을 바꾸지 않았다.|

## 메모리 해석

PC의 전용 C64x+ 메모리와 가상 카드 쓰기 오버레이에 한정한다. 실제 DSP 제출·실제 저장장치 쓰기는 없다. rearB의 각 출력은 192,000개 32비트 저장으로 768,000 B를 채웠다. 누락과 출력 밖 저장이 관찰되지 않았다. 출력별 dma_bytes는 0이다. 관찰한 QDMA 전송을 LCD 프레임 전체 DMA로 계산하지 않는다. 펌웨어 응답, IRQ 확인, 게시·반환 순서와 픽셀 도착은 모델 안의 증거다. 물리 캐시 writeback, 버스 정지, 프로세스 강제 종료 뒤 지연 쓰기와 보호 범위는 여전히 미확정이다. [기존 예약 메모리 분석](../oasis45/DSP.md) 유지. 미확인 버퍼는 격리하고 재사용하지 않는다.
