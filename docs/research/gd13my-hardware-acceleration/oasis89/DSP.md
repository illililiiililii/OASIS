# OMAP35x · 경로별 트래픽과 실제 완료 경계

[전송별 관측기](../../../../tools/oasis89_traffic.py) · [경계 검증](../../../../tests/check89_traffic.py) · [PC 원본 기록 요약](traffic.json)

## 관측

기존 .061 DSP Bridge와 ARM 명령 생성기, PC C64x+ 엔진을 유지했다. 새 옵션 `--traffic89`는 각 PaRAM 전송에서 가로 길이, 행 수, 부호 있는 증가량을 사용해 양 끝점과 소유 영역을 계산한다. 실행기가 실제로 복사한 바이트 수를 채널별로 대조한다. 영역 간 침범, 음의 stride로 시작점을 벗어나는 사례, 다음 기술자와 이전 완료가 섞인 사례, 채널·바이트 수 불일치를 별도 거부했다. 이번 범위는 PC 모델의 DSP 주소 구간이다. 물리 페이지 번호가 아니다.

AA 8장, 순정 DMB 요청, AA 8장을 전환했다. 초기 지연 출력까지 완료 응답 20개, 메일박스 읽기·W1C 각 32개, QDMA 1,280건. 그림당 64건 모두 L1D → 복호 풀 610,560 B와 복호 풀 → 복호 풀 61,056 B로 나뉘었다. 후자 양쪽을 합하면 풀에 대한 논리적인 읽기와 쓰기는 그림당 732,672 B다. **최종 UYVY 영상 표면을 직접 채운 QDMA는 0건이다.** DMA 완료로 일반 DSP 코어의 표면 저장과 캐시 인계를 대신할 수 없다.

|800×480, 30장/초 가정|논리적 바이트/초|
|---|---:|
|복호 풀의 위 QDMA 양 끝점 중 외부 풀 부분|21,980,160|
|완성된 UYVY 표면 한 번 쓰기|23,040,000|
|표면 한 번 읽기|23,040,000|
|불필요한 동일 포맷 전체 복사 한 번의 추가 읽기와 쓰기|46,080,000|

프레임 1장 768,000 B. 화면이 초당 60회 같은 크기를 다시 읽으면 표면 읽기는 46,080,000 B/s다. 이는 전달량 산술이며 캐시 재사용, 파이프라인 내부, 참조 영상과 버스 중재를 포함한 실제 DRAM 측정값이 아니다. 향후 복사 제거 조건은 표시 장치의 읽기 종료가 보증된 별도 임대 버퍼다. 현재 동일 출력 주소에 덮어쓰는 경로로 무복사를 허용하지 않는다.

## TI 자료와 구별할 점

- 30 fps에서 350 MHz라면 한 장에 약 11.67M 사이클이다. TI 2010년 미리보기 표 3의 YUV422 시험은 864×480, 1.4 Mbps 표본에서 평균/최악 191/270 MHz, 854×480, 10 Mbps에서는 365/562 MHz다. 해상도만으로 실차 처리율을 판정할 수 없다. 해당 EVM의 코덱 버전·가속기·캐시 조건이 .061과 일치한다는 증거는 없다. [TI SPRS542A, 표 1~4](https://software-dl.ti.com/dsps/dsps_public_sw/codecs/OMAP35xx/OMAP35xx_latest/H264_Decoder_OMAP3530_Datasheet_2_01_007.pdf)
- 정상 완료 모드를 쓴 1,280건은 PC 초기값에서 비게시 쓰기 조건 충족 0건이다. 20개 응답에서 캐시 폴링 이후 출력 영역 읽기 0건이다. 주변장치 절전 경합에 대한 3.1.1.170의 조치는 출력 표면의 최종 쓰기 보장이 아니다. 중간·최종 인터럽트는 같은 TCC를 쓸 수 있어 상태 비트 하나로 구별하면 안 된다. [TI SPRZ278F, 81쪽](https://www.ti.com/lit/er/sprz278f/sprz278f.pdf#page=81) · [OMAP35x TRM 14.4.4.6.7](https://www.ti.com/lit/ug/spruf98y/spruf98y.pdf)
- AA → DMB → AA의 순차 임대 종료와 실제 동시 경합을 구분한다. 실물에서는 정지, 외부 쓰기 종료, ARM 재획득 이전 캐시 처리, MMU·TLB 및 DMB 독점권을 별도로 관측해야 한다. 하나라도 불명확하면 기존 버퍼 격리를 유지하고 독립 메모리 SW 경로만 검토한다. 비정상 종료 후 OS가 페이지를 보존한다는 증거가 없으므로 물리 제출은 보류한다.

재현 명령은 저장소 루트에서 다음 인수로 실행한다. 원본 로그에는 호스트 시간값이 있으므로 새 실행에는 별도 이름과 새로운 해시를 사용한다.

```text
python -m oasis_async_replay --bridge ../Workspace/astra43/stock/dsp_bridge.dll --lib ../Workspace/astra75/readback75/libc6x.dll --dmb ../Workspace/astra44/stock/GDDTDMB.exe --count 8 --gop 4 --neutral-control --ownership --mail79 --sdram-queue --licfg-reset --errata80 --traffic89
python -m check89_traffic
```

두 번째 명령은 보존한 Workspace/astra89/traffic.out을 다시 검사한다.
