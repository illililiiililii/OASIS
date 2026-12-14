# 격리 실행과 구조 선택

[원시값](results.json) · [프로토콜 측정기](../../../tools/measure_ce_pipeline.py) · [영상 검증기](../../../tools/verify_ce_paired_uyvy.py)

## 동일 영상 수신

실제 링크한 DLL을 Unicorn으로 실행했다. 일회성 상호 인증과 기존 TLS 검증을 거쳤다. 800×480 명목 30 fps, 움직임 12장, 131,254 B, 정방향·역방향으로 한 번씩 실행했다. 각 실행에서 12 ACK, 6 터치, 110 디코더 함수 호출, 모든 표시 BGRA 해시 일치와 추적 할당 반환을 확인했다. USB는 모의 bulk IN, GDI는 CPU 메모리 읽기다. 작업자는 준비 이벤트에서 문맥을 전환한다. 다음은 repeat 그룹의 호스트 시간 ms다. 각 단계는 중첩 호출을 제외한 장당 평균, ACK는 24장 중앙값이다.

|구조·DLL 앞자리|USB 요청|피크 B|수신|TLS 수신|H.264|BGRA|ACK|
|---|---:|---:|---:|---:|---:|---:|---:|
|RC4형 동기 e0497073|265|3184082|4.99|20.53|116.26|15.03|151.74|
|동기 묶음 d3c01965|69|3188178|1.57|19.89|109.16|14.47|145.44|
|RC5형 작업자 7f8e51de|265|3249618|6.92|25.12|140.22|17.95|211.21|
|작업자 묶음·교환 b764c805|69|3220946|1.76|21.49|115.19|14.73|167.48|
|작업자 묶음·교환·BT 화면 전용 2e387516|69|3220946|1.93|21.75|122.57|15.43|167.91|

동기식은 수신 버퍼를 직접 소비하므로 작업자에게 넘기는 별도 사본이 원래 없다. 빈 작업자 슬롯과의 교환은 작업자에만 필요하다. 양쪽 모두 512 B 단위, 최대 4096 B로 현재 본문 크기를 넘지 않도록 묶었다. short 대조군은 각 212회 513 B 단축 완료에서도 정상 픽셀을 반환했다. btpair 그룹은 별도 부하에서 BT 전용끼리 ABBA 순서로 동기 206.56 ms, 작업자 225.82 ms였다. 구간별 CPU 차이는 호스트 부하가 섞여 있다. 실제 초당 표시 장수와 코어 사용률은 산출하지 않는다.

**선택** 동기 묶음은 처리량 비교 기준, 작업자 묶음·교환은 제어 우선 시험 경로다. focus 그룹은 각 영상 메시지 직후 포커스 요청을 넣고 작업자의 시작을 응답까지 의도적으로 미뤘다. 동기식은 12건 모두 해당 프레임 표시·ACK 뒤, 작업자는 12건 모두 그 전에 거절 응답을 보냈다. 무음 BT 경로에서 순정 출력권을 유지하고 최종 영상 ACK 개수도 유지했다. 이 결과는 실행 순서의 가능성을 보인다. 실제 WinCE에서의 응답 시간 상한을 보장하지 않는다. 두 구조 모두 30 fps와 실제 후방 우선권은 입증되지 않았다.

## I420에서 UYVY로

RC5 i30usb.dll의 h264bsd로 x264 Baseline, 참조 1, B 없음, 1500 kbps 목표, 30 fps 합성 영상을 해상도별 두 세션 4장씩 복호화했다. 40장 I420 전체를 FFmpeg와 바이트 비교하고 세션별 할당·장치 잔류가 없음을 확인했다. 별도 ARM 패커에는 보이는 영역의 I420을 입력하고 각 행의 U Y0 V Y1 순서를 독립적으로 생성했다. 영상별 첫 세션 4장, 홀수 상단 크롭, 잔여 열, stride 패딩, 앞뒤 가드 및 한 바이트 부족한 표면을 검사했다. 4:2:0 색차를 두 행에서 공유하는 방식이므로 FFmpeg 보간형 4:2:2 변환과 구분한다.

|크기|SPS level_idc|기존 NEON 슬롯|두 줄 NEON 슬롯|
|---|---:|---:|---:|
|320×240|20|214572|193492|
|352×288|20|280428|253972|
|640×360|30|609612|563572|
|720×480|30|908668|842468|
|800×480|31|1004668|933668|

표는 장당 수치가 아닌 4장 합계다. Cortex-A8 Unicorn, GCC -O2에서 번역 블록 크기/4를 합산했다. 실제 연산 사이클과 캐시 지연은 미측정이다. CE에 링크한 -O3 패커는 별도 SDK 제공자의 콜백으로 크롭, 스칼라 꼬리, WVGA를 검증했다. 실기 드라이버, 오버레이 스케일링과 실제 색상은 미확인이다.

## P0 표시권 회수

기존 제공자 8305e3c3…092c0b41에 표시된 4×2 표면을 설정하고 Lock 내에서 표시권을 회수했다. 반환값 0인데도 24 B 중 픽셀 16 B가 변경됐다. [수정](../../../src/ce/experiments/ce_ddraw_sdk_output.cpp)은 Lock 직전 및 성공 직후 재조회한다. 철회되면 픽셀 쓰기를 건너뛰고 Unlock과 기존 정리 경로를 따른다. 이전 표면이 보인 경우 hide도 확인했다. 새 빌드에서 최초 및 표시 중 모두 변경 0 B, 기존 9개 수명 시나리오·busy·재열기·영구 거부·중간 철회 통과. 복사 중간의 비동기 선점과 DDI 자체가 멈춘 경우까지 해결하지 못한다. 카메라 VID2 근거상 실제 독립 표면과 우선권 검증 없이 배포하지 않는다.

## 재현

[공통 빌드 옵션](../standard-gen4-gd/implementation.md)에 --field-accel-detail을 사용한다. REF는 동기, SYNC는 --video-batch-read, WORKER는 --video-worker, MIX는 WORKER에 --video-batch-read --worker-exchange, BT는 MIX에 --bt-screen-only, INLINE은 SYNC에 --bt-screen-only --paired-uyvy다. BT 및 페어링 옵션은 --device-build에서 거절한다.

```text
python tools/measure_ce_pipeline.py --rom-exports ROM --openssl OPENSSL REF SYNC WORKER MIX BT BT MIX WORKER SYNC REF
python tools/measure_ce_pipeline.py --rom-exports ROM --openssl OPENSSL INLINE BT BT INLINE
python tools/measure_ce_pipeline.py --rom-exports ROM --openssl OPENSSL --focus-probe INLINE BT
python tools/measure_ce_pipeline.py --rom-exports ROM --openssl OPENSSL --fragment INLINE BT
python tools/measure_ce_pipeline.py --rom-exports ROM --openssl OPENSSL --usb-unavailable BT
python tools/verify_ce_paired_uyvy.py RC5 --compiler ARM_GCC --rom-exports ROM
python tools/build_ce_sdk_probes.py --rom-evidence ROM build --ddraw-output --sdk SDK --ce-tools VC_CE --output build/NEW
python tools/verify_ce_ddraw_output.py build/NEW/i30ddraw.dll --neon-build INLINE --rom-exports ROM
```

로컬 실험 폴더는 D:/GD13MY-Dev-Interim/Workspace/accel6, WORKER·MIX는 Workspace/after5다. SDK는 기존 Toradex CE600과 VS2008 CE 도구를 사용했다. 실험 빌드, 시험 인증 및 임시 게스트 설정은 설치 패키지에 포함하지 않는다.
