# OASIS Terra–Sol 통합 후보 · 실기 HOLD

기준 `experiment/native-navy` `058797a` 위의 Terra `fdd5910`과 Sol `38f904d`를 별도 `integration/oasis-terra-sol` worktree에서 결합했다. 이후 Sol `b63ff28`의 PC WinUSB bulk 파이프 유형 검사를 독립 검토하고 cherry-pick했다. 실행 중인 통합 홈의 원래 개발 worktree와 이미지는 변경하지 않았다.

Sol의 변경은 PC 진단, 복구 관찰 모형, DSP 통계 설명과 선택형 `OASIS_GRACE19` 동시 종료 리스너 처리다. 실제 USB 콜백·121 원인·케이블 재연결, 장치 복구와 DMA 성공을 입증하지 않는다. Terra의 변경은 PC 계측·원본 기록과 시험기의 동시 게스트 후보 감지다. 43/100, 실기 설치 HOLD 및 RC6 보류를 유지한다.

## PC 회귀

- 관련 12개 모듈 76개 시험 통과. ARM 격리 링크의 기존 2/4-byte `wchar_t` 경고가 발생했다.
- 전체 `python -B -m unittest discover -s tests -p 'test_*.py'`: **557개 실행, 통과, 69개 skip**. Skip된 환경·실기 시험을 통과한 것으로 세지 않는다. 원본 로그 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-final-20261217.log`.
- `b63ff28` 적용 후 관련 57개 시험 통과. 변경된 현재 소스로 PC zipapp을 재생성하고 전체 회귀를 실행해 **559개 실행, 실패 0, 69개 skip**. 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-b63-20261217.log`. 이는 PC 모의 파이프 결과이며 실폰에서 오류 121 해결을 입증하지 않는다.
- Sol `bb3561f`, `6bbac09`, `0ba32fa`의 PC WinUSB 실패 단계 기록과 미전송 요청에 대한 응답 대기 취소를 독립 검토해 통합했다. 관련 USB/TLS 회귀 73개 중 1개 skip, 전체 자동 회귀는 **564개 실행, 실패 0, 69개 skip**. 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-0ba-20261217.log`. 세 변경은 실제 121 원인이나 재연결 성공을 입증하지 않는다.
- Sol `e0423f3`의 Bluetooth 관측 무효화 시 대기 명령 취소와 `34ff77f`의 PC 복구 재고 출력 완전한 레코드 검사도 독립 검토·통합했다. .061 APP 벤치 사본과 ARM 컴파일러·ROM export 자료를 통합 worktree에서 지정해 Bluetooth·홈·복구 관련 **75개 시험 통과**. 이후 같은 준비 환경의 전체 자동 회귀는 **568개 실행, 실패 0, 17개 skip**이었다. 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-bt-20261217.log`. ARM 시험은 실제 Bluetooth 전달, 오디오·HFP 동시 동작이나 독립 복구 진입 증거가 아니다.
- Terra의 선택형 보정 드라이버 추적과 순정 ARM 명령 대조를 추가한 뒤 같은 준비 환경 전체 **569개 실행, 실패 0, 17개 skip**이었다. 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-touch-driver-20261217.log`. 단독 정상 guest의 합성 입력 관측은 [보정 연구](terra-pc-fast-viewer.md#보정-중-순정-드라이버-입력-관측)에 있으며 이전 정체의 원인을 확인한 것은 아니다.
- Sol `c3b9065`의 PC 수신기 후방 선점 시 로컬 마이크·재생 장치의 해제 순서를 독립 검토하고 반영했다. 현재 소스에서 PC zipapp을 재생성한 전체 회귀는 **571개 실행, 실패 0, 17개 skip**이었다. 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-c3-20261217.log`. 이는 PC 모의 USB 오류 및 자원 반환 대조이며 실제 차량 후방카메라나 A2DP/HFP의 안전성 증거가 아니다.
- Sol `aaf4201`의 PC 사용자 종료 시 화면·오디오 반환 순서도 검토·반영했다. 관련 PC 85개 중 실패 0, 2개 skip, 현재 소스 zipapp과 ARM 벤치 입력을 갖춘 전체 회귀는 **572개 실행, 실패 0, 17개 skip**이었다. 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-aaf-20261217.log`. 실제 USB 오류 121의 원인과 장치에서의 종료·재접속은 미확인이다.
- Terra는 USB 없는 별도 probe에만 합성 보정 입력 유실 및 조건부 1회 재입력 장애 대조를 추가했다. 유실 후 자연 발생 정체와 동일 픽셀 화면을 만들었지만 1회 재입력은 완료되지 않았다. 일반 viewer 정책은 그대로이며 자연 실패의 원인으로 단정하지 않는다. 현재 준비 환경의 전체 회귀 **575개 실행, 실패 0, 17개 skip**. 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-cal-fault-20261217.log`, [시험과 한계](terra-pc-fast-viewer.md#합성-접촉-유실과-제한적-재입력-대조).
- Sol `52a00e6`의 PC 폰 주도 종료 시 응답 전 자원 반환을 독립 검토해 통합했다. 최신 PC zipapp과 .061 ARM 벤치 입력을 갖춘 전체 회귀 **579개 실행, 실패 0, 17개 skip**. 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-52a-20261217.log`. 실제 폰 응답 지연 및 재접속은 미확인이다.
- Terra의 선택형 native timer PC 표본 연구 DLL과 ROM 블록 검사, .061 ARM 벤치 입력을 갖춘 전체 PC 자동 회귀는 **586개 실행, 실패 0, 15개 skip**. 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-timer-pc-20261217.log`. 이는 연구 DLL을 지정한 회귀이며 그 DLL을 일반 실행에 채택하거나 실기 정확성을 입증하지 않는다. [표본 조건과 한계](terra-pc-fast-viewer.md#합성-재입력-후-타이머-읽기-위치-표본).
- LR·CPSR을 기록한 v2 sampler와 .061 ARM 벤치 입력을 지정한 전체 회귀도 **586개 실행, 실패 0, 15개 skip**이었다. 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-timer-lr-20261217.log`. 실행 중 추가한 저장 표본 검증까지 포함한 관련 9개 시험을 별도 통과했다. [관측과 한계](terra-pc-fast-viewer.md#타이머-재호출의-lr-및-irq-마스크).
- Sol `57e2b9a`의 선택형 WinCE 사용자 종료 자원 반환 순서와 `5fba212`의 종료 중 보류 PCM credit 대조를 검토해 반영했다. 현재 소스 및 v2 연구 DLL과 ARM 벤치 입력을 사용한 PC 자동 회귀는 **588개 실행, 실패 0, 15개 skip**이다. 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-5fb-20261217.log`. ARM 대역의 종료 중 PCM 폐기는 기존 동작과 동치이나 실제 전화기·CE USB 오류 121 및 동일 케이블 재접속의 검증은 아니다.
- Sol `7ebf06e`·`410842c`의 WinCE 리스너 취소 시 파이프 개방 및 초기 전송 결과 대조, `24d0d37`의 PC 가상 분리 실패 시 읽기 정리, `aa74b5c`의 이전 실패 이벤트 소유권 부정 시험을 검토해 반영했다. Terra의 격리 보정 stack sampler와 함께 PC 전체 회귀 **596개 실행, 실패 0, 15개 skip**, 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-aa74-20261217.log`. Sol의 이벤트 대조는 모형 명명 이벤트의 수명 규칙을 사용하며 실제 CE 드라이버·폰에서 발생하는 경합이나 USB 오류 121의 해결 증거는 아니다. 진행 중 읽기의 실제 취소 및 종료 보장은 계속 조사한다.
- Sol `14e5cae`의 PC 가상 USB 연결 실패 시 열린 링크 정리 및 다음 열거 경로를 반영하고 PC USB 관련 시험 **55개 통과**를 확인했다. 처음 호출한 관련 시험 명령에는 존재하지 않는 모듈 이름 2개가 포함돼 로더 오류가 났고, 실제 모듈명 `test_gd13my_projection`, `test_usb_winusb_pipe_timeout`으로 정정하여 실행했다. 이후 Sol `df37566`의 읽기 정리 중 예외에 대한 보유권 변경은 실패한 인계 후 `next_poll`이 무한대로 남는 경로를 Sol과 함께 검증 중이므로 아직 통합하지 않았다. 이는 물리 재접속에 관한 증거가 아니다.
- Sol `df37566`과 후속 수정 `e91652f`를 함께 통합했다. Terra가 발견한 실패한 인계의 무한 polling 지연을 Sol은 호출자가 `next_poll`을 직접 고치지 않는 시험으로 재현하고, 정리 완료 후 재열거와 새 버전 응답 없는 인계 거부를 대조했다. 전체 PC 회귀 **602개 실행, 실패 0, 15개 skip**, 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-e916-20261217.log`. 이전 항목의 통합 보류는 이 후속 수정에 한해 해제됐다. 실제 USB 121 및 물리 재접속은 여전히 미검증이다.
- Sol `18d9f42`의 이미 AOA 모드인 장치의 인터페이스 준비 재시도와 `45d6405`의 수신기 연결 중 사용자 취소를 독립 검토해 반영했다. 변경된 소스와 기존 pinned descriptor로 PC zipapp을 다시 생성한 뒤 전체 PC 회귀 **613개 실행, 실패 0, 15개 skip**, 원본 `D:/GD13MY-Dev-Interim/Workspace/terra-perf/integration-full-unittest-45d-20261217.log`. 가짜 USB를 사용했으며 실제 USB I/O 취소와 같은 케이블 재접속 성공은 확인되지 않았다.
- 최초 빈 worktree 실행은 556개 중 15 failure, 30 error, 71 skip이었다. 생성된 `aasdk.pb`, PC zipapp, pin 검사하는 `wincedecompr.py`가 없어 재현 실패가 대부분이었다. 이 파일들은 본래 개발 worktree의 descriptor와 decoder를 복사하고 현재 소스에서 zipapp을 생성하여 통합 worktree에만 마련했으며 Git에 추가하지 않았다. 중간에 표준 `zipapp -m`의 종료 코드 전파 차이로 1개 실패했고, 프로젝트 빌드와 동일한 `raise SystemExit(main())` 진입점을 생성한 후 재검증했다. 초기와 중간 로그는 각각 `integration-full-unittest-20261217.log`, `integration-full-unittest-prepared-20261217.log`에 남았다.
- 별도로 `test_av9_binding`은 기준 `058797a`에서도 40MiB 합성 FAT가 최신의 정식 256MiB DiskA 검사를 통과하지 못해 실패했다. 결속 시험의 합성 픽스처에서만 metadata 검사 호출을 격리하고, 동일 40MiB가 실제 metadata 검사에서 거부되는 부정 시험을 추가했다. 운영 검사 코드는 바꾸지 않았다. 이 모의 픽스처는 실제 정식 DiskA 검사 통과 증거가 아니다.

```powershell
$env:PYTHONPATH='src;tools;tests'
& 'C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe' -B -m unittest discover -s tests -p 'test_*.py'
```

다음 작업: Sol은 USB 오류 121 및 동일 케이블 재연결의 장치 경로와 PC 읽기 종료 보장을 계속 조사한다. Terra는 합성 입력 장애에서 관측한 `0x8401ff40` 호출 경로의 반복 조건 및 자연 발생 정체와의 관계를 분리한다. 자연 발생 보정 정체의 원인은 미확정이다. WinCE·성능 시험 전 Sol과 자원 배분을 조율하고 기존 뷰어를 복원한다. 장치 조작 없이 증명할 수 없는 복구 진입·영속성, 후방 안전과 물리 DMA는 미완료다.
