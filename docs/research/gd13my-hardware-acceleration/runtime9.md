# .061 CE 로더, ARM 문맥 및 FFmpeg 비벡터 대조군

2026-12-14, fe25087 기준. 실제 기기 설치 HOLD. 원본, RC5, APP 패키지 및 일반 빌드 옵션은 변경하지 않았다. [runtime8](runtime8.md)의 NEON 성능 수치를 WinCE에 적용할 근거가 부족해 별도의 고정 입력 PE 시험과 비벡터 대조군을 만들었다.

## NEON 기능 조회 및 선점 위험

`tools/verify_ce_processor9.py`는 순정 BSP.hdr와 BSP.spd.000에서 직접 읽은 kernel SHA-256 `272b17f49f8c3dd9854755b25a7e6f0173bffb9b53798126c1ecb3f025f7c91e`만 허용한다. ROM의 코드 조각을 Unicorn Cortex-A8에서 연결해 실행했다. 전역 포인터와 스레드 상태는 합성 페이지다. 전체 권한 전환, 실제 스케줄러 또는 실기 CPU를 재현하지 않았다.

1. CE600 SDK `Toradex_CE600/Include/ARMv4I/winnt.h` 3034–3036행에서 `PF_ARM_NEON=0x8000001b`를 확인했다. 1a는 VFP3, 1c는 비정렬 접근이다. 헤더 SHA-256 `2e319fa21f37f14746b811323bb69322d7e88539ae4a00e1578fd825c55f70c8`.
2. coredll.dll ordinal 1758 `IsProcessorFeaturePresent` 0x40026c0c → 0xf101fef0 → kernel.dll 0x840223ec → -68. Win32 테이블 0x8401e468의 두 디스패치 테이블 모두 슬롯 68이 0x8403ec88이다. 1b는 OEM +0xc0으로 전달된다. nk.exe 0x8400cab0이 지정한 함수 0x84013200에서 MRC로 읽은 모의 MIDR은 0x410fc080이다. 0x84004ed0의 10개 항목에 1b가 없어 0을 반환했다. 0x80000001의 양성 대조군은 1이며 1c는 아키텍처값 6과 7에 대해 0과 1로 달라졌다.
3. kernel.dll 0x8401fb18–0x8401fb54의 VFP 소유자 교체 경로에서 0x84022b34 및 0x84022b50이 컨텍스트 +0xac에 D0–15만 저장·복원한다. nk.exe 0x84017e40이 지정한 추가 콜백 +0x120/+0x124는 각각 0x84017e38/0x84017e3c의 `bx lr`다. 두 소유자에 서로 다른 값을 넣은 시험에서 D16–31은 이전 소유자 값을 그대로 유지했다. 기존 NEON DLL에는 RVA 0x14e8 `vld1.8 {d20,d21}`, 0x1514 `vzip.8 d16,d17`가 있다. 빌드 때 Capstone으로 확인한다.
4. 실리콘의 NEON 유무는 미정이다. 이 경로로는 전체 레지스터의 보존을 보장할 수 없다. 다른 기능 플래그나 CPU명에 따른 강제 활성화는 제외한다. 이 위험은 기존 NEON 출력 코드 선택에도 적용된다. 시스템 이미지 변경은 하지 않는다.

## 격리 EXE 및 DLL

`tools/build_ce_ffmpeg9.py`가 시험 입력 2 AU(22,009 및 17,522 B), 64 B 패딩과 PyAV 기준 I420/UYVY CRC32를 EXE에 포함한다. 전체 12 AU SHA-256 `2bb742952207486ba873f9b15bf781ef568e8d2835de84bb069664399c540b50`를 먼저 검증한다. 배치 경로는 폐기용 에뮬레이터의 `\DiskA\Application\NAVI`에 한정한다. 이름만 i30aa.exe이며 AA 세션, USB 통신 및 파일·레지스트리 쓰기가 없다. DLL은 LocalAlloc/LocalFree 두 항목만 coredll.dll에서 가져온다. EXE는 LoadLibraryW와 GetProcAddressW로 open/step/pack/close를 찾고 두 세션에서 각각 두 장을 검증한다. Sleep(1)은 양보 기회만 제공하며 스레드 전환 증거로 쓰지 않는다.

| 구분 | i30aa.exe SHA-256 | DLL SHA-256 |
|---|---|---|
| probe, 기능 확인 후 로드 | cf7b80e4762b43d4ab51800aa37e0803b3de8bbb2832c58328d19f681e6c01ae | i30ff9.dll 6995a7877dd1af70b661ca27ebaebe9734ca9593e43c51e03eee2f9642dbdfce |
| probe2, 로드 및 함수 조회 후 기능 확인 | 1a5f2c63be110a3533b1b969170c64900a24135de7567ff46f8170967b035d8d | 동일 |
| probe3, 별도 비벡터 전용 | 51b1f57e25f8f07e8354124a8cb59a25ec090ff82164925a59431279fccd2bae | i30sf9.dll 7195abcaf2ba82e7b1680b2d8632a4a02cdf8b1d67ad112231633bc3ae2fade0 |

NEON DLL은 [이전 엄격 검사 PE](runtime8.md) `7476ab8809fcab21445810b6f6aa33667c90f021594e04310ce77d694257b9e3`의 export 디렉터리 이름만 바꾸었다. PE 진입점 0x1000의 11개 명령은 스칼라다. NEON 미지원 응답 때 probe2는 함수 네 개를 찾은 다음 디코더 호출과 할당 없이 해제하고 10을 반환한다. probe3은 소프트 부동소수점용 별도 코드와 별도 DLL명만 사용한다. 두 바이너리 쌍의 재빌드 해시가 일치했다.

### 오프라인 검증 범위

`tests/verify_ce_ffmpeg9.py`는 coredll API를 대역으로 실행하며 로더 호출과 별개로 DLL 진입점을 실행한다. probe 및 probe2 각 8건, probe3 7건 통과. 성공은 0x34000000과 0x37000000 두 베이스에서 각각 rc=00, I420 및 UYVY 4장 대조, 최대 할당 합 4,962,304 B, 해제 후 잔류 0이다. NEON 성공 경로는 가상 CPU의 양성 대조군에서만 실행했다. 미지원 및 probe3에서는 CP10/11과 FPEXC를 끈 상태로 시험했다.

| 주입 | 기대·관측 rc |
|---|---|
| NEON 부재 (probe/2) | 10 |
| DLL 부재, close 심볼 누락 | 11, 12 |
| UYVY 할당 실패, 4 MiB 힙 확보 실패 | 13, 14 |
| 첫 AU 뒷부분을 사설 메모리에서 0으로 대체 | 15, 일치 프레임 0 |

16과 17은 I420 및 UYVY 불일치, 18–20은 종료·해제 오류용이다. 이 표는 WinCE 로더와 실기 시험을 포함하지 않는다.

## 스칼라 FFmpeg 대조군

FFmpeg 7.1.1 ARM926EJ-S 명령 집합, -marm -mfloat-abi=soft, 어셈블리·NEON·VFP·런타임 CPU 탐지 비활성, H.264 디코더만 선택. soft.bench 1,713,152 B, SHA-256 `29ab9bb4ff3055d2d43d8b0d011479ac0a9e4bd72e70dd2097c1eceed1b699b8`. `tools/build_ce_ffmpeg9_soft.py`는 임시 소스에서만 전용 호출표 식별자 0x534f4654를 사용한다. `tools/measure_ce_ffmpeg9_soft.py`는 위 해시에만 이 호출표를 제공한다. 기존 NEON 모듈 진입 조건은 바꾸지 않는다. DD의 packed 경로는 `ce_aa_native_display.cpp`의 행별 복사 콜백이 필수다. 첫 대조에서 이 콜백까지 제외하자 표면 해시 검사가 실패했다. packed 전용 복사를 보존하고 I420의 NEON 변환만 끈 뒤 모든 기준 해시를 재확인했다.

동일한 800×480 Baseline 12 AU, 임시 TLS, AAP, 터치, ARM i30usb/i30nav/i30ddraw, 모의 DD API에서 각 3회 정·역·정순으로 실행했다. 두 Unicorn CPU 모두 CP10/11 및 FPEXC를 껐다. 각 세션에서 ACK 12개와 SHA-256 기준 표면 12개, 인증 및 정상 종료, 핸들·할당 잔류 검사를 통과했다. 한 세션에서 12/ΣACK시간으로 계산한 처리량과 프레임 평균 지연·호스트 CPU 시간의 세션별 중앙값이다. 호스트 부하가 흔들리므로 WinCE·LCD FPS나 실기 속도 개선율로 환산할 수 없다.

| 경로 | 3회 ACK/s | ACK ms | CPU ms | 최대 LocalAlloc B | 별도 AU 복사 B/세션 |
|---|---|---:|---:|---:|---:|
| h264bsd I420 | 3.37 / 1.88 / 1.94 | 515.43 | 498.70 | 2,228,202 | 0 |
| FFmpeg 스칼라 UYVY | 3.37 / 3.12 / 2.74 | 321.07 | 307.29 | 5,653,924 | 131,254 |
| FFmpeg 스칼라 I420 | 3.86 / 5.23 / 3.09 | 259.11 | 243.49 | 5,461,924 | 131,254 |

비벡터 FFmpeg I420은 약 3.08 MiB를 더 할당했다. DLL 이미지 자체는 제외했다. 힙 내부 표본 3,208,056 B는 이미 4 MiB 할당에 포함된다. I420의 최종 표면도 UYVY이므로 하드웨어 I420 오버레이 지원 근거가 없다. 4 MiB 할당을 거절한 세션에서 FFmpeg 출력 0장, h264bsd 12장으로 복귀했다. DD Lock 중 표시권 회수 시 h264bsd와 FFmpeg I420 모두 한 장은 쓰지 않고 이전 표면을 보존했으며 11장만 정상 출력했다. 실제 후진 화면이나 파일시스템 지연은 이 시험에 포함되지 않는다.

별도 계측은 시작과 종료까지 두 ARM CPU의 실행 블록 크기 합을 4로 나눴다. 정순과 역순 결과를 병기한다. UC_HOOK_CODE 전수 계측은 90초 스케줄러 감시 시간을 초과해서 폐기했다. 대신 C 언어 UC_HOOK_BLOCK으로 계측했다. 블록 중간 정지, Thumb 혼재 가능성 때문에 아래 값은 ARM 4바이트 슬롯 근사치다. 하드웨어 실행 명령 수와 사이클은 미확인이다.

| 경로 | 정순 | 역순 | 기준 대비 |
|---|---:|---:|---:|
| h264bsd I420 | 281,922,720 | 281,923,790 | 기준 |
| FFmpeg 스칼라 UYVY | 219,649,556 | 219,650,630 | −22.09% |
| FFmpeg 스칼라 I420 | 216,030,116 | 216,031,194 | −23.37% |

구성의 `CONFIG_GPL`, `CONFIG_NONFREE`, `CONFIG_VERSION3`는 모두 0이며 선언은 LGPL 2.1 이상이다. [FFmpeg 공식 라이선스 안내](https://ffmpeg.org/legal.html)에 따른 소스 일치, 고지, 교체·재링크 조건과 코덱 권리 검토 전에는 배포하지 않는다. configure는 스레드 지원이 없어 다중 스레드 환경에서는 이 라이브러리를 사용하지 말라고 경고한다. newlib의 enum 폭 경고, 시스템 호출 스텁, 메모리 부족 이후 상태, 지연 출력과 B 프레임, 실제 CE의 장시간 선점 안전성이 남았다. 테스트는 단일 소유자와 순차 실행만 검증했다. RC6 기본값 변경 근거로 사용할 수 없다.

## 재현

`../Ops/Enter-GD13MY.ps1` 실행 후 [runtime8의 PowerShell 변수](runtime8.md) `$py, $rom, $cc, $j, $u, $ssl, $provider, $flags, $suffix`를 사용한다. 기존 빌드가 있는 경우 새 폴더를 지정한다. Python 모듈 검색 경로에 tools와 src가 필요하다. `$bash`는 Git Bash, `$zig`는 Windows x64용 Zig 0.15.2다. 이 명령은 에뮬레이터를 실행하거나 실기 매체에 기록하지 않는다.

```powershell
$n='D:/GD13MY-Dev-Interim/Workspace/accel9-ce-new'
$env:PYTHONPATH="$pwd/tools;$pwd/src"
$env:Path="$u/usr/bin;$(Split-Path $cc);$env:Path"
if ((Get-FileHash "$u/ffmpeg-7.1.1.tar.xz").Hash -ne '733984395e0dbbe5c046abda2dc49a5544e7e0e1e2366bba849222ae9e3a03b1') { throw 'Unexpected archive' }
New-Item -ItemType Directory -Path $n -ErrorAction Stop
tar -xf "$u/ffmpeg-7.1.1.tar.xz" -C $n
& $bash tools/prepare_ffmpeg9_soft.sh "$n/ffmpeg-7.1.1"
& $py tools/build_ce_ffmpeg9_soft.py $cc $rom "$n/ffmpeg-7.1.1" "$n/soft.bench"
& $py tools/verify_ce_processor9.py D:/i30_2013/GD13MY
foreach ($p in 'probe','probe2') {
    & $py tools/build_ce_ffmpeg9.py $cc $rom "$j/strict/decoder.bench" "$n/$p"
    & $py tests/verify_ce_ffmpeg9.py "$n/$p" $rom
}
& $py tools/build_ce_ffmpeg9.py $cc $rom "$n/soft.bench" "$n/probe3"
& $py tests/verify_ce_ffmpeg9.py "$n/probe3" $rom
& $py tools/build_ce_ffmpeg9_soft.py --bridge @flags "$n/unicorn-only"
& $py tools/build_ce_ffmpeg9_soft.py --bridge --planar-trial @flags "$n/planar/unicorn-only"
$inputs=@("$j/post/base$suffix","$n/unicorn-only$suffix","$u/decoder3.elf",$rom,$ssl,'--pe',"$n/soft.bench",'--provider',$provider,'--planar',"$n/planar/unicorn-only$suffix")
& $py tools/measure_ce_ffmpeg9_soft.py @inputs --repeat 3 --modes dd ff planar
& $py tools/measure_ce_ffmpeg9_soft.py @inputs --modes no-arena revoke-planar revoke-dd
& $zig cc -O3 -shared -nostdlib tests/ce_ffmpeg9_count.c -o "$n/block9.dll"
& $py tools/measure_ce_ffmpeg9_soft.py @inputs --counter "$n/block9.dll" --modes dd ff planar
& $py tools/measure_ce_ffmpeg9_soft.py @inputs --counter "$n/block9.dll" --modes planar ff dd
```

시험한 i30usb.dll의 SHA-256은 dd `23ada5e4acbec962ad9285fa5a74b6aa261ec5a64b1e400a41b3c1f021fa81bf`, ff `7fb6deabb6bf0f1db1973cf7f7eed63126d81cf9f12b3e4f003cbc0041634d7d`, planar `114f73476c39ebcbe9c921c66dfc7a8c5da30b99f078c4f1428133be7d05fb2a`이다. 기존 i30ddraw.dll SHA-256 `321c530d53635c46fd2e9d4518835e45615aae0e417f361810eaaec366cd8513`를 고정했다.

## WinCE guest probe2

Run tools/ce9_stage_probe.py once against the pinned disposable RC5 source. Only the test copy has 124 files. SHA-256 04c952ca2c079d47218fa94e23de7b1eb45c46cb006c58f4a9047f03d5b3b799. Use as a volatile app-volume on the .061 viewer. The menu home tile invokes i30nav.dll in process. To exercise the PE use 내비설정 → 기타 → Android Auto (SHOT_NMN09). See ce9-neon.txt. DLL loading and symbol resolution succeeded. Feature rejection rc=10 occurred before decoder initialization. A GDDMedia Data Abort was logged earlier, before invocation. No forced NEON, overlay, projection or hardware FPS claim.

## WinCE guest probe3

tools/ce9_stage_probe.py --scalar → disposable SHA-256 a2673cea638f6aed420df0abdeebe89cdd456b5fc295001ff1cf47f6a03ae223. Same .061 guest and settings entry. See ce9-scalar.txt. Two opens, two access units per session, all four planar and packed checks matched expected CRCs, rc=00. This exercises real guest PE loading, DLL calls, decoding, conversion and release in the test process. It does not observe GPU scanout, sustained playback, real AA throughput, memory pressure or ARMv7 NEON scheduling. The loader-only fixtures cannot be installed. The common earlier display exception is investigated in [ddi9](ddi9.md).
