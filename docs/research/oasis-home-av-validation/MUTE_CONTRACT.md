# OASIS · 순정 라디오/DMB 음소거 호출 규약 검증

기존 RC5 APP에서 추출한 `LibSound.dll` SHA-256 `fab98f28e1852ecd66930951f746075a663aa028c488fd3947ffc802200c9a79`, 순정 `LibDMB.dll` SHA-256 `0751a3324f51ad9bea07f4eb0895e0bc75a992372065f403b0afca510370b148`을 오프라인으로 읽었다. WinCE·휴대폰·USB·실기 접근 없음. **현재 확보된 근거만으로 안내·전화와 후방 관련 음성을 보존하는 사용자 음소거 변경 API를 승인할 수 없다.** 실기 설치 HOLD.

## LibSound: 조회와 명령은 확인, 음원 격리는 미확인

`lSoundGetMuteValue` VA `0x1011d0`은 객체 `0x104060+0x2c`를 반환한다. 이 객체는 DLL 인스턴스 내부 상태이므로 다른 프로세스에서 DLL을 새로 로드해 같은 값이 보인다고 가정하지 않는다. RC5 `GDdmedia.exe` SHA-256 `965bab6a208f0d9fab95b851d6ff4deb9686c60399e02c8df01d2abd0911533e`는 해당 getter를 `0x9f5e8`으로 import한다. 따라서 기존 AV 발행 스레드에서 조회해 홈으로 전달하는 방식은 **상태 수집 후보**이며, 샘플의 초기화·freshness 및 AV 주체 생존과 통화 중 의미를 별도 확인해야 한다.

순정 수신 파서 `0x10163c`의 숫자 대조와 getter를 실제 ARM으로 실행했다. [원본 결과](RAW_LOGS/mute-arm.json): 입력 1 → `0xffffffff` (-1), 입력 0 또는 2 → `0xfffffffe` (-2), 입력 `0x99` → `0xfffffffd` (-3), 그 밖은 기존 값 유지다. 이전 [뷰어 기록](../../testing/GD13MY_VIEWER_USABILITY_REGRESSION.md)은 초기 상태 바이트 0을 음소거로 해석했으며 가상 음소거에서 `D0 B2`와 순정 MUTE 표시를 관찰했다. 이 로그와 별도로 -3의 실제 의미, 모든 음원·전화·안내 상태에서의 동일성 및 오래된 상태 여부는 미확인이다. 값을 C bool이나 0/1로 처리하지 않는다.

`lSoundSendAudioOnCode` `0x101370`, `lSoundSendAudioOffCode` `0x101380`, `lSoundSendMuteToggleCode` `0x1013a0`, `lSoundSendMuteCode(value)` `0x101360`은 모두 `0x101a1c`에서 `LibComm!lCommSendData(0xd0,0xa2,1,&byte)`로 간다. 순서대로 byte `01`, `00`, `ff`, 인자 하위 byte다. 실제 호출은 ARM 훅으로 전송 직전에 중단했고 통신은 하지 않았다. 명령 이름이 mute라도 On/Off와 공유되므로 전화·안내·후방 등 다른 오디오 경로를 보존한다는 근거가 아니다. 사용자 조건상 명령 사용은 보류한다. 독립 절대 명령·toggle 모두 `LibComm` 하위·MICOM·오디오 권한 처리까지 별도 검증해야 한다.

## LibDMB: 전용 이름이지만 안전성·조회 미확인

`lTDMBSetMute(value)` VA `0x10125c → 0x103254`는 객체 +0x48에 인자를 기록하고 `0x101c68`을 부른다. 객체 +4가 4일 때만 `LibComm!lCommTDMBSendData(0x13,2,[0x01, value==1])`을 호출한다. ARM 대조는 value 0·1·2에서 `01 00`, `01 01`, `01 00`, 객체 모드 3에서 발신 없음. 1 이외 모든 값이 두 번째 byte 0이 된다는 것은 허용 인자 범위를 입증하지 않는다. 확인한 export에는 `lTDMBGetMute`가 없다. 이 값이 실제 사용자의 음소거인지, 채널별 제어인지, 후방·안내·전화에 영향을 주는지는 미확인이다. 실패·수신 확인 및 DMB 상태 변화도 검증하지 않았으므로 사용자 토글에 바로 연결하지 않는다.

## 에뮬레이터의 별도 경로

현재 해시 고정 가상 `MicomCdp.audio_request`는 `D0 A2`를 처리하지 않는다. [독립 객체 시험](RAW_LOGS/mute-micom.json)에서 toggle byte ff 입력은 mute 상태와 출력에 변화가 없었다. 반면 뷰어의 `stock-media-mute`는 `set_media_muted`를 직접 호출해 `D0 B2` 응답을 만든다. 따라서 기존 PC의 MUTE UI/오디오 대조는 수신 경로의 증거이지 `lSoundSendMuteToggleCode`의 왕복 동작 증거가 아니다. 안전하게 시험하려면 별도 합성 MICOM에 A2 계약을 모델링하되 가짜 응답과 실제 장치 응답을 구분해야 한다. 실제 MICOM 구현/명령 의미와 전역 오디오 도메인 확인 전 변경 배포 불가.

## 권고 및 차단 조건

홈에서는 우선 AV 소유 프로세스에서 유효하고 최신인 getter 상태만 읽어 알려진 상태를 구분하는 설계를 검토한다. 상태 미확정, stale, 전화·안내·후방의 ownership 변경이나 source 전환 시에는 명령을 막는다. 토글 버튼 및 전송 동작은 다음이 입증될 때까지 HOLD: 순정 수신의 B2와 getter 상관, D0 A2 및 DMB 0x13의 명령 처리·범위, user media mute와 자동/안내/전화/후방 mute의 구별, 음원 변경과 소유자 소실·재실행, 독립 통화/안내/후방 음성의 실제 보존. 상태를 강제 FM으로 바꾸거나 volume 0을 쓰지 않는다. 실제 오디오/차량 시험은 승인된 별도 환경에서만 수행한다.

## 재현

`tools/oasis_mute_arm_probe.py`는 양 DLL의 해시를 검사해 순정 ARM을 Unicorn 사설 RAM에서 실행하고 함수 포인터 호출 직전만 계측한다. `tools/oasis_mute_micom_probe.py`는 실제 Python 가상 MICOM 객체만 조작한다. `LibSound.dll`은 `Workspace/rc5/archive`의 APP 멤버를 `build_gd13my_diska.app_files`로 읽어 임시 위치에 추출했으며 펌웨어 사본을 저장소에 포함하지 않았다.

```powershell
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
& $py -B tools/oasis_mute_arm_probe.py --sound D:/GD13MY-Dev-Interim/Temp/oasis-mute/LibSound.dll --dmb C:/Users/Admin/astra27/aa/video/LibDMB.dll
& $py -B tools/oasis_mute_micom_probe.py --repo D:/GD13MY-Dev-Interim/Repo
```
