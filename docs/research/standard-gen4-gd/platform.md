# 더 뉴 i30 국내형 표준형 4세대 GD 플랫폼

2026-12-13 · `ST.GD.KOR.E553.251022` · 로컬 배포 파일 정적 분석. 원본은 읽기 전용으로 열었다. 기기 실행·서명 검증·업데이트·다른 세대에 대한 설치 호환성은 시험하지 않았다. 2세대 WinCE와 비교할 범위는 [세션과 화면 전환](session.md)이다.

## 배포본 식별 및 교차검사

[전체 인벤토리](inventory.tsv)는 원본 루트 기준 경로, 바이트 수, SHA-256, CRC32를 기록한다. 원본 306파일 11,703,976,753바이트. `.ver`의 305개 항목은 경로·크기·CRC32가 모두 일치했다. 부호 있는 CRC는 하위 32비트로 비교했다. 파일 순서와 줄바꿈을 고정하고 전체 재독 결과도 대조했다.

|그룹|수|바이트|
|---|---:|---:|
|Bin|28|33,871,465|
|DATA|219|9,207,822,279|
|update|20|1,649,219,686|
|vr|36|813,033,774|
|루트 .ver 및 APK 2개|3|29,549|

- `The_New_i30_BlueLink.ver` SHA-256 `1f5895339cd089d5f85604ad6abdcbd1c7e9ce30f4dd18e9165467163080fb01`. 이번 사본에 고정한 기준값이다. 제작사 진위는 별도 검증이 필요하다.
- `inventory.tsv` UTF-8 LF SHA-256 `98787d76caba23b8670ade7584330b34bd3f28c9301f2a59a9f132f9c946cd85`.
- 루트 `HKMC_Navi.apk`와 `HKMC_Navi_ST4.apk`는 명세상 0바이트다. system.img 내부 `app/HKMC_Navi.apk`와 구분한다.
- `.ver` 및 `build.prop`의 `ro.build.product`는 `ST.GD.KOR.E553.251022`, `update/version.ini` SYSTEM 및 `update/update.ini` CONFIG_PRODUCT_SW_VERSION은 `ST.GD.KR.E553.251022`다. 표기 차이를 그대로 유지했다.
- `update/system/update.zip`은 167,345,994바이트, 비암호화 ZIP 10항목. `update-binary`는 ELF32 little-endian ARM이다. `updater-script`는 boot, system, recovery에 raw image를 기록하며 eMMC mmcblk0p5(system), p1(vad), p8(data), p7(log)에 ext4 포맷 명령이 있다. 따라서 이 업데이트를 GD13MY 본체 또는 2세대 시험 이미지에 사용하면 안 된다.
- 같은 디렉터리의 `update_encrypted.zip`, `update_system.bin`은 ZIP 디렉터리상 각각 암호화 플래그 3/3. 복호화하지 않았다. `vr.img`는 ext 계열 매직, `hib.img`는 `SSCOMP#5`를 확인했다. 이번 조사에서는 평문 ZIP의 system.img만 분석용으로 꺼냈다.

## 내부 플랫폼 및 선언

`system.img` SHA-256 `e56dd7b995c922aa7a585e2d59aeaf22cb6f1b7d8a81f80c397848b6ed04b142`. ZIP에서 스트림으로 읽은 값과 별도 추출 파일이 같다. ext4, SYS.KR.251022, 76,544블록 × 4,096바이트 = 313,524,224바이트. inode 256, extents, journal. `build.prop` 기준 Android 2.3.4 SDK 10, 현대 st_gd_kr, freescale imx53_ard, ARD, imx5x, armeabi-v7a / armeabi, GDAS.S4AMC.KR. 실측 CPU 클럭·가용 RAM은 알 수 없다.

[매니페스트 선언 목록](components.tsv)은 system.img 내 61 APK에서 AndroidManifest.xml만 메모리로 읽어 얻었다. 60 application, 796 activity, 12 activity-alias, 50 provider, 86 receiver, 83 service, 총 1,087건. `framework/hkmc-res.apk`는 대상 선언이 없다. 값이 없는 칸은 `-`로 표시했다. 클래스명은 원래 표기, process는 생략 시 application 또는 package 기본값, actions는 각 컴포넌트의 필터 합집합이다. 실행 중인 프로세스, 바인더 서비스 전체 또는 권한 허용 여부를 나타내지 않는다.

|기능|정적 증거 및 한계|
|---|---|
|AA|`app/HKMC_GalReceiver.apk` SHA-256 `3fea07276f11d22e3f8d63064eb64d00d17680588a457bc301c5736dabf38041`. `HKMC_GalReceiver.odex`는 ODEX 036, 내장 DEX 035. 별도 DEX 리더로도 클래스 648, 정의 메서드 12,299 일치. 서비스·화면·부트 수신기는 모두 기본 프로세스 `com.google.android.projection.sink`를 선언한다.|
|USB|`lib/libautoreceiver_jni.so` DT_NEEDED에 `libusb-1.0.9.AA.so`. `libusbhost.so`와 `libusbotgmode_jni.so`도 이미지에 있으나 AA의 직접 사용은 별도 확인이 필요하다.|
|소리|AA JNI가 libmedia.so에 직접 의존한다. libaudio.so, libaudioflinger.so, libaudiopolicy.so, HKMC_AvMusic, HKMC_MediaGate가 공존한다. 각 출력의 실제 소유권은 선언만으로 알 수 없다.|
|영상|AA JNI가 libsurfaceflinger, libsurfaceflinger_client 및 lib_omx_{osal,core,utils,res_mgr}_v2_arm11_elinux 계열에 의존한다. lib_omx_vpu_dec_v2_arm11_elinux.so가 libvpu.so, lib_vpu_wrapper.so를 필요로 한다. `lib/firmware/vpu/vpu_fw_imx53.bin`도 있다. AA JNI의 직접 libvpu 의존성은 없다. VPU 실제 실행·2세대 TI DSP 호환 여부는 입증되지 않았다.|
|차량·카메라|`bin/micomd`, `bin/submicomd`, `lib/libcamera.so`, `lib/libcamera_client.so`, `lib/libcameraservice.so`가 존재한다. `app/HKMC_RearCamera.apk`의 별도 기본 프로세스는 `com.hkmc.system.app.rearcamera`다. PgsManager, BCMManager, MicomPowerManager는 RearMode ODEX에서 확인했다.|

## 교차검사 기록

GalReceiver와 RearCamera 각각 매니페스트 내 비 application 구성 요소 7개와 5개 클래스가 ODEX에 존재했다. 자체 인덱서와 Androguard의 내장 DEX 리더로 클래스명, 메서드 ID·이름·코드 오프셋을 대조했다. GalReceiver 648클래스·12,299메서드, RearCamera 147클래스·946메서드가 모두 일치했다. 이 환경의 lxml 로딩 오류 때문에 Androguard 대조는 별도 프로세스에서 사용하지 않는 APK import만 빈 모듈로 대체하여 DEX에 한정했다. 매니페스트 선언 자체는 자체 Android binary XML 판독 결과다. 잘린 XML 및 다른 버전 명세를 거부하는 것도 확인했다.

## 재현

저장소 루트에서 실행한다. 7-Zip은 작업 폴더에만 추출한다. 기존 파일을 덮어쓰지 않으며 검사기가 다른 system.img 해시를 거부한다. 별도 개인 인증 자료는 필요 없다. Python 3.11 이상, USB 분석에만 pyelftools와 Capstone이 필요하다.

```powershell
. ../Ops/Enter-GD13MY.ps1
$py = $env:GD13MY_PYTHON
$g = 'D:/The_New_i30_BlueLink'
$a = 'D:/GD13MY-Dev-Interim/Workspace/gen4-gd'
$d = 'docs/research/standard-gen4-gd'
$z = 'C:/Program Files/7-Zip/7z.exe'
& $py -B tools/inventory_standard_gen4_gd.py $g --verify "$d/inventory.tsv"
if ($LASTEXITCODE) { throw 'Package mismatch' }
& $z e "$g/update/system/update.zip" system.img "-o$a" -aos
if ($LASTEXITCODE) { throw 'Image extraction failed' }
& $py -B tools/inspect_standard_gen4_components.py "$a/system.img" --sevenzip $z --verify "$d/components.tsv"
if ($LASTEXITCODE) { throw 'Image or manifest mismatch' }
& $z x "$a/system.img" "-o$a/selected" -aos build.prop app/HKMC_GalReceiver.apk app/HKMC_GalReceiver.odex app/HKMC_RearCamera.odex lib/libautoreceiver_jni.so lib/libusb-1.0.9.AA.so
if ($LASTEXITCODE) { throw 'Module extraction failed' }
& $py -B tools/inspect_standard_gen4_odex.py "$a/selected/app/HKMC_GalReceiver.odex" --trace 'GalReceiverService\$ConnectionHandler;\.handleMessage$'
& $py -B tools/inspect_standard_gen4_odex.py "$a/selected/app/HKMC_RearCamera.odex" --trace 'RearMode;\.openCamera$'
& $py -B tools/inspect_standard_gen4_usb.py "$a/selected/lib/libautoreceiver_jni.so" --verbose
```

동일 형식의 새 표는 `--verify` 대신 `--write`와 원본 밖의 새 파일명을 준다. ODEX 도구는 분기·직접 호출을 확인하는 용도다. 최적화된 가상 호출은 슬롯으로 남기고 메서드 이름을 임의 배정하지 않는다. 공개 저장소에 원본 APK, ODEX, 펌웨어 또는 키를 추가하지 않는다.
