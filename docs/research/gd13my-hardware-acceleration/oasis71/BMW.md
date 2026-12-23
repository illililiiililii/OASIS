# BMW 공개 구현 비교 · 71

외부 저장소는 Workspace/astra71 아래에 커밋별로 확인했다. 코드·문서 위주로 선택 체크아웃했으며 서브모듈, 인증 자료, 설치 프로그램 실행이나 외부 코드 이식은 하지 않았다.

## CIC 우선 비교

- [CIC AA 코어](https://github.com/josemalm32/bmw-cic-androidauto/blob/dea2e07a3d96a44d19a26620ee1dbd6ac1ca9c25/src/libcicaa/aa_core.c#L509-L568)와 649–663, 835행. SH4/QNX와 DM642 환경이다. 영상 창 1, DSP 대기 2장과 프레임 간격을 고려해 ACK를 최대 60ms 보류한다. 늦은 소비자는 IDR 요청 경로가 있다. 여기서 배운 점은 대기열과 송신 완료를 분리해 볼 필요가 있다는 것이다. OASIS에 해당 보류값을 적용하지 않았다.
- [음향 서비스 광고 및 ACK](https://github.com/josemalm32/bmw-cic-androidauto/blob/dea2e07a3d96a44d19a26620ee1dbd6ac1ca9c25/src/libcicaa/aa_audio.h#L132-L150). 과거 AAC 주석과 달리 현재 g_aac는 0이다. 플래그가 없으면 음악 채널을 생략하고 안내·시스템 채널을 유지한다. 플래그를 켜면 USB 음악 PCM이다. 48–49, 191–199, 253–284행에서 음악·음성 창 4, 수신 후 세션별 단일 응답을 확인했다. aa_core.c 791행의 포커스 응답표는 OASIS의 음악 허가·그림·응답 확인 규칙과 다르다. BT 광고 생략만으로 실차 A2DP나 조향 버튼 동작을 입증할 수 없다.
- [HMI](https://github.com/josemalm32/bmw-cic-androidauto/blob/dea2e07a3d96a44d19a26620ee1dbd6ac1ca9c25/src/plugin/AAPlugin.cpp#L776-L798)에서 후방·PDC가 화면을 점유할 때와 AA 복귀를 분리한다. 1196행의 별도 음악 프로세스와 2056행의 위치 콜백도 확인했다. 위치 문자열의 0,0을 배제하지만 이것만으로 GD13MY의 DrFish 유효 위치를 판정할 수 없다. aa_core.c 679, 806행의 로컬·상대 종료와 [설치 스크립트](https://github.com/josemalm32/bmw-cic-androidauto/blob/dea2e07a3d96a44d19a26620ee1dbd6ac1ca9c25/installer/copie_scr.plain.sh)의 교체 전 백업·실패 롤백은 WinCE FAT의 전원 중단 복구 증거가 아니다.
- [CIC 사용 조건](https://github.com/josemalm32/bmw-cic-androidauto/blob/dea2e07a3d96a44d19a26620ee1dbd6ac1ca9c25/NOTICE.md)은 PolyForm Noncommercial 중심이며 구성품별 고지가 있다. 무료 배포라는 이유로 재사용 권한을 가정하지 않았다.

## 다른 프로젝트

- [JayJay3071 NBT](https://github.com/JayJay3071/nbt-android-auto/blob/084faf411e867854510af1c3a069171594f2019a/src/android_auto/aa_video_capture.cpp#L439-L475)와 [valinet NBT](https://github.com/valinet/nbt-aacp/blob/29b9e5f540209c8830d083c00d0ec5fe22be82fc/src/android_auto/aa_video_capture.cpp#L424-L449)의 video_consumed 및 postAudioConsumed는 소비를 세션에 다시 알린다. 두 저장소는 공통 계보이며 별도 독립 시험 두 건으로 세지 않는다. PolyForm Noncommercial과 GPLv3 및 추가 허용 조건이 파일별로 다르다.
- [kdrcoding](https://github.com/kdrcoding/bmw-headunit-carplay/blob/325fb3d7a7e022f717392daa53e8199f9bb97dfb/src/nbtevo.rs#L72-L154)은 기종 탐지·지원 버전 분류를 포함한 설치 도구다. CIC 전송 계층의 근거로 사용하지 않았다. [MacPlay](https://github.com/Roylyl/MacPlay/blob/48373bc481f1bd18020efaa1a16303d49784e7ce/native/livi-gst-video/rust/audioplayer/src/lib.rs#L285)는 GStreamer 출력 큐 체류량을 계측한다. 두 프로젝트의 루트 라이선스는 GPLv3다.

## 반영

tools/oasis71_credit.py는 START마다 영상과 음악의 미결 메시지를 따로 계산한다. 송신 시도와 성공을 구분하고 STOP의 작업 슬롯을 별도 기록한다. 시간 가중 미결 수는 CE가 관측한 완결 메시지에서 단일 ACK 성공을 뺀 값이다. 폰 수신 성공·실제 스피커 재생 시간·하드웨어 큐 깊이는 이 지표로 알 수 없다. tools/oasis58_live.py는 실패 판정을 유지한 채 후방 영상 번호와 합성 화면 해시를 대조한다.
