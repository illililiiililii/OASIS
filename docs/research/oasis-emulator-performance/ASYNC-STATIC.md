# OASIS ARM–DSP 병렬 경계 정적 대조

대상은 Astra `8f8bac1`의 Git 객체다. 게스트 실행이나 기존 합성 벤치 반복 없이 `tools/oasis_async.py`, `oasis_guest_core.py`, `oasis_stock_core.py`, `oasis_surface.py`를 읽었다. 연구 worktree의 오래된 동명 파일이 아닌 지정 커밋의 내용이며, 현재 개발 HEAD의 동작을 보장하지 않는다.

`Independent`는 소유자 스레드를 기억하고 단일 worker에서 DSP generator를 실행한다. DSP의 `Shadow`는 ARM RAM 전체를 공유하지 않고 초기 이미지와 64KiB ring, 별도 arena를 갖는다. `issue`는 활성 surface의 seq·주소·길이·헤더·토큰과 입력 hash를 기록하고, 입력과 원래 출력 및 ring을 복사한다. `poll`은 완료 전 원래 ring과 출력이 달라졌는지, 입력이 변경되지 않았는지, 토큰과 DSP store footprint가 유효한지 확인한다. 유효한 응답일 때 출력 픽셀을 ARM에 복사한 뒤 ring을 기록해 완료를 전달한다. 변경된 상태를 단순 무시하거나 먼저 ACK를 보내지 않는다.

`oasis_guest_core.py`의 `_service_dsp`는 ARM 쪽에서 미래 완료를 폴링하고, 완료 시 전달한다. `close`는 worker의 session 종료를 기다리고 폐기된 작업의 출력을 재게시하지 않는 구조다. 별도 DMA probe에서는 worker가 `Event`로 대기하는 동안 ARM 소유자에서만 콜백을 수행한다. 따라서 명령 중첩, 취소, 재시작, 카메라 선점 및 이벤트 순서가 병렬화의 필수 회귀 조건이다.

성능 후보는 제출·완료 때의 64KiB ring 전체 복사·비교, 입력 hash 재계산과 동등성 확인, 출력 영역 원본 읽기 및 최대 768,000바이트 출력 복사다. 이 작업은 소유권과 stale 응답 검증의 일부이므로 프로파일 없이 삭제하거나 축소하면 안 된다. `oasis_stock_core.py`는 C64x 엔진을 `ctypes.CDLL`로 연결하므로 native 호출 중 다른 Python 스레드 실행 가능성은 있으나, Python 콜백·메모리 접근과 실제 GIL 보유 시간 및 CPU 중첩률은 이 정적 증거만으로 알 수 없다. `host_dsp_ns`는 DSP worker 경과시간이며 ARM과 겹치는 시간을 빼지 않은 전체 호스트 CPU 비중이 아니다.

다음 단독 실험에서는 같은 CE DLL·입력·가상 장치로 동기/비동기 각각 3회 이상 실시하고, DSP worker wall/thread CPU, ARM thread CPU 및 중첩 구간, 제출 전과 완료 후 복사·hash 시간, 프로파일 오버헤드를 별도로 계측한다. DSP 출력·ring, IRQ/ACK 및 반환 순서, 후방 선점과 복귀 첫 픽셀을 동시에 검증한다. 메모리 압박 또는 오류가 발생하면 중단하고 결과를 분리한다. 전체 시스템 또는 물리 DSP 처리량은 이 문서에서 주장하지 않는다.
