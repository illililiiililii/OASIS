# .061 부팅 중 화면 드라이버 예외 대조

기존 UART와 .061 APP 및 BSP kernel의 읽기 전용 정적 분석이다. WinCE 재실행, 실제 장치 조회, 식별값 수집, 예외 우회, 에뮬레이터 및 드라이버 변경은 없었다.

## 재현 근거

Workspace 하위 각 폴더의 단일 *.serial.log를 바이너리로 읽었다. 숫자는 줄바꿈과 색상 제어를 포함한 원본의 첫 일치 바이트 오프셋이다. 각 로그에서 GET_HW_KEY, Exception 'Data Abort', c08e4e04가 각각 1회다.

|폴더|MMCODEC Release Date|GET_HW_KEY|c08e4e04|FIX_MP3_ALBUMART|SUPPROT_SETERO|Start shot show|
|---|---:|---:|---:|---:|---:|---:|
|accel8/stock-run|45707|45829|45998|46607|46657|526120|
|accel8/detail-run|139389|139509|139678|140131|140181|591094|
|accel9/rb-only-run|47575|47632|47801|48228|48278|518804|
|accel8/rc5-run|139389|139509|139678|140131|140181|590393|
|accel8/layout-run|49615|49672|49841|50268|50318|520276|

다섯 예외 모두 NK.EXE, VM-active GDDMedia.exe, PC c08e4e04, RA c08e4dfc, BVA 0이다. 후속 두 MMCODEC 로그는 동일 기동 단계의 복귀 지점과 일치한다. 동일 스레드가 복귀했는지, 예외 처리 시간이 얼마인지는 UART만으로 결정할 수 없다.

## 호출 및 인자 대조

[mm9](../../../tools/verify_gd13my_mm9.py)의 APP 추출 및 coredll 서수 대조와 [ddi7](../../../tools/verify_gd13my_ddi7.py)의 .061 kernel 첫 섹션 추출을 재사용했다. Capstone ARM 모드, APP DLL 기본 주소 0x100000, ddi.dll 0xc08e0000이다.

1. LibCDP.dll RVA 0x713c → 0xb610 및 LibUSB.dll 0xa804 → 0x15c60은 LibMMCodec.dll의 lmmCodecSetNotifyhWnd를 가져온다. 둘 중 실제 발신자는 미확인이다. LibMMCodec 0x116644 → 0x11e138에서 창과 메시지 인자가 비영이면 0x11e194가 Release Date를 기록한다. 0x11e1a8 → 0x11d428 후 0x11e1ac/0x11e1b4에서 표의 두 후속 문자열을 사용한다. 0x109aec에도 같은 0x11d428 호출이 있어 함수명만으로 최초 경로를 특정할 수 없다.
2. 0x11d464 분기 양쪽에서 GetDC(NULL), ExtEscape(입력 크기 0, 입력 NULL, 출력 크기 32, 출력 포인터), ReleaseDC가 대응한다. ExtEscape 지점 0x11d4b0/0x11d52c → 0x126798, 반환 0이면 0x126528 진단 호출이다. 두 호출의 요청 상수와 ddi.dll 0xc08e4c6c–74 비교값이 일치한다.
3. ddi.dll 0xc08e4dc0 진단 뒤 R6 출력 포인터와 [FP+4] 크기 32를 이미 검사한다. 0xc08e4df8 → 0xc090ce28은 IAT 0xc0911004를 사용한다. [서수 대조표](inventory-api.tsv)에서 CEDDK!MmMapIoSpace다. R2=32, R3=0 비캐시 요청이다. 0xc08e4dfc에서 R2를 0으로 바꾼 뒤 0xc08e4e00은 카운터만 비교하고 0xc08e4e04가 R0 기준 조건부 로드를 한다. BVA 0은 이 시점의 읽기 주소다. 출력 R6 저장은 다음 명령이다. 매핑 반환 NULL을 검사하지 않는 경로와 부합한다. 장치 주소, 반환 데이터는 조사 대상에서 제외했다.

## 판정

부팅 중 예외가 순정과 두 가지 배치에서 공통으로 관측되고 같은 초기화 함수의 후속 로그까지 이어진다. 이 예외의 발생 유무만으로 장시간 대기군과 짧은 대기군을 분리할 수 없다. 저장 배치 대조를 폐기할 사유는 발견하지 못했다. 단, 에뮬레이터의 기기 호환성에 미확인 변수가 남는다. 실제 매핑 실패 원인, 예외 이후 미디어 서비스 상태, 실기 재현, 후방 영상 표시 시점은 이 비교로 입증되지 않는다. 보호 기능을 변경하거나 예외를 무시해 정상 판정을 내리지 않는다.
