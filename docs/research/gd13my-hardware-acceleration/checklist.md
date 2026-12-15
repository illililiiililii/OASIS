# 전수 연구 요구사항 대조표

## 2026-12-15 · OASIS 18 · 통합 홈 Bluetooth 부분 완료

[ARM 재현과 제한](bluetooth18.md) · a93833b. 순정 UI와 홈의 네 조작을 전송 함수 직전까지 대조했다. 곡명·가수는 합성 입력으로 확인했다. 73건 통과. 다음 검증은 BT HMI 유휴 주기와 실제 기기 메타데이터·통화 경합·가청 출력이다. PC 사본 전용, RC5 보존, 실기 HOLD.

## 2026-12-15 · OASIS 17 · 실기 HOLD, RC6 보류

[OASIS 실험과 재현](oasis17.md) · [영상 A/B](pipeline17.json) · [실폰 30분](phone17.json) · [RC5 홈 대조](home17.jsonl).

- 완료 범위 — 4d05867 순정 ARM 적재 50구간 및 실제 WinCE 요청 시 전 구간 일치 3회. 로컬 ARM 에뮬레이터에 DSP 실행 백엔드가 없어 생존 응답 0. 합성 성공 배제 유지. 실기 의존 — 코덱 Level 3.1, 버퍼 반환과 DMA·LCD 동기화.
- 부분 완료 — c72a0a6 정수 FFmpeg word17 DD. 동일 36 AU 게스트 ACK 평균 5.9% 단축. 0a77f23, 9fb1f2e 삼성폰 1802초, 후진 3회, 재승인 뒤 STOP 2회 복귀. 실폰 아이콘 5회 중 2회 이중 입력, 3회 16.27~32.54초. 다음 계측은 Terra 4b28ee6의 접점·메시지·리셋 구분. 시간 기반 중복 제거 금지.
- 미완료 — 동일 케이블 재시작 시 버전 응답 후 ClientHello 만료 2회. 별도 PC 초기화로 원상 복구했다. 실제 A2DP/HFP 동시 출력, 저장장치 형상, 독립 복구 진입, 후방 지연 위험은 계속 열려 있다.
- e043d82 홈 미디어 바, 빈 소스 정상 처리, FM 선국, FM·DMB 음소거 가상 왕복, 64개 회귀 통과. OASIS_MEDIA_LAB 전용 명령이다. 실제 안내·통화 음성 보존 및 DMB 채널 목록 수명은 미검증. 실험 볼륨과 RC5를 혼용하지 않는다. RC5 원본 뷰어를 통합 홈으로 복원했다. D 여유 58.09GiB, 삭제 없음.

## 2026-12-15 · OASIS 16 · Astra 270bcf8 · 실기 HOLD 및 RC6 보류

[OASIS 상세 결과와 재현](oasis16.md) · [Level 3.1](level16.md) · [USB](usb16.md) · [정수 FFmpeg](ff16.md). 기존 경로 및 원본 보존. 아래 15차 기록을 보완한다.

- 완료한 PC 검증. Terra 8638a65까지 대조. 부팅 시 생존 응답 미관측과 할당 분기, 합성 풀 6조건 30개 게시 확인. guard16에서 확인되지 않은 VID 반환을 일반 경로에서 차단하고 소프트웨어 전환. ARM 72/72 연속 대조. 5400장 정답 대조는 호스트 복호에 한정.
- 부분 완료. 312b3e8 실폰 시험 3회에서 후방 두 표본, 복귀 뒤 두 변화 확인. 지연 STOP 두 건 복귀. 5a759a2 이후 시험 옵션에만 복귀권 만료 적용. 15건 ARM 시험 통과. 후속 검증은 별도 새 사본에서 9cb80988… DLL 해시와 이미지 목록을 다시 고정하고 반복 후진·만료 경계·명시적 종료를 실폰 대조한다. 기존 stage_phone16.py는 최초 시험본에 고정돼 있다.
- 미해결. 후방 첫 두 표본 및 AA 복귀 속도, DMB 교착, 자동 재열거, 순정 독립 복구 및 불리한 초기 설치 배치. 측정된 아이콘 변화 27.59초. ACK 앞당김·NEON 강제·시험 기능 기본화 없음.
- 실기 의존. C64x+ 동작과 L3.1 수용, 셔틀·DMA·표시 반납 및 차량 LCD, 실제 카메라 전환, A2DP/HFP·저장장치 형상·복구 진입. 완료 근거 없이는 DSP 직접 표시·실기 설치 보류.
- 작업 중 D 여유 58.65GiB, C 약 7.50GiB. 추가 정리·프로그램 삭제·개인 자료 이동 없음. 불량 USB 미사용. Terra에 독립 결과 공유.

## 2026-12-15 · Astra 15 · 10bb4b3 · 실기 HOLD, RC6 보류

- 완료 범위는 [TI 패키지·ABI 및 저장 기록](ti15.md), [ARM 77개 대조·WinCE 명령 추적](dsp15.md), [소프트웨어 폴백](fallback15.md), [AVC 조건·실폰 후진 3회](sps15.md)에 명시했다. SDK와 인증 자료는 저장소에 없다. TI 예제 RAM 충돌 47MiB+4KiB와 실폰 L3.1이 확인됐다.
- 실기 의존. 두 가상 AA 실행 모두 VID_INIT의 첫 CAP 전송 실패, 둘째의 dsp_bridge +0x256304 공유 포인터 부재를 직접 관측했다. VID 디코드 0건. FF10 전환 후 가상폰 39/39 및 45/45 ACK가 DSP, 실제 DMA·캐시, 30FPS 또는 DSS 직접 연동의 증거가 되지 않는다. 직접 출력은 현재 차단한다.
- P0 실패. 실폰 FF10 시험 첫 후방 LCD 호스트 8.637/5.169/6.827초. 첫 해제만 DD 이후 LCD 변화, 둘째 재복호 후 DD 미관측, 셋째 USB read cancelled. 시험 ADB 초기화가 필요했다. raw 경로 Images/Scratch/rc5-phone-rc5-phone-20261215-110827. 실폰 터치 복귀, 실제 A2DP/HFP, 자동 재연결, 순정 복구 및 저장장치 안전은 미확인이다.
- 부분. I30_RETURN15_TRIAL은 ARM 대조 및 격리 DLL 빌드만 완료했다. 다음에는 기존 창에서 실폰 표시를 시작하기 전 STOP/START/FOCUS 순서, 승인 상태와 세션 전환을 숫자로만 계측한다. 정상 종료·재설정과 늦은 STOP을 구별하기 전 적용 금지. 기존 P0 보류 조건 및 단일 게스트 유지.

## 2026-12-15 · Astra 14 · 609b07f 이후 · 실기 HOLD, RC6 보류

- P0 실패 [후방카메라](cam14.md). 가상폰 처리 중 두 차례 후진과 새 AA LCD 복귀, 별도 복귀 터치 대조 완료. DD 선행 재확인, Sleep(1), 세션 우선순위 하향은 채택하지 않았다. 단일 DiskA 4KiB 읽기 1바이트 부족 시 3회 모두 후방 영상 없음. 483c07b의 driver14b에서 moviDisk 0x15134 반복 58619회. 다음에는 정상 읽기에서 0x13bd0 전후와 0x15400 외부 잠금 진입부터 대조하고, 게스트 IRQ 재발행과 실제 드라이버 분기를 분리한다. TC 합성 금지. 실폰·DMB·미디어·실기에서 동일 원인이 확인되지 않았다.
- P0 부분 [복구](recovery14.md). ARM 분기 19건. 저장소 하위 실패와 상위 성공의 불일치가 남았다. 독립 복구·보호·반복 설치 배치는 미해결이다. 신규 설치·물리 USB 시험 없음.
- P1 [Terra 962483e 재검산](terra14.md) 및 [RC5 홈](home14.md). 15개 가상폰 기록과 실패 대조 확인. 정수 FF10은 격리 전용, 실제 DSP·NEON·Bluetooth 음향·동일 케이블 재연결·실폰 장기 안정성 미확정. 새 실폰 시험 없음. RC5 OEM 뷰어에서 첫 장치 0xffffffff와 FM 선택 뒤 0x81 전달을 확인했다. 다음 게스트 실행 전 뷰어 정상 종료 필요. 실험 원본은 Workspace/accel10/av13, RC5와 순정 원본 보존.

## 2026-12-15 · Astra 13 · 8058727 이후 · 실기 HOLD

- P0 부분 완료 [후방 계측](clock13.md)과 [카메라 ARM](cam13.md). 실폰 FF10 첫 LCD 8.340/10.490초, USB 가상 시계 16에서 8.088/5.919초. 후진 4회 모두 FF10 종료 전 표시. 디코딩 전 USB 대기에서도 9.477초. CAM 초기화 구간에 카드 읽기 증가가 0인 지연도 있다. 이전 14–15초 로그만으로 대기 원인을 하나로 정할 수 없다. 실기 응답, 반복 터치, DMB·미디어 교착, 오류 동시 발생은 미해결이다. 순정 지연·경고와 화면 소유권 검사를 유지한다.
- P0 [설치 배치](keep10.md). 기존 적용·보존 복원·재설치의 전체 체인 재검사와 9개 기록 오류 거부 완료. RB는 보존되나 다른 파일은 최대 21단절. 4fa9878 사전 검사에서 경쟁 1클러스터 조건은 두 이력 모두 거부. Terra cc18906 반영, c8d83ab에서 일시 파일 추가·삭제 감시 및 가상 FAT 경계 교정. 임의 배치에서 연속성, 전원 차단과 재복구, 실기 쓰기 차단은 미확인이다.
- P0 [독립 복구](recovery13.md). 보호 비트만으로 크기 변경 export의 MBR 쓰기 전달을 차단할 수 없다. 순정 경로의 실제 호출 여부와 APP 없이 검증기를 먼저 실행할 승인된 진입 경로는 미확인이다. 실제 장치, 불량 USB, RC6 사용 금지.
- P1 [가상폰 3경로](clock13.md) 완료. 6dd86d9, Workspace/accel10/av13/vp2·3·4. 동일 36개 입력에서 정수 I420 디코딩 198.31 대 286.36 게스트 ms. 손상 NAL 중단은 ARM 시험. 실폰·가상폰의 장시간 내구성과 실제 A2DP/HFP는 미확인. [DSP](dsp13.md) UYVY 수용과 새 화면 보장은 별개다. 실 DSP 및 NEON 기본 사용 금지.
- P1 [재연결](bt13.md). 247c431 등록 실패 인계 중단은 ARM 시험만 통과했다. 이번 WinCE와 실폰 시험 DLL에는 해당 변경이 없다. 기존 AOA 상태에서 재시도 실패로 PC USB 모드 초기화에 의존했다. 다음에는 동일 PE로 버전 응답부터 재진입 및 실제 음향을 분리 검증한다. 개인 시험 인증 자료는 저장소와 후보에 포함하지 않는다.

## 2026-12-14 · Astra 12 · 실기 HOLD

- P0 [배치와 복원](keep10.md) PC 전용. 최초 순정 RB 보존 설치 123 → 보존 복원 119 → 재설치 123. 전부 순정 메뉴 승인·적용·가상 USB 없는 콜드 부팅과 두 FAT·해시 확인. 4개 모듈을 지정 삭제해야 한다. 삭제 누락 대조는 4개 잔존, 기존 전체 복원 대조는 RB 10단절. 손상된 RB 또는 공간 부족 시 사용 금지. 실기·RC6·불량 매체 금지.
- P0 [후방](keep10.md) 보존본 DMB 선국 중 FRAME 008/010. [실폰](runtime10.md) single 16단절 대비 보존본 0단절에서 후진 첫 표본까지 호스트 기준 약 35–38초 → 14–15초. 각 2회. 양쪽 모두 AA 복귀 뒤 재디코딩과 LCD 변화. 실기 지연·구조적 해결 미입증. 단축 읽기 장애와 [독립 복구](recovery10.md) 보호 실패 시 쓰기 위험 유지.
- P1 개인 시험 경로 Workspace/accel11-usb/{single,contiguous}. 공개 금지. 단일 콜백으로도 기존 AOA에서 TLS 기한 초과. PC USB 모드 초기화 뒤 실폰 투영 가능. 순정 BT 출력 및 자동 재연결 미해결. [DSP](dsp11.md)와 NEON 강제 사용 금지. 다음 비교는 동일한 리소스 내용 및 같은 호스트 부하에서 UART와 LCD 시간축을 별도 계측한다.

## 2026-12-14 · Astra 11 · 실기 HOLD

- P0 설치 부분 완료. [keep10](keep10.md) 122개 변형으로 기존 순정 RB를 연속 보존. USB 없는 메뉴 LCD 재확인. 기존 RC5 불합격 유지. [av11_bind](../../../tools/av11_bind.py)는 PC의 가상 입력에만 적용. 공식 전체 복원과 118개 실험 복원을 구분한다.
- P0 후방 미해결. 지연 조건 FRAME 005/006 확인, 단축 읽기 뒤 72.477초간 후방 LCD 0. [순정 MMC ARM 대조](mmc10.md)에서 대기 또는 거짓 성공이 가능해 강제 완료 금지. [독립 복구](recovery10.md)는 보호 실패 후 쓰기 가능성, 실제 진입과 반복 시 파티션 안전성 미확인.
- P1 [정수 FFmpeg](runtime10.md) 개인 실폰 30분 이상, 게스트 DD 698/698, 실제 FPS 우열 미판정. 연결 중 버즈 소리 없음, 분리 재생 정상. 재생 서비스 미광고 시 폰 상세 72. 같은 케이블 TLS 기한 두 차례 초과. 단일 콜백 실험은 ARM에서 중복 요청 2→1, 실폰 확인 전 미통합. 새 빌드 경로 Workspace/accel11-usb, 이전 사본 보존.
- P1 [DSP](dsp11.md) 640조건에서 DMB 형식 6의 명령 쌍만 확인. 실제 DSP 완료와 DSS 직접 출력 미검증. Terra 9ef761a의 docs/research/{fat-storage-validation/RECHECK_43.md,neon-kernel-validation/README.md,aa-pipeline-profiling/HANDOFF.md} 대조. 독립 FAT 59조건과 구간 창 9 확인. VFP 소유자 전환 대조에서 D16–31 보존 근거 없음. NEON 강제 금지. 동일 12 AU 3회씩 h264bsd DD 1.40/1.22/1.51, 정수 UYVY 1.16/1.20/3.25, 정수 I420 1.36/1.40/3.75 ARM ACK/s. 부하가 달라 속도 우열 미판정. RC6·불량 USB·실기 쓰기 금지.

## 2026-12-14 · Astra 10 · 43a0f44 후속 · 실기 HOLD

- P0 배치 부분 완료. [보존 실험](keep10.md)에서 119개 순정 시작 → 순정 설치기 122개 적용 → 합계 123개 정확, 순정 RB 유지, 단절 0. 변형된 RC5 테마를 일부 포기한 사전 조건부 실험이다. 기존 RC5 불합격과 순정 전체 복원 시 재단편화 위험은 유지한다.
- P0 후방 부분 완료. 보존 실험 DiskA에 종전 DiskA3 설정을 조합한 USB 없는 새 CE에서 순정 경고, DMB→후진 LCD 서로 다른 FRAME 208/223/236, 후진 해제 후 DMB를 육안과 PNG 판독으로 확인했다. 자동 초기 두 장 기록 누락으로 첫 지연 판정 보류. tools/av10_io.py 단위 대조 4조건 통과. 실기 표시·교착 미해결.
- P0 [보호·독립 재시도](recovery10.md) 부분 완료. 합성 보호 실패 뒤 하위 쓰기 요청 도달, APP 누락 시 강제 입력 지속 보장 없음. 실제 저장소, 강제 입력, 독립 사전검사와 재파티션은 미해결.
- P1 [FFmpeg 및 BT 우선](runtime10.md) ARM 12조건 완료. 실제 AA 연결 성능·복귀·장시간·동일 케이블과 A2DP/HFP 실음 검증 별도. 기존 ACK 및 TLS 유지. NEON, 배포 및 RC6 보류.
- P1 [DSP](dsp10.md) ARM 부분 완료. 잔류 슬롯, 대기 인자, 오래된 성공 응답 재현. 실제 DSP 결과·해상도·DSS 공유 미검증. Terra 담당 커널·캐시·독립 FAT 결과는 별도 대조.

## 2026-12-14 · Astra 9 · fe25087 + Terra 9a2fe59 검토 · 실기 HOLD

|요구|상태|확인 범위 및 남은 조건|
|---|---|---|
|FAT 정확도·대상 동일성|PC 완료, 실기 미확인|[바인딩](binding9.md). 두 모드 각각 정상 1·거부 5 및 48개 링크 조합. 불변 스냅샷 소비까지 보호. 독립 CE 재개방은 미보호|
|설치 배치|재현 완료, 예방 미해결 P0|[OEM 순서·재설치](fat9.md), [캐시 분석](cost9.md). 최초 16→순정 복원 25→재설치 13단절. OEM 호환 연속 할당 보장 없음|
|후방|단일 파일 대조 완료, P0|[LCD 판독](lcd9.md) 184.641→2.618초. [공통 예외](ddi9.md). 자동선국·미디어 전환, 읽기 오류 시 실제 LCD, 실기 시간 미검증|
|FFmpeg|부분 완료|[CE 시험](runtime9.md) NEON DLL 로드 및 심볼 확인 뒤 기능 미지원. D16–31 보존 불명. 스칼라 2회·4장 CRC 일치. 실제 AA, 오버레이, OOM, 배포 조건 미완료|
|DSP|부분 완료·실기 의존|[ARM 분석](dsp9.md) 2040개 중 특정 검사 통과 503개는 모두 폭 720. DSP 최대 폭 증명 아님. 할당 실패 정리, DMA, 새 프레임 및 DSS 출력 미확인|
|독립 복구|부분 완료 P0|[시작·보호 실패](recovery9.md) 보호 설정 실패 뒤 진행 가능. 기존 18건 유지. APP 외부 승인 경로, 실제 보호, 복구 축소 방지 미확인|
|BT·자동 인계|부분 완료·외부 의존|[세션](bt9.md) ARM 16, PE 실패 8·시작 16·설정, DLL 게이트 12, 회귀 13. 실폰 재열거·동시 음향 미확인|
|Terra|독립 재현용 도구 완료|[재시험](lcd9.md). ARM ACK 중앙값 2.16/2.68/4.17은 Terra의 h264bsd/FFmpeg UYVY/I420 대역 시험값. 실제 FPS 아님. 프로토콜 변경 없음|
|RC6|미제작|RC5 보존. 설치용·복구용 물리 USB 작업 없음. 독립 복구 및 후방 안전 미충족|

## 2026-12-14 · 7831397 / Astra 8 · 실기 HOLD

아래 원문 행별 기록에 대한 최신 판정이다. 같은 주제에서는 이 표를 먼저 본다.

|후속 요구|상태|근거 및 남은 조건|
|---|---|---|
|1. FFmpeg ARM AA 비교|PC 시험 완료, CE 배포 부분 완료|[최종 21+6세션 및 손상 6건](runtime8.md). I420 수신 측 패킹 우세. 전용 로더·newlib·ABI·저작권 고지·재링크와 실제 CE 검증 전 배포 제외|
|2. 후진 동기 호출|부분 완료 P0|[순정·RC5·배치 대조](av8.md). 지연 재현, FAT 읽기와 시간 중첩, 검사 추가. [FAT 경계 7개 대조](av8-extents.json). 현장 배치 보장과 자동선국 전환 미해결|
|3. DSP·전수 조사|부분 완료 및 실기 의존|[질의 루프, LibMMCodec, VID2](dsp8.md). 1,313개 목록은 전 함수 분석을 의미하지 않는다. 독립 H.264 경로 미확인. 실제 DSP·DMA·캐시·현재 프레임 출력 필요|
|4. BT·세션|부분 완료 및 외부 의존|[ARM 13건](bt8.md). 선택 경로와 서비스 광고 보존. 실폰 동일 케이블 재시작, A2DP/HFP 동시 음향, 자동 실행과 해제 후 LCD 미검증|
|5. Terra|완료한 범위 768c230|[ACK 대조](runtime8.md). 읽기 전용. 가상 시각 배제, 조기 ACK 없음|
|6. 독립 복구|부분 완료 P0|[Launch25 6조건](recovery8.md). 기존 검사 18건 보존. APP 외부 선행 실행 미확보, 응급 축소 및 검사 후 변경 차단 미해결|
|6. RC6|미제작|설치 후 배치 비보장, 카메라 P0와 독립 복구, CE 로딩 미확인. RC5 유지|
|7. 작업 관리|체크포인트|실제 USB·본체 미사용. 보호 영역 변경 없음. 제한 없는 설치 승인으로 해석하지 않는다.|

원문 SHA-256 6307ebfde49fb5712cd740eea2c4720f3f4e8de8d038578440e3d62334ecd48c · 기준 168a8bf. 번호는 원문 행이다. 완료는 오른쪽 증거의 시험 범위에 한정한다. 실기 및 외부 의존은 해당 관측에 필요한 조건이다. 설치 승인 점수와 무관하다.


## 1. 작업 환경

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|5|최신 커밋: `8150392`|완료|[근거](../../../AGENT_README.md)|
|6|브랜치: `experiment/native-navy`|완료|[근거](../../../AGENT_README.md)|
|7|기준 후보: `renew-28-rc5`|완료|[근거](../../../AGENT_README.md)|
|8|작업 경로: `D:/GD13MY-Dev-Interim/Repo`|완료|[근거](../../../AGENT_README.md)|
|9|대상 펌웨어: `GD13MY.KOR.SOP.00.061`|완료|[근거](../../../AGENT_README.md)|
|10|OS: Windows CE 6.0|완료|[근거](../../../AGENT_README.md)|
|11|SoC: TI OMAP3530 추정|실기 의존|[근거](../../../AGENT_README.md)|
|12|RAM: 256MiB|완료|[근거](../../../AGENT_README.md)|
|13|목표: Android Auto 800×480 30FPS|부분 완료|[근거](../../../AGENT_README.md)|
|15|기존 AGENT_README.md, DESIGN.md, HANDOFF.md, 하드웨어 가속 연구 자료 및 첨부한 Gemini 최종 기술 보고서를 확인하고 작업을 시작하라.|완료|[근거](../../../AGENT_README.md)|

## 2. 연구 목표 및 방향 변경

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|21|이번에는 DMB에 국한하지 않고 **2세대 순정 펌웨어 전체에서 사용 가능한 모든 하드웨어 가속 기능과 멀티미디어 코덱을 전수 조사하라.**|부분 완료|[근거](README.md)|
|23|4세대 및 G80 펌웨어 연구는 필요한 경우에만 참고하고, 실제 대상인 2세대 순정 펌웨어와 TI 공식 기술 자료를 중심으로 연구하라.|완료|[근거](README.md)|
|25|단순히 기존 DMB 호출을 재현하는 것보다 효율적이고 범용적인 디코더 인터페이스가 존재하는지 확인하는 것이 핵심이다.|부분 완료|[근거](README.md)|

## 3. Gemini 연구 자료 검증 및 공식 개발 자료 확보

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|29|첨부한 Gemini 최종 보고서는 외부 기술 자료 탐색의 출발점으로 활용하되, 검증된 사실로 무조건 받아들이지 마라.|완료|[근거](ti.md)|
|35|OMAP35xx Technical Reference Manual (`SPRUF98Y`).|완료|[근거](ti.md)|
|36|OMAP3530/3525 공식 데이터시트.|완료|[근거](ti.md)|
|37|OMAP35xx Silicon Errata (`SPRZ278`).|완료|[근거](ti.md)|
|38|OMAP35xx Peripherals Overview (`SPRUFN0`).|완료|[근거](ti.md)|
|39|TI/Adeneo Windows CE 6.0 BSP.|외부 의존|[근거](ti.md)|
|40|TI DVSDK_WINCE `1_00_00_05a`.|외부 의존|[근거](ti.md)|
|41|BSP-WINCE-OMAP35x `06_13_00b`.|외부 의존|[근거](ti.md)|
|42|WINCE_SDK `01_00_00`.|외부 의존|[근거](ti.md)|
|43|TI H.264 DSP 코덱 및 개발 문서.|부분 완료|[근거](ti-inventory.tsv)|
|44|DSP/BIOS Bridge 및 DSP/BIOS Link.|부분 완료|[근거](ti-inventory.tsv)|
|45|Codec Engine, XDM, XDAIS, VIDDEC2.|부분 완료|[근거](ti-inventory.tsv)|
|46|DirectShow, OpenMAX IL, DDGPE 및 DSS 관련 자료.|부분 완료|[근거](ti-inventory.tsv)|
|47|`felipec/gst-dsp` 등 참고 가능한 공개 구현.|완료|[근거](ti-inventory.tsv)|
|49|공식 배포처와 공개 미러를 확인하고 실제 확보한 자료는 버전, SHA-256, 라이선스 및 출처를 기록하라.|완료|[근거](ti-inventory.tsv)|
|51|Linux 전용 자료는 구조 참고용으로만 활용하고 WinCE 호환성을 별도로 판단하라.|완료|[근거](ti.md)|
|53|외부 자료 확보에 실패하더라도 순정 펌웨어 분석을 중단하지 마라.|완료|[근거](ti.md)|

## 4. 순정 펌웨어 전체 전수 조사

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|57|APP뿐 아니라 확보된 모든 순정 펌웨어 구성 요소를 조사하라.|부분 완료|[근거](inventory.md)|
|59|NK.bin 및 WinCE ROM.|부분 완료|[근거](inventory.md)|
|60|XIP 및 내장 시스템 모듈.|부분 완료|[근거](inventory.md)|
|61|전체 EXE·DLL·드라이버.|부분 완료|[근거](inventory.md)|
|62|DSP 실행 이미지 및 내장 바이너리.|부분 완료|[근거](inventory.md)|
|63|레지스트리 하이브.|부분 완료|[근거](inventory.md)|
|64|부팅 및 시스템 초기화 구성.|부분 완료|[근거](inventory.md)|
|65|저장장치별 순정 파일.|부분 완료|[근거](inventory.md)|
|66|시스템 진단 및 엔지니어링 모드.|부분 완료|[근거](inventory.md)|
|68|모든 바이너리의 Import, Export, 문자열, 호출 관계 및 내장 데이터 구조를 인덱싱하라.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|70|확장자나 파일명만으로 판단하지 말고 이름이 변경되었거나 다른 바이너리에 내장된 DSP 코드와 코덱도 탐색하라.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|74|H.264 / AVC.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|75|MPEG-2 / MPEG-4 / DivX.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|76|DSP/BIOS Bridge.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|77|DSP/BIOS Link.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|78|Codec Engine.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|79|XDM / XDAIS / VIDDEC.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|80|DirectShow.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|81|OpenMAX IL.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|82|DirectDraw / DDGPE.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|83|OpenGL ES / EGL / PowerVR SGX.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|84|IVA2.2 / DSS / DISPC.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|85|DMA / VRFB.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|86|하드웨어 색 변환 및 스케일링.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|87|물리 메모리 및 공유 버퍼 관리.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|89|각 모듈의 실제 존재 여부, 호출 프로그램, 지원 기능 및 AA 활용 가능성을 기록하라.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|

## 5. 순정 기능별 하드웨어 가속 분석

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|97| DMB  ·  H.264 DSP 디코더 및 영상 출력 |부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|98| CD  ·  오디오 코덱 및 DSP |부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|99| DVD  ·  MPEG-2 및 기타 영상 디코더 |부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|100| USB 미디어  ·  H.264·MPEG-4 등 범용 코덱 |부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|101| iPod  ·  미디어 처리 및 영상 출력 |부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|102| AUX  ·  외부 영상 입력 및 오버레이 |부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|103| 순정 지도  ·  GPU·DirectDraw·그래픽 가속 |부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|104| 후방카메라  ·  DMA·YUV·오버레이·화면 선점 |부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|105| 부팅 화면  ·  그래픽 및 영상 처리 |부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|106| 시스템 진단  ·  하드웨어 시험 및 디코더 인터페이스 |부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|108|해당 기능이 실제 대상 차량에서 지원되는지 먼저 확인하고, 지원되지 않는 기능은 그 근거를 기록하라.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|
|110|특히 DMB 외에 범용 H.264 디코더가 존재하거나 D1 이상의 해상도를 처리하는 멀티미디어 경로가 있는지 집중적으로 조사하라.|부분 완료|[근거](inventory.md) · [매체·IPC](media7.md)|

## 6. SoC 및 하드웨어 구성 확인

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|114|현재 OMAP3530은 추정 상태이므로 순정 펌웨어의 실제 하드웨어 정보를 최대한 확인하라.|부분 완료|[근거](gemini.md)|
|116|OMAP3530 / OMAP3525 / DM3730 구분.|실기 의존|[근거](gemini.md)|
|117|CPU 및 DSP 클럭 설정.|실기 의존|[근거](gemini.md)|
|118|IVA2.2 존재 여부.|실기 의존|[근거](gemini.md)|
|119|PowerVR SGX530 존재 여부.|실기 의존|[근거](gemini.md)|
|120|DSS VID1/VID2 구성.|부분 완료|[근거](gemini.md)|
|121|DMA 및 VRFB 지원.|부분 완료|[근거](gemini.md)|
|122|NEON/VFP 지원.|실기 의존|[근거](gemini.md)|
|123|DSP MMU 및 메모리 맵.|부분 완료|[근거](gemini.md)|
|124|물리 메모리 예약 영역.|부분 완료|[근거](gemini.md)|
|126|순정 부트 코드, 드라이버, 레지스트리 및 하드웨어 초기화 루틴을 분석하라.|부분 완료|[근거](gemini.md)|
|128|Gemini가 제시한 SoC 식별 레지스터 주소와 비트 정의는 TI 공식 TRM 및 실제 소스코드로 검증하라.|완료|[근거](gemini.md)|
|130|에뮬레이터에 구현된 레지스터 반환값을 실제 SoC 식별 근거로 사용하지 마라.|완료|[근거](gemini.md)|
|132|실기에서만 확인 가능한 항목은 안전한 읽기 전용 진단 계획으로 분리하라.|완료|[근거](gemini.md)|

## 7. DSP 디코더 완전 분석

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|140|DSP/BIOS Bridge 표준 구현인지 확인.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|141|DSP/BIOS Link 또는 Codec Engine 사용 여부.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|142|현대모비스 또는 협력사의 독자 래퍼 여부.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|143|Export 및 Import 함수 전체 분석.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|144|IOCTL 코드 및 구조체 정의.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|145|DSP 이미지 로드 및 초기화 방식.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|146|코덱 노드 식별 및 실행 방식.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|147|ARM과 DSP 간 메시지 및 버퍼 교환.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|148|디코딩 완료 및 오류 반환 방식.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|150|TI 공식 자료와 순정 구현을 대조하여 실제 호환되는 부분과 다른 부분을 구분하라.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|154|NK.bin의 ROMHDR 및 OEMAddressTable.|완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|155|DSP 예약 물리 메모리.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|156|공유 메모리 및 연속 물리 버퍼.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|157|DSP 코드·힙·스크래치 영역.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|158|입력 비트스트림 버퍼.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|159|참조 프레임 및 출력 버퍼.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|160|최대 지원 해상도.|실기 의존|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|161|H.264 프로파일 및 레벨.|실기 의존|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|162|최대 비트레이트 및 참조 프레임 제한.|실기 의존|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|166|1. 순정 DMB 애플리케이션.|완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|167|2. DSP 호출 래퍼.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|168|3. 커널 드라이버.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|169|4. DSP 코덱 자체.|실기 의존|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|170|5. 예약 메모리 크기.|부분 완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|
|172|실제 제한 위치를 확인하기 전에는 800×480 지원 여부를 단정하지 마라.|완료|[근거](dsp-mapping.md) · [DSP](dsp7.md)|

## 8. 영상 출력 및 하드웨어 가속 최적화

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|178|DSP 출력 픽셀 포맷.|부분 완료|[근거](trials.md) · [DSP](dsp7.md)|
|179|I420 / NV12 / UYVY / YUY2 지원 여부.|부분 완료|[근거](trials.md) · [DSP](dsp7.md)|
|180|DSS 하드웨어 YUV→RGB 색 변환.|실기 의존|[근거](trials.md) · [DSP](dsp7.md)|
|181|하드웨어 스케일링.|실기 의존|[근거](trials.md) · [DSP](dsp7.md)|
|182|DirectDraw 오버레이.|부분 완료|[근거](trials.md) · [DSP](dsp7.md)|
|183|VID1/VID2 하드웨어 파이프라인.|부분 완료|[근거](trials.md) · [DSP](dsp7.md)|
|184|DMA 및 공유 버퍼.|부분 완료|[근거](trials.md) · [DSP](dsp7.md)|
|185|불필요한 메모리 복사 제거.|부분 완료|[근거](trials.md) · [DSP](dsp7.md)|
|186|NEON 색 변환 및 패킹.|완료|[근거](trials.md) · [DSP](dsp7.md)|
|187|디코더와 출력 버퍼의 직접 연동.|부분 완료|[근거](trials.md) · [DSP](dsp7.md)|
|191|`H.264 → 순정 DSP 디코더 → YUV 버퍼 → DSS 하드웨어 오버레이 → LCD`|실기 의존|[근거](trials.md) · [DSP](dsp7.md)|
|193|직접 YUV 출력이 불가능하다면 최소한의 NEON 변환을 사용하라.|부분 완료|[근거](trials.md) · [DSP](dsp7.md)|
|195|기존 RC4/RC5의 GDI, DirectDraw, NEON, VID1 연구 결과를 재사용하고 불필요한 중복 시험은 피하라.|완료|[근거](trials.md) · [DSP](dsp7.md)|
|197|후방카메라가 사용하는 하드웨어 자원과의 충돌 여부를 반드시 확인하라.|실기 의존|[근거](trials.md) · [DSP](dsp7.md)|

## 9. 구현 방식별 비교 및 격리 시험

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|203|1. 순정 범용 H.264 하드웨어 디코더 재사용.|부분 완료|[근거](trials.md)|
|204|2. 순정 DMB DSP 디코더 재사용.|부분 완료|[근거](trials.md) · [DSP](dsp7.md)|
|205|3. 호환되는 TI 공식 WinCE 코덱 활용.|외부 의존|[근거](trials.md)|
|206|4. 순정 DSP 인터페이스 기반 경량 구현.|부분 완료|[근거](trials.md) · [DSP](dsp7.md)|
|207|5. FFmpeg ARMv7 NEON + DSS 오버레이.|부분 완료|[근거](trials.md) · [ARM](arm7.md)|
|208|6. 기존 h264bsd + NEON + DSS 오버레이.|부분 완료|[근거](trials.md) · [ARM](arm7.md)|
|210|각 방식의 호환성, CPU 사용량, RAM 사용량, 메모리 복사량, 예상 성능, 구현 난이도 및 안전성을 평가하라.|부분 완료|[근거](trials.md) · [ARM](arm7.md)|
|212|Android Auto 전체 런타임에 연결하기 전에 독립적인 디코더 시험 프로그램으로 검증하라.|부분 완료|[근거](trials.md) · [ARM](arm7.md)|
|216|320×240. (h264bsd Baseline 및 FFmpeg 3프로파일·UYVY 대조)|완료|[근거](trials.md) · [ARM](arm7.md)|
|217|352×288. (h264bsd Baseline 및 FFmpeg 3프로파일·UYVY 대조)|완료|[근거](trials.md) · [ARM](arm7.md)|
|218|640×360. (h264bsd Baseline 및 FFmpeg 3프로파일·UYVY 대조)|완료|[근거](trials.md) · [ARM](arm7.md)|
|219|720×480. (h264bsd Baseline 및 FFmpeg 3프로파일·UYVY 대조)|완료|[근거](trials.md) · [ARM](arm7.md)|
|220|800×480. (h264bsd Baseline 및 FFmpeg 3프로파일·UYVY 대조)|완료|[근거](trials.md) · [ARM](arm7.md)|
|221|1280×720 — 지원 근거가 있는 경우에만. (해당 근거 없어 제외)|부분 완료|[근거](trials.md) · [ARM](arm7.md)|
|223|H.264 Baseline/Main/High 프로파일은 실제 지원 근거에 따라 시험하라.|부분 완료|[근거](trials.md) · [ARM](arm7.md)|
|227|디코딩 정확성.|완료|[근거](trials.md) · [ARM](arm7.md)|
|228|이전 프레임 반환.|부분 완료|[근거](trials.md) · [DSP](dsp7.md) · [ARM](arm7.md)|
|229|버퍼 소유권.|부분 완료|[근거](follow-up.md) · [ARM](arm7.md)|
|230|DMA 및 캐시 일관성.|실기 의존|[근거](trials.md) · [ARM](arm7.md)|
|231|디코더 초기화 및 종료.|완료|[근거](trials.md) · [ARM](arm7.md)|
|232|반복 실행.|완료|[근거](trials.md) · [ARM](arm7.md)|
|233|메모리 누수.|부분 완료|[근거](trials.md) · [ARM](arm7.md)|
|234|오류 복구.|부분 완료|[근거](trials.md) · [ARM](arm7.md)|
|235|DMB와 후방카메라 자원 충돌.|실기 의존|[근거](trials.md)|
|236|소프트웨어 폴백.|완료|[근거](trials.md)|
|238|FFmpeg 장치 대역이나 에뮬레이터의 성공 응답을 실제 DSP 연산 성공으로 보고하지 마라.|완료|[근거](trials.md)|
|240|외부 DSP 이미지의 로드 및 실행은 ABI, 메모리 맵, 드라이버 호환성과 라이선스가 검증되기 전까지 보류하라.|완료|[근거](trials.md)|

## 10. Android Auto 오디오 개발 방향 재조정

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|248|기존 Bluetooth 우선 오디오 정책의 구현 여부 확인.|완료|[근거](bluetooth.md) · [채널](bt7.md)|
|249|최신 RC5에서 해당 정책이 유지되는지 확인.|완료|[근거](bluetooth.md) · [채널](bt7.md)|
|250|AA 실행 중 순정 Bluetooth A2DP 유지.|실기 의존|[근거](bluetooth.md) · [채널](bt7.md)|
|251|AA의 불필요한 WaveOut 및 오디오 장치 점유 방지.|완료|[근거](bluetooth.md) · [채널](bt7.md)|
|252|스마트폰의 실제 Bluetooth 오디오 라우팅 확인.|외부 의존|[근거](bluetooth.md) · [채널](bt7.md)|
|253|음악 및 길안내 음성의 Bluetooth 출력 가능 여부 확인.|외부 의존|[근거](bluetooth.md) · [채널](bt7.md)|
|254|Bluetooth 사용 중 AA 영상 및 터치 정상 동작 확인.|외부 의존|[근거](bluetooth.md) · [채널](bt7.md)|
|255|순정 통화 및 마이크 기능 보존.|실기 의존|[근거](bluetooth.md) · [채널](bt7.md)|
|257|Android Auto USB 오디오 및 마이크 구현은 삭제하지 말고 선택 기능으로 보존하라.|완료|[근거](bluetooth.md) · [채널](bt7.md)|
|259|Bluetooth 우선 모드와 USB 오디오 모드를 선택할 수 있는 기존 설정이 있는지 확인하고, 없다면 구현 가능성을 검토하라.|완료|[근거](bluetooth.md) · [채널](bt7.md)|
|261|스마트폰이 AA 연결 중 Bluetooth 오디오 출력을 허용하지 않는 경우에는 그 제한을 명확히 보고하고 강제 우회하지 마라.|완료|[근거](bluetooth.md) · [채널](bt7.md)|

## 11. 기존 개발 작업 재개

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|269|P0: 후방카메라 및 DMB 교착 안전성.|부분 완료|[근거](dispatch7.md) · [매체·IPC](media7.md)|
|270|P0: 독립 순정 복구.|부분 완료|[근거](recovery7.md)|
|271|P1: 하드웨어 영상 디코딩 및 출력.|부분 완료|[근거](follow-up.md) · [DSP](dsp7.md) · [ARM](arm7.md)|
|272|P1: 순정 Bluetooth + AA 화면 동시 사용.|부분 완료|[근거](follow-up.md) · [채널](bt7.md)|
|273|P1: RC4/RC5 기반 최적화 조합 비교.|완료|[근거](trials.md)|
|274|P1: AA 자동 실행 및 USB 재연결.|부분 완료|[근거](follow-up.md) · [채널](bt7.md)|
|275|P2: USB 오디오 및 마이크 개선.|부분 완료|[근거](follow-up.md) · [채널](bt7.md)|
|277|RC4의 처리 구조와 RC5의 영상 작업자 구조에 신규 USB 묶음 수신 및 버퍼 최적화를 각각 적용하여 동일 조건으로 비교하라.|완료|[근거](trials.md)|
|279|성능과 안정성이 더 우수한 구조를 선택하고, 기존 RC5 구조를 무조건 유지하지 마라.|부분 완료|[근거](trials.md)|
|281|충분한 개선 효과가 확보된 이후에만 RC6 통합 후보를 제작하라.|미완료|[근거](follow-up.md)|

## 12. 연구 결과 문서화

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|287|`docs/research/gd13my-hardware-acceleration/`|완료|[근거](README.md)|
|291|Gemini 보고서 검증 및 정정 사항.|완료|[근거](README.md)|
|292|공식 기술 자료 확보 목록.|완료|[근거](README.md)|
|293|순정 펌웨어 전체 인벤토리.|부분 완료|[근거](README.md)|
|294|SoC 및 하드웨어 구성.|부분 완료|[근거](README.md)|
|295|전체 코덱 및 가속 기능 목록.|부분 완료|[근거](README.md)|
|296|순정 기능별 하드웨어 가속 경로.|부분 완료|[근거](README.md)|
|297|DSP 드라이버 및 코덱 상세 명세.|부분 완료|[근거](README.md)|
|298|DSP 메모리 맵 및 해상도 제한.|부분 완료|[근거](README.md)|
|299|DSS 및 영상 출력 구조.|부분 완료|[근거](README.md)|
|300|구현 방식별 비교 및 선정 근거.|완료|[근거](README.md)|
|301|격리 시험 결과.|완료|[근거](README.md)|
|302|Bluetooth 우선 오디오 구현 상태.|완료|[근거](README.md)|
|303|실제 적용한 코드 및 성능 비교.|완료|[근거](README.md)|
|304|실기에서만 검증 가능한 항목.|완료|[근거](README.md)|
|306|핵심 결론에는 바이너리 경로, 함수 주소, 호출 관계, 구조체 및 공식 문서 페이지 등 재검증 가능한 근거를 남겨라.|부분 완료|[근거](README.md)|

## 13. 공통 작업 조건

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|310|Astra 활용. (Codex 세션, 별도 Astra 모델 선택 미확인)|부분 완료|[근거](../../../AGENTS.md)|
|311|별도의 전체 작업 시간 제한 없음.|완료|[근거](../../../AGENTS.md)|
|312|LeanREA, Ghidra, Ghidra MCP, Unicorn, Capstone, Rizin, Serena, Code Review Graph, RTK, Ponytail, Caveman 등 사용 가능한 도구 적극 활용.|완료|[근거](../../../AGENTS.md)|
|313|하위 에이전트를 활용한 병렬 분석 및 독립 교차 검증.|완료|[근거](../../../AGENTS.md)|
|314|기존 연구 결과 재사용 및 중복 분석 최소화.|완료|[근거](../../../AGENTS.md)|
|315|D: 여유 공간 8GiB 이상 유지.|완료|[근거](../../../AGENTS.md)|
|316|순정 펌웨어 및 기존 RC4/RC5 보존.|완료|[근거](../../../AGENTS.md)|
|317|불량 VendorCo USB 사용 및 추가 검사 금지.|완료|[근거](../../../AGENTS.md)|
|318|WinCE 인스턴스 하나만 실행.|완료|[근거](../../../AGENTS.md)|
|319|ChatGPT 앱 강제 종료 금지.|완료|[근거](../../../AGENTS.md)|
|320|임시 캡처 자동 정리 정책 유지.|부분 완료|[근거](../../../AGENTS.md)|
|321|검증된 변경 사항 수시 커밋·푸시.|완료|[근거](../../../AGENTS.md)|
|322|AGENT_README.md, DESIGN.md, HANDOFF.md 갱신.|완료|[근거](../../../AGENTS.md)|
|324|부트로더, OS 이미지, MICOM 및 보호 영역을 수정하지 마라. OEM 무결성 검사와 TLS 인증 검증을 유지하라.|완료|[근거](../../../AGENTS.md)|
|326|실기 설치 HOLD 및 기존 독립 복구 안전 조건을 유지한다.|완료|[근거](../../../AGENTS.md)|

## 14. 최종 목표

|행|요구사항|상태|근거·범위|
|---|---|---|---|
|330|2세대 순정 펌웨어에서 사용할 수 있는 모든 하드웨어 가속 기능을 파악하고, 가장 효율적인 Android Auto 영상 처리 방식을 선택하여 실제 구현하라.|부분 완료|[근거](README.md)|
|332|순정 하드웨어 디코더를 사용할 수 있다면 우선 활용하고, 불가능하다면 검증된 NEON 소프트웨어 디코더와 하드웨어 오버레이 조합으로 최대한 최적화하라.|부분 완료|[근거](README.md)|
|334|순정 Bluetooth 오디오와 AA 화면·터치 동시 사용을 주 사용 방식으로 완성하라.|외부 의존|[근거](README.md)|
|336|연구 보고서 작성만으로 종료하지 말고, 구현 가능한 부분은 실제 개발 및 검증까지 자동으로 진행하라.|부분 완료|[근거](README.md)|
