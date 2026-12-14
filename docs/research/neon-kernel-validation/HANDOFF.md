# Astra 인계

8058727 후속 독립 조사: [FFmpeg 상위 레지스터](FFMPEG_LOW_REGISTERS.md), [정수 및 제한적 NEON 변환 실험](../arm-integer-optimization/README.md). FFmpeg의 수작업 NEON과 컴파일러 생성 코드 양쪽에서 상위 레지스터 명령을 확인했다. 제한적 한 함수만으로 커널 안전성을 주장할 수 없다.

순정 커널에 대한 판정은 **NEON 안전성 미확보**다. [원본 코드와 합성 두 소유자 시험](README.md)은 D16–D31 보존을 보여주지 못하며 반대로 해당 조각에서 값 누출을 재현한다. FPSCR 및 D0–D15는 해당 조각에서 복원됐다. 현 feature 0을 우회하지 않는다. 실제 하드웨어, CE 전체 스케줄러와 예외 디스패치는 미확인이다.

재현(기존 파일을 덮어쓰지 않는다):

```powershell
$py='C:/Users/Admin/AppData/Local/i30-phase2-venv/Scripts/python.exe'
$tools='D:/GD13MY-Dev-Interim/Repo/tools'
$fw='D:/i30_2013/GD13MY'
& $py -B tools/inspect_neon_kernel.py --astra-tools $tools --firmware $fw --output NEW-disassembly.json
& $py -B tools/verify_vfp_switch_independent.py --astra-tools $tools --firmware $fw --output NEW-switch.json
```

추가 시험 시 `ce_neon_preemption_probe`의 CE ABI 링크, 실제 스케줄링 전환 관측과 오류·종료에 대한 격리된 검증부터 수행한다. 시제품의 성공은 기능 조회가 허용되고 선점이 실제 발생했는지 독립 검증하지 않으면 안전성 증거가 아니다. 검사기와 저장장치 후속은 [FAT 인계](../fat-storage-validation/HANDOFF.md)를 참조한다.
