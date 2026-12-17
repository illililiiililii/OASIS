# Terra 인수 · PC WinUSB 핸들 수명

기존 [실폰 기록](oasis29.md)의 121은 PC WinUSB를 사용하는 ARM 격리 시험에서 세션 종료 뒤 AOA가 유지된 상태의 첫 bulk OUT 오류다. 실제 CE USB 호스트의 오류로 치환하거나 원인을 확정하지 않는다. 외부 초기화 없는 자동 재접속 성공은 여전히 0회다.

PC 진단용 `WinUsbBulkHandle`의 control과 pipe reset은 닫힌 인터페이스를 검사하지만 bulk read/write에는 같은 검사가 없었다. 종료 후 또는 미초기화 상태의 호출은 native pipe policy와 전송 함수까지 도달할 수 있었다. bulk read/write에도 같은 `Disconnected` 검사를 추가해 순차적인 종료 후 재사용을 native API 호출 전에 거부한다. `tests/test_usb_winusb_pipe_timeout.py`는 닫힌 상태·인터페이스 부재에 대해 실제 native 함수가 호출되지 않는지 검사한다. 정상 읽기 및 timeout·control 회귀를 포함한 해당 모듈 6건 통과.

이 변경은 실폰의 오류 121을 수정하거나 CE USB 드라이버의 동작을 바꾸지 않는다. 동시 close와 in-flight 전송의 동기화를 보장하지 않으며, 실제 폰·USB 재접속 및 실제 장치 USB 호스트는 시험하지 않았다. 다음 단계는 재열거·선택한 인터페이스 경로·핸들 해제와 첫 OUT 상태를 해당 장치에서 비밀 데이터를 기록하지 않고 구분하는 것이다. USB 초기화나 매체 변경을 자동 실행하지 않는다. 실기 HOLD를 유지한다.

## PC 종료 결과 계측

기존 `WinUsbBulkHandle.close()`는 `WinUsb_Free`와 `CloseHandle`의 반환값을 확인하지 않아, 이전 실폰 기록만으로 PC 측 두 핸들의 해제 성공 여부를 판정할 수 없다. 종료 시 각각의 성공·실패와 실패 직후 오류 번호를 `close_status`에 보관하고, 선택형 `tools/oasis29_phone.py`의 완료된 세션 결과에 `host_close`로 남긴다. 인터페이스 포인터, 경로, 페이로드와 인증 정보는 기록하지 않는다. 첫 호출에서 실패해도 두 번째 핸들 해제를 시도하며, 기존과 같이 자동 재시도나 장치 리셋은 하지 않는다. 닫기 결과는 OS API의 반환값이며 장치 재열거 또는 폰의 AOA 상태를 보증하지 않는다.

가짜 WinUSB와 kernel32의 두 해제 실패를 주입해 오류 번호를 각각 분리하고 두 API 모두 1회 호출됨을 확인했다. host 관련 40건 중 39건 통과, 1건 기존 조건부 skip. 실제 전화 연결은 실행하지 않았다. 기록이 생성되더라도 이 값만으로 121의 원인이나 해결을 판정하지 않는다.

가상 USB `PhonePort.close_device`의 선택형 진단에도 같은 결과를 연결했다. `keep_link=True`로 수신기에 핸들을 인계하는 경우에는 닫기 결과를 보고하지 않으며, WinUSB가 아닌 백엔드도 결과 미확인으로 남긴다. 인계·반환 경계와 host USB 관련 79건 중 78건 통과, 기존 조건부 1건 skip. 실제 핸들 해제나 실폰 재접속 시험은 아니다.
