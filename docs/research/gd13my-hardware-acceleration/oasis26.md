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

## OEM 설치와 일반 순정 복원

[6단계 재검증 기록](oasis26/cycle.jsonl)과 [오류 대조](oasis26/faults.json). 커밋 82c2354. 2026-12-16 PC 실험. 부팅마다 새 WinCE를 실행하고 직전 단계의 휘발성 쓰기를 이어받았다. 과거 실험의 설치 저널은 사용하지 않았다. 순정 미디어, 512바이트 클러스터 DiskA, 32KiB 가상 USB, 부팅 보조와 소프트웨어 GL, 승인 버튼 입력 재생을 사용했다. 보호 검사 범위는 코드에 명시한 섹터 구간과 파티션이며 물리 하드웨어 보증 범위는 없다.

|단계|설치|일반 복원|
|---|---|---|
|USB 및 설치기|44개, CRC 및 APP MD5 성공 지점 확인|44개, 동일 검사 지점 확인|
|실제 생성 순서 및 쓰기 합계|122개, 87,980,514바이트|118개, 86,828,793바이트|
|적용 중 DiskA 최소 여유|95,417,856바이트|95,694,336바이트|
|적용 중 DiskA3 최소 여유|65,783,296바이트|65,783,296바이트|
|적용 직후와 USB 없는 콜드 부팅 후|123개 일치, 324669클러스터 소유|119개 순정 일치, 322419클러스터 소유|
|양 FAT 및 미소유 클러스터|일치, 0|일치, 0|
|1MiB 이상 파일의 비연속 지점|NFDNaviGui_lit.gcf 21|NFDNaviGui_lit.gcf 19, GDdNavi.exe 4, vhresdll.dll 1|

기존 순정 RBMedia_lit.gcf의 전체 체인을 유지했다. 복원에는 RETURN-FOUR-NOT-FOR-USB를 사용해 순정 118개를 설치하고 네 개의 추가 모듈을 삭제했다. 최종 순정 파일이 정확하지만 전체 순정 USB를 그대로 사용한 시험은 아니다. 양쪽 모두 적용 시 DiskA 외 쓰기는 관측되지 않았다. 준비와 일반 부팅은 설정 파티션도 사용했다. 복원 단계는 Windows 읽기 공유 잠금을 추가했다. 최초 설치 실행은 매체 전후 대조 및 가상 USB 검증으로 진행했다.

설치본은 최초 관찰기가 순정 전용 메뉴 픽셀을 기다리다가 시간 제한에 도달했다. 메뉴 이벤트와 USB 부재를 확인하고 최종 800×480 PNG 전체를 기존 av11_cold.py의 candidate 고정 해시와 대조해 일치했다. 이 화면까지의 시간은 확정할 수 없다. 해당 상태에서 복원을 이어갔다. 복원 뒤에는 순정 메뉴 표시 19074253틱, rollback PNG 전체 일치. 두 단계 모두 각 적용 직후와 콜드 부팅 후의 DiskA 볼륨 해시가 동일했다. 후속 실행기는 시작부터 메뉴 기준을 구분한다.

재현은 위 환경에서 새 빈 cycle 경로에 tools/oasis26_oem.py 실행. --resume-recorded-install은 이 PC 최초 설치의 세 저널 해시와 화면이 일치하고 복원 폴더가 아직 없을 때만 사용한다. tools/oasis26_results.py로 6개 보고서 및 실제 쓰기 순서·파일을 대조한다. tests/oasis26_faults.py는 이번 설치 저널만 허용하고 메모리 사본에만 오류를 준다. 준비 후 미적용, FAT 한쪽 변경, i30usb.dll 한 바이트 손상을 각각 거부하고 원복 후 재검증했다. 정렬된 최종 섹터에서 전원 차단 순서를 추정하지 않았다. 중간 쓰기 전원 상실, APP 없는 독립 복구, 물리 매체 및 다른 FAT 배치는 여전히 미검증이다.

## 후속 연구 분리

DSP c6324f9의 페이지 검증은 격리 시험용이다. 다른 핸들이 첫 슬롯을 정리할 수 있는 경로와 순정 할당기 실패 때문에 사전 주소 검사만으로 일반 장치 DSP를 허용할 수 없다. Terra dc62ab1, ac7d96a에서 기존 네이티브 블록 클록과 MMC FIFO의 Python 호출 감소를 재확인했다. 신규 WinCE 전체 성능 개선으로 계산하지 않았다. 장치 DMA 완료·캐시·배타성·DSS 반환과 물리 후진 중 선점은 추후 기기 검증 조건이다.

## 설치본 PC 뷰어 회귀

install-cold까지의 DiskA를 원본의 별도 사본에 재구성했다. Workspace/oasis26/pc-installed.img 전체 SHA-256 0940efb6f031f8ae009788cb51dedd556196ddf832950cf3cea3cbd533ad930c. 파티션 SHA-256은 재검증 기록의 fb4e3bcd…와 동일하다. RC5에서 이전한 별도 DiskA3 설정 10511섹터, 가상 장치와 소프트웨어 GL, 4.5MHz 게스트 설정 및 PCM 캡처 OFF를 사용했다. OEM 설치 및 복원 시험과 실행을 분리했다.

[PC 시험 입력](../../../tools/oasis26_panel.py)을 기존 observe-phases-p0.py의 WindowedRun 대입 시점에 observe(RearObserved)로 감싼다. 1회차 [지도·후진](oasis26/map-camera.jsonl)은 AA 미실행 상태에서 가상 패널 후진 큐 등록부터 번호 4 판독까지 82330틱, 호스트 2.499초. 번호 6은 0.123초 뒤 판독했다. 해제 전후 비교용 지도 PNG(pre 및 post)는 모두 bf08205ca2220c3c1b6d8b8ef48a87d5897e7c58c244efc8ebefa9db372fe4f1. 해제 후 최초 복귀 지연은 계측하지 않았다. 실제 카메라, AA 실행 중, DMA 경합 및 DMB 자동선국 결과로 일반화할 수 없다.

2회차 [라디오와 홈](oasis26/radio-home.jsonl)은 새 뷰어에서 observe(RearObserved, radio_home=True)로 가상 라디오 키와 CLOCK 단타를 전달했다. UART 순서 I30_HOME CLOCK request accepted → I30_HOME enter → I30_HOME radio snapshot received. 실제 가상 LCD에서 지도와 FM1 94.5MHz가 함께 표시됐다. 물리 라디오 수신이나 무선 음향 시험은 아니다. 별도 자동화 도구는 디렉터리 오류 267로 시작되지 않아 뷰어 자체의 시험 큐를 사용했다. UI, 순정 커널 및 MICOM 코드는 바꾸지 않았다.
