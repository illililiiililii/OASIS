"""OASIS PC-only ARM USB test with an approved private handset, no ADB or reset."""
from hashlib import sha256
from pathlib import Path
from time import sleep
import json
import os
import phone20 as p
from oasis26_package import LAB

DRIVER=LAB/'release-worker/i30usb.dll'
PIN='3427397e1cca1be709939ccc09f3aebdd4a84da308404cfe8aea63003f9d5ed3'


class Device(p.Direct):
    handoff_limit=128  # Live frames are independent of the dummy peer's one-item list.

    def CeGenRandom(self,size,output,*_):
        self.cpu.mem_write(output,os.urandom(size))
        return 1

    def IsProcessorFeaturePresent(self, *_):
        return 0

    def mount(self):
        # No FFmpeg PE, PC decoder, synthetic image input or display override.
        self.pixels=sha256()

    def LoadLibraryW(self, *args):
        raise AssertionError('Unexpected extra DLL')

    def WaitForSingleObject(self,handle,ms,*rest):
        # The device build has no experimental LocalExit event. Model the
        # navigation window's cancellation via the existing Gate instead.
        if handle==3 and not self.retired and not self.grace:
            now=self.GetTickCount()
            if self.hides and not self.camera_active and self.projected>=self.pictures:
                self.camera_active=True
                self.restore_due=now+700
                self.timeline.append((now,'hide'))
            elif self.camera_active and now>=self.restore_due:
                self.camera_active=False
                self.hides-=1
                self.restore_at=self.projected
                self.timeline.append((now,'restore'))
            if not self.hides and self.projected>=getattr(self,'restore_at',0)+self.pictures:
                self.cancel_at=self.projected
                return 0
        return super().WaitForSingleObject(handle,ms,*rest)

    first_in=None
    grace=False

    def complete(self,handle,*rest):
        pending=self.pending_read
        result=super().complete(handle,*rest)
        if pending and pending[0]==handle and result and self.first_in is None:
            size=self.transfers[handle]
            prefix=bytes(self.cpu.mem_read(pending[2],min(12,size)))
            self.first_in='other'
            if len(prefix)==12:
                if prefix[:2]==bytes([0,3]) and prefix[4:8]==bytes([0,2,0,1]):
                    self.first_in='version-ok' if prefix[10:]==bytes(2) else 'version-refused'
                elif prefix[1]&8 and prefix[4:6]==bytes([23,3]):
                    self.first_in='encrypted-record-before-version'
        return result

    def trial(self, link):
        self.link=link
        self.started=p.monotonic()
        try:
            self.attach()
        except Exception:
            print(json.dumps(dict(io=len(self.trace),presented=self.projected,
                                  hides=self.hides,local=self.local,retired=self.retired)))
            raise
        assert not (self.allocations or self.transfers or self.pipes or self.loaded or self.local or self.pending_read)
        assert not self.worker and all(row[2] for row in self.handles.values())
        return dict(first_in=self.first_in,ms=self.GetTickCount(), io=self.trace[:3], count=len(self.trace),
                    presented=self.projected,distinct=len(set(self.hashes)),
                    cancel_at=getattr(self,'cancel_at',None),retired=self.retired,error=self.error,usb_failure=self.last_failure,
                    worker_created=bool(self.task),worker_exited=self.exited if self.task else None,
                    authenticated=any('authenticated service discovery completed' in line for line in self.debug),
                    hidden=sum(tag=='hide' for _,tag in self.timeline),
                    visible=sum(tag=='restore' for _,tag in self.timeline),
                    peak=self.peak_bytes)


def main():
    global DRIVER, PIN
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--grace',action='store_true')
    parser.add_argument('--passive',action='store_true')
    args=parser.parse_args()
    if args.grace:
        DRIVER=LAB/'grace27-worker/i30usb.dll'
        PIN='01be8c5cb4e2e31090d00d98c00724f91242c15097e990ebf672abde0b13ba44'
    if not __debug__ or sha256(DRIVER.read_bytes()).hexdigest()!=PIN:
        raise RuntimeError('Require pinned device build')
    p.DLL=DRIVER
    p.ce.FORMAT=Path(os.environ['GD13MY_HOME_EXPORTS'])
    files=p.bench_files()
    files['i30-aa-accel.opt']=b'D'
    backend=p.PyUsb(p.libusb_path())
    for i in range(10):
        guest=Device(files,4)
        guest.hides=1
        guest.grace=args.grace
        link=p.acquire(backend,'1-1',i==0)
        try:
            result=guest.trial(link)
            print(json.dumps(dict(cycle=i+1,grace=args.grace,**result)),flush=True)
            if args.passive and i==0 and result['authenticated']:
                # Observe *after* CE has relinquished the link. Send nothing.
                try:
                    buf=link.read(1200,size=16384)
                except p.Timeout:
                    buf=b''
                print(json.dumps(dict(post_close_bytes=len(buf),tls_prefix=bool(len(buf)>=9
                    and buf[1]&8 and buf[4:6]==bytes([23,3])))),flush=True)
                del buf
        finally:
            link.close()
        if not (result['authenticated'] and (result['retired'] if args.grace else result['cancel_at']) and (not result['worker_created'] or result['worker_exited'])
                and result['presented']>=8 and result['visible']==1 and not result['error']):
            raise SystemExit(1)
        del guest
        sleep(2)


if __name__=='__main__':
    main()
