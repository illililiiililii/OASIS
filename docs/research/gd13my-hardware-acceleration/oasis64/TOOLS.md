# 64 개발 환경과 검증 범위

기존 Codex 도구 목록과 로컬 경로를 확인한 뒤, 누락된 도구는 개발 작업 영역 astra64에만 두었다. 시스템 재부팅, 전역 Git/셸 후크, 프로젝트 지침 교체, 인증 경로 인덱싱은 하지 않았다. 이 세션의 CLI·직접 MCP 실행과 Codex 상시 등록은 구분한다.

|공식 출처|방식과 관측 결과|
|---|---|
|[Ponytail](https://github.com/DietrichGebert/ponytail/tree/c01848810e995f356b91dfcf5d1d24fa8c5dda67)|원본 SKILL.md를 읽고 기존 batch, staged, finish, entry_proc와 설정 v2를 재사용했다. 별도 TLS 소비자나 새 UI 엔진을 만들지 않았다.|
|[Caveman](https://github.com/JuliusBrussee/caveman/tree/95227c7c981aa64e97c2398cb3d704e2612fe4b7)|이번 작업의 짧은 진행 보고에만 적용. 실패·안전·인계 기록은 유지한다. 두 문서 모두 영구 등록하지 않았다.|
|[RTK](https://github.com/rtk-ai/rtk) · [uv](https://github.com/astral-sh/uv)|공식 Windows x64 자산을 공개 digest와 대조했다. RTK 1.4.0으로 Git 상태를 조회했다. uv 0.14.0으로 Python 3.12 도구 환경 분리. USB와 ARM 원시 자료는 압축 필터를 통과시키지 않았다.|
|[Serena](https://github.com/oraios/serena)|serena-agent 2.1.0 로컬 인덱싱. oasis59_flow.py 심볼 45개. 상시 MCP 연결은 사용하지 않았다.|
|[Code Review Graph](https://github.com/tirth8205/code-review-graph)|2.4.0.1 CLI. 선별 코드 스냅샷 133파일, 노드 1190개, 간선 7434개. submit_pcm 호출 지점 4개 조회. 이후 수정본의 자동 갱신 또는 런타임 호출 횟수를 뜻하지 않는다.|
|[Context Mode](https://github.com/mksglu/context-mode)|2.2.24, npm 설치 스크립트 비활성. Node 24.20에서 Codex용 stdio 서버로 ctx_index와 ctx_search 호출, gd13my_home.c 83조각과 map_owner 검색 확인. 전역 감시·자동 요약 미설정.|
|기존 LeanREA, Capstone, Unicorn, UI/UX Pro Max|.061 ARM 분기·복사 길이·가드 검증, 터치 영역 및 중첩 검토. 픽셀 단위는 LCD와 실제 CE 메시지로 재확인했다.|

빌드와 시험은 계속 기존 프로젝트 Python을 사용한다. 도구별 권한은 로컬 사용자 범위이며 격리된 설치 디렉터리가 OS 권한을 제한하지는 않는다. 토큰 절감률과 도구별 시간 절감률은 측정하지 않았다. claude-token-optimizer 미적용.
