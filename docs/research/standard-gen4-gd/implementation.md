# 4세대 대조 후 WinCE ARM 선택 실험

2026-12-14 · [기능별 결정](system-spec.md) · [RC5 통합 시험](../../testing/GD13MY_RC5_GATE.md) · [입력·출력·DLL 해시와 구간별 원시값](pipeline.json)

## 어떤 비용이 줄었나

[측정기](../../../tools/measure_ce_pipeline.py)는 같은 800×480 H.264 동영상 12장(131,254 B, 명목 30 fps)을 임시 상호 인증 세션으로 전달한다. ARM DLL을 Unicorn에서 실행하고 USB 및 WinCE API를 대역으로 둔다. 한 건 완료 전에 다음 영상 ACK를 주지 않는다. 원본을 해시한 뒤 첫 프레임부터 마지막까지 GDI 인자에서 BGRA 18,432,000 B를 읽어 연결 해시를 비교했다. 모든 실행에서 e56fa28f…6371bf6d가 일치했다. 물리 LCD나 실제 DSP 증거는 없다.

정순과 역순 각 1회, 행별 24장이다. 시간 단위는 호스트 벽시계 ms다. ACK는 중앙값, 나머지는 중첩 호출을 뺀 합계/24다. 요청 수는 회당 영상 구간 모의 bulk IN이며, 피크는 추적한 동적 할당 바이트다.

|DLL 앞 7자리|요청|피크 B|read_link|BearSSL 수신|secure_read 잔여|receive_media|h264bsd|BGRA|video_push 잔여|작업 전환 대역|ACK|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|RC4 0acbd24|265|3184074|4.415|21.752|0.749|0.010|115.825|14.118|4.303|해당 없음|153.61|
|RC5 7f5adec|265|3249610|5.521|22.317|0.769|0.014|130.979|15.709|4.136|0.096|195.93|
|계측 7f8e51d|265|3249618|5.579|22.563|1.060|0.011|117.469|15.823|4.561|0.093|187.40|
|계측+교환+묶음 b764c80|69|3220946|1.612|20.819|0.920|0.010|112.644|13.898|4.446|0.090|167.13|

- 계측판 대비 조합판에서 read_link 호출 327→131, 실제 모의 요청 265→69, 추적 피크 28,672 B 감소. RC5의 실험 옵션 2개를 새 작업자 계측과 조합했다. 소유 버퍼 교환은 수신 패킷당 영상 본문 1회 복사를 없애며, 묶음 버퍼 4,096 B와 USB에서 TLS로 가는 복사는 남는다. TLS와 버전 교섭은 묶지 않는다. 513 B 단축 완료 212회를 별도 주입해 순서와 출력, 종료 후 할당·이벤트 해제를 검사했다.
- 첫 장에서 계측→조합의 번역 블록 ARM 슬롯은 read_link 74,390→66,217, 기타 89,314→1,298, 수신 암호 처리 6,943,979 동일, 디코드 12,506,814→12,506,924, 변환 8,359,701 동일. 조건 불성립 명령과 블록 경계 오차를 포함한다. 기타에는 인라인 복사 외 코드도 들어간다. 실제 CPU 명령 은퇴 수나 사이클로 환산하지 않는다.
- 해석상 한 건 크레딧은 디코드·변환 작업이 끝나야 회수된다. 제어 작업 분리로 영상 자체의 연산량은 줄지 않는다. 4×2 동일 색 묶음 시제품은 첫 장 변환 슬롯을 5,830,529까지 줄였지만 별도 왕복 측정에서 34.38/43.78 ms로 RC5 14.11/13.84 ms보다 오래 걸려 소스에서 제외했다. 실제 코어 성능은 미확인이다.
- secure_read 잔여에는 AAP 수신 경계 처리와 TLS 부가 작업이 섞인다. receive_media 단독으로 AAP 전체를 대표하지 않는다. video_push 잔여에는 화면 전송 대역과 해시 읽기가 들어간다. GDI 대역 시간은 실제 패널 갱신 비용을 나타내지 않는다. 단일 CPU 문맥을 ready에서 교대하므로 WinCE 스케줄러 대기·병렬성·IRQ·캐시·RAM 전체·물리 USB는 측정하지 못한다. 호스트 부하에 따른 변동이 크며 RC4 대비 지속 FPS 향상을 보이지 않았다. 기존 WinCE 통합 시험 시간과 합산하지 않는다.

## 오류 경계와 구현

- [작업자와 오디오](../../../src/ce/ce_aa_projection.c)에서 계측 작업자는 파일 핸들 없이 개인 카운터를 쓰고 완료 후 소유자가 회수한다. RC5 기록의 디코드 0건은 누락이다. 계측판과 조합판은 DLL 함수 진입 110회와 카운터 110회가 일치했다. 한 장당 여러 호출이 가능하다.
- 4세대 [미디어 감시](session-spec.md)의 START 이전 구간만 적용했다. 포커스 6 전송 성공부터 1초 이상 미시작을 기록한다. 반복 승인으로 시간을 연장하지 않고 포커스 회수·선점·STOP에서 취소한다. START 뒤 중단은 별개다. 강제 PLAY나 허위 포커스 통지는 보내지 않는다. 마이크는 요청 시 채널 상태와 필드 존재 비트, 표시·설정 조건과 실제 캡처 장치 획득을 분리한다. 일반판의 SETUP 조건은 유지한다. 음성 저장 없음. ARM 오디오·선점·재연결·USB 시험 11건 통과. 실폰 음악 유지, 안내 혼합, PCM 음성 전달, 동일 케이블 TLS 재실행은 미해결이다.
- [VID1 진단](../../../tools/verify_ce_vid1_known_stream.py)에서 bce8915b…5be620cc 대조 DLL은 검사 뒤 표시 진입 시 매핑을 덮으면 두 번째 화면에 첫 장을 재사용했다. 새 21899f0ee009e3d31196150ca3a5cccbe8f4f419dc79fa2e8b23f3d31e695268 진단판은 UYVY 768,000 B를 한 번 할당하고 같은 사본을 검사·표시한다. 두 세션 8장 일치, 검사 후 덮기 방어. 이전 프레임·이전 한 줄·이전 세션 마지막 장 주입 시 격리 후 소프트웨어 재생 및 재열기 일치. 사본 할당 실패 시 DECODE 0회로 소프트웨어 전환. 폴백 전 사본 해제. 이 검사는 알려진 4장에만 적용한다. 동일 영상이나 임의 실시간 영상의 세션 식별, DMA 완료와 캐시 일관성을 보증하지 않는다. FFmpeg가 장치 출력을 대신했다. [기존 해상도·프로파일 실험](../../testing/GD13MY_RC4_DSP.md)의 한계를 유지한다.
- 2세대 기본은 h264bsd + GDI다. 실제 TI DSP의 입력 지원, DMB 교착과 후방 화면 우선권, 독립 복구, 저장장치 형상은 미해결이다. 일반판 3개 파일은 RC5와 SHA-256 일치. ARM 링크 시 newlib/libgcc의 wchar_t 4바이트와 CE 2바이트 경고가 남는다. 검증한 바이트 복사 경로 밖의 ABI 일치는 미확인이다.

## 재현과 승인 범위

RC5와 같은 ARM 컴파일러, ROM exports, BearSSL 0.6, h264bsd를 사용한다. build_ce_usb.py의 공통 옵션은 아래와 같다.

```text
--night-sensor --audio-playback --audio-capture --aoa-manufacturer Hyundai --runtime-acceleration --directdraw-output --neon-bgra-opt-in
```

일반판은 --video-worker --device-build, 계측판은 --video-worker --field-accel-detail, 조합판은 계측판에 --worker-exchange --video-batch-read를 추가한다. VID1은 공통 옵션에 --vid1-known-stream만 더한다. 장치 빌드와 실험 옵션을 혼합하지 않는다.

```text
python tools/measure_ce_pipeline.py --rom-exports ROM --openssl OPENSSL RC4 RC5 DETAIL MIX MIX DETAIL RC5 RC4
python tools/measure_ce_pipeline.py --rom-exports ROM --openssl OPENSSL --count DETAIL RC5 MIX
python tools/measure_ce_pipeline.py --rom-exports ROM --openssl OPENSSL --fragment RC5 MIX
python tools/verify_ce_vid1_known_stream.py NEW --rom-exports ROM --control OLD
python -m unittest discover -s tests -p test_ce_audio_preemption.py
```

각 인자는 DLL과 abi.json을 담은 폴더 또는 해당 도구·파일 경로다. report와 counts에서 주입하지 않은 단축 완료 필드는 생략 가능하다. 사용자 위임 범위에서 로컬 격리 빌드·일회성 시험 인증·ARM 실행·문서화·지정 브랜치 푸시를 수행했다. 인증 자료는 커밋하지 않는다. 실제 장치, VendorCo, 보호 영역 및 OEM 검사는 변경하지 않았다. RC6 제작과 반복 OEM 시험을 보류한다.
