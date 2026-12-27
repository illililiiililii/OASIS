"""Generate a network-free field worksheet from the actual review schema."""
import json
from pathlib import Path
from oasis86_visit import PHASE, template

PAGES={
    'install-pre':'순정 기준선',
    'install-post':'설치 후 확인',
    'return-pre':'복원 전 확인',
    'return-post':'순정 복귀',
}
LABELS={
    'model_and_update_state':'기종·버전과 업데이트 해제 확인',
    'parked_supply':'정차·안정 전원 확보',
    'rear_entry_and_release':'후방 진입과 해제, 첫 화면·복귀 지연 없음',
    'warning_priority':'차량 경고음·센서·후방 우선권 정상',
    'stock_media_calls':'순정 미디어와 전화 정상',
    'settings_recorded':'개인 설정과 화면 기준선 별도 기록',
    'service_entry':'공식 서비스 접근 조건 및 실제 진입 확인',
    'service_return':'서비스 종료 후 순정 기능 정상 복귀',
    'watchdog_and_cold_boot':'워치독 정상화·콜드 부팅 확인',
    'healthy_storage':'읽기 오류 없음·내부 저장 공간 확보',
    'rb_contiguous':'RBMedia 원본 해시와 연속 배치 확인',
    'independent_recovery':'APP 불능 시 독립 복구 절차·장비 확보',
    'verified_separate_media':'진단·설치·복구 매체 분리 및 독립 재독',
    'no_active_faults':'현재 사용을 막는 결함 없음',
    'stock_reference_recorded':'순정 복귀 대조 자료 확보',
    'stock_navigation':'순정 지도·경로 안내 정상',
    'radio_dmb_usb':'FM·DMB·USB 전환 정상',
    'bt_a2dp_hfp':'Bluetooth 음악·통화·복귀 정상',
    'reboot':'재부팅 후 정상 동작',
    'user_settings_match':'사용자 설정을 기준선과 항목별 대조',
    'navigation_preferences':'경로 안내선 종류·안내 음량·지도 배율 설정 일치',
    'saved_locations':'등록지·최근 목적지의 항목과 접근 동작 일치',
    'radio_and_volume':'FM 프리셋·마지막 소스·음량 설정 일치',
    'paired_devices':'기존 BT 등록 목록 유지·동일 기기 재연결',
    'display_and_clock':'미등 연동·화면 밝기·시각 설정 유지',
    'aa_auth_display_touch':'AA 인증·영상·터치 정상',
    'audio_guidance':'음악과 안내음 동시 출력 정상',
    'aa_reverse_return':'AA 음악 중 후방 왕복 5회 이상 정상',
    'aa_radio_return':'AA와 순정 라디오 왕복 정상',
    'exit_reconnect':'정상 종료·물리 재연결 확인',
    'stock_app_only':'순정 APP 119개 일치·추가 4개 없음',
    'no_update_prompt':'업데이트 요청 없음·마커 해제 확인',
    'stock_recovery_verified':'순정 복원 후 전체 기능 대조 완료',
}


def render():
    forms={p:template(p) for p in PHASE}
    if set(PAGES)!=set(PHASE) or set(LABELS)!=set().union(*(f['observations'] for f in forms.values())):
        raise ValueError('worksheet and verifier differ')
    data=json.dumps(dict(forms=forms,pages=PAGES,labels=LABELS),ensure_ascii=False).replace('<',r'\u003c')
    page=Path(__file__).with_suffix('.html').read_text(encoding='utf-8')
    if page.count('/*SCHEMA86*/')!=1:
        raise ValueError('worksheet marker')
    return page.replace('/*SCHEMA86*/',data).encode('utf-8')
