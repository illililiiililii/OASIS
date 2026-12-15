# RC5 통합 홈의 AV 미확인 경로

Terra 962483e의 paint_av 관찰을 RC5 실행 파일 양단까지 확장했다. 실제 단말 또는 현재 뷰어의 원인을 확정하지 않았다. 소스를 임의로 라디오로 바꾸거나 이전 음원을 유지하면 잘못된 장치에 명령을 보낼 수 있어 런타임은 바꾸지 않았다.

## 경로

[AV 발신](../../../src/ce/gd13my_home_av.c)과 [홈 수신](../../../src/ce/gd13my_home.c)은 서로 다른 프로세스다. WinCE 가상 주소이며 오프라인 ARM 시험에서는 같은 주소로 로드했다.

- Workspace/rc5/archive의 GDdmedia.exe SHA-256 965bab6a208f0d9fab95b851d6ff4deb9686c60399e02c8df01d2abd0911533e. 0x25f4c → 0xaf000 → 0xaf31c에서 공유 상태와 창을 확인한다. 0xaf694의 R0가 lSystemGetCurDevID 결과다. 라디오 ID 1·0x71·0x81·0x82이면 0xaf720에서 대역과 주파수를 검사한다. AM 500–1800, FM 8750–10800 밖이면 sample은 0이다. DMB 0xb8–0xbb, USB 0xa1–0xa2, iPod 0xa5, AUX 0xc0–0xc3, Bluetooth 0xad는 별도 controls 상위 비트로 전달한다. 그 외 장치 ID는 화면용 음원이 0이다.
- 0xaf774의 Z 비트가 창 일치 여부다. 0xafd18의 R2/R3가 PostMessageW(0x8051) 인자이고 0xafd1c의 R0가 성공 여부다. 이전 발행과 값·창·제목이 모두 같으면 발행을 생략할 수 있다.
- GDdNavi.exe SHA-256 7720bd3b575142e5c6b1be95cf918e903af6ac4d5e4cf1007f57b09a7b0a5485. 0xc67fa0–0xc68018에서 기존 공유 매핑과 리스너를 확인하고 요청(0x8052)을 보낸다. 초기 연결 실패 시 활성 홈에서 메시지 처리 중 500ms 간격으로 다시 시도한다. 0xc688b8 수신 후 창 비교를 통과하면 0xc68924의 R5가 주파수 재검증 결과이고 R8은 원래 controls다. 대역 0에 source가 1–5 밖이면 해당 문구가 표시된다. I30_HOME radio snapshot received 로그는 nonzero sample의 변경 때만 나오므로 로그 부재만으로 연결 실패를 판정하지 않는다.

## 재현 및 판정

Repo에서 . ../Ops/Enter-GD13MY.ps1 실행 후 & $env:GD13MY_PYTHON -B -W ignore tests/verify_home14.py 실행. [검사](../../../tests/verify_home14.py)는 고정 아카이브 두 해시를 확인하고 각 PE의 ARM 15개 지점에서 연속 두 명령을 대조했다. 두 번째 명령 1비트가 다른 15개 대조는 모두 제외했다. Unicorn에서 RC5 기계어에 모의 OS·장치 반환값을 넣었다.

- 장치 0은 창 일치와 발행 성공에도 대역·음원 0을 전송했다. FM 주파수 0은 검증에 실패했다. 유효한 9450에서 PostMessage 실패를 주입한 뒤 동일 샘플을 다시 주자 재전송했다. Bluetooth 0xad는 음원 5를 발행했다. 다른 소유자와 소유자 소실을 구분했다.
- 첫 매핑 실패 뒤 매핑·리스너·요청 성공을 관찰했다. 별도의 수신기에서 (0,0), 잘못된 FM, 정상 FM, Bluetooth 입력에 대해 (대역,음원) 각각 (0,0), (0,0), (129,0), (0,5)를 확인했다. 이 시험은 식별·분기 검증까지이고 화면 페인트 또는 실제 방송 수신을 시험하지 않는다.

[PC 계측기](../../../tools/home14_observe.py)를 기존 격리 뷰어의 Python 실행 파일과 view_gd13my.WindowedRun을 import하는 어댑터 경로 사이에 넣을 수 있다. 실행 중인 게스트에는 부착하지 않는다. 새 출력 이름에서 .home14.jsonl을 생성하고 2048행에서 중단한다. 매핑·장치·대역·유효성·창·송수신과 시각만 기록한다. 제목·주파수·창 주소는 남기지 않는다. 반복되는 일부 관찰은 생략한다. 분기 주소와 두 명령 비교는 파일 인증이 아니다. 이 래퍼 자체의 전체 WinCE 부팅은 미확인이다.

다음 대조는 같은 격리 이미지에서 최초 홈과 FM 선택 후 홈의 device → valid → publish → queued → received → accepted와 실제 홈 LCD를 비교한다. 매핑이 생겼는데 device가 없으면 발신 루프·라이브러리 조회를 분리 점검한다. 0 값의 정상 전달과 메시지 미도착은 구별한다. FAT 지연, 실제 전원 상태, 오디오 출력과의 인과관계는 미확인이다.

## RC5 OEM 설치본 가상 부팅 대조

[31행 관찰 기록](home14-trace.jsonl). Workspace/accel7/dispatch-view.ps1의 로컬 복사본 Workspace/accel10/av13/view14.ps1에서 Python 어댑터 앞에 tools/home14_observe.py를 넣었다. -Version 27 -OemInstalled는 이 스크립트에서 Workspace/rc5/candidate.img와 RC5 순정 설치 기록을 확인한다. 새 OEM 설치 시험은 아니다. 단일 WinCE 뷰어 20261215-090233에서 순정 경고 확인 후 지도의 집 아이콘을 눌렀다.

- 첫 홈에서 owner 참, device_id 0xffffffff, matched 참, publish(0,0), queued 참, received와 accepted(0,0). LCD에 AV 상태 미확인. 발신과 수신 양쪽에서 빈 상태가 일치했다. 장치 ID가 왜 초기 미확정인지는 미해결이다.
- 전체 메뉴 → 뷰어의 가상 라디오 → 순정 FM1 → CLOCK(F9) → 지도에서 홈. device_id 129, band 129, valid 참, matched 참, publish(129,0), queued 참, received와 accepted(129,0). 최종 LCD에 FM1 94.5 MHz와 지도, 홈 메뉴 표시. 전환 경로에 지도 홈 터치가 포함되므로 CLOCK 단독 복귀 성공으로 집계하지 않는다. 실제 방송·음향 미검증.
