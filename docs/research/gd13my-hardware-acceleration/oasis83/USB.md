# OASIS 83 · 완료된 IN의 잔여 바이트

PC 전용 borrow83은 prefix81에서 성공한 IN 핸들을 닫은 후 수신 버퍼에 남은 데이터를 직접 소비한다. 기존 offset과 used를 사용하며 pending IN이 없고 알림 객체가 유지된 경우에만 허용한다. 별도 플래그 한 단어를 추가했다. 기존 read_pcm은 잔여 바이트를 모두 소비해야만 다음 IN을 제출한다. OUT 저장소는 독립이다. 취소 미확인 버퍼의 격리, ACK·TLS·보호 시간은 그대로다.

- tests/ce_notify65.c ARM에서 237B의 4+233, 512B의 1+200+311, 즉시 덮어쓰는 모의 드라이버로 1+505+6을 16회 확인했다. 마지막 6B에만 다음 IN 제출, 모든 바이트 및 최종 제출·닫기 수 일치. 콜백 순서·취소·실패 경로와 prefix81 대조 통과. 16회에서 중간 복사 8176B를 피하는 구조다. 실제 시간 절감이나 음악 정체 해소를 의미하지 않는다.
- build_ff10.compile_test의 81 prefix 옵션에 borrow83=True 추가. astra83/borrow 아래 별도 빌드. i30usb.dll SHA-256 7c43aafecfb7c63ae73f6b7db533034f437145852f8178154d979152dc30dfa8. 첫 검사에서 기존 시계 서명이 일치하지 않았다. 새 BL이 81과 동일한 RVA 10e0 / 파일 4e0의 import thunk로 향하는지 확인한 후 고유 서명을 추가했다.
- oasis58_live.py --preflight --name pre83b --first dsp --prompt59 --probe60 --product61 base --trace-primary61 --manual-exit --controls --stage64 late71 --independent69 --lc78 --integer82 a8base --prefix81 --borrow83 --ddi76 이미지 검사 통과. 삼성폰 음악 경로는 speaker, 활성 플레이어 0. 유선 음악 및 동일 START 재합류 미판정.
