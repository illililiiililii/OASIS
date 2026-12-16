# OASIS 외부 SpeedNavi 사례 확인

[사용자가 제공한 영상](https://www.youtube.com/watch?v=veVSf5n4hBM)은 `표준형 2세대 순정 내비게이션 구동`, 게시자 `성이름`, 약 230초다. 영상 약 5초와 64초의 PC 화면에서 `SpeedNavi` 창 제목, Bandicam 워터마크와 지도 UI를 직접 확인했다. 이를 통해 전체 CE 에뮬레이션, Device Emulator, ARM DBT, API 호환 계층, Windows 포팅, 원격 화면 중 어느 구현인지 구분할 수 없다. 공개된 설명과 댓글에서 영상 제작자의 실행 방식이나 저장소를 확인하지 못했다. 영상의 지도 프레임 속도는 OASIS의 순정 시스템 부팅이나 물리 기기 전체의 성능과 동일한 지표가 아니다.

별도로 [현대엠엔소프트 연혁을 인용한 보고서](https://www.ktb.co.kr/common/download.jspx?cmd=viewPDF&path=%2Fattach_file%2FRESEARCH%2F61685%2F1%2F20170410_B2510_ykmoon_106.pdf%23page=33)는 2002년 PDA용 SpeedNavi와 2004년 SpeedNavi GiNi를 구분해 기록한다. [2011년 제품 소개](https://kr.aving.net/news/articleView.html?idxno=197871)도 이 명칭을 내비게이션 소프트웨어에 사용한다. 따라서 영상 창 제목만으로 SpeedNavi가 독자적인 CE 에뮬레이터 이름이라고 결론낼 수 없다. 이 자료도 영상의 실제 바이너리나 실행 방식을 증명하지 않는다.

순정 추출물의 `GDdNavi.exe`를 읽기 전용으로 검사한 [결과](RAW_LOGS/speednavi-pe.json)는 PE machine `0x1c2`(ARM), subsystem 9(Windows CE), `COREDLL.dll`과 `libGLES_CM.dll` 등의 import다. 이 파일은 ASCII 또는 UTF-16LE의 `SpeedNavi` 연속 문자열을 포함하지 않는다. [검사 코드](../../../tools/oasis_perf_speednavi_pe.py)는 PE 메타데이터만 내보낸다. 문자 부재는 리소스, 다른 실행 파일, 동적으로 만든 창 제목, 또는 영상의 다른 제품을 배제하지 않는다. 로컬 펌웨어나 실행 이미지는 외부로 반출하지 않았다.

해당 영상 구현과 직접 연결된 공개 소스 및 재사용 가능한 엔진은 아직 찾지 못했다. 기존 OASIS의 ARM Unicorn은 이미 QEMU 계열 동적 변환이므로, 외부 엔진의 채택은 동일한 장치 모델·IRQ·메모리 의미와 실제 성능 비교를 충족할 때만 판단한다. 공개 자료의 이름 유사성만으로 Windows 네이티브 포트나 호환 계층의 존재를 추정하지 않는다.

별도 공개 기술로 [Microsoft Device Emulator의 shared-source V1 저장소](https://github.com/gitntel/Microsoft-Device-Emulator)는 ARM→x86 JIT, MMU, 가상 보드와 주변장치를 사용하는 전체 시스템 에뮬레이터라고 설명한다. 이 저장소의 라이선스 및 실제 GD13MY의 ARMv7·보드·DSP 호환성은 검토·실행하지 않았다. [PocketHLE](https://github.com/j92580498-max/PocketHLE)는 CE 앱의 API 경계를 대체하는 고수준 방식으로 소개되며, 순정 커널과 보드를 그대로 검증하는 현재 요구의 직접 대조군은 아니다. 이 두 프로젝트가 영상에 사용됐다는 증거는 없다. OMAP35x EVM과 ARM JIT를 별도로 제공하는 CERF의 더 구체적인 코드·라이선스 대조는 [CERF-ENGINE.md](CERF-ENGINE.md)에 있다.
