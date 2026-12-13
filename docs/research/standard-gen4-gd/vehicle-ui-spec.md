# GD 4세대 AA의 설정·차량 정보·순정 화면 연동

ST.GD.KOR.E553.251022 · 2026-12-14 · [세션](session.md) · [카메라](usb-rear-deep.md) · [이전 비교 근거](platform.md)

## 판독 기준

**확인**은 배포본 정적 코드와 데이터에서 확인한 경로다. 4세대 실차의 발생 횟수·런타임 선택·전송 성공은 미확인이다. 주소는 16진수 내장 DEX code_item과 첫 명령 기준 바이트 오프셋이다. 별도 표기 없는 코드는 system.img의 app/HKMC_GalReceiver.odex이다. G는 GalReceiverService, R은 GalReceiver다. 최적화한 quick 슬롯은 이름으로 복원하지 않았다. 코드가 존재하는 것과 한국 사양에서 그 분기를 선택하는 것은 구분한다.

### 대상 한국형의 설정 초기값과 보존 경로

1. **확인** build.prop의 ro.product.locale.region=KR, ro.product.ideabank_ver=2410. framework/framework.odex의 internal.BuildInfo 정적 초기화 4c97c4+20..66은 지역 속성을 읽어 KR 비교 후 0을 저장하는 경로를 둔다. +230..24e 및 +518은 정수 속성의 하한 1600을 적용한다. framework/com.windriver.odex a1678+0..4, +d8..dc에서 com.hkmc.BuildInfo로 전달한다. KR 비교는 execute-inline 명령이다.
2. app/SettingsProvider.odex DatabaseHelper.loadSystemSettings 399c+10은 system(name,value)에 INSERT OR IGNORE를 준비한다. +482..4c4에서 REGION 1·3·10·8·4 혹은 0이고 버전 1820 이상인 경우 +4c8 android_device 리소스 0x7f05001b를 선택한다. 그 외 +716은 0x7f05001c다. 양쪽은 +4d8 aa_first_popup(0x7f05001d)으로 합류한다. app/SettingsProvider.apk의 resources.arsc 0x1c84 RES_TABLE_TYPE_TYPE(type 5)에서 헤더 크기 0x34, 값 시작 +0xc8, 인덱스 27~29의 정수 값은 순서대로 1, 0, 1이다. **추론** 한국 출고 DB 신규 행은 AA 허용 1, 최초 팝업 1이다. 기존 행·업데이트 복원·실차 사용자의 최종값은 달라질 수 있다.
3. app/Settings.odex SettingMenu.isSupportAndroidAuto df90c+e..50은 설치 패키지 목록을 조회한다. app/HKMC_AllMenu.odex ApplicationMenu.support_AA f984+a는 패키지 유무를, isEnableAA edec+8..3e는 패키지와 android_device==1을 모두 요구한다. G.isAAEnabled bb520+10..34도 Settings.System.getInt 결과 1만 허용하고 SettingNotFoundException 시 초기값 false로 돌아간다. G.onConnected be780+18과 onCreate be810+2d2에서 검사한다. 이 값 하나로 전경 전환·부팅 시 자동 표출을 단정할 수 없다.
4. Settings의 AndroidAutoSetting.getData 8f15c+e, saveValue 8f218+44에 일반 화면 읽기·쓰기가 있다. 누락 시 +5a..96은 REGION 0에서 0, AndroidAutoSettingTab.InitGetData 8f9c8+8e..9e의 같은 지역 초기값은 1이다. 어느 화면이 최종 노출되는지는 미확정이다. 탭형 onCheckChanged 8fed4+a..28의 ideaBankVersion ≥2020 경로에서 켜기는 showAndroidAutoEnablePopup 8fdc8으로 들어가고 끄기는 값 0을 저장한다. 팝업의 두 콜백 8f834/8f890이 각각 0/1을 기록한다. access$100 8faa4 → saveValue 8fbdc+38에서 notifyPhoneProjectionChanged를 호출한 다음 +4e에서 putInt 한다. 통지 시점에 타 프로세스가 새 DB 값을 읽는다고 가정하지 않는다. +64..118에는 VCRM 기능별 기록 분기가 있다. SettingsDataBackUp.makeDataToXML e9a84+6f0/+704에서 Android_Device와 android_device를 참조한다.
5. G.getFirstAAConnect bda3c+c..20은 aa_first_popup==1을 검사한다. G$7.onServiceDiscoveryRequest b4a98+12..50은 공장 모드에서 반환한다. 최초에는 access$3802(ba020)로 mIsCheckedInitPopUp을 세우고 access$4400(ba0e0) → sendWaitInitDialog, 그 외에는 access$2800(b9ecc) → sendWaitShowFRXDialog다. G$7.onPreparedVideo b46d0+282..33c에는 최초 상태, 전원 화면, 후방, 사용자 동의, 홈, AlertInitDialogActivity 전경 재확인이 있다.
6. G.backupData ba824+a..36은 최초 상태를 /update/backup_data/androidauto에 true/false로 기록한다. restoreData bc074+24,+58..6e,+cc..d2는 true이면 0, 그 외에는 1을 GPMUtils.putFirstAAConnect cd2ec에 전달한다. 이 함수 +34..5c가 다시 반전해 각각 DB 값 1과 0을 기록한다. AlertInitDialogActivity.caab0에도 같은 반전이 있다. 이전 세션의 AOA 주소·TLS 수명이나 AA 허용 설정을 이 파일에서 복구한다고 해석하지 않는다.

## 홈·물리 입력·전화·표시권

|정적 경로|확인한 데이터 흐름|
|---|---|
|app/Launcher2.odex WidgetButtonView.setGPMIcon 5d6e8+e,+f6,+122..12e|연결 상태 필드와 아이콘 설정, projection.sink 패키지와 MainActivity 클래스 저장 경로가 있다. WidgetButtonView$10.onClick 5b804+76..b2는 btphone 서비스 → ITelephony.isCallInHoldIncommingState가 참이면 drawOSD_Hold로 분기한다.|
|app/HKMC_MyMenu.odex 19464+134/+138, HKMC_AllMenu.odex 10ac8+132/+136|각 mode_change_index에서 같은 패키지·클래스를 참조한다. HKMC_IBoxSystemUI.odex 1154c+156..184는 두 문자열이 모두 일치할 때 표시 상태 플래그를 세운다. 12520+42/+b2는 초기 안내와 GPM 팝업을 별도로 식별한다.|
|app/HKMC_MediaGate.odex af1c+278..302|mGpmConnected 또는 getGpmStatus()==6 경로와 BT HFP 기기명·A2DP 확인 경로가 나뉜다. 후자에서 ModeManager.enableMediaKey 인자에 256이 들어간다. c0cc+6d8과 10b04+b2는 MEDIA_GPM_SHORTCUT 처리 근거다.|
|GalReceiverManager.sendKeyEvent b0d58+18 → IGalReceiverService$Stub$Proxy c11b4|Parcel 두 개, null 여부 1/0, +32..36의 IBinder.transact 번호 5·flags 0. Stub.onTransact b27e4+8의 sparse-switch 키 5가 +11a로 간다. +130..140에서 KeyEvent.CREATOR와 슬롯 34가 이어진다. G$1.sendKeyEvent b2df4+3c → R.sendKeyEvent도 확인했다. 슬롯 자체의 바인딩은 추론이다.|
|G$9.onKey b4e2c|+242..2aa의 특정 분기는 AA 전경과 SteerButton을 요구한다. 후방이면 BT 수신 중일 때만 +294로 전달하고, 후방이 아니면 +2aa에서 보낸다. +426..47e에는 외부 음성 앱, 동의 상태, 통화 중 PTT 억제 검사가 있다. +6d0..732는 전경 AA와 활성 BT 통화가 겹치면 화면 전환 금지 경로다. G$18.onReceive b2388+30/+40/+15e는 내비·BT 통화·긴 PTT 단축 명령을 구별한다. +1e2에 AVM/후방 검사, +232에 코드 84 long press가 있다. 이 코드는 GD13MY의 물리 배선 번호가 아니다.|
|G.onStartNaviCommand bbb94|입력 2에서 startMainActivity 후 +2e에서 오디오 포커스 요청. 실패 시 +52/+5c에서 폰에 손실 통보 후 restorePreviousMode. 성공 시 +64 → startNaviView bcff0이 65538과 동작 0/1 쌍을 보낸다. G$14.onNavigationFocusRequest b1b68+34..4c,+d6..e6은 NATIVE에 INACTIVE, 다른 경로에 ACTIVE를 저장한다. +bc/+ce에서 startNavigationStatus와 sendNavigationFocusState가 호출된다.|
|GPMUtils.isAvaliableMusicOSD cc69c|+3a..9e 및 +fa..162에 모드키 정책, 홈/AA 전경, 사용자 동의, BT·UVO 통화, 팝업과 다른 AV 전경 검사가 있다. GpmMicomAudioInterface.getGpmNaviVolume c0920+2..30은 관리자 부재 시 0, 버전 1740 이상에서 getAAGuidanceVolume, 이전에는 getCarPlayNaviVolume을 조회한다. 이것만으로 볼륨 팝업 생성·믹싱 계수를 판정할 수 없다.|

## 센서 전송 경로와 주행 제한

### 생성·등록·해제

- R.init ac534+62..fc에서 SensorSource, SensorDispatcher, LocationSensors와 DrivingDataSensors를 만들고 두 수집기를 배열 0, 1번에 넣는다. Dispatcher.init c367c+36..62는 수집기별 Set에서 중복을 제거하고 합친다. R.init+28a..304에서 getSupportedSensors 반환 목록을 정수 배열로 변환한 뒤 채널 인자 3과 함께 SensorSource.init으로 넘긴다. +508에서는 setSensorSource를 호출한다. SensorSource.aed98+0..2e는 nativeInit의 0 반환 분기에서 배열을 순회해 nativeRegisterSensor를 호출한다. 전달 배열이 null일 때만 기본 배열을 고른다. 생성자 aeccc+34..72의 기본 6개(위치·속도·방향·야간·주행제한·위성)를 실제 광고 전체로 세지 않는다.
- DrivingDataSensors.discoverSensorsImpl c2110에서 속도·기어·주행제한·주차 브레이크·야간, LocationSensors.c2a94에서 gps 관련 슬롯 25의 반환이 참이면 위성·위치·방향을 추가한다. 이 두 경로상 최대 8종이다. 자이로·연료·HVAC 등 래퍼 존재만으로 활성 서비스를 인정하지 않는다.
- SensorDispatcher.c34a0은 HashSet, Handler, ArrayList와 잠금 객체를 만든다. c3710+4..24에서 잠금 아래 SensorSinkWrapper를 교체한다. SensorHandler.c3438+c..48에서 잠금, 대상 유무와 메시지 필드를 검사한다. 값 0은 c3524 → sendRegularUpdates, 비영은 c353c → sendUpdate다. c3554+3c..8e는 속도와 방향을 갱신하고 카운터 0이면 위성도 요청한다. 증가 후 Message.obtain과 long 100을 슬롯 39에 전달한다. **추론** 목표 재예약 간격 약 100 ms. 실제 도착률, 스레드 우선순위와 위성의 반복 주기는 미확인이다.
- DrivingDataSensors.registerSensorsImpl c21d8+38..64는 MicomService.SYSTEM_SERVICE → ServiceManager.getService → ISystemService.Stub.asInterface → addListener다. +72..a4에 VideoSetupManager와 별도 리스너를 만든다. c2390+12/+36에서 두 리스너를 제거한다. R.doStop ac1ac+44/+86에는 생성기 중지와 디스패처 종료가 있다.

### 값의 출처와 변환

- G$7.onPreparedVideo b46d0+19c/+1ae → R.acae8/acacc → c2af0/c2194에서 초기화하며, 후자는 gear·parking brake·night를 즉시 reportAvailable한다. c1c08/c1c58/c1cc0/c1cfc에서 D/N/P/R 상태 1일 때 해당 Gear 열거값을 저장하고 알린다. c1c94는 주차 상태를 별도로 전달한다. c22c4+54..8c에서 기어·주차·야간 전송을 구분한다.
- 속도는 c22c4+14..4a에서 초기화 이후 getCarSpeed(1)을 폰 전송에, getCarSpeed(0)을 GPMUtils.setSpeed에 사용한다. c5c9c+10은 TM_HSCANAdapter 호출이고 어댑터가 없으면 0을 반환한다. SensorSource.reportSpeedData afae4+3c..60은 입력 2 미만을 0으로 만들고 double로 변환해 0.44704 및 1000을 곱한 후 정수로 변환해 nativeReportSpeedData를 호출한다. **추론** mph에서 mm/s로 변환하는 계수와 일치한다. GD13MY 속도 신호 단위는 이 근거로 확정하지 않는다.
- onDimChanged c1d6c+34의 packed-switch는 +98에 첫 키 0, 오프셋 11·28·39(코드 단위)를 둔다. 0 → +4a에서 자동 모드와 조명값 사용, 1 → +6c에서 수동 주간, 2 → +82에서 수동 야간이다. c20e0/c20f8의 필드 쓰기와 +42의 변경 통지를 대조했다. c1e28+34..5c에서는 조명값을 보관하고 자동일 때만 야간값을 갱신·통지한다. SensorSource.af9b8+30..44에 별도 덮어쓰기 가능 경로와 nativeReportNightModeData가 있다.
- c2b20+4..8c에서 위성·위치·방향별 리스너를 조건부 등록한다. onLocationChanged c2488+4..18은 위치를 저장하고 LOCATION과 GPMUtils.setLocation에 연결한다. c2bc4+19a..1b8은 위치가 없으면 0을 반환한다. SensorSource.reportLocation af6a0+18..e0의 일반 경로는 두 좌표에 10⁷, 정확도에 1000, 고도에 100, 속도에 1000, 방위에 10⁶을 곱해 정수화한다. +17a의 nativeReportLocation은 13개 레지스터 워드를 사용한다. **추론** quick getter 필드 순서는 인접 로그와 데이터형을 대조했다. +182의 override 경로와 둘 다 없는 +2f4를 분리했다.
- LocationSensors$3.c2534는 GPHDT·GPGGA·GPRMC 토큰을 +4/+bc/+26a에서 구별한다. 반면 R.startFakeNMEAData ad238은 GPM 상태 6일 때 SensorGenerator를 시작하며, c16b8+6 및 c16e4+16/+76/+1ba는 /sdcard/NMEA 파일 읽기 → G.parseNmea다. bee5c+2c2 → R.acfc0은 기존 위치 수집기를 종료·비운 뒤 SensorSource.sendNmeaGpsData를 호출할 수 있다. 파일 존재나 실차 실행은 미확인이다. G.initNaviGpsReceiver bb4f0의 NAVI_GPS_CHANGED 등록 루틴도 호출 여부는 미확인이다.

### 안전 경계

GPMUtils.cbacc+36..3a의 초기 제한 마스크는 31이다. Protos.DrivingStatus 509c8, 50aa8+a, 50b9c를 대조하면 영상·키보드·음성·설정·메시지 길이 제한은 각각 1·2·4·8·16이다. G$20.onReceive b30c4+26..aa에서 후방 활성은 전체 마스크, 그 외 규제 진입은 마스크 XOR NO_VOICE_INPUT(초기값 기준 27), 규제 종료는 UNRESTRICTED를 reportDrivingStatusData로 보낸다. G$RearViewStatusListener b9324+e..58은 상태 1에서 전체 제한을 전달한다. 해제 측 +64..d2에서 홈/AA 전경에 따라 OSD 메시지 4/5를 선택하고 +98에서 규제 상태를 다시 읽는다. 입력 차단·안내 상태와 실제 카메라 준비는 별도다. SensorSource.af2c0+30..40에는 저장값이 최솟값 표식과 다를 경우 대체하는 분기가 있어 최종 전송값은 실차 미검증이다.

## GD13MY 적용 판단

G80 DHPE의 [기존 인계 8항](../genesis-premium-gen2/FINAL_HANDOFF.md)은 i386 사용자 공간과 MOST 연계를 확인했지만 AA 본체를 특정하지 못했다. 아래 모든 행에서 G80의 설정값·센서 단위·우선순위는 미확인이다. 비용은 256 MiB WinCE에서 기존 UI 위에 추가하는 상태량의 설계 추정이며 드라이버 비용은 제외한다.

|기능|현행과 결정|예상 비용·가치·위험|
|---|---|---|
|AA 허용·최초 안내|① RC5의 USB/부팅 자동 실행 OFF, 순정 안내 유지. 설정 DB 초기값 복제 제외|추가 RAM 없음. 활성화와 화면 승인을 혼동하면 오실행 위험|
|화면 복귀|② 해제 직전 순정 소유권 재검사 원칙 채택. 기존 ce_aa_native_display.cpp의 i30_stock_display_safe와 실제 새 화면 관측을 병행|상태 수 바이트, 이벤트당 상수 비용. 편의성보다 안전 우선. 실제 후방 준비 신호 미확정 P0|
|안내 및 순정 AV|③ 요청 상태와 실제 취득을 분리하고 실패 시 직전 소유자를 재검사하는 방식 권고|수십 바이트, 전환 때만 검사. 끊김 완화 가능. 통화·DMB 선점 회귀 위험 높음|
|주야간|① RC5 ce_aa_projection.c sample_night_mode의 1초 검사·18~06시 및 변화 시 전송 유지. ④ 실제 조명 이벤트는 식별 후 시험|수 바이트, 부하 낮음. RTC 이상·터널 반응은 미확인|
|PTT·통화·볼륨|④ 승인된 키 매핑과 통화 상태가 확보된 뒤 격리 시험|키 상태 수십 바이트. 오입력·후방 충돌 위험 높음. MICOM 명령 이식 제외|
|위치·방향·속도·기어|④ 시간·단위·유효성·구독 확인 전 미광고. ⑤ 파일 기반 시험 위치와 타 차종 CAN 경로 제외|고정 최신 표본 수백 바이트와 타이머. 수신기 공유·잘못된 차량 정보 위험이 이점보다 큼|
|Android 전용 IPC·OSD|⑤ Binder, SettingsProvider, VCRM, Android 패키지 의존 코드는 직접 이식 제외|CE에 같은 프레임워크가 없어 비용과 회귀 범위가 큼|

### 재검증

[플랫폼 절차](platform.md)의 system.img에서 별도 임시 경로로 app/Settings.odex, SettingsProvider.odex와 APK, Launcher2.odex, HKMC_AllMenu·MyMenu·MediaGate·IBoxSystemUI의 ODEX 및 framework/framework.odex, com.windriver.odex를 읽는다. tools/inspect_standard_gen4_odex.py Index.defined에서 위 주소를 찾고 Index.trace로 분기와 인자를 대조한다. CLI의 민감 이름 필터로 일부 입력 메서드는 생략된다. 자료와 인증 정보는 저장소에 포함하지 않았다.

|추가 파일|SHA-256|
|---|---|
|Settings.odex|58a700b3cd243e461af97b42364d6ae25ca27e529a3283ce20949b8fcd3f4951|
|SettingsProvider.odex|699466ed39c780cef704cc6ca412253eaacaae87fdfe5e56d7518a43e945314d|
|SettingsProvider.apk|d36c144e5b1f7174e87d5382db6e7cb86645009dc57d43920b0fc9cfb061ed99|
|Launcher2.odex|35636e76d5f5628ae58310113e7aede716eb7fb611707097d6309bd90e285ad5|
