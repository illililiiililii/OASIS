# 기존 기준 자료

기준 소스 `fc13ee76a1396723fadac383190125f9fc439f64`. RC5는 `--video-worker`를 켠 시험 후보이며, RC4와 원본 펌웨어를 변경하지 않았다. 원래 작업 트리의 미커밋 문서는 작업 시작 시 읽었으나 이 브랜치에 복사하지 않았다.

* [RC4](../../testing/GD13MY_RC4_GATE.md), [RC5](../../testing/GD13MY_RC5_GATE.md): 동일 H.264 1,721쌍 ACK 중앙값 RC4 게스트 1257.29 ms/호스트 1980.82 ms, RC5 1295.68/2050.72 ms. 실제 표시 FPS가 아닌 ACK 지연이다. 동일 입력, 환경 차이와 전 구간 정의는 원문 참조.
* [기존 격리 비교](../gd13my-hardware-acceleration/trials.md): 800×480 12개 합성 프레임, 정순·역순 각 1회. 모의 USB 요청 동기 265→묶음 69회, 호스트 read_link 평균 4.99→1.57 ms/장. `h264bsdDecode` 116.26→109.16 ms/장. Unicorn 호스트 시간이며 실제 USB 또는 ARM 주기 수가 아니다. 작업자 교환은 다른 구조라 독립적인 묶음 효과로 해석하지 않는다.
* [4세대 구조 비교](../standard-gen4-gd/queues-deep.md) 및 [구현](../standard-gen4-gd/implementation.md): 단일 슬롯에서 완료 후 크레딧을 반환하는 현행 방식과 제어 응답 분리를 비교했다. 실제 4세대 서비스 실행 결과가 아니다.
* 사용자 관측 DirectDraw 약 0.7 FPS와 기타 모드 10~20초/장은 조건 및 원시 기록 미확인으로 독립 검증하지 못했다.

`RAW_LOGS/repeat.json`은 기존 `Workspace/accel6/repeat.json`의 합성 fixture 원본이다. 각 빌드는 두 번씩만 시험했다. 이번 추가 3회 반복은 [벤치마크](BENCHMARK.md)에 분리했다. 인증키, 실제 휴대전화 데이터는 포함하지 않는다. 이 자료의 실행 조건과 제한은 위 원문이 우선한다.
