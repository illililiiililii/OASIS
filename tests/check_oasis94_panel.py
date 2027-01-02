"""Isolated CE proof of the exact R16 panel, with no phone or host enrollment."""
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from queue import SimpleQueue
import sys
from threading import Event
from time import monotonic
from unittest.mock import patch

from PIL import Image
import view_gd13my as viewer
import check89_renderer as renderer
from check92_status import REFERENCE, HEADER, TIMER_HZ, BACK, VISIT
from check_oasis94_stage import UP, PINS, read, NAV, PANEL, HOME
from check_a011_pair import app_files
from oasis90_input import TouchQueue
from oasis90_drive import machine

ROOT=HOME.parent/'astra94'
TAB=(700,103)
DECODER=(640,178)
UPDATE=(642,306)
STEPS=VISIT[:6]+(('automatic',TAB),('software',DECODER),('dsp',DECODER),
                  ('fast',UPDATE),('routes',(647,370)),('back',BACK),
                  ('chime',(640,434)),('return',BACK),('other-exit',BACK),
                  ('open-again',(602,247)),('readback',TAB))
RESTORE=VISIT[:6]+(('reboot',TAB),('default-video',DECODER),('default-rate',UPDATE),
                   ('startup-tab',(92,100)),('audio-tab',(244,100)),('shortcut-tab',(397,100)),
                   ('backup-tab',(548,100)),('default-check',TAB),('other-exit',BACK))


PERSIST='47ce7fdb31bf6702c3d96a9f7901e7690fca57196c2289ca17c5a6e21237e806'

def capture(folder,steps,installed,persistent):
    class Observer(viewer.WindowedRun):
        consent94=False
        last94=None
        started94=None
        idx94=0

        def poll_devices(self,cpu):
            super().poll_devices(cpu)
            if self.closing.is_set():return
            assert self.phone_port is None
            now=monotonic()
            if now>limit:raise TimeoutError('isolated panel')
            if not self.consent94 and self.prompt:
                p=viewer.navigation_consent_point(self.display,self.uart.output)
                if p:
                    self.pointer.press(p,False)
                    self.pointer.release(p)
                    self.consent94=True
            if not self.navigation_ready:return
            tag,target=steps[self.idx94]
            if self.started94 is None:
                self.started94=self.changed94=now
                self.ticks94=self.clock_ticks()
                self.contacts94=self.touch.consumed
                assert self.consent94 and self.pointer.empty() and not self.micom.rear_view_active
                assert not self.micom.held_sources and self.controls.empty()
                if target=='menu':self.menu_button.set()
                elif target:
                    self.pointer.press(target,False)
                    self.pointer.release(target)
                return
            if self.last94 is not self.last_frame:
                self.changed94=now
                self.last94=self.last_frame
            elapsed=now-self.started94
            if elapsed>150:raise TimeoutError(tag)
            if (not self.last94 or elapsed<(15 if tag=='home' else 8) or now-self.changed94<.8 or
                (self.clock_ticks()-self.ticks94)<(42 if tag=='home' else 12)*TIMER_HZ or
                self.menu_button.is_set() or self.menu_sent is not None or not self.pointer.empty() or
                self.held_contact is not None):return
            raw=self.last94
            assert raw.startswith(HEADER) and len(raw)==1152015
            digest=sha256(raw[len(HEADER)+80*2400:]).hexdigest()
            ref=REFERENCE.get(tag if tag!='other-exit' else 'other4') if tag!='start' else None
            if ref and digest!=ref and elapsed<40:return
            with Image.open(BytesIO(raw)) as im:
                assert im.size==(800,480)
                im.save(folder/(tag+'.png'))
            contacts=self.touch.consumed-self.contacts94
            print('CE',tag,digest,contacts,flush=True)
            rows.append(dict(page=tag,body=digest,touch=contacts,frame=sha256(raw).hexdigest()))
            with (folder/'visit.jsonl').open('a') as out:print(json.dumps(rows[-1]),file=out)
            assert not ref or digest==ref,tag
            if tag in ('fast','readback','return','back','reboot'):
                assert digest=='d4c113c9c7c2839833076ccd096fba3d69d6ea63296e77734002b6deb777c2f8',tag
            if tag in ('automatic','default-rate','default-check'):
                assert digest=='10cf06c966bc7720a2495216e65262a3415abacd8e6d9fc6808ec67f71ce9622',tag
            if isinstance(target,tuple):assert contacts>0
            self.idx94+=1
            self.started94=None
            if self.idx94==len(steps):self.closing.set()

    limit=monotonic()+1600
    rows=[]
    closing=Event()
    with ExitStack() as stack:
        stack.enter_context(patch.object(viewer,'WindowedRun',Observer))
        if installed:
            from check_a011_camera import installed as checked
            chain=checked('a011r16-enhanced')
            assert chain[1][NAV].hex()==PANEL
            stack.enter_context(patch('check89_live.chain',return_value=chain))
            def intact(image,parts,sectors,app,*,profile):
                assert app==chain[1] and app[NAV].hex()==PANEL
            stack.enter_context(patch.object(renderer,'install',intact))
        elif persistent:
            src=ROOT/'panel-47ce7fdb.pc'
            assert src.resolve(strict=True)==src and sha256(src.read_bytes()).hexdigest()==PERSIST
            stack.enter_context(patch.dict(renderer.PROFILES,{66:(src,PERSIST,4)}))
            stack.enter_context(patch('oasis90_drive.settings_profile',return_value=66))
        else:
            pair=read(UP/'USB/GD13MY',PINS[0])
            blob,=[v for k,v in app_files(*pair) if k.casefold()==NAV]
            assert sha256(blob).hexdigest()==PANEL
            src=folder/'navigation.pc'
            with src.open('xb') as f:f.write(blob)
            stack.enter_context(patch.dict(renderer.PROFILES,{66:(src,PANEL,4)}))
            stack.enter_context(patch('oasis90_drive.settings_profile',return_value=66))
        machine('enhanced',viewer.ViewerMessages(),TouchQueue(),Event(),closing,
                SimpleQueue(),folder.parent)
    assert closing.is_set() and len(rows)==len(steps)
    return rows


def run(mode,attempt,visit):
    if (not __debug__ or mode not in ('panel','installed','persistent') or visit not in ('first','restart') or
        not attempt.isascii() or not attempt.isdecimal() or ROOT.resolve(strict=True)!=ROOT):
        raise ValueError('fresh local CE observation required')
    base=ROOT/(mode+attempt)
    if visit=='first':base.mkdir()
    elif not (base/'first/readback.png').is_file():raise ValueError('first pass required')
    folder=base/visit
    assert folder.resolve()==folder
    folder.mkdir()
    rows=capture(folder,STEPS if visit=='first' else RESTORE,mode=='installed',mode=='persistent')
    print('Captured',len(rows),'frames; require independent review',flush=True)

if __name__=='__main__':run(*sys.argv[1:])
