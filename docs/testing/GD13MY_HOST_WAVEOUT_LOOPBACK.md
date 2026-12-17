# PC WaveOut 미디어·안내 출력 검증

소스 기준은 A002 보관 이후 `6aabba7`이다. 별도 작업 트리에서 기존 PC `AudioMixer`와 `WavePlayback`을 통해 미디어 650 Hz와 안내 1300 Hz 합성 신호를 20 ms 블록 12개로 제출했다. 실제 Windows WASAPI loopback은 기본 멀티미디어 재생 엔드포인트만 열고 마이크는 열지 않았다. 파형 대신 각 주파수와 대조 주파수 1900 Hz의 집계만 기록했다.

- 재생 엔드포인트는 Windows에서 `스피커(2- Realtek(R) Audio)` 한 개였다.
- 무재생 대조에서는 수신 프레임과 두 주파수 동시 검출이 0이었다.
- 재생 시 48 kHz, 31,680프레임을 읽었고 20 ms 구간 33개 중 13개가 두 신호 검출 기준을 충족했다. 제출 직전과 완료 뒤의 엔드포인트 볼륨·음소거 조회값은 동일했다.
- 입력은 합성 PCM이다. 이 시험은 실제 호스트 출력 엔드포인트로 전달된 신호를 확인했다. CE·Android Auto의 원본 음원, 실내 가청 음압과 차량 스피커, 후방·경고·HFP 우선권은 별도 검증 대상이다. A002, 실폰, USB, 게스트와 통합 브랜치는 변경하지 않았다.

재현은 별도 worktree에서 기존 phase2 가상환경으로 실행한다. 단독 호스트 Realtek 출력이 하나이고 음소거 상태가 아닐 때만 짧은 합성 신호를 재생한다. 이 명령은 기본 자동 회귀에 포함되지 않는다.

```powershell
$env:PYTHONPATH = 'src;tools;tests'
python -B tests/oasis_host_render_loopback.py --zig <Zig 실행 파일>
```

로컬 원본 기록은 `D:/GD13MY-Dev-Interim/Workspace/first-vehicle-sol-061-a002/sol-host-waveout-loopback.log`다.
