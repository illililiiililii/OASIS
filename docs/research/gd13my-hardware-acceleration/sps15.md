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
