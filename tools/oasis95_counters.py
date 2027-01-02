"""Opt-in virtual R17 field counters. Do not persist the marker or any console bytes."""
import re

MARKER='/i30-aa-diagnostics.opt'
TAG=re.compile(rb'(?<![0-9])([0-9]{1,10}) (aa_audio_focus|perf_ms_frames|decode_calls_ms|'
               rb'display_dropped_suppressed|system_busy_ms_ram_free|music_stop|music_start|music_wait_start|'
               rb'waveout_error|waveout_close|projection_exit|video_focus|local_goodbye|video_packet_error|'
               rb'pcm_rx_queued_bytes|pcm_busy_unfocused_bytes|projection_cleanup|'
               rb'presentation_max_ms|video_bytes_ack_ms) ([0-9]{1,10}) ([0-9]{1,10})\r?\n')


def opt_in(mount,image,parts,sectors):
    first,last=parts[2]['lba']
    local=sectors.copy()
    with mount(image,parts,local,2,True) as fs:
        if fs.exists(MARKER):
            raise ValueError('pre-existing diagnostic preference')
        fs.writebytes(MARKER,b'')
    if not sectors.keys()<=local.keys() or any(not first<=k<=last and sectors.get(k)!=v
                                              for k,v in local.items()):
        raise ValueError('unexpected diagnostic partition')
    with mount(image,parts,local,2) as fs:
        if not fs.isfile(MARKER) or fs.readbytes(MARKER)!=b'':
            raise ValueError('field preference')
    return local


class Counters:
    """Absolute offsets into the append-only UART. Never return raw input."""
    def __init__(self):
        self.end=0

    def read(self,uart):
        stop=len(uart)
        if stop<self.end:
            raise ValueError('truncated trace')
        if stop==self.end:
            return ()
        prior=self.end
        self.end=stop
        result=[]
        for m in TAG.finditer(uart,max(0,prior-128),stop):
            if m.end()<=prior:
                continue
            tick,key,a,b=m.groups()
            values=int(tick),int(a),int(b)
            if max(values)<=0xffffffff:
                result.append((key.decode('ascii'),*values))
        return result
