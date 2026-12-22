# 회수 자료를 PC에서 읽기 전용으로 검토

[현장 기준](../oasis40/FIELD.md) · [외부 구현 대조](../oasis60/SDK.md) · [판독기](../../../../tools/oasis61_field.py) · [시험](../../../../tests/test_oasis61_field.py)

**현장 실행·설치·물리 DSP·원격 제어는 HOLD다.** 기존 Gate 0 실행 파일과 진단 USB 구성을 바꾸지 않았다. 이 판독기는 PC에 이미 수동으로 복사된 자료를 읽는다. 실물 장치와 통신하거나 파일을 전송·배포·실행하지 않는다.

## 사용

1. PC 고정 디스크의 새 전용 폴더에 회수한 `gate0_probe.log` 사본만 둔다. 설치 USB나 드라이브 루트를 지정하지 않는다. 원본 로그에는 파일명 등이 있으므로 비공개로 보관한다.
2. 이미 허용된 화면 비교 자료를 함께 검토하려면 같은 폴더에 `before.png`와 `after.png`를 한 쌍으로 둔다. Gate 0 자체는 화면을 수집하지 않는다. 별도 승인 없이 차량 화면을 자동 수집하지 않는다.
3. 다른 PC 사본과 바이트 단위로 대조하려면 `--copy`로 두 번째 전용 폴더를 지정한다. 검사 중 폴더를 편집하지 않는다. 예시는 프로젝트 환경을 불러온 Windows PowerShell에서 실행한다.

```powershell
$py = $env:GD13MY_PYTHON
& $py -B tools/oasis61_field.py D:\Review\local
& $py -B tools/oasis61_field.py D:\Review\local --copy D:\Review\duplicate
```

|종료 코드|의미와 조치|
|---:|---|
|0|기존 판독 조건과 이번 검사에서 경고가 없다. 실차 동작이나 설치 적합성을 뜻하지 않는다.|
|1|잘못된 자료, 추가 파일, 변동 또는 사본 불일치. 원문을 보존하고 출처와 사본을 확인한다.|
|2|부분 수집 또는 경고가 있다. `flags`별 근거를 확인한다.|
|3|주 로그에서 install.a 존재 또는 판독 불명 중단 기록을 확인했다. 이미지와 다른 사본을 열지 않고 즉시 중단한다. 현 상태를 유지한다.|

`copy_checked=true`는 검사한 두 폴더의 허용 파일이 일치했다는 뜻이다. 출처 인증이나 실물 매체 전수 검사 기능은 없다. 상위 폴더의 재분석 지점, 링크, 임의 추가 항목, 실행 파일, 설치 트리거, 1 MiB 초과 로그, 2,000,000 B 초과 PNG를 거부한다. 800×480 RGB8 한 장으로 기록된 IHDR·IDAT·IEND 구조, CRC, 해제 길이와 행 필터를 확인한다. [기존 LCD 비교기](../../../../tools/oasis60_station.py)를 재사용하고 비교 후 처음 읽은 자료를 재대조한다. 원문·기기명·파일명·고유 해시·화면 픽셀은 결과 JSON에 넣지 않는다. 개인 정보가 담긴 원본 파일은 계속 외부 공유 금지다.

## 관측과 한계

- [Gate 0](../../../../src/ce/gates/inventory.h)의 Drivers/Active에 등록된 장치명과 Key가 모두 맞으면 `active_matches`에 표시한다. BuiltIn의 노드·DLL 명칭은 `registered_dll_matches`로 분리한다. 일치하지 않는 항목은 해당 형식의 관측이 없다는 의미다. 호환성이나 실제 작동은 판정하지 않는다.
- `usb_diskb_link`는 USB Mass Storage 활성 레코드, 동일 DSK 이름의 USBHDProfile STORE 한 건, DiskB 탑재의 일치 여부다. DiskA와 같은 저장소, 중복·불명 매핑은 확정하지 않는다. 단일 포트의 허브 전원과 VBUS, Wi-Fi 동시 사용, 실제 HID 입력은 별도 확인이 필요하다.
- [기존 .061 ROM 조사](../oasis45/ramfs.json)에서는 USBD·USBHID·HIDPARSE·KBDHID·MOUHID·MUSBHCD 모듈을 찾았다. NDIS·NDISUIO 활성 기록만으로 RTL8192CU 드라이버 존재나 무선 연결을 판단할 수 없다. [HG 접근법](https://github.com/Suoliman/WindowsCE-car-mod/blob/main/guides/02-wifi-adapter.md)에서 화면·로그를 분리해 검토하는 원칙만 가져왔다. 원격 입력·파일 배포와 운용 중 드라이버 변경은 포함하지 않았다.
- **단축 IN은 항상 `not_measured`다.** [GD 가상 대조](../oasis60/PHONE.md)에서 302/512 B 뒤 추가 요청을 기다린 것은 USB 저장장치 탑재와 다른 경로다. [CERF의 MUSB 모델](https://github.com/gweslab/libCerfCore/blob/55b74f6238bdfd10afe8d319c5413e75b66859f5/src/socs/omap3530/omap3530_musb.cpp)은 EP CSR 조회로 이 완료 분기를 재현하기 어렵다. [TI SPRUF98](https://www.ti.com/lit/pdf/spruf98) §23.1.4.4.2에 따라 RX DMA mode 0/1과 IRQ 관측을 구분해야 한다. 향후 승인된 무설치 시험에서 실제 요청 크기·최대 패킷 크기·전달 길이·다음 IN 유무·API 완료 코드와 시간을 같은 요청 단위로 기록한다. 추가 송신 없이 짧은 응답이 반환되지 않거나 시간 제한을 넘기면 중단한다. Gate 0에서는 장치 핸들을 추가로 열지 않는다.

## PC 시험

기존 가상 .061 `Workspace/astra47/probe3/4000.usb` 사본은 PARTIAL을 유지했다. MUSB HCD·OTG, NDIS, NDISUIO, EthMan 활성 기록과 USB 저장장치→DiskB 연결을 확인했다. APP 미확인·시각 초기화 경고는 남았다. 별도 합성 119개 일치 표본은 종료 코드 0과 설치 HOLD를 함께 확인했다. OASIS 60 가상 CE 시스템·제품 정보 화면을 각각 수동 복사한 시험 쌍에서는 패널 76,068픽셀만 달랐다. 이 두 자료는 서로 다른 시점의 PC 표본이다.

```powershell
$env:PYTHONPATH += ";$PWD/tests"
& $py -B -m unittest test_oasis61_field test_oasis60.Station
```

신규 13건과 기존 LCD 비교 1건 통과. 기존 비공개 가상 CE 로그 사본이 없는 개발 환경에서는 해당 재판독 1건만 건너뛴다.
