# 609b07f 실험 재현

Windows의 독립 연구 worktree에서 실행한다. 다른 WinCE 게스트가 없는지 직접 확인하고 D: 10GiB 이상(필수 하한 8GiB)을 확보한다. 아래는 가상폰·가상 카메라 전용이며 실기 설치 절차가 아니다. 각 이름과 출력은 기존 파일을 덮어쓰지 않는 새 이름을 사용한다. `av13_virtual.py`는 고정 해시의 로컬 실험 이미지를 임시 복제하고 종료 시 복제본을 정리한다. 개인 인증 자료나 원본 펌웨어를 Git에 추가하지 않는다.

```powershell
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
$env:GD13MY_HOME_CC='C:/Users/Admin/AppData/Local/i30-phase5-tools/arm-gnu-14.2/bin/arm-none-eabi-gcc.exe'
$env:GD13MY_HOME_EXPORTS='D:/GD13MY-Dev-Interim/Tools/phase1-rom.json'
$env:PYTHONPATH="$pwd/tools;$pwd/src"
$env:TEMP='D:/GD13MY-Dev-Interim/Temp'; $env:TMP=$env:TEMP
# build/accel6-recheck의 abi.json과 i30ddraw.dll은 기존 동일 해시 시험 SDK를 복사한다.
# 세 명령은 동시에 실행하지 않는다.
& $py -B tools/av13_virtual.py planar NEWPLANAR
& $py -B tools/av13_virtual.py packed NEWPACKED
& $py -B tools/av13_virtual.py h264bsd NEWH264
& $py -B tools/terra14_gdi_run.py NEWGDI
```

`tools/terra14_batch.py`, `tools/terra14_extra_batch.py`는 이번 실행 이름으로 고정돼 동일 이름이 이미 있으면 중단한다. 새 이름으로 각각 세션을 별도 실행한다. 기존 빌드와 로컬 경로가 없으면 핀 검사에서 실패한다. `terra14_trace_build.py trace|control`, `terra14_dsp_build.py`, `terra14_dsp_detail_build.py`는 고정 출력 디렉터리가 이미 있으면 덮어쓰지 않으므로 새 실험 경로를 지정해 빌드해야 한다. DSP 실행 예시는 아래와 같으며 해시는 빌드 산출물에 따라 새로 검증한다.

```powershell
& $py -B tools/terra14_dsp_run.py NEWDSP --usb-sha256 USB_SHA256 --nav-sha256 NAV_SHA256
& $py -B tools/terra14_dsp_run.py NEWDETAIL --detail --usb-sha256 DETAIL_USB_SHA256 --nav-sha256 DETAIL_NAV_SHA256
& $py -B tools/terra14_trace_run.py trace NEWTRACE --usb-sha256 TRACE_USB_SHA256 --nav-sha256 NAV_SHA256 --lcd-samples
```

출력은 `D:/GD13MY-Dev-Interim/Workspace/accel10/av13/NEW.../`에 남는다. 정상 종료 후 `tools/terra14_summary.py`, `terra14_other_summary.py`, `terra14_trace_summary.py`, `terra14_ack_order.py`, `terra14_correlate.py`, `terra14_gdi_prefix.py`의 `--help`를 확인해 새 JSON/CSV를 만든다. 단일 in-flight ACK 순서 기반 연결과 합성 표식 후보는 패널 표시 보장이 아니다. PC 표본 후킹 실패, GDI 표본 및 DSP 상세 로그의 한계는 [실행 결과](WINCE_609.md)와 [DSP](DSP_609.md)에 있다.
