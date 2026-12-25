# 80 · .061 IVA2 관측

정오표는 [TI SPRZ278F](https://www.ti.com/lit/er/sprz278f/sprz278f.pdf) 20, 26, 79, 81, 102쪽을 적용했다. 로컬 PDF SHA-256 5991980e9da35f3bf26c328a24aabdc2889ae4f854b67dba54ae8ab17771bd4a. 다섯 항목은 SR 3.1.2 이하 조건이다. 실제 부품·리비전 미판정 상태로 OMAP3530/25를 가정한 검토다. .061 dsp_bridge.dll 안의 이미지와 순정 ARM 호출을 검사했다. 전체 WinCE 커널의 절전 정책이나 다른 DSP 이미지는 별개다.

|3.1.1 하위 항목|순정 코드에서 확인한 범위|남은 제약|
|---|---|---|
|9 L1D|PC 해석기에서 조건 판정 전 목적 레지스터 A/B별 같은 사이클의 로드를 관측했다. 44,508,676개 중 두 경로가 모인 15,863,709쌍, T1 거짓·T2 실행 4쌍, 같은 64 B 줄 0쌍이다. 주소 계산은 쓰기 없는 형태로 변환했다.|이 표본에서만 앞 네 조건 동시 충족 없음. 실제 캐시 미스·두 way 유효·LRU dirty, 미실행 코드 및 TI 컴파일러 패치 적용 여부는 알 수 없다.|
|16 Q1 진행|0x83da3ee0에서 DMAQNUM0~7 각각 0x11111111, 0x83d8b208에서 QDMAQNUM 0x1111. 4채널 트리거 435/435/15/15회 모두 Q1. QUETCMAP·QUEPRI 쓰기 미관측.|TI의 짧은 주변장치 Q0 분리 예와 다르다. 다른 주체의 Q0 적체·실제 중재는 PC 동기 복사로 재현되지 않는다. 임의 재배치 금지.|
|168 iVLCD|순정 실행에서 H.264 입력과 픽셀 결과를 비교했다. C64x+ 경로가 하드웨어 iVLCD를 사용한다는 증거는 없다.|손상 시 오류가 늦게 보고될 수 있다. 현재 MB 위치나 정상 IRQ만으로 앞부분의 정확성을 보증할 수 없다. 손상 시 독립 SW 경로와 새 IDR을 사용하고 의심 버퍼는 보존한다.|
|170 DMA 요청과 절전|관측한 AB 전송은 CCNT 1, 링크 0xffff, OPT에 TCINTEN만 있다. LICFG 0xf0은 실리콘 읽기값이 아닌 기존 시험의 초기 조건이다. DMATRUECOMPEN·ITCINTEN 조합이나 주변장치 되읽기 연쇄는 확인하지 못했다.|메모리 복사와 주변장치 요청은 구분한다. 실제 요청 해제와 retention 순서, McBSP 등의 소유자 확인 전 절전 횡단 재사용 금지.|
|196 인터럽트와 절전|DSP 0x83da0c64에서 0x48094108 비영 해제 쓰기 28회, 같은 주소 32비트 읽기 0회. ARM 응답 26회와 IRQ 해제 26회는 반대편이다.|TI Bridge 일반 설명을 이 이미지에 적용했다고 볼 수 없다. 다른 주소 별칭·다른 ISR·실제 IDLE 진입 시점 미검증. 지연 응답·절전 후에는 재발행과 버퍼 반환을 금지한다.|

[원시 집계](iva.json). 기존 [79 재생 명령](../oasis79/DSP.md)에 `--mail79 --errata80`를 사용한다. 75 관찰 DLL과 `tools/build_oasis_core.ps1 -Engine <고정 tic6x-emu> -Zig <zig> -Stream23 -ReadbackOut <새 절대 경로> -Loads80`의 별도 PC DLL을 비교했다. 고정 해시가 다른 DLL에서는 loads가 null일 수 있으므로 0으로 읽지 않는다. 해석기 JIT off, 단일 워커, 실행 사이클 기준의 표본이다. AMR 주소 계산 외 추가 메모리 접근은 없다. 앞의 횟수는 실제 실리콘 파이프라인·전체 바이너리 전수 검사가 아니다.

79 mail79.json 대비 두 대조 모두 26개 명령 및 QDMA 원장 일치. AA → 분리 DMB → AA 14/14 반환, 프레임 단위 submit·host_dsp_ns·arm_steps 외 전체 값 일치. 새 두 실행 간 버스 집계도 동일. test_oasis80_iva, test_oasis79_mail, test_oasis_async, test_oasis_surface, test_oasis78_returns 59건 통과. 물리 버스 완료·TLB·커널 페이지 보존·DMB 동시 사용 승인은 여전히 없다.
