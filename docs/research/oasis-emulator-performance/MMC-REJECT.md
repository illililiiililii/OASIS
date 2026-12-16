# 보호된 MMC 쓰기 거절 경로

대상 `465a02e:tools/gd13my_mmio.py`, SHA-256 `d9cd49194b27345efca14feb2a203d2c436aad2bb8ca3f107e4ba9cd4f072476`. `Workspace/oasis29/run5.json`과 `run6.json`은 CMD24 LBA 7999505를 `protected_or_unsupported`로 기록하며 변경 섹터 0이다. 이 결과에는 해당 시점 CSRE, STAT, IE, ISE 및 드라이버의 R1 소비 여부가 포함되지 않는다. 탐색기 대기의 단일 원인을 결정하지 못한다.

[합성 재현](../../../tools/oasis_perf_mmc_reject.py)은 임시 backing 파일만 사용해 writable_lbas 없음과 범위 밖 요청을 검증한다. 두 경우 RSP10 `0x04000900`의 bit26 WP_VIOLATION, STAT `0x1` CC, pending write 없음이다. IE/ISE를 모두 켜면 IRQ가 있지만 CC clear 후 STAT와 IRQ는 0이고 BWR·TC·DTO·ERRI·CERR는 없다. overlay는 변경되지 않는다. [원본](RAW_LOGS/mmc-reject-465a02e.json). 이 합성 IRQ 마스크는 실제 run5/6 설정이 아니다.

특히 CSRE offset `0x024`의 bit26을 1로 써도 CERR bit28이 설정되지 않았다. [TI OMAP35xx MMC/SD/SDIO Reference Guide SPRUFD2 §1.7.2.3 및 MMCHS_STAT](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/968/OMAP35xx_2D00_MMC_2D00_SD_2D00_SDIO_2D00_Interface.pdf#page=73)에 따르면 R1의 오류 bit와 동일 위치 CSRE가 모두 1이면 CERR을 표시한다. CSRE reset은 0이므로 무조건 CERR을 설정하는 것은 근거가 없다. 모델에서 해당 조건의 CERR 반영 누락은 확인됐지만 run5/6에 적용되는지는 미확인이다. R1은 이미 거절 응답이므로 CTO를 강제로 설정해서도 안 된다. 데이터 타임아웃은 실제 데이터 단계·설정된 timeout 조건을 별도 검증해야 한다.

권고: 별도 계측 빌드에서 거절 명령 전후 CMD·RSP10·CSRE·STAT·IE·ISE·PSTATE와 순정 드라이버의 응답 및 대기 경로를 기록한다. CSRE mask와 R1 오류의 조건부 CERR, W1C와 인터럽트 게이팅을 명세에 맞게 격리 단위시험하고, 실제 게스트에서 결과와 진행을 대조한다. 보호 쓰기 허용, 오류 신호 위조 또는 원본 이미지 수정은 불필요하다. 이 연구는 컨트롤러 동작을 변경하지 않았다.

## run10과 FIFO·타임아웃 추가 검토

Astra의 run10 직접 계측은 CSRE=0, IE=ISE=`0x10330033`, RSP10=`0x04000900` 두 번 읽음, STAT=`0x1` 반복이라고 전달됐다. 따라서 앞서 확인한 조건부 CERR 누락은 **이 부팅의 대기 원인에서 제외**한다. 추가 문서 검토와 실제 카드 상태 전이 검증은 별개다.

TI SPRUFD2 §1.4.3 및 STAT 기술에 따르면 PSTATE의 BWE bit10이 0인 상태에서 DATA 쓰기는 BADA bit29를 표시하고 데이터를 기록하지 않아야 한다. 거절 후 강제로 DATA를 쓰는 [합성 재현](../../../tools/oasis_perf_mmc_reject.py)은 BWE=0, BADA=0, overlay 불변을 보였다. BADA 누락은 이 조건에서 확인됐지만 run10에서 게스트가 DATA를 썼는지는 확인되지 않았다. BWR은 호스트가 전체 블록을 쓸 수 있는 FIFO 공간에 대한 상태이며 DMA 전송 시 BWR 대신 DMA 요청을 사용한다. 보호 R1 직후에 이 FIFO가 어느 시점에 준비되는지 이 자료만으로 단정할 수 없다.

같은 자료의 DTO 조건은 R1b/R5b busy, 쓰기 CRC status 또는 그 뒤 busy, 읽기 데이터 타임아웃이다. 정상적으로 R1을 받은 사실과 쓰기 보호 오류만으로 즉시 CTO 또는 DTO를 세울 근거는 없다. CSRE=0에서 컨트롤러가 보호 응답 이후 어떻게 데이터 단계를 진행하거나 중지하는지 직접 명시한 자료는 확보하지 못했다. SYSCTL timeout 설정, PSTATE/BWE, DATA 접근, 응답 이후 드라이버 동작과 참조 장치 또는 동등 구현의 시퀀스가 필요하며 임의 모델링은 보류한다.
