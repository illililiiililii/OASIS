# TI 자료와 독립 구현 대조

보존 위치는 Workspace/astra60/ti. [크기와 SHA-256](materials.json)은 로컬 식별용이다. 웹페이지도 포함한다. TI가 공개한 MD5와 대조 가능한 두 SDK의 16개 파일 중 14개 일치. 두 DVSDK release_notes.html은 모두 불일치했다. 줄바꿈과 끝부분 비교로 원인을 확정하지 못했다. 원본을 고치거나 설치 근거로 쓰지 않았다. 비교값이 없는 파일은 인증된 배포물로 간주하지 않는다. SDK·타사 코드·이미지는 Git에 재배포하지 않는다.

## 제한된 파일

- [01.01.00 패치 목록](https://software-dl.ti.com/sdoemb/sdoemb_public_sw/wince_sdk/01_01_00/index_FDS.html)의 [BSP 전체 소스](https://software-dl.ti.com/dsps/forms/export.html?prod_no=/BSP_WINCE_ARM_A8_01_01_00_patch_01_Source.exe), [DVSDK](https://software-dl.ti.com/dsps/forms/export.html?prod_no=/dvsdk_wince_01_11_00_03_patch_01_setup.exe), [SGX](https://software-dl.ti.com/dsps/forms/export.html?prod_no=/wince_gfx_sgx_01_01_00_patch_01_setup.exe), [시험 자료](https://software-dl.ti.com/dsps/forms/export.html?prod_no=/BSP_test_results.tar).
- [01.00.00](https://software-dl.ti.com/sdoemb/sdoemb_public_sw/wince_sdk/01_00_00/index_FDS.html)의 [구 BSP](https://software-dl.ti.com/dsps/forms/export.html?prod_no=/BSP_WINCE_ARM_A8_01_00_00_Source.exe), [구 DVSDK](https://software-dl.ti.com/dsps/forms/export.html?prod_no=/dvsdk_1_10_00_00_setup.exe), [구 SGX](https://software-dl.ti.com/dsps/forms/export.html?prod_no=/wince_gfx_sgx_01_00_00_setup.exe).
- 공개 목록, 계약 및 설명서는 열렸으나 export 양식은 비로그인 환경 HTTP 401. 필요한 경우 위 TI 목록에서 해당 파일을 선택하고 제시되는 myTI 로그인·수출 확인·라이선스 절차를 본인 계정으로 진행한다. 401만으로 로그인 후 제공을 보장할 수 없다. 양식 자체가 열리지 않으면 TI 지원에 정확한 파일명을 제시해 공식 보관 경로를 요청한다. 설치 후 재부팅이나 기존 WinCE 트리 변경은 하지 않았다.
- [구 EVM BSP 06.15.00](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_sb/targetcontent/bsp/06_15_00/exports/bsp_omapwince_06_15_00_releasenotes.pdf) §4.1.6의 USBHCD 예제는 미시험으로 명시된다. [TI E2E DevKit8500 매뉴얼](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/791/DevKit8500-User-Manual.pdf) 4장과 [BeagleBoard C4](https://old.beagleboard.org/static/BBSRM_latest.pdf)도 확보했다. 개발 환경과 PHY를 구분하는 참고자료이며 Mobis 보드 정의는 없다.
- Internet Archive의 BSP_WINCE_ARM_A8, OMAP35xx WinCE, dvsdk_wince 검색에서 확보 가능한 동일 배포본을 찾지 못했다. GitHub smartphoneworld/TI_WinCE_BSP는 빈 저장소, [MTI](https://github.com/radtek/MTI_WINCE317_BSP/tree/32ea5df0f2918036f4b53a4b3aabecb113213cc6)는 별도 보드 소스. 일부 MUSB 파일에 Microsoft 계약 조건이 있어 편입하지 않았다.

## 공개 패키지와 사용처

| 자료 | 확보 및 적용 |
|---|---|
| [Codec Engine 2.25.00.05](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_sb/targetcontent/ce/2_25_00_05/index_FDS.html) · [WinCE 예제](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_sb/targetcontent/ce/2_25_00_05/exports/codec_engine_2_25_00_05/examples/build_instructions_wince.html) | 소스·예제 추출. video2와 알고리즘 인터페이스를 분리한다. 배포물의 BSD 및 GPLv2 예외를 개별 확인해야 한다. |
| [xDAIS 6.26.01.03](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_sb/targetcontent/xdais/6_26_01_03/index_FDS.html) | BSD manifest, 실제 헤더로 [ARM 시험](DSP.md). |
| [DSPLink 1.65.02.09](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_sb/targetcontent/DSPLink/1_65_02_09/index_FDS.html) | 이전 [1.65.00.03](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_tii/DSPLink/1_65/1_65_00_03/index_FDS.html) 양식 대신 공개 비 Linux 아카이브 추출. BSD manifest. WinCE PMGR와 OMAP3530 HAL 분석. |
| [Local Power Manager 1.24.03.11](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_sb/targetcontent/lpm/1_24_03_11/index_FDS.html) | 아카이브와 OMAP3530GPP/DSP 문서 추출. 순정 전원 소유자와 동등성 미확인. |
| [EDMA3 LLD 01.11.00.03](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_sb/targetcontent/edma3_lld/edma3-lld-bios5/01_11_00_03/index_FDS.html) · [DSP/BIOS 5.41.00.06](https://software-dl.ti.com/dsps/dsps_public_sw/sdo_sb/targetcontent/bios/dspbios/5_41_00_06/index_FDS.html) | Windows 설치 파일 확보. 각각 edma.exe, bios_setupwin32_5_41_00_06_ccsv4.exe. Authenticode NotSigned, 7z 미지원. 실행·설치 및 내부 소스 검증 안 함. |
| [OMAP3530](https://www.ti.com/product/OMAP3530) | SPRUF98 §23.1.4.4.2.1~2는 RX DMA mode 0의 패킷별 동작과 mode 1의 최대 패킷/단축 IRQ 처리를 구분한다. SPRZ278 advisory 3.1.1.180은 DMA RX와 OCP FIFO **쓰기** 중첩에 의한 전송 손상이다. 정상 302B IN 뒤 소프트웨어가 더 기다린 현상을 이 erratum으로 설명하지 않는다. |
| [CERF](https://github.com/gweslab/cerf/tree/7a3be0b105a16b863222cbea496d2302530cfd04) · [장치표](https://cerf.cx/devices/) | 프로젝트와 엔진, [Core MUSB](https://github.com/gweslab/libCerfCore/blob/55b74f6238bdfd10afe8d319c5413e75b66859f5/src/socs/omap3530/omap3530_musb.cpp) 확보. OMAP3530 EVM 대상과 GD13MY CE6 구성이 다르다. EP TxCSR/RxCSR 읽기 0으로 대기를 끝내므로 단축 IN 완료나 실제 AOA 역압 대조에 맞지 않아 빌드하지 않았다. CERF License 1.2 비상업·표기 조건에 따라 코드 미편입. |

### HG 비교

[WindowsCE-car-mod](https://github.com/Suoliman/WindowsCE-car-mod/tree/fd9702c9453d69aafa13ae3b087ea8d6b9f07f53) 전체 git 복제와 fsck. 저자 코드 MIT, 폰트와 제3자 드라이버·순정 파일에는 독립 사용 조건이 적용된다.

1. [HG의 단축 패킷 사례](https://github.com/Suoliman/WindowsCE-car-mod/blob/main/guides/02-wifi-adapter.md)를 GD 독립 대조에 적용했다. 설명상 HG는 버퍼가 덜 찼을 때 기다리는 HCD를 메모리에서 수정한다. 공개 자료에서 동일 바이너리나 변경 바이트를 검증할 수 없다. GD는 기존 PC 보정의 분기 관찰 모드와 길이별 ARM 시험을 추가했다. [실폰 결과](PHONE.md).
2. RTL8192CU 0BDA:8178, RTLWFAG.DLL은 별도 NDIS 미니포트다. CE6 ARM만 같아도 USBD·NDIS·WZC·전원·단일 포트 허브·순정 미디어 소유권을 보장하지 않는다. 드라이버 확보·설치·레지스트리 변경 없음.
3. hgcar.py는 HTTP로 캡처, 터치·키, 파일, 프로세스, 로그를 제어한다. 공유 키를 URL에 넣는 원격 제어는 채택하지 않았다. 대응 서버와 수정 DLL 일체를 이 저장소로 재현할 수 없다. [station](../../../../tools/oasis60_station.py)은 로컬 PNG와 사건 기록으로 검토 절차를 구현했다. 차량에서는 정차 확인 후 현장 사용자가 허용한 캡처·카운터만 반출하는 단계부터 검토한다. 자동 입력·배포·실행은 미구현. 별도 인증 채널, 현장 중단, 후방·통화·업데이트 차단과 연결 해제 시 권한 소멸이 필요하다.
4. 홈·지도는 순정 창이 앞에 오는 것을 관찰해 덮는 방식이다. MAP 물리 신호를 직접 재매핑했다는 증거가 없다. 상시 최상위 금지와 후방 확인을 제시한다. GD는 기존 소유권 판정과 후방 선점을 유지했다.
5. mkpe.py는 clang ARMv5TE soft-float와 lld, 수제 PE ARM 0x1c0·서브시스템 9·COREDLL imports 조합이다. 고정 주소와 BSS 초기화 제약이 있어 OASIS의 기존 ARM GNU 빌드를 유지했다.
6. HG의 DiskA3/boot와 백업 사본 원복 절차는 GD의 APP 복원·업데이트 상태와 다르다. 부팅 등록이나 파일 덮어쓰기 미적용.
7. HG 저자 명시 OMAP2430과 GD 가정 OMAP3530은 CE ARM과 USB 전송 종료 규칙을 비교할 수 있다. CPU 세대, IVA, 보드 PHY 및 클럭, IRQ·DMA 매핑·드라이버 주소는 공유 전제에서 뺐다. GD 실제 칩은 Gate 0 대상이다.
8. 검토 커밋에서 CarPlay 송수신 구현은 발견하지 못했다. 라이선스나 연동 가능성을 추정하지 않는다.
