# RC4 VID1 점유 경합·부분 반환·출력 정합성

2026-12-14 KST. RC4 release의 i30usb.dll SHA-256 `0acbd24935e14ca9aa941a1229099b9404b41668c3f43abeeff49ecaa7fc7936`을 사용했다. **X 모드는 실험 유지**. 순정 ARM과 RC4 ARM 명령은 실행했고 VID1 장치 응답과 영상 표면은 대역으로 공급했다. TI DSP, 실제 DMA·캐시, WinCE 게스트, USB와 차량 본체는 사용하지 않았다.

## 기존 시험과 달라진 점

[RC3 DMB 대조](GD13MY_RC3_DSP.md)에서 확인한 요청 비교를 새 DLL에 한정해 재실행했다. [이전 중간 실패 재생](GD13MY_RC3_STAGE_COST.md)에서 다루지 않은 세 상황을 [새 분리 검사기](../../tools/verify_ce_rc4_vid1_ownership.py)로 시험했다. 800×480 Baseline 연속 4장의 Annex B 입력 SHA-256은 `bec898abb65eb361a708c4eca942863b6c6664d99d827a4585adfa874d1cadcf`이다. 네 장은 각각 서로 다르다.

|상황|ARM 실행 결과|판정 범위|
|---|---|---|
|순정 요청 대조|GDDTDMB 및 RC4의 320×240, 352×288, 720×480, 800×480에서 INIT·DECODE·CLEANUP별 16개 워드 총 192개 일치. 브리지 50구간, 2,437,588바이트 경계 확인.|동일한 합성 주소 및 피치의 지정 필드만 비교. DMB에서 해당 해상도가 실제 재생된다는 근거는 없다.|
|A가 사용 중 B 시작, A 종료 후 B 계속, 새 C 시작|A는 4장 UYVY, B는 첫 장과 A 종료 후 나머지 3장 모두 h264bsd I420, C는 4장 UYVY 일치. VID1 열기 2회, 디코더 3개의 일반 힙 할당 최종 0.|AA 객체 간 이름 있는 이벤트가 중복 점유를 막았다. 같은 주소 공간에서 호출 순서를 제어했다. 실제 순정 DMB와 AA 프로세스 사이의 상호 배제, 동시 스레드 경합은 미검증이다.|
|CLEANUP 성공, 출력 FREE 성공 후 입력 FREE 실패|출력 768,000바이트만 반환했다. 입력 307,200바이트와 장치 핸들·이벤트가 격리됐다. 같은 주소 공간에서 두 번 재실행해 8장 모두 h264bsd I420 일치. 추가 VID1 열기·IOCTL 및 중복 FREE가 없었다.|불명확한 입력 버퍼를 재사용하지 않았다. 자원 회수 완료로 세지 않았다. 이후 실제 DMB 재진입과 드라이버 해제는 확인이 필요하다.|
|DECODE는 성공하나 두 번째 출력이 직전 화면|장치 BOOL 성공, 4바이트 결과 0, 요청 상태 0x65, 슬롯 3 및 별도 슬롯 0 그대로 두고 화면만 첫 장으로 되돌렸다. DLL이 4회 모두 표시 성공을 반환했고 출력은 1·1·3·4였다. 두 번째만 기준과 불일치했다.|상태 코드만으로 유효 화면을 보증할 수 없다는 결함 주입 결과다. 실제 드라이버에서 캐시 오염이 발생했다는 증거는 없다.|

모의 VID1은 ARM 입력 매핑을 읽은 뒤 FFmpeg로 UYVY를 공급했다. 출력 오염은 정상 두 번째 UYVY가 첫 번째와 다름을 확인하고, 표시 콜백에 들어가기 전에 주입했다. 기준 두 번째 화면 SHA-256은 `6aaf4e2f1855ad8edacb72d123b1d61e976e55060f54fe5332f983dd8f6539ee`, 주입 후 관측값은 `b84dd97bb834637a3776f571320f0186fc41ad9fdc954a2c7fa932a898e415a1`이다. 검사기 성공은 예상한 오염을 정확히 찾아냈다는 뜻이다.

실제 판정에는 서로 다른 패턴이 반복되는 고정 입력, 출력 형식·피치·가시 영역을 고려한 순번별 영상 대조, 재생 종료와 순정 DMB 재진입, 후방카메라 선점 관측이 필요하다. 정지 화면은 연속 프레임이 같을 수 있으므로 동일 픽셀만으로 오류로 처리하면 안 된다. 이번 실험에서는 캐시 제어나 강제 반환, 런타임과 빌드를 변경하지 않았다.

## 재현

```powershell
. ../Ops/Enter-GD13MY.ps1
$env:PYTHONPATH = "$pwd/tools;$pwd/src"
$build = 'C:/Users/Admin/astra27/rc4/release'
$rom = 'C:/Users/Admin/astra27/aa/video'
& $env:GD13MY_PYTHON -B tools/verify_ce_vid1_dmb.py $build "$rom/dsp_bridge.dll" "$rom/GDDTDMB.exe" "$rom/ddi.dll.0x1000" --rom-exports ../Tools/phase1-rom.json
& $env:GD13MY_PYTHON -B tools/verify_ce_rc4_vid1_ownership.py $build --rom-exports ../Tools/phase1-rom.json
```

순정 입력의 SHA-256은 GDDTDMB.exe `ef49d83e77d0430510b85d38656550449b144383c1dfaca6faffeedb885d023f`, dsp_bridge.dll `4e70275cd88034a63710cf863b663fb29d863811bf717b35a9bd2e70b9f665ae`, ddi.dll RVA 0x1000 구간 `d451441d07fbcf9c8feb8914ee43e58d8a07dcad7bbe75210233953fc5d2564b`이다.
