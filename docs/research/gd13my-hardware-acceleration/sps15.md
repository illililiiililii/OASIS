# Astra 15 · 800×480 AVC의 파라미터와 연속 복호화

**결론**. 800×480 순차 주사 영상은 50×30 = 1,500 매크로블록이다. [ITU-T H.264 Annex A 표 A-1](https://www.itu.int/rec/dologin_pub.asp?id=T-REC-H.264-200305-S%21%21PDF-E&lang=s&type=items#page=225)의 L3.0 한도는 장당 1,620, 초당 40,500이다. 따라서 고정 간격 25fps는 37,500, 27fps는 40,500, 30fps는 45,000으로 마지막 조건은 초과한다. L3.1의 장당 3,600 및 초당 108,000에는 모두 들어간다. 27fps는 이 두 항목만 고려한 L3.0 상한이다. 비트레이트, DPB, 실제 TI 처리량 및 AA 협상은 별도로 검증해야 한다. SPS 재표기나 무작위 프레임 생략은 하지 않았다.

## 검증 자료

[tools/sps15.py](../../../tools/sps15.py)와 [tests/test_sps15.py](../../../tests/test_sps15.py)는 Annex B에서 첫 VCL이 선택한 PPS와 SPS를 연결한다. 크롭, 프로파일, 레벨, 프레임 번호 폭, POC, SPS 최대 참조 장수, PPS의 기본 참조 목록 길이와 CABAC, VUI 시각 정보를 판독한다. 모든 슬라이스의 참조 목록 변경이나 실제 최대 DPB 사용량을 증명하는 검증기는 아니다. VUI의 scale/(2×tick)은 여기 사용한 fixed_frame_rate 순차 주사에서만 fps로 해석했다.

- Deep Research에서 받은 GD13MY_DSP_research_bundle.zip은 50,233바이트, SHA-256 459d88c7188fac4228215c2137a27e5f90cd2b05f7534d72482a0c5f563d9c18이다. 자체 코드로 두 .264를 읽었고 동봉 스크립트나 예제 실행은 필요 없다. 모두 단일 IDR, 프로파일 66, 제약 바이트 0xc0, 4:2:0 8비트, 800×480, SPS 참조 1, PPS L0 기본 1, CABAC 0. Level 30과 31의 VUI는 각각 25 및 30이다.
- bp30_800x480_25.i420 576,000바이트 SHA-256 4081dc2a821742d4f5e3205f0b071be959c2035572eaa39093c8d0840f7fac28, bp31_800x480_30.i420 SHA-256 745213faa050a90fa1c1c08ed4f7502da15548e9b83bf28ac3cc4c79485d4bdb. 두 파일 모두 호스트 FFmpeg와 RC5 ARM h264bsd 출력에 바이트 단위로 일치했다. 두 사진의 내용이 다르므로 레벨만 분리하려면 아래 대조군을 사용한다.
- 이전 Workspace/accel10/av13/uart14/virtual-phone.json의 첫 frame_timing H.264 해시는 eb8c6ee10c926a65fe61ebb584d473636cdda1d0a6a9bd3effb29a8cc39052ca다. 가상폰 StreamingPhone의 첫 빨간 표본을 재생성해 해시를 일치시킨 뒤 L3.0, 15fps, 66/0xc0, 참조 1, CABAC 0을 확인했다. 이 시험으로 30fps 수용 능력이나 삼성폰 송신 조건을 확정할 수 없다.

## 연속 대조군

RC5 release-worker/i30usb.dll SHA-256 7f5adec6d25d45ad926c5cf96465a1a44895dd56da7a62deb191aa28431e96d2. PyAV 19.0.2, libavcodec 63.1.102, x264 QP 24, 단일 스레드, 장면 전환 IDR 없음, 키 간격 30, 참조 1. 같은 이동 휘도·색차 원본으로 생성했다. 각 조건의 VCL NAL 앞에 4바이트 빅엔디언 길이를 붙여 순서대로 해시했다. 세 조건에서 VCL과 순서별 I420 전체가 일치했다.

|SPS 및 VUI|64장 Annex B SHA-256|3,600장 Annex B SHA-256|
|---|---|---|
|3.0 · 27|8f5a417ac512fb2dc75c8df97a9c53c6d74d462d359c90d7f399c16b161a55c2|117d787ad8a7d77133cdba37dc88a5bfc154ddb2707ca9537ee31c9750c4c256|
|3.1 · 27|34bd1d2ec5326748cd3b9bbecab6f35680e52d822bec09a8905d37e7a9d73b6a|eb6d2d59a61b85966c40da45b825418cfed1cf72f85db2d61cb023576c99bb5a|
|3.1 · 30|611fc33f2bf52a9b8692c3401bca870743d099fc1022f1e8d624608311795c3e|c2bb47cecd64fc28cae9a7b47f3a134c1bb194bd488b3027f8cee588fd5d1561|

- 64장씩 IDR 3장 포함, VCL c132d38c6bc885aaba162cac5426d2cb300da44ff0d6176794d58f05b550019a, I420 8165fa6864a13f3acc4011955825f68c8fb07a82ddc9092c4fa040089659f50d. 세 조건에서 Unicorn ARM을 경로별 192장씩 수행했다. no-device는 h264bsd 복호화 I420을 호스트 기준과 매 장 대조했다. normal은 ARM VID1 요청 버퍼를 읽어 호스트 FFmpeg로 복호화 후 UYVY를 써 주는 StreamProbe 대역이다. 입력 동일성, 출력 전달과 세션 종료 후 추적 할당·장치·점유 해제를 확인했다. 실제 DSP 실행, DMA, 표시, XDM 반환 ID 처리나 실시간 처리율의 근거로 쓸 수 없다.
- 3,600장씩 IDR 120장 포함, VCL 5c2cf054c8313a6c10efcf5f0b22034c6b6d6f097e4689bceae32500ba9d2c35, I420 121b7051a7dc31b16f4fa1e33403a4dc4bfa0f3b7aa76d8fe6e981e71c464d05. 호스트 FFmpeg에서 10,800장이 모두 인접 장과 달랐고 지연 잔류 프레임이 없었다. 입력 길이는 조건당 120–133초다. 본체 장기 내구 시험은 남았다.

## 재현

~~~powershell
. ../Ops/Enter-GD13MY.ps1
$env:PYTHONPATH="tools;src"
& $env:GD13MY_PYTHON -B tests/test_sps15.py
& $env:GD13MY_PYTHON -B tools/sps15.py --bundle ../Workspace/ti15/deep15.zip --arm ../Workspace/rc5/release-worker
& $env:GD13MY_PYTHON -B tools/sps15.py --frames 64 --arm ../Workspace/rc5/release-worker
& $env:GD13MY_PYTHON -B tools/sps15.py --frames 3600
~~~

## 개인 시험용 관찰기

가상 주소 재배치 대역과 오염된 명령·허용 크기 초과·크롭·잘린 헤더 등 단위 시험 5건을 통과했다. tools/sps15.py observe 다음에 기존 뷰어 어댑터 경로와 인수를 둔다. probe3/i30sf9.dll 해시 7195abcaf2ba82e7b1680b2d8632a4a02cdf8b1d67ad112231633bc3ae2fade0 전용이다. RVA 0x11b8 decoder_step에서 0x1228/0x122c가 AVPacket +24/+28에 AU와 길이를 잠시 기록하고 0x1238/0x123c에서 지운다. 0x12e4의 재배치된 포인터와 서로 다른 코드 표본을 확인한 후 읽는다. 최대 AU 512KiB의 앞 16KiB만 메모리에서 해석한다. FF10 열림 또는 파라미터 버퍼링 로그 뒤 256회만 폴링하며 .sps15.json에 숫자와 첫 슬라이스 종류만 남긴다. 원시 AU, SEI, 화면과 인증 자료는 이 관찰기에 저장하지 않는다. 표본이 없으면 미확인이다. 이 관찰기는 게스트 부팅 및 실폰에서 별도 검증해야 한다.

## 삼성폰 실측과 후진 3회

2026-12-15 11:08:27 KST, 격리 시험 이미지 accel11-usb/contiguous/phone.img SHA-256 a3628e5840215b24ce104cd932ded76ae2eda59ea7439144583db6eb10754a06, 게스트 16MHz 설정, 개인 시험 인증과 호스트 시간 사용. 이 시험에서는 DSP를 요청하지 않았다. 최초 이전 AOA 상태를 기존 Ops/Reset-Samsung-UsbTrial.ps1과 전용 ADB 포트 5039로 풀었다. PC 개입 없는 동일 케이블 재시작 성공으로 세지 않는다.

- TLS 인증 및 서비스 탐색, stock Bluetooth 설정, PCM 두 채널 열림, 정수 FF10 첫 800×480과 DD I420 수락, UYVY 표시 로그 확인. 음악 출력이나 마이크 전달은 판정하지 않았다.
- [첫 IDR](phone15/headers.json)은 66/0x00, L3.1, 프레임 전용, 4:2:0 8비트, SPS 최대 참조 1, POC 2, PPS CABAC 0, 기본 L0/L1 각 1이다. timing이 없어 전송 주기를 알 수 없다. TI 2.01.007의 문서상 L3.0과 다르다. 이 값만으로 실제 모든 그림의 참조 목록이나 비트레이트를 판정할 수 없다.
- tools/av13_report.py에 [edges.jsonl](phone15/edges.jsonl)을 지정하면 아래 값을 재현한다. MICOM 후진 요청부터 가상 LCD에서 읽은 서로 다른 카메라 번호 1,2를 비교했다. 총시간은 각 에지 기준 누적 ms이다. 호스트와 게스트는 같은 시간축이 아니다.

|회차|첫 후방 호스트 / 게스트|두 번째 후방 호스트 / 게스트|해제 후 관찰|
|---|---|---|---|
|1|8636.73 / 3936.92|8718.90 / 3952.91|재허가, 디코드, GDI, DD, LCD 변경 10744.40 / 4296.54 및 10815.90 / 4312.53|
|2|5168.94 / 2480.47|5300.46 / 2504.46|재허가 3579.66, FF10 종료 19237.95, 첫 재복호 21744.01, 이후 DD 수락·복귀 미확인|
|3|6827.35 / 3096.77|6907.88 / 3112.76|USB read cancelled, AAP 수신 실패, 디코더와 화면 해제. 취소 원인 미확정|

첫 회차의 changed는 새 비어 있지 않은 LCD 표본이며 개인 화면을 분석하거나 터치를 보내지 않았다. 두 번째는 복호 후 1초 간격 25회 뷰어 PNG 해시가 한 종류였고 채널 3 USB 입력은 이어졌다. 정지 영상과 화면 미갱신을 이 검사 하나로 구분할 수 없다. 세 번째는 rx_off 전체 문자열도 미관측이다. 세 회차 모두 후진 진입 P0 및 복귀 신뢰성 평가에 실패했다.

### 지연 STOP 분리 시험

src/ce/ce_aa_projection.c의 stop_video는 이미 PROJECTED를 재허가한 뒤 STOP이 오면 reset_video에서 요청과 허가를 모두 버린다. FOCUS 없이 START만 오면 paint_packet이 디코드할 때 can_paint가 거짓이다. 위 두 번째 실행의 로그 순서와 맞지만 실제 AAP STOP 및 FOCUS 순서까지 증명한 것은 아니다.

tools/build_ff10.py return15로만 활성화한 I30_RETURN15_TRIAL은 STREAMING 중 순정 양보와 재허가가 성공한 경우에 한해 STOP 이후 자격을 한 번 기억한다. START에서 같은 채널의 요청 상태와 현재 표시 가능 창을 다시 확인하고 기존 update_focus 경로로 알린다. STOP 자체는 표시하거나 송신하지 않는다. 명시적 FOCUS, SETUP, CLOSE, 중복 STOP은 이전 자격을 지운다. 추가 ACK나 저장소 쓰기는 없다.

tests/test_ce_audio_preemption.py의 15개 ARM 시험을 통과했다. test_delayed_stop_after_regrant는 기존·실험 각 5조건(늦은 STOP, 일반 STOP, 타 화면 소유, 명시적 NATIVE, 중복 STOP)을 비교한다. 링크 시 libc memset의 wchar_t 폭 경고가 있었다. 시험 DLL i30usb.dll SHA-256 a7817ede186968a33c21ee00924491eb5a5f1e29a5720fd6017835601cf35068을 별도 컴파일했다. 이 DLL로 실폰 검증은 수행하지 않았다. 새 포커스 요청이 없는 오래된 스트림까지 복원할 우려가 있어 다음 검증에서 STOP 사유와 재허가 사이의 세션 구분부터 계측한다. 배포 기본값은 비활성이다.
