# Terra 인수 · PC WinUSB 핸들 수명

기존 [실폰 기록](oasis29.md)의 121은 PC WinUSB를 사용하는 ARM 격리 시험에서 세션 종료 뒤 AOA가 유지된 상태의 첫 bulk OUT 오류다. 실제 CE USB 호스트의 오류로 치환하거나 원인을 확정하지 않는다. 외부 초기화 없는 자동 재접속 성공은 여전히 0회다.

PC 진단용 `WinUsbBulkHandle`의 control과 pipe reset은 닫힌 인터페이스를 검사하지만 bulk read/write에는 같은 검사가 없었다. 종료 후 또는 미초기화 상태의 호출은 native pipe policy와 전송 함수까지 도달할 수 있었다. bulk read/write에도 같은 `Disconnected` 검사를 추가해 순차적인 종료 후 재사용을 native API 호출 전에 거부한다. `tests/test_usb_winusb_pipe_timeout.py`는 닫힌 상태·인터페이스 부재에 대해 실제 native 함수가 호출되지 않는지 검사한다. 정상 읽기 및 timeout·control 회귀를 포함한 해당 모듈 6건 통과.

이 변경은 실폰의 오류 121을 수정하거나 CE USB 드라이버의 동작을 바꾸지 않는다. 동시 close와 in-flight 전송의 동기화를 보장하지 않으며, 실제 폰·USB 재접속 및 실제 장치 USB 호스트는 시험하지 않았다. 다음 단계는 재열거·선택한 인터페이스 경로·핸들 해제와 첫 OUT 상태를 해당 장치에서 비밀 데이터를 기록하지 않고 구분하는 것이다. USB 초기화나 매체 변경을 자동 실행하지 않는다. 실기 HOLD를 유지한다.
