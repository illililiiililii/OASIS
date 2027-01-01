"""Guard installed UI paths without starting a guest or mounting an image."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import check_a011_controls as panel
from check_a011_pair import R3
from check111_controls import Controls,TAGS,main


class Menu(unittest.TestCase):
    def test_r6_routes_require_r6_receipt(self):
        self.route(panel.R6,'--r6',('a011r6-enhanced','2134','2135'))

    def test_r7_routes_require_r7_receipt(self):
        self.route(panel.R7,'--r7',('a011r7-enhanced','2144','2145'))

    def test_r8_routes_require_r8_receipt(self):
        self.route(panel.R8,'--r8',('a011r8-enhanced','2154','2155'))

    def test_idle_tuner_retains_failed_record_and_requires_r8(self):
        from check178_dmb import TAG,Notice
        from check_a011_tuner import audit
        self.assertEqual(panel.TRIALS[panel.R8][2],'2155')
        self.assertEqual(panel.TUNERS['2156'],panel.R8)
        with self.assertRaises(ValueError):audit(panel.R9,idle=True)
        tag=TAG+'2156'
        args=dict(home=True,renderer=64,route170=True,worker194=True)
        with self.assertRaisesRegex(ValueError,'reserved'):
            main(tag,'retire','stages',guest=Notice,**args)
        with self.assertRaisesRegex(ValueError,'isolated'):
            main(tag,'retire','stages',guest=Controls,menu_a011=True,**args)
        with patch.object(panel,'receipts',side_effect=RuntimeError('receipt')) as proof:
            with self.assertRaisesRegex(RuntimeError,'receipt'):
                main(tag,'retire','stages',guest=Notice,menu_a011=True,**args)
            proof.assert_called_once_with(panel.R8)

    def test_r10_changed_motion_never_starts_the_arm_trial(self):
        import check_a011_r7 as probe
        with patch.object(probe.emu,'stress_frames',return_value=[(b'changed',0)]), \
                patch.object(probe,'installed_r10',side_effect=AssertionError('ran before pin')):
            with self.assertRaisesRegex(ValueError,'motion input'):
                probe.review(r10=True)

    def test_r10_pe_is_exactly_one_page_larger(self):
        from check_a011_pair import read,app_files
        from check194_extent import checked_image,pefile
        meta=panel.record('enhanced',panel.R10)
        pair=read(panel.folder('enhanced',panel.R10)/'USB/GD13MY',tuple(meta['archive']))
        raw,=[v for k,v in app_files(*pair) if k.casefold()==panel.DRIVER]
        self.assertEqual(panel.sha256(raw).hexdigest(),panel.INPUT10)
        checked_image(raw,254464,209920)
        with pefile.PE(data=raw) as pe:
            pe.OPTIONAL_HEADER.SizeOfImage=270336
            with self.assertRaises(AssertionError):
                checked_image(pe.write(),254464,209920)

    def test_r12_only_accepts_the_matching_receiver_and_journal(self):
        self.route(panel.R12,'--r12',('a011r12-enhanced','2194','2195'))
        self.assertEqual(panel.driver_clusters(panel.R12),497)
        self.lineage(panel.R11,panel.R12)

    def test_r13_uses_new_receiver_and_distinct_install_journal(self):
        self.route(panel.R13,'--r13',('a011r13-enhanced','2224','2225'))
        self.assertEqual(panel.driver_clusters(panel.R13),498)
        self.assertNotIn(panel.R13,panel.RAM_TRIALS)
        self.lineage(panel.R12,panel.R13)

    def test_r14_keeps_the_owner_and_updated_av_together(self):
        self.route(panel.R14,'--r14',('a011r14-enhanced','2234','2235'))
        self.assertEqual(panel.PANELS[panel.REAR_R14],panel.R14)
        self.assertEqual(panel.driver_clusters(panel.R14),498)
        self.assertNotIn(panel.R14,panel.RAM_TRIALS)
        self.lineage(panel.R13,panel.R14)

    def test_r15_keeps_owner_and_separates_stock_media(self):
        self.route(panel.R15,'--r15',('a011r15-enhanced','2244','2245'))
        self.assertEqual(panel.PANELS[panel.REAR_R15],panel.R15)
        self.assertEqual(panel.driver_clusters(panel.R15),498)
        self.assertNotIn(panel.R15,panel.RAM_TRIALS)
        from check89_path import pin,APP,FILL
        from check_a011_r14_warning import DISPATCH_PIN
        from check_oasis93_side import RADIO_PIN
        actual={APP:bytes.fromhex(RADIO_PIN)}
        self.assertEqual(pin(actual,'a011r15-enhanced'),FILL)
        with self.assertRaises(ValueError):
            pin(actual,'a011r14-enhanced')
        with self.assertRaises(ValueError):
            pin({APP:bytes.fromhex(DISPATCH_PIN)},'a011r15-enhanced')

    def test_ram_trial_is_not_a_new_package_or_installed_r12(self):
        self.route(panel.DRAINED,'--media-head',('a011r12-enhanced','2204','2205'))
        self.assertEqual(panel.driver_clusters(panel.R12),497)
        with self.assertRaises(KeyError):panel.driver_clusters(panel.DRAINED)
        with self.assertRaises(ValueError):panel.options(['--r12','--media-head'])
        with self.assertRaises(ValueError):panel.summary(dict(version=panel.R11,ram_trial=panel.DRAINED))
        with self.assertRaises(ValueError):panel.summary(dict(version=panel.R12,ram_trial='other'))
        from check_a011_source import checked_drained
        with self.assertRaises(ValueError):checked_drained(bytes(254464))

    def test_mix_excludes_other_trials_and_unverified_revisions(self):
        from check_a011_source import _installed,checked_mix
        self.route(panel.MIX,'--full-mix',('a011r12-enhanced','2214','2215'))
        with self.assertRaises(ValueError):panel.options(['--media-head','--full-mix'])
        with self.assertRaises(KeyError):panel.driver_clusters(panel.MIX)
        with self.assertRaises(ValueError):panel.summary(dict(version=panel.R11,ram_trial=panel.MIX))
        with self.assertRaises(ValueError):checked_mix(bytes(254464))
        with self.assertRaises(ValueError):_installed('Route205Packet',panel.R11,None,full_mix=True)
        with self.assertRaises(ValueError):_installed('Route205Packet',panel.R12,None,drained=True,full_mix=True)

    def test_mix_wave_only_has_a_separate_menu_and_no_tuner(self):
        from check_a011_tuner import audit
        from check_a011_wave_boundary import Boundary,MixBoundary,WaveOnly
        self.assertEqual(panel.options(['--mix-wave']),(panel.WAVE,False))
        self.assertEqual(panel.PANELS['2216'],panel.WAVE)
        self.assertNotIn(None,panel.TUNERS)
        self.assertNotIn(panel.WAVE,panel.TUNERS.values())
        self.assertIs(WaveOnly.install,Boundary.install)
        self.assertIs(WaveOnly.__init__,MixBoundary.__init__)
        self.assertIs(WaveOnly.finish,MixBoundary.finish)
        with self.assertRaises(ValueError):panel.options(['--mix-wave'],tuner=True)
        with self.assertRaises(ValueError):panel.options(['--mix-wave','--full-mix'])
        with self.assertRaises(ValueError):audit(panel.WAVE)
        args=dict(home=True,renderer=64,route170=True,worker194=True,guest=Controls)
        tag=TAGS[64]+'2216'
        with self.assertRaisesRegex(ValueError,'reserved'):main(tag,'retire','stages',**args)
        with patch.object(panel,'receipts',side_effect=RuntimeError('receipt')) as proof:
            with self.assertRaisesRegex(RuntimeError,'receipt'):
                main(tag,'retire','stages',menu_a011=True,**args)
            proof.assert_called_once_with(panel.WAVE)

    def test_ram_extension_cannot_relocate_any_old_chain(self):
        from check_a011_head_ram import extension
        folder=panel.PREFIX.rstrip('/')
        old={panel.DRIVER:tuple(range(10,507)),folder:(2,),panel.TARGET:(3,4)}
        files={'temp':bytes(513)}
        new=old|{panel.DRIVER:old[panel.DRIVER]+(507,),panel.PREFIX+'temp':(508,509)}
        extension(old,new,files)
        for delta in ({panel.DRIVER:old[panel.DRIVER]}, {panel.DRIVER:tuple(range(11,509))},
                      {panel.TARGET:(4,3)}, {folder:(7,)}, {panel.PREFIX+'temp':(508,)},
                      {'/unexpected':(510,)}):
            with self.assertRaises(AssertionError):extension(old,new|delta,files)

    def test_r13_public_kit_cannot_substitute_for_synthetic_receiver(self):
        from check_a011_pair import read,app_files
        from check194_extent import pefile
        from check_a011_wave_boundary import Boundary
        from check_a011_source import checked_r13
        from check89_clockarm import compare_site
        from oasis50_audio import AudioMonitor
        info=panel.record('enhanced',panel.R13)
        pair=read(panel.folder('enhanced',panel.R13)/'USB/GD13MY',tuple(info['archive']))
        raw,=[v for k,v in app_files(*pair) if k.casefold()==panel.DRIVER]
        self.assertEqual(panel.sha256(raw).hexdigest(),panel.INPUT13)
        with pefile.PE(data=raw) as pe:
            self.assertEqual(compare_site(pe,worker194=True,r13=True)[0],0x55b4)
            with self.assertRaises(ValueError):compare_site(pe,worker194=True,r12=True)
            with self.assertRaises(ValueError):compare_site(pe,worker194=True,r12=True,r13=True)
            with self.assertRaises(ValueError):Boundary(pe,None,r13=True)
        with self.assertRaisesRegex(ValueError,'laboratory receiver'):checked_r13(raw)
        for options in ({},{'r13_lab':True},{'r13_lab':True,'full_mix_trial':True}):
            with self.assertRaises(ValueError):AudioMonitor(raw,**options)

    def test_r12_rejects_the_old_monitor_and_modified_text(self):
        from check_a011_pair import read,app_files
        from check194_extent import checked_image,pefile
        meta=panel.record('enhanced',panel.R12)
        pair=read(panel.folder('enhanced',panel.R12)/'USB/GD13MY',tuple(meta['archive']))
        raw,=[v for k,v in app_files(*pair) if k.casefold()==panel.DRIVER]
        self.assertEqual(panel.sha256(raw).hexdigest(),panel.INPUT12)
        checked_image(raw,254464,209920,r12=True)
        with self.assertRaises(ValueError):
            checked_image(raw,254464,209920)
        with pefile.PE(data=raw) as pe:
            offset=pe.sections[0].PointerToRawData
        changed=bytearray(raw)
        changed[offset]^=1
        with self.assertRaisesRegex(ValueError,'R12 monitor code'):
            checked_image(bytes(changed),254464,209920,r12=True)

    def test_r11_only_accepts_the_matching_receiver_and_journal(self):
        self.route(panel.R11,'--r11',('a011r11-enhanced','2184','2185'))
        self.assertEqual(panel.driver_clusters(panel.R11),497)
        self.lineage(panel.R10,panel.R11)

    def test_r10_routes_require_r10_receipt(self):
        self.route(panel.R10,'--r10',('a011r10-enhanced','2174','2175'))
        self.assertEqual(panel.driver_clusters(panel.R10),497)

    def test_r10_cannot_borrow_r9_radio_display_receiver_or_journal(self):
        self.lineage(panel.R9,panel.R10)

    def test_r9_routes_require_r9_receipt(self):
        self.route(panel.R9,'--r9',('a011r9-enhanced','2164','2165'))

    def test_r9_cannot_borrow_r8_receiver_or_journal(self):
        self.lineage(panel.R8,panel.R9)

    def route(self,version,option,expected):
        from check178_dmb import Notice,TAG
        profile,controls,tuner=panel.TRIALS[version]
        self.assertEqual((profile,controls,tuner),expected)
        self.assertEqual(panel.options(['--audit',option]),(version,True))
        self.assertEqual(panel.options([option]),(version,False))
        for args in (['--r5'],[option,'--audit'],[option,option],['--r6','--r7']):
            with self.assertRaises(ValueError):
                panel.options(args)
        for tag,guest,other in ((TAGS[64]+controls,Controls,Notice),(TAG+tuner,Notice,Controls)):
            with self.subTest(tag=tag):
                args=dict(home=True,renderer=64,route170=True,worker194=True)
                with self.assertRaisesRegex(ValueError,'reserved'):
                    main(tag,'retire','stages',guest=guest,**args)
                with self.assertRaisesRegex(ValueError,'isolated'):
                    main(tag,'retire','stages',guest=other,menu_a011=True,**args)
                with patch.object(panel,'receipts',side_effect=RuntimeError(version+' receipt')) as proof:
                    with self.assertRaisesRegex(RuntimeError,version+' receipt'):
                        main(tag,'retire','stages',guest=guest,menu_a011=True,**args)
                    proof.assert_called_once_with(version)

    def test_r6_cannot_borrow_r4_display_or_journal(self):
        self.lineage(panel.R4,panel.R6)

    def test_r7_cannot_borrow_r6_display_receiver_or_journal(self):
        self.lineage(panel.R6,panel.R7)

    def test_r8_cannot_borrow_r7_bt_receiver_or_journal(self):
        self.lineage(panel.R7,panel.R8)

    def lineage(self,old,new):
        def files(v):
            raw=(panel.folder('enhanced',v)/'installed.json').read_bytes()
            return {k:bytes.fromhex(h) for k,h in json.loads(raw).items()}
        a,b=files(old),files(new)
        display=panel.PREFIX+'i30nav.dll'
        if new in (panel.R9,panel.R11,panel.R12,panel.R13,panel.R14):
            self.assertEqual(a[display],b[display])
            self.assertEqual(a[panel.BT],b[panel.BT])
        elif new==panel.R8:
            self.assertEqual(a[display],b[display])
            self.assertNotEqual(a[panel.BT],b[panel.BT])
        else:
            self.assertNotEqual(a[display],b[display])
        proof=dict(version=new,seed=dict(pin='seed'),pins=panel.record('enhanced',new)['pins'])
        js=[(None,'seed')]
        for i,step in enumerate(('install-prepared','install-applied','install-cold')):
            proof[step]=dict(pin=str(i))
            js.append((panel.HOME/(new+'-enhanced-cycle1')/step/'writes.bin',str(i)))
        panel.guard(b,js,proof)
        if new in (panel.R10,panel.R14):
            self.assertEqual(a[panel.BT],b[panel.BT])
            self.assertNotEqual(a[panel.RADIO],b[panel.RADIO])
            with self.assertRaises(AssertionError):
                panel.guard(b|{panel.RADIO:a[panel.RADIO]},js,proof)
        if new in (panel.R7,panel.R8,panel.R9,panel.R10,panel.R11,panel.R12,panel.R13,panel.R14):
            self.assertNotEqual(a[panel.DRIVER],b[panel.DRIVER])
            with self.assertRaises(AssertionError):
                panel.guard(b|{panel.DRIVER:a[panel.DRIVER]},js,proof)
        copied=panel.DRIVER if new in (panel.R9,panel.R11,panel.R12,panel.R13,panel.R14) else panel.BT if new==panel.R8 else display
        with self.assertRaises(AssertionError):
            panel.guard(b|{copied:a[copied]},js,proof)
        with self.assertRaises(AssertionError):
            panel.guard(b,js[:1]+[(Path(str(p).replace(new,old)),h) for p,h in js[1:]],proof)
        with self.assertRaises(AssertionError):
            panel.guard(b,js,proof|dict(pins=panel.record('enhanced',old)['pins']))

    def test_wrong_session(self):
        args=dict(guest=Controls,home=True,renderer=64,route170=True,worker194=True,menu_a011=True)
        tag=TAGS[64]+panel.NUMBER
        with patch.object(panel,'receipts',side_effect=RuntimeError('check receipt')):
            for delta in (dict(guest=None),dict(home=False),dict(worker194=False),dict(art=1),
                          dict(voice199='Route205Packet'),dict(preferences166=object()),dict(menu_a011=1)):
                with self.subTest(delta=delta),self.assertRaisesRegex(ValueError,'isolated R4'):
                    main(tag,'retire','stages',**(args|delta))
            with self.assertRaisesRegex(ValueError,'isolated R4'):
                main(TAGS[64]+'1941','retire','stages',**args)
            with self.assertRaisesRegex(RuntimeError,'check receipt'):
                main(tag,'retire','stages',**args)

    def test_tuner_and_panel_cannot_cross(self):
        from check178_dmb import Notice,TAG
        from check137_dmb import Tuner
        args=dict(guest=Notice,home=True,renderer=64,route170=True,worker194=True,menu_a011=True)
        tag=TAG+panel.TUNER
        with self.assertRaisesRegex(ValueError,'reserved R4'):
            main(tag,'retire','stages',guest=Tuner,home=True,renderer=63)
        with patch.object(panel,'receipts',side_effect=RuntimeError('check receipt')):
            for delta in (dict(guest=Controls),dict(guest=Tuner),dict(renderer=63),
                          dict(route170=False),dict(worker194=False),dict(copy173=True)):
                with self.subTest(delta=delta),self.assertRaisesRegex(ValueError,'isolated R4'):
                    main(tag,'retire','stages',**(args|delta))
            for other in (TAG+'1781',TAGS[64]+panel.NUMBER,tag+'1'):
                with self.assertRaisesRegex(ValueError,'isolated R4'):
                    main(other,'retire','stages',**args)
            with self.assertRaisesRegex(RuntimeError,'check receipt'):
                main(tag,'retire','stages',**args)

    def test_missing_and_foreign_receipt(self):
        with TemporaryDirectory() as tmp,patch.object(panel,'HOME',Path(tmp)):
            path=Path(tmp)/(panel.R4+'-enhanced-cycle1')
            path.mkdir()
            with self.assertRaisesRegex(ValueError,'cold boot required'):
                panel.receipts()
            for version,profile,physical in [(R3,'enhanced',False),(panel.R4,'base',False),
                                             (panel.R4,'enhanced',True)]:
                (path/'install-cold.json').write_text(json.dumps(dict(
                    version=version,profile=profile,physical=physical)))
                with self.assertRaises(AssertionError):
                    panel.receipts()

    def test_crossed_menu_inputs(self):
        meta=panel.record('enhanced',panel.R4)
        installed=panel.folder('enhanced',panel.R4)/'installed.json'
        app={k:bytes.fromhex(v) for k,v in json.loads(installed.read_bytes()).items()}
        proof=dict(version=panel.R4,seed=dict(pin='seed'),pins=meta['pins'])
        js=[(None,'seed')]
        for i,name in enumerate(('install-prepared','install-applied','install-cold')):
            proof[name]=dict(pin=str(i))
            js.append((panel.HOME/(panel.R4+'-enhanced-cycle1')/name/'writes.bin',str(i)))
        panel.guard(app,js,proof)
        for bad in (js[:-1],js[:1]+js[:0:-1],js[:-1]+[(js[-1][0],'wrong')]):
            with self.assertRaises(AssertionError):
                panel.guard(app,bad,proof)
        for k in (panel.DRIVER,panel.NAV,panel.AAC,panel.TARGET):
            with self.assertRaises(AssertionError):
                panel.guard(app|{k:bytes(32)},js,proof)


if __name__=='__main__':
    unittest.main()
