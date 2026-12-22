# DSP 반환과 화면 표시

[집계](results.json) · [TI 자료](SDK.md)

## 실폰을 연결한 가상 CE

fifoA 한 인증 세션에서 운영자 입력 0, 음악 113프레임 처리 시 자동 선점 시작. DSP 39장 → 후방 번호 16개 → SW 9장 → FM 판독 성공 → NAVI → DSP 4장. 미확인 전환 0. 설정 3 + 영상 DATA 45/14/4 = ACK 66, 각 스트림 미대응 0. PC IRQ26 수신·확인 61/61, DSP pictures·retired 51/51이다. 전환 전후 LCD에서 확인한 DSP 출력은 43장이다. 나머지 8장을 표시 성공으로 세지 않는다.

음악 DATA 251건, AAC 120프레임, ACK 121건(설정 포함), 비영 WaveOut 블록 123개. 임시 포커스 상실과 반환 각각 2회, PONG과 AAC 재합류는 1회. [기존 처리](../../../../src/ce/ce_aa_projection.c)는 권한을 잃은 스트림의 후발 데이터를 재생하거나 ACK하지 않는 분기가 있다. 131건 모두의 분기 원인을 개별 기록하지 않았다. 마지막 복귀 음악 연속성, 안내 동시 출력은 미확인이다. 자동 순환 목표 후 detach로 종료했고 rx_failure 1, PC FIFO 잔여 128, guest_stopped, released=true다. 정상 GOODBYE는 별도 SW 두 시험만 통과했다. DMB 반복·완료 누락 주입·장시간 DSP 실행은 이번 결과에 포함하지 않는다.

## 검증 코드

- [완료 기록 검사](../../../../tools/oasis58_review.py)는 DSP START 경계별 seq 증가, submit → reply → IRQ 확인 → retired 시각, 완료 누락·fence·소비 길이와 표시된 평면의 SHA-256을 대조한다. IRQ 수와 표시 수를 같은 값으로 강제하지 않는다. fifoA에서 43개 모두 일치. 종료 합계는 별도 확인한다. [로컬 검토 도구](../../../../tools/oasis60_station.py)는 불일치 또는 회수 미확인 시 실패로 종료한다.
- TI xDAIS 6.26.01.03의 packages/ti/xdais/dm/ividdec2.h에서 outputID와 freeBufID는 독립이며 outBufsInUseFlag는 다음 process 호출에 대한 별도 정보다. [ARM 시험](../../../../tools/oasis60_xdais.py)은 XDC 기본형을 명시하고 실제 헤더로 GNU ARM 14.2 정수 코드를 빌드, Unicorn에서 표시만·반환만·둘 다·사용 중 조합 등 6건 통과. 이 설정의 OutArgs는 1,952 B다. 알고리즘이 실제로 반환을 보장하는지 검사한 것은 아니다.
- DSPLink 1.65.02.09 dsplink/gpp/src/pmgr/WinCE/drv_pmgr.c에서 stop과 detach가 분리된다. arch/OMAP3530/omap3530_hal_pwr.c의 PowerUp/PowerDown은 작업이 없고 Reset이 타이머와 IVA2 클럭·리셋을 다룬다. 별도 hal_mmu.c도 존재한다. GD의 순정 Bridge ABI·하드웨어 정지 계약은 확인되지 않았다. SPRUF98 14장의 IVA MMU 및 EDMA 구조만으로 모든 버스 접근 종료를 입증할 수 없다.
- 실제 DMA 한계, 캐시 동기화, DMB 자원 충돌, 미완료 시 물리 페이지 수명은 미검증이다. 물리 제출·반환 승인 없음. 의심 버퍼 재사용 금지. 기본 SW와 기존 PC 실험 DSP 분리를 유지한다.

```powershell
& $py -B tools/oasis60_xdais.py "$sdk/sources/xdais_6_26_01_03/packages" "$env:LOCALAPPDATA/i30-phase5-tools/arm-gnu-14.2/bin/arm-none-eabi-gcc.exe"
& $py -B tools/oasis60_station.py --events "$w/fifoA/events.jsonl"
```
