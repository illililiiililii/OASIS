# SW46 · 무설치 복호·색 변환 비교

현장 실행 HOLD. [기존 OASIS 44 배포본](../oasis44/media.json)과 분리한 Gate 1A 후보. 실제 LCD, DirectDraw, 드라이버, 전화와 AA를 열지 않는다. [키트 SHA-256·가져온 함수·ARM 검증](abi.json)

| 파일 | SHA-256 |
|---|---|
| `sw_decode_bench.exe` · 2,807,296 B | `69c4d245b9f47b4da0c505b058de03a96b8fab67d93ebe81f094a8fc5a00438f` |
| `OASIS46-sw-HOLD.zip` | `cd71a8cee836c6d8be7b1234154691aa518cc02510739a6e4424c1cb192b433a` |

## .061 가상 WinCE 실측

[USB 로그 원본](sw46.txt) · [검산 결과](bench.json). 같은 800×480 입력 12장을 20번 연속 복호했다. 2개 세션, 총 480프레임과 1,920회 변환 CRC 통과. 출력 장치 미사용. 아래는 QPC 32,768 Hz 기준 산술평균 ms/장이다.

| 디코더 | 복호 | 기존 UYVY → 개선 | 기존 RGB565 → 개선 | 복호 + 개선 UYVY |
|---|---:|---:|---:|---:|
| h264bsd | 297.470 | 89.018 → 61.242 | 501.507 → 342.576 | 2.787 FPS |
| 정수 FFmpeg | 155.773 | 85.770 → 61.229 | 501.579 → 342.636 | 4.608 FPS |

- UYVY는 각각 31.2%, 28.6%, RGB565는 모두 31.7% 단축됐다. h264bsd 첫 기존 UYVY의 825.7 ms 이상치를 평균에 포함했다. 이전 45 비교의 중앙값과 구분한다. 성능 후보는 정수 FFmpeg + UYVY다. 실기 30 FPS 여부와 실제 화면 출력 비용은 미측정이다.
- 프레임별 추적 힙 관측 최댓값은 각각 1,486,184 B와 3,208,728 B다. 세션별 첫 GOP 대비 마지막 GOP의 차이와 코덱 종료 후 기준 대비 차이는 모두 0 B다. 최저 가용 물리 RAM은 180,297,728 B다. 전체 시스템의 무누수를 뜻하지 않는다.
- 첫 병행 실행 `guest1`은 PC 시간 한도 1,800초로 240+228장 뒤 잘렸다. 판독기는 해당 로그를 거부했다. 위 수치는 동일 실행 파일·동일 가상 매체의 단독 실행 `guest2`로 한정한다. PC 감독 한도만 3,000초로 설정했다. 게스트의 30분 예산은 동일하다. 두 CLOSED와 END OK 및 로그 검산 뒤 호스트 패널을 종료했다. 가상 DiskA와 지도 기록은 0, DiskA3 오버레이는 4섹터였다. 게스트 OS 활동을 포함하는 값이다.
- 검산 명령은 `python tools/gates46_results.py docs/research/gd13my-hardware-acceleration/oasis46/sw46.txt`다.

## 판독과 선택

ZIP은 `Workspace/astra46`에 있다. 검수는 `python tools/gates46_media.py check <ZIP 또는 복사본 루트>`로 한다. 승인 전 실물 매체 작업은 하지 않는다. OASIS43은 기존 도구의 고정 경로 및 미사용 로그 표식 버전이다. 실행 파일명과 초기 로그, 라이선스 두 개를 유지한다. Gate 0, DSP, 설치·복원 자료와 섞지 않는다.

- 기본 short는 h264bsd와 정수 FFmpeg를 차례로 12장씩 처리한다. `MID.RUN`은 각 240장, `LONG.RUN`은 각 1,800장이다. 두 표식의 동시 사용은 거부한다. 장시간 시험은 실기로 이관한다.
- 기본 pair는 프레임 하나를 한 번 복호한 뒤 네 변환의 순서를 회전한다. `BASE.RUN`은 기존 방식만, `FAST.RUN`은 개선 방식만 선택한다. 같은 방식 안에서 두 출력의 순서를 교대한다. 두 표식의 동시 사용은 거부한다.
- 표식은 `OASIS43` 폴더 내 0바이트 일반 파일이다. 선택했을 때만 검사기에 `--mode mid` 또는 `--mode long`과 `--method base` 또는 `--method fast`를 지정한다. 기존 로그 덮어쓰기 금지. 승인된 경우에만 Explorer에서 `\DiskB\OASIS43\sw_decode_bench.exe`를 한 번 실행한다.
- 내부 STOP 확인, 실행 예산 30분, 시작 전 32 MiB·실행 중 16 MiB 여유 하한, 동기화·재독 실패 시 중단을 유지한다. STOP 표식은 사전 중단용이며 정상 배포 목록에 넣지 않는다. 실행 중 매체를 빼거나 PC에 다시 연결하지 않는다. 프로그램 종료와 로그 회수 후 `python tools/gates46_results.py <복사한 로그>`로 판독한다.

`dec`는 복호, `uy0/uy1`은 기존/개선 UYVY, `rgb0/rgb1`은 기존/개선 RGB565 누적 QPC 틱이다. 각 값에 1,000을 곱하고 주파수와 프레임 수로 나누면 ms/장이다. `decode_mfps`는 복호만, 나머지 `*_mfps`는 복호와 해당 변환 하나를 합산한 1/1000 FPS다. 전체 벽시계에는 CRC, 다른 변환, 파일 검사와 기록도 포함한다. 30 FPS 영상의 종단 성능을 보증하지 않는다.

## 검증과 ABI

- [비교 커널](../../../../src/ce/gates/convert45.h)을 [SW46](../../../../src/ce/gates/sw_decode_bench46.c)에 적용했다. 한 개의 정렬된 출력 버퍼를 공유한다. 정적 RGB 표 6,144 B와 기존 8 MiB 힙 상한을 구분한다. I420 및 선택한 모든 출력의 CRC를 매 프레임 독립 기준과 대조한다. 첫 GOP는 각 틱과 픽셀 CRC도 남긴다.
- ARM 실행 시험에서 세 모드 모두 디코더별 12장, 총 72장과 192회 변환을 확인했다. 추적 힙 증가는 0 B다. OS 호출과 시계는 모형이므로 속도 자료로 사용하지 않는다. 9개 기간·방식 조합의 STOP, 상충·비정상 크기 표식, 내부·RAM 경로, 저메모리, 로그 오류도 검사했다. PC 검사기는 9개 올바른 매체 구성을 인정하고 트리거·표식 불일치와 불완전한 로그를 거부했다.
- CE 경로는 16비트 `uint16_t`와 `u"..."`를 사용하고 SW46의 C `wchar_t`를 FFmpeg·newlib와 같은 4바이트로 맞췄다. 기존 ABI를 쓰는 다른 대상에는 별도 매크로를 적용하지 않는다. wchar_t 링크 경고는 없어졌다.
- FFmpeg까지 짧은 열거형으로 컴파일한 예비 실험에서 AVPixelFormat 오류 반환의 축소 경고가 발생했다. 해당 빌드는 폐기했다. 고정된 기존 FFmpeg·애플리케이션은 int 열거형, GCC 런타임·newlib·libnosys 일부는 가변 크기다. **열거형 링크 경고 200건이 남아 있다.** 도구 체인의 스텁 경고도 유지했다. 링크 맵에서 런타임과 교차하는 비 EABI 심볼을 검토하고 허용 목록에 고정했다. 애플리케이션 열거형을 인수나 구조체로 전달하는 경계는 발견하지 못했다. 심볼 이름 검사는 향후 타입 변경까지 증명하지 못한다. CE 파일 입출력은 COREDLL을 직접 사용한다.

## PC 재현

기존 개발 환경에서 새 영숫자 ID로 `python tools/build_gates46.py sw4 > ../Workspace/astra46/sw4.log 2>&1`을 실행한다. ZIP과 시험 폴더는 기존 경로가 있으면 새로 만들지 않는다. `python tools/gates46_media.py package sw4`와 `python tools/gates46_media.py stage mid46`은 고정된 작업 폴더만 사용한다. 검증 순서는 `python tests/gates46_sw.py`, `python tests/gates46_abi.py sw4`다. 게스트는 `python -c "import sys;sys.path.insert(0,'tools');from gates43_guest import main;raise SystemExit(main(sw46=True))" mid46 guest1`로 시작한다. 가상 USB에서 END OK 확인 후 PC 계측 패널만 종료한다.
