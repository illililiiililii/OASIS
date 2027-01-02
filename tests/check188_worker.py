"""Isolated receiver with both A010 software decoder interfaces and route publication."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from time import time
from unittest.mock import patch

from check158_device import ROOT,ce,emu
from check89_identity import certificates
from oasis91_runtime import require_sw,DYNAMIC,SYMBOLS


class EnrolledUsb(emu.UsbClient):
    # Enrolled receivers allocate a temporary identity buffer even on
    # the version-only path. Keep the original missing-file response.
    # The TLS variant parses the embedded CA and zeroes the entire TLS
    # session. Use its ARM interpreter budget, retaining USB wall deadlines.
    instruction_limit=emu.TlsUsbClient.instruction_limit
    allocate=emu.TlsUsbClient.allocate
    GetSystemTimeAsFileTime=emu.TlsUsbClient.GetSystemTimeAsFileTime
    LocalAlloc=emu.TlsUsbClient.LocalAlloc
    LocalFree=emu.TlsUsbClient.LocalFree

    drain_fixture=False
    owner_fixture=False
    owner_handles=0
    owner_name='I30.GD13MY.061.AccessoryOwner27'
    owner_token=250

    def CreateEventW(self,attrs,manual,initial,name,*args):
        if self.owner_fixture and self.text(name)==self.owner_name:
            assert not attrs and manual==1 and not initial and self.owner_token not in self.events
            self.event_error=183 if self.owner_handles else 0
            self.owner_handles+=1
            return self.owner_token
        return super().CreateEventW(attrs,manual,initial,name,*args)

    def CloseHandle(self,handle,*args):
        if self.owner_fixture and handle==self.owner_token:
            assert self.owner_handles>0
            self.owner_handles-=1
            return 1
        return super().CloseHandle(handle,*args)


    def WaitForSingleObject(self,handle,ms,*args):
        # Ordinary test sessions consume notifications immediately. Delayed
        # consumers model both manual-reset events independently.
        if self.drain_fixture and self.events.get(handle) in ('Failure','Ready'):
            assert ms==0
            return 258
        return super().WaitForSingleObject(handle,ms,*args)

    def attach(self):
        self.clock=int(time())
        self.next_heap=emu.TlsUsbClient.heap
        self.allocations={}
        self.local_buffer_requests=[]
        self.fail_media_allocation=False
        result=super().attach()
        assert not self.allocations and not self.owner_handles
        return result


def check(exercise=None,*,split=False,idle=False,packet=False,reserve=False,cadence=False):
    if not __debug__:
        raise ValueError('all checks required')
    public,ctx,creds=certificates()
    return _build(public,split,idle,packet,reserve,cadence,
                  (lambda dll: exercise(dll,creds,ctx)) if exercise else None)


def a011_receiver(*,handoff=False,r7=False,r8=False,r9=False,swipe=False,retry=False,display_retry=False,retry_read=False,wave_open=False,version_return=False,space_read=False,media_head=False,contact_return=False,full_mix=False,version_event=False,switch_event=False,drain_event=False,owned=False):
    """Build against the public A010 binding only. Never package a lab certificate."""
    if not __debug__:
        raise ValueError('all checks required')
    profile=ROOT.parent/'Workspace/astra41/offline.json'
    assert profile.resolve()==profile and profile.stat().st_size<=9216
    ce.device_identity_header(profile)
    public=json.loads(profile.read_bytes())
    source,=[p for p in DYNAMIC if p.name=='i30usb.dll']
    prior=source.read_bytes()
    assert sha256(prior).hexdigest()==DYNAMIC[source] and public['service']=='CarService'
    binding=[bytes.fromhex(public[k]) for k in ('ca_der','client')]
    assert all(prior.count(v)==1 for v in binding)
    def collect(dll):
        modules={p.name:p.read_bytes() for p in dll.parent.iterdir()
                 if p.name in ('i30usb.dll','i30aa.exe','i30nav.dll')}
        assert len(modules)==3 and all(modules[dll.name].count(v)==1 for v in binding)
        return modules
    result=_build(public,True,True,True,True,False,collect,handoff=handoff,r7=r7,r8=r8,r9=r9,swipe=swipe,retry=retry,display_retry=display_retry,retry_read=retry_read,wave_open=wave_open,version_return=version_return,space_read=space_read,media_head=media_head,contact_return=contact_return,full_mix=full_mix,version_event=version_event,switch_event=switch_event,drain_event=drain_event,owned=owned)
    result['identity']='A010 public binding'
    return result.pop('session'),result


def _build(public,split,idle,packet,reserve,cadence,exercise,*,handoff=False,r7=False,r8=False,r9=False,swipe=False,retry=False,display_retry=False,retry_read=False,wave_open=False,version_return=False,space_read=False,media_head=False,contact_return=False,full_mix=False,version_event=False,switch_event=False,drain_event=False,owned=False,protected_key=False):
    if protected_key and not owned:
        raise ValueError('protected storage requires the complete owner guard')
    if owned and not drain_event:raise ValueError('owner requires drain')
    if drain_event and not switch_event:raise ValueError('drain requires START guard')
    if switch_event and not version_event:raise ValueError("switch event requires R13")
    if version_event and (not version_return or contact_return or space_read or media_head or full_mix):
        raise ValueError('version event requires standalone R12')
    if full_mix and (not version_return or contact_return or space_read or media_head):
        raise ValueError('mix requires standalone R12')
    if contact_return and (not version_return or space_read or media_head):
        raise ValueError('contact return requires standalone R12')
    if media_head and (not version_return or space_read):raise ValueError('media head requires unchanged R12 timing')
    if space_read and not version_return:raise ValueError('spacing requires R12')
    if version_return and not wave_open:raise ValueError('version return requires observed opens')
    if wave_open and not retry_read:raise ValueError('open observation requires R11')
    if retry_read and not display_retry:raise ValueError('retry read requires display retry')
    if display_retry and not (retry and swipe):raise ValueError('display retry requires complete R10')
    if retry and not r9:raise ValueError("guide retry requires R9")
    if swipe and not r9:raise ValueError("wide input requires R9")
    if r9 and not r8:
        raise ValueError('R9 requires the complete R8 composition')
    if r8 and not r7:
        raise ValueError("R8 requires the complete R7 composition")
    if r7 and not (handoff and split and idle and packet and reserve and not cadence):
        raise ValueError('R7 requires the complete A011-R6 SW profile')
    providers={p.name:p.read_bytes() for p in DYNAMIC if p.name in SYMBOLS}
    deps=ROOT.parent/'Workspace/work/renew-26-rear-nav-check/dependencies'
    rom=Path(os.environ['GD13MY_HOME_EXPORTS'])
    with TemporaryDirectory(prefix='receiver188-') as tmp:
        work=Path(tmp)
        shutil.copytree(ROOT/'src/ce',work/'src/ce')
        if r7:
            from oasis_a011_receiver import prepare
            composition=prepare(work,r8=r8,r9=r9,swipe=swipe,retry=retry,display_retry=display_retry,retry_read=retry_read,wave_open=wave_open,version_return=version_return,space_read=space_read,media_head=media_head,contact_return=contact_return,full_mix=full_mix,version_event=version_event,switch_event=switch_event,drain_event=drain_event,owned=owned)
        profile=work/'public.json'
        profile.write_text(json.dumps(public),encoding='ascii')
        out=work/'out'
        with patch.object(ce,'ROOT',work), patch.object(emu,'FORMAT',rom):
            meta=ce.build(Path(os.environ['GD13MY_HOME_CC']),out,deps/'bearssl-0.6',
                          deps/'h264bsd',rom_evidence=rom,night_sensor=True,
                          audio_playback=True,audio_capture=True,runtime_acceleration=True,
                          video_worker=True,bounded_exit=True,aoa_manufacturer='Hyundai',
                          device_build=True,usb_guidance=True,playback_four=True,
                          device_route_status=True,join_20=True,pair_multiblock=True,
                          media_burst=True,pcm_window=True,contact_release=True,
                          media_rejoin=True,ordered_return=True,prompt_gap=True,
                          device_identity=profile,directdraw_output=True,neon_bgra_opt_in=True,
                          a009=True,dev49=True,audio50='focus57',_pc_a010_sw=True,_pc_split190=split,
                          _pc_idle191=idle,_pc_packet196=packet,_pc_reserve205=reserve,_pc_cadence206=cadence,
                          _pc_map_handoff=handoff,_protected_key=protected_key)
            nav=meta['i30nav.dll']
            assert bool(nav.get('pc_map_handoff'))==handoff
            if handoff:
                assert nav['pc_map_handoff']==['route62','transition83','present109']
                assert nav['wait_up_on_reset'] and nav['directdraw_output']
            dll=out/'i30usb.dll'
            assert ('pc_split190' in meta[dll.name])==split
            row=meta[dll.name]
            if protected_key:
                assert row['private_key_storage']=='ce-dpapi-der-v1'
                assert [r['name'] for r in row['imports']].count('CryptUnprotectData')==1
            assert ('pc_idle191' in row)==idle
            assert ('pc_packet196' in row)==packet
            assert row.get('pc_guide_slots205')==(16 if reserve else None)
            assert bool(row.get('pc_cadence206'))==cadence
            assert set(meta)=={dll.name,'i30aa.exe','i30nav.dll'}
            for name,info in meta.items():
                assert info['device_build'] and sha256((out/name).read_bytes()).hexdigest()==info['sha256']
            assert row['identity_binding']==sha256(ce.device_identity_header(profile).encode('ascii')).hexdigest()
            assert row['peer_service']=='CarService' and not row['aa_diagnostics']
            assert 'local_mtls_test' not in row and 'custom_peer_validation' not in row
            assert row['bounded_exit'] and row['ordered_return'] and row['media_rejoin']
            assert row['prompt_gap_ms']==400 and row['playback_slots']==4
            assert row['video_decoder']=='i30sf9-or-h264bsd' and row['pc_audio50']=='focus57'
            assert row['vid1_policy']=='blocked-no-physical-fence' and row['device_route_status']
            assert 'DeviceIoControl' not in {item['name'] for item in row['imports']}
            assert row['pc_a010_sw'] and 'i30sf48.dll'.encode('utf-16le') not in dll.read_bytes()
            report=require_sw(dll.read_bytes(),providers)
            with patch.object(emu,'UsbClient',EnrolledUsb), patch.object(EnrolledUsb,'drain_fixture',drain_event), \
                 patch.object(EnrolledUsb,'owner_fixture',owned):
                cases=emu.verify_usb_client(dll)
            prefs=emu.Settings(out/'i30aa.exe','preferences').exercise_preferences()
            assert len(cases)==26 and prefs['controls']==10 and prefs['independent_auto_flags']
            results=dict(release=False,physical=False,installed=False,identity='temporary laboratory',
                         route=row['device_route_status'],imports=len(row['imports']),sw=report,
                         sizes={name:(out/name).stat().st_size for name in meta},
                         controls=prefs['controls'],usb_cases=sorted(cases))
            if r7:
                results['composition']=composition
            if exercise:
                results['session']=exercise(dll)
            return results


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
