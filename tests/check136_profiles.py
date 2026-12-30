"""Only explicitly supported combinations can enter a private measured trial."""
PREFIX='mtls89renderExternal104WaitPresentWorkerVoiceRefillDeepCommitPrimeScanSerialQueue'
PROFILES={'Packet':('packet136',False),'Combined':('ninepacket139',True),'Lease':('lease141',True),'Ten':('ten143',False),'Fair':('fair144',True),'Recycle':('recycle147',True),'Look':('look149',True),'Burst':('ten143',False),'Last':('ten143',False),'Bound':('boundary151',False),'Wide':('long152',False),'Slice':('slice154',False),'Front':('long152',False),'Lead':('slice154',False)}


def validate(extra,queue,nine):
    if extra and (not queue or extra not in PROFILES or PROFILES[extra][1] is not nine):
        raise ValueError('unknown private queue variant')


PANEL142=PREFIX+'NinePanel'
PANEL145=PREFIX+'TenPanel'
PANEL159=PREFIX+'View'


def variant(tag):
    for prefix,key,flow in ((PANEL142,'Panel','lease141'),(PANEL145,'TenPanel','ten143'),(PANEL159,'View','slice154')):
        if not tag.startswith(prefix):continue
        number=tag[len(prefix):]
        if not number.isascii() or not number.isdecimal():
            raise ValueError('numbered PC63 lease trials only')
        return key,flow
    for label,(flow,nine) in PROFILES.items():
        prefix=PREFIX+('Nine' if nine else '')+label
        if tag.startswith(prefix):
            number=tag[len(prefix):]
            if not number.isascii() or not number.isdecimal():
                raise ValueError('numbered trials only')
            return label,flow
    return '',None
