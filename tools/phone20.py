"""OASIS private ARM/USB isolation bench. Never log frames or credentials."""
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from time import monotonic, sleep
import argparse
import json
import os
import ssl
from verify_ff10 import ce, Native, BASE, WORK
from i30_receiver.cli import libusb_path
from i30_receiver.transport import GD13MY_ACCESSORY_IDENTITY, request_aoa, Timeout, TransportError, InterfaceNotReady
from i30_receiver.usb_pc import PyUsb

DLL = WORK/'oasis-phone19c/return16/isolated-field-diagnostic-batch/i30usb.dll'
DIGEST = 'd3521872ffca4826ab0ca6367f76e13388e48ddf9dd8048cdbc166f07bc3e399'
IMAGE = WORK/'accel11-usb/contiguous/phone.img'
Samsung = (0x04e8, 0x6860)
Accessory = (0x18d1, 0x2d01)


def bench_files():
    from ce9_stage_probe import PyFatFS
    with IMAGE.open('rb') as source:
        import hashlib
        if hashlib.file_digest(source, 'sha256').hexdigest() != 'a3628e5840215b24ce104cd932ded76ae2eda59ea7439144583db6eb10754a06':
            raise ValueError('unexpected fixture')
    with PyFatFS(str(IMAGE), offset=1048576, read_only=True) as fs:
        files = {name: fs.readbytes('/Application/NAVI/'+name) for name in
                 ('i30-aare-ca.der','i30-aare-client.pem','i30-aare-client-key.pem','i30-aare-peer-sha256.txt')}
    files.update({'i30-aa-diagnostics.opt':b'1','i30-aa-accel.opt': b'D'})
    return files


class Direct(Native):
    gesture = ()
    timeout_us = 75000000
    instruction_limit = 1800000000
    local = retired = False
    pending_read = None
    error = None
    overlay = None

    def __init__(self, files, pictures):
        self.started = monotonic()
        # Parent's unused synthetic peer has no data path. All bulk IO goes to WinUSB.
        super().__init__(DLL, files, ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER), [b'unused'],False,False)
        self.mode, self.hashes, self.cpu_frames = 'planar', [], []
        self.pictures = pictures
        self.trace = []
        self.timeline = []
        self.hides = self.hide_due = self.restore_due = 0
        self.mount()

    def OutputDebugStringW(self, msg, *_):
        result = super().OutputDebugStringW(msg)
        label = self.debug[-1]
        if 'projection yielded' in label or 'projection resumed' in label or 'OASIS16' in label:
            self.timeline.append((self.GetTickCount(), label))
        return result

    def SendMessageW(self, *args):
        assert not self.camera_active
        ok = super().SendMessageW(*args)
        if ok:
            self.timeline.append((self.GetTickCount(), 'present'))
            if self.hides and self.projected % self.pictures == 0:
                self.hide_due = self.GetTickCount() + 10
        return ok

    def GetTickCount(self, *_):
        return int((monotonic()-self.started)*1000)

    def Sleep(self, ms, *_):
        sleep(min(ms,20)/1000)
        return 0

    def CreateEventW(self, attrs, manual, initial, name, *_):
        if name and self.text(name).endswith('.USB.LocalExit'):
            assert not self.local and manual and not initial
            self.event_error = 0
            self.local = True
            return 0x1919
        return super().CreateEventW(attrs, manual, initial, name)

    def WaitForSingleObject(self, handle, ms, *_):
        if handle == 0x1919:
            now = self.GetTickCount()
            if self.hide_due and now >= self.hide_due:
                self.hide_due = 0
                self.camera_active = True
                self.restore_due = now + 700
                self.timeline.append((now,'hide'))
            elif self.restore_due and now >= self.restore_due:
                self.camera_active = False
                self.restore_due = 0
                self.hides -= 1
                self.timeline.append((now,'restore'))
                self.restore_at = self.projected
            return 0 if not self.hides and self.projected >= getattr(self,'restore_at',0)+self.pictures else 258
        if handle == 3 and (self.retired or self.GetTickCount() > 45000):
            return 0
        return super().WaitForSingleObject(handle, ms)

    def EventModify(self, handle, op, *_):
        if handle == 3:
            assert op == 3
            self.retired = True
            return 1
        return super().EventModify(handle, op)

    def CloseHandle(self, handle, *_):
        if handle == 0x1919:
            self.local = False
            return 1
        return super().CloseHandle(handle)

    def GetLocalTime(self, addr, *_):
        from datetime import datetime
        from struct import pack
        t = datetime.now()
        self.cpu.mem_write(addr,pack('<8H',t.year,t.month,t.isoweekday()%7,t.day,t.hour,t.minute,t.second,t.microsecond//1000))
        return 0

    def waveInOpen(self, *args):
        # Model the WinCE format query only, never acquire a PC microphone.
        assert super().waveInOpen(*args) == 32
        return 0

    def bulk(self, pipe, callback, context, flags, size, data, physical):
        assert not (callback or context or physical) and 0 < size <= 8192
        if flags & 128:
            assert pipe == 0x81 and self.pending_read is None
            handle = self.issue(0)
            self.pending_read = handle, size, data
            return handle
        assert pipe == 1
        try:
            self.link.write(bytes(self.cpu.mem_read(data,size)), 1500)
            self.trace.append(('out',size,self.GetTickCount()))
            return self.issue(size)
        except TransportError as exc:
            self.error = ('out',type(exc).__name__,exc.native_error)
            return 0

    def complete(self, handle, *_):
        if not self.pending_read or handle != self.pending_read[0]:
            return 1
        _, size, address = self.pending_read
        try:
            part = self.link.read(15,size=size)
        except Timeout:
            return 0
        except TransportError as exc:
            self.error = ('in',type(exc).__name__,exc.native_error)
            part = b''
        assert len(part) <= size
        if part:
            self.cpu.mem_write(address, part)
        self.trace.append(('in',len(part),self.GetTickCount()))
        self.transfers[handle] = len(part)
        self.pending_read = None
        return 1

    def close_transfer(self, handle, *_):
        if self.pending_read and self.pending_read[0] == handle:
            self.pending_read = None
        return super().close_transfer(handle)

    def trial(self, link):
        self.link = link
        self.started = monotonic()
        self.attach()
        assert self.run(self.entry,(BASE,0,0)) == 1
        assert not (self.allocations or self.transfers or self.pipes or self.loaded or self.local or self.pending_read)
        stages = [s for s in ('ClientHello sent','authenticated service discovery completed',
                  'FF10: first 800x480','FF10: DD accepted I420','FF10: closed')
                  if any(s in line for line in self.debug)]
        import re
        markers=[line for line in self.debug if re.fullmatch(r'\d+ [a-z_0-9]+ \d+ \d+|OASIS(1[5679]) [a-zA-Z0-9 :_]+|FF10: [a-zA-Z0-9 ]+',line)]
        print(json.dumps(dict(markers=[x for x in markers if any(y in x for y in ('route_', 'OASIS16', 'local_', 'projection_exit', 'usb_auth_end','usb_accessory_end'))], last_transfers=self.trace[-6:])), flush=True)
        return dict(stages=stages, presented=self.projected, retired=self.retired,
                    error=self.error, io=self.trace[:3], transfers=len(self.trace), ms=self.GetTickCount())


def recovery_times(timeline, expected):
    state = 'initial'
    delays = []
    start = None
    for tick, event in timeline:
        if event == 'hide':
            assert state == 'live'
            state = 'hidden'
        elif 'projection yielded' in event:
            assert state == 'hidden'
            state = 'yielded'
        elif event == 'restore':
            assert state == 'yielded'
            start = tick
            state = 'waiting'
        elif 'projection resumed' in event:
            assert state in ('initial', 'waiting')
            state = 'grant'
        elif event == 'OASIS16 START request':
            assert state == 'grant'
            state = 'ready'
        elif event == 'present':
            assert state in ('live','ready')
            if state == 'ready' and start is not None:
                delays.append(tick-start)
            state = 'live'
    assert state == 'live' and len(delays) == expected
    return delays


def acquire(backend, port, initial):
    until = monotonic()+12
    while monotonic()<until:
        rows = [d for d in backend.devices() if d.port == port]
        if len(rows)>1:
            raise ValueError('ambiguous port')
        if rows:
            d, = rows
            pair = d.vendor,d.product
            if d.mass_storage or pair not in (Samsung,Accessory):
                raise ValueError('unexpected device')
            if initial:
                if pair != Samsung:
                    raise ValueError('start from normal Samsung mode')
                request_aoa(backend,d,replace(GD13MY_ACCESSORY_IDENTITY,manufacturer='Hyundai'))
                initial=False
            elif pair == Accessory:
                try:
                    return backend.open_accessory(d,release_libusb=True)
                except InterfaceNotReady:
                    pass
        sleep(.15)
    raise Timeout('AOA enumeration timeout')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--port',choices=['1-1'],required=True)
    parser.add_argument('--handle',choices=['hold','reopen','external'],required=True)
    parser.add_argument('--cycles',type=int,default=10)
    parser.add_argument('--frames',type=int,default=4)
    parser.add_argument('--hide', type=int, choices=range(11), default=0)
    args=parser.parse_args()
    if not __debug__ or not 1<=args.cycles<=20 or not 1<=args.frames<=30 or sha256(DLL.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('unsafe configuration')
    ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    files=bench_files()
    backend=PyUsb(libusb_path())
    link=None
    try:
        for index in range(args.cycles):
            guest=Direct(files,args.frames)
            guest.hides=args.hide
            if not link:
                link=acquire(backend,args.port,index==0)
            row=guest.trial(link)
            if args.hide:
                print(json.dumps(guest.timeline), flush=True)
                recovery_times(guest.timeline, args.hide)
            print(json.dumps(dict(cycle=index+1, handle=args.handle,interface=link.interface_number,
                                  endpoints=[link.input_endpoint,link.output_endpoint],**row)),flush=True)
            if not row['retired'] or row['presented']<args.frames or len(row['stages'])!=5 or row['error']:
                raise SystemExit(1)
            if args.handle!='hold':
                link.close()
                link=None
            del guest
            import gc
            gc.collect()
            if args.handle=='external' and index+1 < args.cycles:
                # External test fixture only. Wait for a real detach/MTP transition.
                # Never initiate a platform reset in the receiver.
                end=monotonic()+75
                while monotonic()<end:
                    port=[d for d in backend.devices() if d.port==args.port]
                    if port and (port[0].vendor,port[0].product)==Samsung:
                        break
                    if port and (port[0].vendor,port[0].product)!=Accessory:
                        raise ValueError('unexpected replacement')
                    sleep(.25)
                else:
                    raise Timeout('no external re-enumeration')
                sleep(2)
                link=acquire(backend,args.port,True)
            sleep(1)
    finally:
        if link:
            link.close()


if __name__=='__main__':
    main()
