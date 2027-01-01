"""A011 PC APP geometry from pinned payloads. All counts are 512-byte clusters."""
SAME_LAYOUT_13=('A011-R13','A011-R14')
SAME_LAYOUT_10=('A011-R10','A011-R11','A011-R12')


def expected_total(version):
    # Check the aggregate separately from the allocation of each file.
    if version in SAME_LAYOUT_13:return 5724
    if version in SAME_LAYOUT_10:return 5723
    if version in ('A011-R8','A011-R9'):return 5720
    if version=='A011-R7':return 5719
    if version=='A011-R6':return 5718
    if version in ('A011-R1','A011-R2','A011-R3','A011-R4','A011-R5'):return 5716
    raise ValueError('incomplete A011 revision evidence')


def expected_chains(version):
    if version not in ('A011-R1','A011-R2','A011-R3','A011-R4','A011-R5','A011-R6','A011-R7','A011-R8','A011-R9',*SAME_LAYOUT_13,*SAME_LAYOUT_10):
        raise ValueError('incomplete A011 revision evidence')
    counts={'i30aa.exe':32,'i30ddraw.dll':15,'i30nav.dll':66 if version in (*SAME_LAYOUT_10,*SAME_LAYOUT_13) else 65 if version in ('A011-R6','A011-R7','A011-R8','A011-R9') else 63,
            'i30usb.dll':498 if version in SAME_LAYOUT_13 else 497 if version in SAME_LAYOUT_10 else 495 if version in ('A011-R8','A011-R9') else 494 if version=='A011-R7' else 493,'i30sf9.dll':3346,'i30lc50.dll':1767}
    if sum(counts.values())!=expected_total(version):raise ValueError('inconsistent A011 geometry')
    return {'/application/navi/'+k:n for k,n in counts.items()}


SIDE93='/application/navi/oasisav.gcf'


def require_side93(events):
    """No six-file fallback for the RB-preserving virtual update."""
    previous=expected_chains('A011-R14')
    if not isinstance(events,dict) or set(events)!=set(previous)|{SIDE93}:
        raise ValueError('missing R15 release evidence')
    item=events[SIDE93]
    if not isinstance(item,dict) or type(item.get('clusters')) is not int or item['clusters']!=33498:
        raise ValueError('wrong R15 resource allocation')
    require_chains('A011-R14',{p:events[p] for p in previous})


def require_chains(version,events):
    expected=expected_chains(version)
    if (not isinstance(events,dict) or set(events)!=set(expected) or
            any(not isinstance(events[k],dict) or type(events[k].get('clusters')) is not int
                or events[k]['clusters']!=count for k,count in expected.items())):
        raise ValueError('incomplete A011 release by file')
