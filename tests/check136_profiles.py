"""Only explicitly supported combinations can enter a private measured trial."""
PREFIX='mtls89renderExternal104WaitPresentWorkerVoiceRefillDeepCommitPrimeScanSerialQueue'
PROFILES={'Packet':('packet136',False),'Combined':('ninepacket139',True),'Lease':('lease141',True),'Ten':('ten143',False)}


def validate(extra,queue,nine):
    if extra and (not queue or extra not in PROFILES or PROFILES[extra][1] is not nine):
        raise ValueError('unknown private queue variant')


PANEL142=PREFIX+'NinePanel'


def variant(tag):
    if tag.startswith(PANEL142):
        number=tag[len(PANEL142):]
        if not number.isascii() or not number.isdecimal():
            raise ValueError('numbered PC63 lease trials only')
        return 'Panel','lease141'
    for label,(flow,nine) in PROFILES.items():
        prefix=PREFIX+('Nine' if nine else '')+label
        if tag.startswith(prefix):
            number=tag[len(prefix):]
            if not number.isascii() or not number.isdecimal():
                raise ValueError('numbered trials only')
            return label,flow
    return '',None
