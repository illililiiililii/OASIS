# OASIS 52 · i30 두 세대의 상태 전달과 복원

[판단 및 우선순위](README.md) · [34개 기능](FEATURES.md) · [추출 근거](evidence.txt) · [읽기 전용 비교 도구](../../../../tools/oasis52_compare.py)

## 시료와 판독 범위

- D 드라이브 `The_New_i30_BlueLink`의 버전 레코드 `+|24059|ST.GD.KOR.E553.251022|HM|The_New_i30_BlueLink|251|1`과 기존 분석용 이미지의 build.prop `ro.product.vehicleinfo=GDAS.S4AMC.KR`가 요청 차종과 일치한다. `ro.build.product`에도 같은 KOR 빌드가 있다. .ver SHA-256 `1f5895339cd089d5f85604ad6abdcbd1c7e9ce30f4dd18e9165467163080fb01`, update/system/update.zip `bfb75d53a74bd5726ae60b2e98cc4440827861bf651fe46bb2246097531ff5db`, 기존 ext4 system.img `e56dd7b995c922aa7a585e2d59aeaf22cb6f1b7d8a81f80c397848b6ed04b142` 재대조. [기존 플랫폼 분석](../../standard-gen4-gd/platform.md)과 [파일 목록](../../standard-gen4-gd/inventory.tsv)을 재사용했다.
- Android 2.3.4 SDK 10, ARD, imx5x, fingerprint의 imx53_ard는 **빌드 대상**이다. 실장 칩 각인·클럭·RAM은 미측정이다. APK의 리소스와 별도 ODEX, framework/Binder, 네이티브 라이브러리가 함께 작동한다. GD13MY .061은 ARM WinCE 6.0의 EXE/DLL, GCF, 창 메시지와 MICOM 연동 구조다. 같은 차종·기능명으로 ABI나 MICOM 명령 호환성을 인정할 근거는 없다.
- 새로 대조한 4세대 지점은 8개 ODEX 52개 메서드다. 아래 16진수는 내장 DEX code_item과 첫 명령 기준 바이트 거리다. `quick` 호출은 수신 타입·메서드가 확정되지 않으면 슬롯으로 남긴다. 플래그·분기·문자열 참조를 추적한 정적 관찰이다. 한국 실차에서의 실행 빈도, 실제 지연이나 화면 배치를 측정하지 않았다. 2세대도 순정, 과거 PC 후보, 별도 실험 코드의 범위를 구분한다.

## 1. 4세대 홈의 Android Auto 버튼은 누가 바꾸는가

1. **지원, 허용, 연결, 활성화가 구분된다.** [설정 분석](../../standard-gen4-gd/vehicle-ui-spec.md)에서 AllMenu의 `support_AA f984`는 패키지 유무, `isEnableAA edec`는 패키지와 `android_device==1`을 본다. SettingsProvider의 새 DB 기본 행과 이미 저장된 설정이 다를 수 있다. `aa_first_popup`도 별개다. 설정만으로 전경이나 재생을 결정할 수 없다.
2. **서비스가 수명주기를 갖는다.** [USB·세션 근거](../../standard-gen4-gd/session.md)의 GalReceiverService.onCreate `be810`, onUEvent `b850c`, onConnected `be780`, onDisconnected `bed30`과 ConnectionHandler `b5954`가 uevent, 중복·허용 검사, 초기화, AOAP, 연결·해제·리셋을 분리한다. 제거 지연 메시지 5는 취소 가능하고 리셋 메시지 4는 재시도 잔량 소진 시 해제·실패 팝업 경로가 있다. 해제 시 예약 메시지와 타이머 정리 후 홈 또는 이전 모드로 가는 분기가 있다. OASIS의 동일 케이블 자동 재시도를 켤 근거로 쓰지 않는다.
3. **준비된 영상에서 상태가 올라가는 경로가 있다.** GalReceiverService$7.onPreparedVideo `b46d0+c` 긴급 상태 검사, `+d8/+da` 상수 6 → setGpmStatus, `+f8` GPM_ACTIVATED 참조를 확인했다. `bf57c+2/+3e`가 상태 저장 후 notifyGpmStatus를 호출하고 `bb7bc+2e/+32`가 mGpmStatus를 IGpmListener에 전달한다. `bd720+7e/+82`에는 **새로 등록한 리스너에 현재 값을 주는 경로**도 있다. USB가 꽂힌 순간과 첫 프레임이 실제 LCD에 그려진 순간을 모두 이 콜백으로 간주할 수 없다.
4. **수신처마다 판정한다.** framework.GpmManager의 Binder 래퍼 `4c6568`는 상태를 저장하고 메시지를 만든다. 홈 WidgetButtonView 생성 `5cacc+16c`은 addGpmListerner(원문 이름)를 호출한다. 서비스 시작 방송 `5c0a8+ac`에는 제거·재등록 경로, 창 분리 `5d9fc+58`에는 해제 경로가 있다. AllMenu도 `10cc4+92`에서 등록하고 `10e6c+6a`에서 해제한다. 홈의 이미지를 전체 메뉴로 보내는 구조에 의존하지 않는다.

| 서비스 값 예시 | isGpmConnected | isGpmActivated | 홈·전체 메뉴·마이메뉴의 연결 플래그 |
|---|---|---|---|
| 1–3 | 아니오 | 아니오 | 거짓 |
| 4–5 | 예 | 아니오 | 거짓 |
| 6 | 예 | 예 | 참 |
| 7을 가정하면 | 예 | 예 | 거짓 |

정상 인터페이스 응답에 한한 분기식이다. framework `4c72b4`와 `4c7070`은 각각 4·6 미만이면 거짓이다. 홈 `5c6fc+2e`, 전체 메뉴 `5d64+34`, 마이메뉴 `f7d8+34`는 **6과 같은지** 본다. 7은 경계 식별용 합성 입력이다. 상태 7의 실재나 전이 순서를 가정하지 않는다. 전체·마이메뉴에서는 불일치 시 캐시를 지우되 값 1인지 다시 비교한다(`+cc/+88`). 매 통지마다 화면이 반드시 다시 그려진다고 볼 수 없다.

5. **홈은 기존 자리의 의미를 바꾼다.** `5c6fc+38/+46 → 5d524 → 5d6e8`. true 경로에서 WidgetAvValues.mGPMConnected, isDipo가 갱신되고 검색 영역은 GONE, 공유 dipo 영역이 있으면 VISIBLE이 된다. 세부 레이아웃·차종 분기가 있으며 이미지 `0x7f020131`, 문구 `0x7f0b006c`, 실행 패키지 `com.google.android.projection.sink`와 `.ui.MainActivity`가 같은 경로에서 바뀐다. false 시 `+134..140`에서 isDipo와 mDipoConnected를 확인해 다른 사용자가 점유한 슬롯을 보호한다. isSearch에 따라 검색 복원, 공유 슬롯 숨김, 대상 초기화가 이어진다. 클릭 `5b804+a0/+ac`에는 수신 대기 통화 검사와 보류 OSD가 있다. 표시와 실행 승인이 분리돼 있다.
6. **전체 메뉴와 마이메뉴는 자체 캐시를 쓴다.** `c808`과 `174b0`은 각 mGpmConnected에 저장한다. AllMenu AppsAdapter.getView `a6d0+10ca/+10fe`에서 캐시와 getGpmStatus를 참조하며 클릭 `5fcc+19c6/+4092`에는 다른 기기 통화·상태 조회가 있다. MyMenu `19464+134/+138`에서도 동일한 실행 대상을 찾았다. IBoxSystemUI `1154c`는 패키지·클래스로 표시 상태를 추적한다. 새 홈을 만들 때 이미 연결된 세션을 다시 읽고, 누르는 순간에도 대상이 유효한지 확인하는 것이 핵심이다.

## 2. 화면·미디어·차량 이벤트

- Launcher의 bindAvLandView `3c6d4`, bindAvView `3c710`, bindButtonView `3c74c`, bindNaviView `3c978`는 전용 뷰를 바인딩한다. AV 위젯 `5a074`는 시간 갱신, 미디어 선택, 투영 음악 아이콘, 주행 규제 진입·해제, BT 갱신을 구분한다. 이름이 혼동되는 `actionWidgetGPMIconUpdate 51e3c`는 repeat(기본 4)·shuffle(기본 0)을 읽고 setRepeatIcon을 호출한다. **AA 진입 아이콘을 바꾸는 함수는 setGPMIcon이다.** 미디어 종류별 drawRadio `4ca1c`, drawDMB `4ac38`, drawBtAudio `4a084`, drawDIPOGPMMusic `4a8b4`가 별도로 존재한다.
- MediaGate `772c+14`가 모드 가용 여부를 받고 `8bd0+44/+e2..ee`는 모드 목록과 USB 이미지·영상·음악 가용 상태를 따로 본다. `af1c`의 GPM과 BT HFP/A2DP 분기, `c0cc`의 미디어 단축 동작은 [기존 분석](../../standard-gen4-gd/vehicle-ui-spec.md)과 일치한다. 항목이 보인다는 이유만으로 장치가 재생 중이라고 표시하면 안 된다.
- [전경 전환](../../standard-gen4-gd/session.md)에서 surfaceChanged/Destroyed와 `b2e48`의 PROJECTED/NATIVE, `b9584`의 포커스 전환은 USB 세션과 구분된다. 내비 명령 `bbb94`은 오디오 포커스 실패 시 손실 통보 및 이전 모드 복원 경로가 있다. `b4e2c`의 핸들 키·PTT 처리는 전경, 후방, 수신·통화 상태, 동의와 음성 앱을 검사한다. 모든 버튼을 AA로 전달하거나 뒤로 가면 매번 세션을 끊는 설계를 피할 이유다. 백그라운드에서 영상이 계속 오는지는 미확인이다.
- [후방](../../standard-gen4-gd/usb-rear-deep.md)의 PgsService는 후진 상태와 카메라 준비를 분리한다. RearMode `231e8+38`은 준비 통지 때 후진 여부를 재조회하고 해제 측 `23290`은 예약 작업을 취소한다. MainActivity의 검은 커버와 SurfaceView는 별도다. AA 커버의 400ms를 카메라 지연으로 복사하지 않는다. 통화는 전환을 거부할 수 있고 음악 OSD `cc69c`는 모드·동의·통화·팝업과 전경을 검사한다. `c0920`은 버전별 안내 음량 조회다. 공조 위젯 `5f480+1c/+3c`는 전원 확인 및 REQUEST_CLIMATE Intent 경로를 갖지만 KH 표기가 있어 GD 적용을 보장하지 않는다. 공조·볼륨 팝업의 전체 우선순위, 표시 지속시간, 실제 앰프 혼합은 확인하지 못했다.
- 추가로 확인한 공조·볼륨 전달은 서로 다르다. HVACService의 전체 상태 `1a8d3c+816`와 변경 통지 `1ad4d8+30e`가 모두 onDatcStatus에 닿는다. Launcher `3c78c`는 기존 공조 리스너 해제, 새 뷰 생성, Workspace.addInScreen 경로가 있고 `5e3bc`는 송풍·자동·듀얼·경고·제습·냉방을 읽는다. 반면 IBoxSystemUI `13d28`은 리스너 등록 후 현 상태를 요청하고 `ea88`은 온도 단위를 반영한다. MicomAudioService `1c78dc`는 스트림 유효성을 검사하고, MicomVolumePanel `1d8b54`에는 상태에 따른 표시 억제와 PgsManager 조회 후 분기(quick 14)가 있다. IBoxSystemUI `1b5f8`도 별도로 표시 상태를 다룬다. **프레임을 공유하더라도 공조·경고·음량의 표시 조건과 닫힘 시점을 하나로 합치지 않는다.**
- 렌더링은 위젯별 표시·텍스트·리소스 교체와 앨범아트 처리를 구별한다. AlbumArtTask.doInBackground `47af4+2c`에 decodeByteArray, getArtwork `4d734`에 decodeStream과 특정 경로의 Bitmap.recycle이 있다. 메모리 상한·모든 경로의 회수·무누수 증거는 아니다. WinCE에 Android의 아트 디코딩·캐시를 그대로 추가할 이유는 약하다.

## 3. 마지막 모드와 자동 재생의 차이

새로 추적한 `framework/com.windriver.odex`의 LastModeController가 핵심이다. Launcher.restoreState만 추적하면 놓치게 된다.

| 메서드 | 실제 근거 | 적용할 원칙 |
|---|---|---|
| saveLastModeStatus `1b8b04` / restoreLastModeStatus `1b8494` | `/data/system/lastmodestatus.dat`, currentmode, usbvolumeid, usbmediascanfinished, isnavigationforeground 키. 저장 쪽 모드 스택과 토글 저장 호출, 임시 파일명 참조 | 화면, 음원, 매체 식별자와 스캔 완료를 분리한다. 원자적 쓰기 성공은 미판정 |
| onLastDeviceStatus `1b75c8` | 업데이트 중 생략, MICOM 전원과 장치 ID, 시스템 불일치, 잘못된 ID의 FM1 대안, LASTMODE_PREPARING과 EXTRA_MODE_TYPE 경로 | 부팅 직후 마지막 앱을 무조건 실행하지 않는다. FM 기본값은 채택하지 않았다 |
| restoreLastModeStack_I `1b5a24` | 마지막 장치 통지를 기다리거나 미디어 스캔·AUX 이벤트를 기다리는 분기. `+3c6`에서 GPM_DIPO_MODEKEY_ENABLED 검사, `+3d2` quick 229 결과에 따라 `+3ea` GPM 미연결 로그 분기와 `+3fe` 재귀 복원. Dipo·CD·iPod에도 구별된 경로 | 일시 미준비와 사라진 소스를 구분한다. 슬롯 229의 함수명과 한국 옵션 선택은 미확인 |
| WidgetAvLandView `59770` / GalReceiverService$4 `b45b4` | 전원 켜짐에서 widgetstart.widgetupdate와 조건부 av.off.widgetupdate. 투영 서비스는 전원 플래그를 지우고 메타데이터가 있으면 `b9ddc`를 통해 updateMusicOSD 호출 | 제목 재표시를 PLAY 성공이나 가청 출력으로 세지 않는다 |

## 4. GD13MY .061에서 실제 재사용할 경계

[APP 원본 대조](../oasis45/inventory.json)와 원본 119개 파일을 사용했다. 아래 주소는 선호 로드 VA이며 IAT는 호출 대상 포인터 슬롯이다. 내비 문자열은 기능의 단서이며 활성화된 화면의 실행 증거는 아니다.

- **AV와 오디오.** GDdmedia가 현재 표시 모드·모드 전환, 후방, 음향 권한, 음소거·음량과 백업을 가져온다. LibSystem, LibRadio, LibDMB, LibUSB도 lSoundSetSoundAuthority를 참조한다. LibSound의 일반·BT·내비 getter `1011e0/10122c/10123c`는 공통 기반 `104060`에서 각각 `+44/+48/+4c`를 읽는다. `lSoundSendVolumeDirectCode 101420`은 `101c38`로 분기한다. 여기서 호출 인자와 바이트 전송 준비가 보이지만 소스별 안전한 쓰기, BT 통화와 음악 분리, 경고음 배제는 증명되지 않았다. 단일 조정 창구에서 우선 조회만 한다.
- **USB.** LibUSB `1125bc`는 LibBackup의 SetUsbLastMode IAT `120170`를 호출한다. `113c30/1148b8`은 GetUsbLastMode `120178`를 호출해 반환값을 검사한다. 이것만으로 마지막 곡 위치나 전체 소스의 복원을 보장할 수 없다. GDdmedia는 하위·상위 폴더, 파일 정보, 전체 경로·인덱스 API를 가져온다. [홈 AV](../../../../src/ce/gd13my_home_av.c)는 24바이트 파일 정보와 기존 로드 결과를 재사용한다. 로드 상태를 추가 질의하면 드라이버가 열릴 수 있다.
- **소스 식별.** [초기 RC5 추적](../home14.md)의 ID 해석은 [후속 ARM 대조](../bluetooth18.md)로 정정됐다. 현재 소스에서 0xa1/0xa2는 CD 계열, 0xad는 USB, 0xc9는 BT 후보다. BT 후보만으로 AVRCP를 보내지 않는다. [BT 실험](../../../../src/ce/gd13my_home_bt.c)은 소유자·기기 변경 및 명령 기한을 검사하며 UTF-8을 변환한다. 속성 2의 의미·실제 폰 전달 순서·문자 깨짐은 실물 미확인이다. A009 차이에 btHAbigP.exe가 없으므로 이 실험을 A009 기본 탑재로 세지 않는다.
- **내비와 전화.** GDdNavi의 포인터 `25428/25ea0`이 같은 `안내중지/재개`를 가리키며 `25430` 목적지삭제와 다르다. `25414/25444/25448`은 등록지점편집·최근검색지·최근목적지다. GDDVoiceHandler에도 자택과 특별등록지점 표기가 있다. btHAbigP에는 자동연결설정·최근통화목록 삭제·전화번호부 삭제와 벨소리/통화음량 문구, BTDB에는 세부 삭제 export가 있다. 기존 화면을 여는 방향이 직접 DB 변경보다 우선이다.
- **이미 만든 UI.** [홈 검증](../../../testing/GD13MY_HOME_QUALIFICATION.md), [순정 별표·목적지 연결](../../../testing/GD13MY_HOME_CONTROLS.md), [갱신 후보](../../../testing/GD13MY_NATIVE_UI_RENEWAL.md)에 400px 지도와 AV, 프리셋, 내비·목적지·등록지점, GPS/SW, CLOCK, 후방 복귀가 있다. 후보별 결과를 합쳐 A009 전체 화면이 완성됐다고 볼 수 없다. A009의 GDdmedia 해시는 [RC5 추적](../home14.md)과 같고 RBMedia_lit.gcf는 순정 유지 대상이다. 여러 프리셋 강조의 실제 튜너 의미, 전화·공조·음량 팝업의 통일, AA 활성 상태와 홈 명령 연계, GPS 속도 유효성은 미완 또는 미확인이다. [기존 설정](../../../../src/ce/ce_aa_usb_settings.c)과 [시작 처리](../../../../src/ce/gd13my_startup_prefs.S)는 USB 자동 실행·부팅 옵션·음향 경로 파일을 사용한다. 순정 내비의 DiskA3 설정과 수명주기가 다르다.

## 재검사

프로젝트 Python 환경에서 7z, pefile, capstone과 기존 APP 판독기를 사용한다. 저장소 루트 기준이며 물리 매체에 접근하지 않는다.

```powershell
. ../Ops/Enter-GD13MY.ps1
& $env:GD13MY_PYTHON -B tools/oasis52_compare.py ../Workspace/gen4-gd/system.img --check docs/research/gd13my-hardware-acceleration/oasis52/evidence.txt
```

425행 일치. 다른 입력을 이미지로 지정한 음성 대조에서는 해시 불일치로 추출 전에 거부했다. ODEX 해시는 code_item 헤더와 insns까지며 예외 테이블은 제외한다. 5개 비교 명령의 상수·레지스터·분기 목적지와 2세대 ARM 참조, 내비 포인터를 별도로 검사했다. 조건표는 DEX를 실제 실행한 결과가 아니다. 원본·재패키징 파일·개인정보는 수록하지 않는다.
