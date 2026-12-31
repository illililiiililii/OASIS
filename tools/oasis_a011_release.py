"""A011 PC APP geometry from pinned payloads. All counts are 512-byte clusters."""
SAME_LAYOUT_10=('A011-R10','A011-R11','A011-R12')


def expected_chains(version):
    if version not in ('A011-R1','A011-R2','A011-R3','A011-R4','A011-R5','A011-R6','A011-R7','A011-R8','A011-R9',*SAME_LAYOUT_10):
        raise ValueError('incomplete A011 revision evidence')
    counts={'i30aa.exe':32,'i30ddraw.dll':15,'i30nav.dll':66 if version in SAME_LAYOUT_10 else 65 if version in ('A011-R6','A011-R7','A011-R8','A011-R9') else 63,
            'i30usb.dll':497 if version in SAME_LAYOUT_10 else 495 if version in ('A011-R8','A011-R9') else 494 if version=='A011-R7' else 493,'i30sf9.dll':3346,'i30lc50.dll':1767}
    return {'/application/navi/'+k:n for k,n in counts.items()}


def require_chains(version,events):
    expected=expected_chains(version)
    if (not isinstance(events,dict) or set(events)!=set(expected) or
            any(not isinstance(events[k],dict) or type(events[k].get('clusters')) is not int
                or events[k]['clusters']!=count for k,count in expected.items())):
        raise ValueError('incomplete A011 release by file')
