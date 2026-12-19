"""Exercise the pinned device DLL through TLS, AAP and video with modeled WaveOut."""
from hashlib import sha256
import json
import os
from pathlib import Path
import ssl
import struct
from measure_ce_pipeline import Bench, ce, test_identity
from oasis32_package import AFTER, DEST


class Mixed(Bench):
    outbound_channels = (0, 1, 3, 4, 6)

    def __init__(self, *args):
        super().__init__(*args)
        self.optional_channels.append(6)
        self.wave_opened = False
        self.accepted = []
        self.credits = []
        self.wave_slots = set()

    local_handle = 0x7aac
    local_open = False
    user_exit = False
    requested = False
    replied = False

    retired = False

    def EventModify(self, handle, operation, *args):
        if handle == 3 and self.user_exit:
            assert operation == 3 and self.replied and not self.retired
            self.retired = True
            return 1
        return super().EventModify(handle, operation, *args)

    def end_video(self):
        if not self.user_exit:
            return super().end_video()
        self.requested = True


    def CreateEventW(self, attrs, manual, initial, name, *args):
        if name and self.text(name).endswith('.LocalExit'):
            assert manual and not initial and not self.local_open
            self.local_open = True
            self.event_error = 0
            return self.local_handle
        return super().CreateEventW(attrs, manual, initial, name, *args)

    def WaitForSingleObject(self, h, timeout, *args):
        if h == self.local_handle:
            assert self.local_open and timeout == 0
            return 0 if self.requested else 258
        return super().WaitForSingleObject(h, timeout, *args)

    def CloseHandle(self, h, *args):
        if h == self.local_handle:
            assert self.local_open
            self.local_open = False
            return 1
        return super().CloseHandle(h, *args)

    def GetFileAttributesW(self, path, *args):
        if self.text(path) == r'\DiskA3\i30-aa-usb-audio.opt':
            return 0x80
        return super().GetFileAttributesW(path, *args)

    def InterlockedCompareExchange(self, addr, value, expected, *_):
        old = self.word(addr)
        if old == expected:
            self.put(addr, value)
        return old

    def InterlockedExchange(self, addr, value, *_):
        old = self.word(addr)
        self.put(addr, value)
        return old

    def waveOutOpen(self, handle, device, fmt, callback, instance, flags, *_):
        assert device == 0xffffffff and not callback and not instance
        assert struct.unpack('<HHIIHH', self.cpu.mem_read(fmt, 16)) == (1,2,48000,192000,4,16)
        if flags == 1:
            self.playback_queries += 1
            return 0
        assert not self.wave_opened and flags == 0
        self.put(handle, 0x4321)
        self.wave_opened = True
        return 0

    def LocalFree(self, handle, *_):
        if handle == getattr(self, 'playback_base', None):
            # LMEM_ZEROINIT is an allocation flag. This exact WAVEHDR owner
            # contains PCM, not the TLS allocation checked by the base class.
            size, mapped, zero_init = self.allocations[handle]
            assert zero_init and size == 20+self.slot_count*(32+3840)+8
            assert not self.wave_opened and not self.wave_slots
            assert self.word(handle) == self.word(handle+8) == 0
            assert bytes(self.cpu.mem_read(handle+size-8,8)) == bytes(8)
            self.cpu.mem_unmap(handle, mapped)
            del self.allocations[handle]
            self.playback_base = None
            return 0
        return super().LocalFree(handle)

    def waveOutPrepareHeader(self, dev, hdr, size, *_):
        assert self.wave_opened and dev == 0x4321 and hdr not in self.wave_slots and size == 32
        base = hdr-20-32*len(self.wave_slots)
        assert base in self.allocations and self.word(base)==dev
        assert len(self.wave_slots)<self.slot_count
        assert self.word(hdr)==base+20+32*self.slot_count+3840*len(self.wave_slots)
        self.playback_base = base
        self.wave_slots.add(hdr)
        self.put(hdr+16, 2)
        return 0

    def waveOutWrite(self, dev, hdr, size, *_):
        assert dev == 0x4321 and hdr in self.wave_slots and self.word(hdr+4) == 3840
        self.accepted.append(bytes(self.cpu.mem_read(self.word(hdr),3840)))
        self.put(hdr+16,3)
        return 0

    def waveOutReset(self, dev, *_):
        assert dev == 0x4321 and self.wave_opened
        return 0

    def waveOutUnprepareHeader(self, dev, hdr, size, *_):
        assert dev == 0x4321
        self.wave_slots.remove(hdr)
        self.put(hdr+16,0)
        return 0

    def waveOutClose(self, dev, *_):
        assert dev == 0x4321 and self.wave_opened and not self.wave_slots
        self.wave_opened = False
        return 0

    def video_reply(self, flags, message):
        if message[:2]==bytes([128,8]):
            self.focus_history.append((message[3],message[5]))
            if len(self.focus_history)>1:
                assert self.focus_history==[(1,1),(1,0)]
                return
        super().video_reply(flags,message)

    def send_video(self, index):
        super().send_video(index)
        if index == 1:
            self.service_frame(bytes([128,2]),6)
            self.service_frame(bytes(10)+self.music,4)

    def dispatch_secure(self, channel, flags, message):
        if self.requested and not channel and message == bytes([0,15,8,1]):
            assert flags == 11 and not self.replied and not self.wave_opened
            self.replied = True
            self.service_frame(bytes([0,16]))
            return
        if not channel and message == bytes([0,19,8,6,16,0]):
            self.service_frame(bytes([0,7,8,0,16,4]),4,4)
            return
        if channel in (4,6):
            if message == bytes([0,8,8,0]):
                self.service_frame(bytes([128,0,8,1]),channel)
            elif message[:2] == bytes([128,3]):
                self.service_frame(bytes([128,1,8,channel+6,16,0]),channel)
                if channel == 4:
                    self.service_frame(bytes([0,7,8,0,16,6]),6,4)
                else:
                    self.service_frame(bytes(10)+self.music,4)
                    self.service_frame(bytes(10)+self.guide,6)
            else:
                assert message == bytes([128,4,8,channel+6,16,1]), message
                self.credits.append(channel)
                if len(self.credits)==2:
                    self.service_frame(bytes([0,7,8,0,16,3]),3,4)
            return
        return super().dispatch_secure(channel,flags,message)


def session(tones=False, av=False, a005=False, a006=False, user_exit=False, rear=False, utc=False):
    if not __debug__: raise ValueError('assertions required')
    from oasis32_av import NEW, DRIVER
    dll = DEST.parent/('mix5-worker' if av else 'mix-worker')/'i30usb.dll'
    expected_driver=NEW[DRIVER] if av else AFTER
    if utc:
        if av or a005 or a006 or rear:
            raise ValueError('Choose one pinned DLL')
        from oasis35_package import DLL, PIN
        dll, expected_driver = DLL, PIN
    if a006 or rear:
        if av or a005 or (a006 and rear):
            raise ValueError('Conflicting DLLs')
        from oasis34_package import ROOT, NEW as CURRENT
        dll, expected_driver = ROOT.parent/'join-worker/i30usb.dll', CURRENT[DRIVER]
        if rear:
            from oasis34_package import REAR
            dll, expected_driver = ROOT.parent/'probe9-worker/i30usb.dll', REAR[DRIVER]
    if a005:
        if av:
            raise ValueError('Choose one pinned device DLL')
        from oasis33_package import PIN, BINARY
        dll, expected_driver = BINARY, PIN
    assert sha256(dll.read_bytes()).hexdigest()==expected_driver
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    frames=[f for f,_ in ce.stress_frames(30,12,motion=True)]
    with test_identity(Path('C:/Program Files/Git/usr/bin/openssl.exe')) as (cert,key,peer):
        pem=cert.read_bytes()
        pin=sha256(ssl.PEM_cert_to_DER_cert(pem.decode())).hexdigest().encode()
        files={'i30-aare-ca.pem':pem,'i30-aare-client.pem':pem,
               'i30-aare-client-key.pem':key.read_bytes(),'i30-aare-peer-sha256.txt':pin+b'\r\n'}
        g=Mixed(dll,files,peer,frames,False,False)
        if user_exit:
            assert a006 or rear or utc
            g.user_exit=True
        g.slot_count=4 if av or a005 or a006 or rear or utc else 3
        if tones:
            from test_terra_duck_wire import tone, pcm_bytes, interleave, interpolation, toward_zero
            mono=tone(48000,960,650,1200)
            voice=tone(16000,323,1300,900)[3:]
            g.music=interleave(mono,mono)
            g.guide=pcm_bytes(voice)
            expected=pcm_bytes(toward_zero(a,4)+b for a,b in zip(mono,interpolation(voice)) for _ in range(2))
        else:
            g.music=struct.pack('<hh',20000,-20000)*960
            g.guide=struct.pack('<h',6000)*320
            expected=struct.pack('<hh',11000,1000)*960
        g.attach()
        assert g.authenticated and (g.replied if user_exit else g.closed_gracefully) and g.input_bound
        if user_exit:
            assert g.retired and g.debug.count('OASIS authenticated GOODBYE reply.') == 1, g.debug[-7:]
        assert g.video_acks==g.projected==len(frames)
        assert [e[:3] for e in g.touch_reports]==list(g.gesture)
        assert not g.local_open and not g.wave_opened and not g.wave_slots and not g.allocations and not any(g.stack)
        assert all(row[2] for row in g.handles.values())
        assert g.playback_queries==1 and sorted(g.credits)==[4,4,6]
        assert g.accepted==[expected,g.music], [struct.unpack('<hh',b[:4]) for b in g.accepted]
        if tones:
            return g.accepted[0]
        print(json.dumps(dict(dll=expected_driver, channels=[v.id for v in g.services.channels], frames=g.projected,local_reply=g.replied,
                              focus=g.focus_history,touches=len(g.touch_reports), credits=g.credits, peak=g.peak_bytes,
                              output=sha256(expected).hexdigest(),physical=False)))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--av', action='store_true')
    parser.add_argument('--a005', action='store_true')
    parser.add_argument('--a006', action='store_true')
    parser.add_argument('--rear', action='store_true')
    parser.add_argument('--utc', action='store_true')
    parser.add_argument('--user-exit', action='store_true')
    args = parser.parse_args()
    session(av=args.av, a005=args.a005, a006=args.a006,user_exit=args.user_exit,rear=args.rear,utc=args.utc)
