"""Small offline operator summary. Use only the reviewer's fixed fields, never the raw log."""
from oasis86_sheet import LABELS

EXPLAIN={
    'install_marker_present_or_unknown':'업데이트 마커 존재 또는 확인 불가. 매체 교체·재기동 금지',
    'utc_invalid_or_unset':'본체 시각 미확인. 날짜·시간원과 시각 유지 확인',
    'inconsistent_clock':'시각 역행 또는 시간 기록 이상',
    'screen_unconfirmed':'보고된 화면 크기와 유효 표시 영역 확인 필요',
    'incomplete_or_wrong_phase_inventory':'현재 단계의 APP 목록 또는 해시 불일치',
    'low_available_ram':'가용 RAM 부족',
    'no_interval_clock':'성능 측정 기준 시계 미확인',
    'worksheet_required':'해당 단계 점검표 미제출',
    'worksheet_invalid':'단계별 점검표가 없거나 형식·단계 불일치',
    'check_benchmarks_and_physical_evidence':'실물 동일성·시각·기능별 전후 자료와 SW·AAC 성능 확인 필요',
    'AAC_missing':'AAC 측정 누락',
    'SW_missing':'영상 복호 측정 누락',
    'SW_incomplete_kit':'SW 실행 파일과 동봉물 대조 누락',
    'AAC_incomplete_kit':'AAC 실행 파일과 동봉물 대조 누락',
    'SW_timer_mismatch':'SW와 순정 진단의 시간 측정 주파수 불일치',
    'AAC_timer_mismatch':'AAC와 순정 진단의 시간 측정 주파수 불일치',
    'SW_memory_mismatch':'SW 가용 메모리가 본체 전체 RAM보다 큼',
    'AAC_memory_mismatch':'AAC 가용 메모리가 본체 전체 RAM보다 큼',
    'AAC_deadline_review':'AAC 프레임 시간 초과 있음',
    'duplicate_gate_snapshot':'앞 단계의 로그 재사용',
    'time_order_uncertain':'진단 순서가 모호하거나 시간이 역행함',
    'device_geometry_changed':'단계별 장치 사양이 다름',
    'incomplete_device_geometry':'장치 사양 기록 누락',
    'app_capacity_unknown':'APP 볼륨 여유 공간을 확인할 수 없습니다',
    'app_capacity_changed':'동일 APP 구성에서 공간 변화 감지. 추가 쓰기 없이 파일 배치와 할당 상태 점검',
    'independent_service_evidence_and_user_approval_required':'독립 복구 증빙과 사용자 승인 필요',
    'check_individual_observations_clock_and_vehicle_identity':'단계별 점검표·실제 기기·시각 직접 대조 필요',
}


def reason(name):
    key,_,state=name.rpartition('_')
    if key in LABELS and state in ('UNKNOWN','FAIL'):
        return ('이상' if state=='FAIL' else '미확인')+' · '+LABELS[key]
    return EXPLAIN.get(name,'세부 기록 확인 필요')


def mib(n):
    return '미확인' if n is None else f'{n/(1<<20):,.2f} MiB'


def brief(result):
    if result.get('installation')!='HOLD':
        raise ValueError('unexpected review status')
    state=result.get('decision')
    if state not in (None,'STOP','TECHNICAL_REVIEW_ONLY'):
        raise ValueError('unexpected decision')
    head={'STOP':'중단', 'TECHNICAL_REVIEW_ONLY':'기술 검토만 가능',None:'단일 자료 대조'}[state]
    lines=[f'{head}   /   차량 설치·물리 DSP·원격 실행 보류']
    if result.get('phase'):
        lines.append('단계  '+result['phase'])
    if 'stopped_at' in result:
        lines.append('최초 중단 단계  '+result['stopped_at'])
    for name in result.get('blockers',[]):
        lines.append(' · '+reason(name)+' ['+name+']')
    if 'media' in result:
        lines.append('PC 진단 구성  '+'  '.join(f'{k} {v}개' for k,v in result['media'].items()))
        lines.append('PC 패키지  '+'  '.join(f"{k} {v['files']}개" for k,v in result['packages'].items()))
        lines.append('실물 USB와 차량을 검사하지 않았습니다.')
    if 'inventory_history' in result:
        lines.append('대조한 이력  '+' → '.join(result['inventory_history']))
        for item in result.get('space_changes',()):
            lines.append(f"공간 대조  {item['reference']} → {item['stage']}  "
                         f"전체 여유 {item['free_delta']:+,} B  가용 {item['available_delta']:+,} B")
        if result.get('space_changes'):
            lines.append('용량이 같아도 FAT 사본 일치나 미연결 할당 부재는 보장되지 않습니다.')
        if result.get('worksheet_history'):
            lines.append('단계별 점검표  '+' → '.join(result['worksheet_history']))
    if 'verified' in result:
        inv=result['verified']
        lines.append(f"APP 해시 일치  {inv['files']}개  {inv['bytes']:,} B   /   설정과 동작은 별도")
    g=result.get('gate',{})
    if g.get('memory'):
        cpu=g.get('cpu',{})
        lines.append('CE CPU  '+'  '.join(f'{k} {cpu.get(k,"?")}' for k in ('arch','type','count','level','revision')))
        lines.append('실제 SoC 리비전·클럭 미확인   /   본체 UTC 동기화 별도 확인')
        lines.append('RAM 가용 / 전체  '+mib(g['memory'].get('available'))+' / '+mib(g['memory'].get('physical')))
        for drive in ('DiskA','DiskA2','DiskA3','DiskB'):
            m=g['volumes'].get(drive,{})
            lines.append(f"{drive}  가용 {mib(m.get('available'))} / 전체 {mib(m.get('total'))}  블록 {m.get('block','?')} B")
        lines.append('USB 연결과 전력 안정성은 별도 확인')
    bench=result.get('benchmark')
    sw=result.get('SW_combined_ms',{})
    aac=result.get('AAC')
    if bench=='SW':
        sw={s['codec']:s['decode_plus_conversion_ms'] for s in result['result']['sessions']}
    if bench=='AAC':
        aac=result['result']
    if sw:
        lines.append('복호 + 변환  ms/장   기존 → 개선   /   표시·USB 동시 부하 제외')
        for codec,row in sw.items():
            lines.append(f"{codec}  UYVY {row['uy0']} → {row['uy1']}   RGB565 {row['rgb0']} → {row['rgb1']}")
    if aac:
        for mode in ('RAW','ADTS'):
            m=aac[mode]
            lines.append(f"{mode}  평균 {m['mean_ms']} ms   최장 {m['worst_ms']} ms   시간 초과 {m['over_frame_duration']} / 96")
        lines.append('PCM 데이터 일치 검사   /   실제 재생·안내음 혼합 제외')
    full=result.get('kit_files_verified')
    for k,v in (full.items() if type(full)==dict else [(bench,full)]):
        if k:
            lines.append(k+('  실행 파일과 동봉물 대조' if v else '  로그만 대조. 실행본 별도 확인 필요'))
    return '\n'.join(lines)
