"""Play back the reduced AV and Bluetooth command path using both R8 package binaries."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest
import pefile
from test_oasis_bt_home import SHARED
from struct import pack
from test_map_route65 import RouteFixture

from check_a011_readback import R8,folder,record,read,hashes,app_files
from check_a011_bt_owner import BT,BluetoothArm,home


def pair(*,touch=False):
    spec=record('enhanced',R8)
    dest=folder('enhanced',R8)
    assert dest.resolve(strict=True)==dest
    inventory=(dest/'installed.json').read_bytes()
    assert sha256(inventory).hexdigest()==spec['pins'][1]
    full=json.loads(inventory)
    assert len(full)==125
    raw=read(dest/'USB/GD13MY',tuple(spec['archive']))
    actual=hashes(raw)
    assert all(actual[k]==v for k,v in spec['files'].items())
    av=home.AV_EXE.casefold()
    nav=home.NAVI_EXE.casefold()
    wanted={BT,av,nav} if touch else {BT,av}
    modules={k.casefold():b for k,b in app_files(*raw) if k.casefold() in wanted}
    assert modules.keys()==wanted,modules.keys()
    pins={k:sha256(b).hexdigest() for k,b in modules.items()}
    assert pins=={k:full[k] for k in modules} and all(full[k]==v for k,v in actual.items())

    return dict(physical=False,installed=False,profile=R8,hashes=pins,**exercise(modules,touch))


def exercise(modules,touch):
    """Use the supplied in-memory binaries without claiming any package identity."""
    av=home.AV_EXE.casefold()
    nav=home.NAVI_EXE.casefold()
    changes=[]
    class Actual(BluetoothArm):
        swap_usb=False

        def step(self,c,pc,size,user):
            if self.swap_usb and self.apis.get(pc)=='GetForegroundWindow':
                self.swap_usb=False
                a=self.a
                a.cpu.mem_write(home.STACK,bytes(c.mem_read(SHARED,328)))
                a.source=0xad
                a.usb_status=3
                a.sample(0,[0]*6)
                c.mem_write(SHARED,bytes(a.cpu.mem_read(home.STACK,328)))
                self.assertEqual(home.word(c,SHARED+4)&0x700,0x200)
            return super().step(c,pc,size,user)

        def test_av_switch_while_bt_is_querying_foreground(self):
            for cmd in (1,2,4):
                self.setUp()
                a=self.a
                self.command(cmd)
                self.swap_usb=True
                self.poll()
                self.assertFalse(self.swap_usb)
                self.assertFalse(self.keys or a.usb_seek or a.usb_toggle)
                self.assertEqual(home.word(a.cpu,home.STACK+164),0)
                self.assertEqual(home.word(a.cpu,home.STACK+4)&0x7e0,0x240)
                a.command(home.PANEL,a.tick,2,0x240)
                a.wake_listener(home.PANEL)
                self.assertEqual(a.usb_seek,[(1,(1,0))])
                a.source=0xc9
                self.poll()
                self.assertFalse(self.keys)
                self.command(2)
                self.poll()
                self.assertEqual(self.keys,[(8,1),(8,0)])
                self.assertEqual(a.usb_seek,[(1,(1,0))])

        def test_packaged_media_touch(self):
            f=RouteFixture('runTest')
            f.pe=pefile.PE(data=modules[nav])
            f.home_api=tuple(self.names[x.ordinal] for x in f.pe.DIRECTORY_ENTRY_IMPORT[-1].imports)
            f.setUp()
            f.visible=f.map_bounds=True
            f.hit=f.renderer_parent=home.MAP
            f.renderer=home.RENDER
            f.cpu.mem_write(f.state+104,pack('<I',1))
            f.cpu.mem_write(f.state+186,b'\1')
            home.HomeArmTests.active(f)
            self.front=home.MAP
            base=home.STACK+0x400
            def tap(x,bluetooth=True):
                self.keys.clear()
                f.av_requests.clear()
                self.a.tick+=200
                f.tick=self.a.tick
                f.cpu.mem_write(base,bytes(self.a.cpu.mem_read(home.STACK,328)))
                f.cpu.mem_write(f.state+48,pack('<II',base,home.word(f.cpu,base+4)))
                for msg in (0x201,0x202):
                    f.msg(msg,x,316,window=home.PANEL)
                self.assertEqual(f.av_requests,[(home.word(f.cpu,base+20),0x8052,home.PANEL)])
                self.assertEqual(home.word(f.cpu,base+16),{470:1,600:4,740:2}[x])
                self.assertEqual(home.word(f.cpu,base+12),f.tick)
                if bluetooth:
                    self.assertEqual(home.word(f.cpu,base+192),home.MAP)
                    self.assertEqual(home.word(f.cpu,base+156),home.word(f.cpu,base+4)&0xffc00760)
                else:
                    self.assertEqual(home.word(f.cpu,base+156),0x240)
                self.a.cpu.mem_write(home.STACK,bytes(f.cpu.mem_read(base,328)))
            for x,key in ((600,6),(600,5),(470,4),(740,8)):
                tap(x)
                self.a.wake_listener(home.PANEL)
                self.poll()
                self.assertEqual(home.word(self.a.cpu,home.STACK+4),0x502)
                self.poll()
                self.assertEqual(self.keys,[(key,1),(key,0)])
            for x in (470,600,740):
                a=self.a
                a.usb_seek.clear()
                tap(x)
                # Source changes after Home posts, before AV consumes
                # the message. The old request belongs to neither peer.
                a.usb_status=3
                a.source=0xad
                a.wake_listener(home.PANEL)
                self.poll()
                self.assertFalse(self.keys or a.usb_seek or a.usb_toggle)
                stale=len(self.keys)+len(a.usb_seek)+a.usb_toggle
                self.assertEqual(home.word(a.cpu,home.STACK+164),0)
                self.assertEqual(home.word(a.cpu,home.STACK+4)&0x7e0,0x240)
                tap(740,False)
                self.assertEqual(home.word(a.cpu,home.STACK+156),0x240)
                a.wake_listener(home.PANEL)
                self.assertEqual(a.usb_seek,[(1,(1,0))])
                self.assertFalse(self.keys or a.usb_toggle)
                usb=len(a.usb_seek)
                tap(x,False)
                a.source=0xc9
                a.wake_listener(home.PANEL)
                self.poll()
                self.assertFalse(self.keys or a.usb_toggle)
                self.assertEqual(a.usb_seek,[(1,(1,0))])
                self.assertEqual(home.word(a.cpu,home.STACK+164),0)
                stale+=len(self.keys)+len(a.usb_seek)-usb+a.usb_toggle
                tap(740)
                a.wake_listener(home.PANEL)
                self.poll()
                self.poll()
                self.assertEqual(self.keys,[(8,1),(8,0)])
                self.assertFalse(a.usb_toggle)
                self.assertEqual(len(a.usb_seek),usb)
                changes.append(dict(x=x,stale=stale,fresh_usb=usb,fresh_bt=len(self.keys)//2))

        @classmethod
        def setUpClass(cls):
            cls.names={v:k for k,v in home.rom_exports(Path(home.EXPORTS)).items()}
            cls.av=pefile.PE(data=modules[av])
            cls.bt=pefile.PE(data=modules[BT])

    names=('test_av_switch_while_bt_is_querying_foreground','test_transport','test_home_intent_survives_only_while_source_and_owner_are_current',
           'test_unknown_playback_or_profile_disables_controls','test_metadata','test_invalidation',
           'test_expired_snapshot_and_metadata_boundaries',
           'test_track_invalidation_cancels_queued_toggle_without_blocking_fresh_input',
           'test_track_is_rechecked_after_publishing_the_bluetooth_snapshot')
    if touch:names=('test_packaged_media_touch',)
    suite=unittest.TestSuite(Actual(name) for name in names)
    result=unittest.TextTestRunner(stream=sys.stderr,verbosity=2,failfast=True).run(suite)
    assert result.wasSuccessful() and result.testsRun==len(names) and not result.skipped
    assert len(changes)==(3 if touch else 0)
    return dict(checks=names,
                **({'handoffs':changes} if touch else {}),
                input='active Home down/up in RAM' if touch else 'AV listener commands in RAM',output='intercepted before Bluetooth I/O')


if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--touch']):raise ValueError('fixed packaged ARM tests only')
    print(json.dumps(pair(touch=bool(sys.argv[1:])),indent=2))
