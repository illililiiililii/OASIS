# OASIS 통합 PC 시험 26

기준 99f4d24, DSP 2d1e5e0, Terra ce817ed. RC6 미제작, 실기 설치 HOLD. 출력 루트는 D:/GD13MY-Dev-Interim/Workspace/oasis26. 실물 USB용 배포물이 아니다.

## 장치용 코드 경계

488796c에서 DSP 연구 소스·검증 도구와 문서를 인수했다. 기존 총괄 인계 기록은 유지했다. Terra의 읽기 캐시는 DSP25에서 수정한 선택형 PC 관측 방식으로만 유지한다. 순정 지도 구간의 측정치를 AA 성능으로 환산하지 않는다. PC 실험 코드와 장치 빌드의 실행 경로는 다음과 같다.

* release-worker는 [장치용 소프트웨어 경로](../../../src/ce/ce_dsp_blocked.c)를 링크한다. [ARM 시험](../../../tests/oasis_device24.py) X, D, S 각각 4장 픽셀 대조, VID1 open 및 미반납 힙 0. 기존 설정과 h264bsd가 남는다. USB DLL은 3427397e1cca1be709939ccc09f3aebdd4a84da308404cfe8aea63003f9d5ed3. 컴파일러가 일부 정적 라이브러리의 wchar_t 폭 4/2 차이를 경고했다. 이식성 확인 항목으로 유지한다.
* stream23은 별도 PC 전용 실험이다. build_ff10.OUT을 WORK/'oasis26'으로 설정해 compile_test('stream23') 실행. DLL 766837d91c2d937078d7590c3a801b64ef9f2dd5fa9496d939651cd2558d3a0d는 전담 비동기 실험본과 일치한다. [ARM 경계 시험](oasis26/stream-arm.log) 및 기존 cerear, snap25, reuse25의 guest24_verify와 [LCD 대조](oasis26/snapshot.json) 통과. 8장 중 전환 1장 억제, 7장 일치. [cefail](oasis26/cefail.json)은 4번째 PC 완료 토큰 누락 후 정수 FFmpeg 복귀로 8장 일치. 실물 DMA 완료 계약, 캐시, DMB와의 배타적 소유권 및 무복사 출력은 미확인이다.
* [기존 실폰 로그 재검산](oasis26/audit.log)에서 live06은 3607.8948초 동안 영상 ACK 4936건, 평균 간격 역수 1.3678 Hz, 중앙 간격 602.7ms, 최대 간격 7461.9ms다. PC C64x+ 실행, VID2 평면과 패킷 해시 일치, 출력과 표시 주소가 달라 복사가 남는다. 실폰 소스의 독립 픽셀 대조는 없다. 2de7d2c 동기 실행에서 측정한 값이다. 원래 목표 7200초 이전에 unexpected release로 종료했다. 실제 본체 성능이나 비동기 후보 1시간 검증으로 쓸 수 없다.

## 패키지와 재현

저장소 루트에서 Ops/Enter-GD13MY.ps1의 Python과 PYTHONPATH=tools;src;tests 사용. 새 빈 실험 경로에서만 생성한다. build_ce_usb.py의 --compiler, --rom-exports는 GD13MY_HOME_CC와 GD13MY_HOME_EXPORTS 환경 변수 사용. --bearssl-source 및 --h264-source는 Workspace/work/renew-26-rear-nav-check/dependencies 아래 bearssl-0.6 및 h264bsd. --device-build --runtime-acceleration --night-sensor --audio-playback --audio-capture --aoa-manufacturer Hyundai --directdraw-output --neon-bgra-opt-in --video-worker로 출력 이름 release 지정. NEON 강제 활성화 없음.

[패키지 도구](../../../tools/oasis26_package.py)는 순정과 RC5 쌍을 고정해 122개를 기록하고 RBMedia_lit.gcf는 검증한 기존 순정 파일을 유지한다. 단편화된 기기에는 적용하지 않는다. 기존 RC5와 다른 항목은 파일 세 개와 유지한 RB뿐이다. 기존 RC5의 해당 AV 테마 차이는 남는다. 인증서와 키는 포함하지 않는다. 44개 파일의 전체 SHA-256은 PC-ONLY-HOLD/manifest.json에 있다.

|대상|SHA-256|
|---|---|
|APP.hdr|55af8655ee58060b3a3607353f09975421bef0dadd6464839e343f5a4a132f07|
|APP.spd.000|a33ae79f6fca9b976071b0c80a2cbd94c10ea94eab677394caa5cf802a4b94d9|
|manifest.json|ce652a2ad5b8d085eb69ffb69071ba448f0b0d7002e0e839adbdd1b709000e74|

[순정 공간 필터](oasis26/preflight.log)는 512바이트 클러스터 189582개 여유, 보수적 비용 171997개, 가장 큰 신규 멤버 96251개. 첫 실행은 원본 119개와 양 FAT·RB를 확인하고 준비 중 같은 원본에 새 공간 필터를 별도 실행했다. 소스에는 향후 실행 전 검사로 연결했다. 임의 배치의 연속 할당 보장은 없다.

[12회 ARM 세션](oasis26/sessions.jsonl)은 매회 동일한 픽셀 해시, ACK 6개, 터치 6개, 최대 추적 할당 3249610바이트다. 같은 DLL 주소 공간에서 장치부착을 호스트가 호출했다. [오류 후 재진입](oasis26/usb.log)과 [설정](oasis26/ce_settings_handoff9.log), [권한](oasis26/nav.log)도 확인했다. 자동 USB 재열거, 실제 Bluetooth 출력과 HFP, 실물 후방카메라, 독립 복구는 별도다. PC에 남은 AOA 상태를 전원 조작으로 지우거나 TLS를 완화하지 않는다.
