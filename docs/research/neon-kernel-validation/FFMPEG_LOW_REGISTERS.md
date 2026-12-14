# FFmpeg 상위 레지스터 독립 조사

판정은 기존과 같이 **현재 순정 커널에서 NEON 안전성 미확보**다. D0–D15 및 FPSCR을 보존하는 기존 순정 VFP 소유자 전환 조각과 달리 D16–D31 보존은 확인되지 않았다. CPU 명령 지원, CE 기능 조회, 예외/지연 소유자 전환과 전체 스케줄러의 안전성은 각각 별도 문제다. 실제 본체는 검증하지 않았다.

FFmpeg 7.1.1 H.264 소스에서 `h264cmc_neon.S`, `h264dsp_neon.S`, `h264idct_neon.S`, `h264pred_neon.S`, `h264qpel_neon.S`의 D16–D31/Q8–Q15 토큰 행은 각각 130, 198, 129, 8, 129개다. 매크로와 별칭·전처리 때문에 토큰 집계는 완전한 실행 경로 목록이 아니다. `h264qpel_neon.S`의 `lowpass_8`은 `q8` 별칭과 상위 D 레지스터를 사용한다.

심볼이 있는 기존 ARM ELF SHA-256 `75dbf26302facc6e41d2f2d687ea26009e37048f5992fae719742b82ae12207a`에서 `ff_h264_idct8_add_neon` 0xefd1c의 `vld1.16 {d16-d19}` 외에 C 컴파일 결과인 `hl_decode_mb_444_complex` 0x3f1d4 `vldr d16, [ip]`, 0x3f1e8 `vstr d16, [ip]`를 objdump로 확인했다. 수작업 어셈블리만 교체해도 컴파일러 생성 코드의 상위 레지스터 사용이 남는다. [심볼 목록](RAW_LOGS/ffmpeg-symbol-inventory.json)은 289개 벡터 포함 심볼 중 215개에서 상위 피연산자를 찾았으나 273개 Thumb/비일반 심볼은 건너뛰었고 도달 가능성은 판정하지 않는다. [PE 선형 검색](RAW_LOGS/ffmpeg-vector-inventory.json)은 코드와 데이터 혼재로 오탐이 가능하므로 개별 디스어셈블리 확인이 필요하다. scalar PE의 2건 역시 선형 검색만으로 실제 명령이라고 단정할 수 없다.

제한적 재구성에는 모든 호출 대상과 컴파일러/링커 산출물을 포함한 ABI 검사, D0–D15 범위의 레지스터 압박과 성능 측정, 기능 조회와 예외·지연 저장·인터럽트·선점·종료 검증이 필요하다. [D0–D3 변환 한 함수](../arm-integer-optimization/README.md)는 기술적 실험이며 H.264 디코더 전체 재구성이나 CE 안전성을 뜻하지 않는다. 기존 다중 스레드 진단은 게스트 사용 중이어서 실행하지 않았다.
