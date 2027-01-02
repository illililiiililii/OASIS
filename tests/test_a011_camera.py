"""No CE startup. Reject incomplete cycles and foreign camera scenarios."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import check_a011_camera as r1
from check89_live import chain,run
from check89_sync import contact
from check94_camera import STEPS


class CameraInputs(unittest.TestCase):
    def test_r12_set_does_not_borrow_pixels_or_inputs(self):
        import json
        from check_a011_rear_set import DOC,same_contact,delta
        stock=json.loads((DOC/'rear96Matched96Stock26.json').read_bytes())
        same_contact(stock,stock)
        for bad in (dict(physical=True),dict(pairs=63),dict(map_ready=False),dict(returned=False),
                    dict(first8=''),dict(full=dict(stock['full'],warning=8004,guide=15219)),
                    dict(inputs=stock['inputs'][:2]+[['rear',26000000,26100000]]+stock['inputs'][3:])):
            with self.assertRaises(AssertionError):same_contact(dict(stock,**bad),stock)
        valid=dict(before=1,reading=2,after=3,full=6)
        with self.assertRaises(AssertionError):delta(dict(valid,full=7),valid)

    def test_same_layout_cannot_transfer_verdict(self):
        import json
        from check_a011_rear_set import DOC,matched_layout
        earlier=json.loads((DOC/'a011-r12-camera.json').read_bytes())['observation']
        later=dict(earlier,profile='a011r13-enhanced',first8='pass')
        self.assertEqual(matched_layout(later,earlier)['first8'],[earlier['first8'],'pass'])
        for invalid in (dict(runs=[]),dict(profile='a011r13-enhanced-undo'),dict(files=119),
                        dict(dispatcher='wrong'),dict(record674=dict(later['record674'],first=23))):
            with self.assertRaises(AssertionError):matched_layout(later|invalid,earlier)

    def test_cold_receipt_required(self):
        with TemporaryDirectory() as tmp,patch.object(r1,'HOME',Path(tmp)), \
                patch.object(r1,'check',side_effect=AssertionError('read too early')):
            for key,(name,mode,when,panel) in r1.A011_MATCH.items():
                with self.subTest(name=name):
                    self.assertEqual(contact(key),STEPS[0][1])
                    self.assertEqual((mode,when,panel),('original','26','path'))
                    with self.assertRaisesRegex(ValueError,'cold phase'):
                        chain(name)

    def test_crossed_profile_and_changed_timing(self):
        for key,(name,mode,when,panel) in r1.A011_MATCH.items():
            tag='compare89sync'+key
            for args in ((name,mode,'20','trace',tag,panel),
                         (name,'media95',when,'trace',tag,panel),
                         (name,mode,when,'trace',tag+'Other',panel),
                         (name,mode,when,'fast',tag,panel),
                         (name,mode,when,'trace',tag,'none')):
                with self.assertRaisesRegex(ValueError,'only matched'):
                    run(*args,replay=True)

    def test_variant_and_revision_controls(self):
        import json
        from check96_acquisition import DOC
        expected={f'MatchedA011R{rev}{profile}{suffix}26'
                  for rev in range(1,15) for profile in ('Base','Enhanced') for suffix in ('','Undo')}
        expected.add('MatchedA011R13EnhancedUndoRepeat26')
        expected.add('MatchedA011R14EnhancedUndoRepeat26')
        expected.add('MatchedA011R14EnhancedReinstall26')
        expected.update(('MatchedA011R15Enhanced26','MatchedA011R15EnhancedUndo26'))
        expected.update(('MatchedA011R15EnhancedUndoRepeat26','MatchedA011R16Enhanced26',
                         'MatchedA011R16EnhancedUndo26'))
        expected.update(('MatchedA011R17Enhanced26','MatchedA011R17EnhancedUndo26'))
        self.assertEqual(set(r1.A011_MATCH),expected)
        for key,(name,*_) in r1.A011_MATCH.items():
            with self.subTest(key=key):
                self.assertEqual(r1.revision(name),'A011-'+key.split('Base')[0].split('Enhanced')[0].removeprefix('MatchedA011'))
                tag='Stock' if 'Undo' in key else 'A010Enhanced' if 'Enhanced' in key else 'A010Base'
                path=DOC/('rear96Matched96'+tag+'26.json')
                row=json.loads(path.read_bytes())
                row['profile']=name
                if name in ('a011r15-enhanced','a011r16-enhanced','a011r17-enhanced'):
                    from check_oasis93_side import RADIO_PIN
                    with self.assertRaises(AssertionError):
                        r1.control(key,row,DOC)
                    row['dispatcher']=RADIO_PIN
                if name in ('a011r10-enhanced','a011r11-enhanced','a011r12-enhanced','a011r13-enhanced','a011r14-enhanced','a011r14-enhanced-reinstall'):
                    from check_a011_pair import RADIO10
                    from check_a011_r14_warning import DISPATCH_PIN
                    with self.assertRaises(AssertionError):
                        r1.control(key,row,DOC)
                    row['dispatcher']=DISPATCH_PIN if name.startswith('a011r14-') else RADIO10
                self.assertEqual(r1.control(key,row,DOC)['key'],row['key'])
                for bad in (dict(dispatcher='0'*64),dict(inputs=[]),dict(profile=name+'-other')):
                    with self.assertRaises(AssertionError):
                        r1.control(key,dict(row,**bad),DOC)

    def test_cow_cannot_be_used_as_a_menu_receipt(self):
        from check89_sync import RAM94,COW94
        from check_oasis94_cow import check_meta,expected,HOME
        self.assertNotIn(RAM94,r1.A011_MATCH)
        self.assertEqual(COW94,{RAM94:('a011r15-enhanced','original','26','path')})
        root=HOME.parent/'astra92'/('rear96'+RAM94)/('compare89sync'+RAM94)
        info=dict(profile='a011r15-enhanced',mode='original',layout_proof=expected(),
                  files=126,physical=False)
        check_meta(info,root)
        for bad in (dict(files=125),dict(physical=True),dict(profile='a011r16-enhanced'),
                    dict(layout_proof=None),dict(layout_proof=dict(expected(),normal_install=True))):
            with self.assertRaises(AssertionError):
                check_meta(dict(info,**bad),root)
        with self.assertRaises(AssertionError):
            check_meta(info,root.with_name('compare89syncMatchedA011R16Enhanced26'))

    def test_radio_probe_rejects_crossed_revision(self):
        from check89_path import pin,APP,FILL
        from check_a011_pair import RADIO9,RADIO10
        old,new=({APP:bytes.fromhex(d)} for d in (RADIO9,RADIO10))
        for name in ('a011r10-enhanced','a011r11-enhanced','a011r12-enhanced','a011r13-enhanced'):
            self.assertEqual(pin(new,name),FILL)
            for foreign in (old,{APP:bytes(32)}):
                with self.assertRaises(ValueError):
                    pin(foreign,name)
        from check_a011_r14_warning import DISPATCH_PIN
        revised={APP:bytes.fromhex(DISPATCH_PIN)}
        self.assertEqual(pin(revised,'a011r14-enhanced'),FILL)
        for binary,profile in ((new,'a011r14-enhanced'),(revised,'a011r13-enhanced')):
            with self.assertRaises(ValueError):pin(binary,profile)
        for name in (None,'a011r9-enhanced','a011r11-base','a011r11-enhanced-undo','a011r12-base','a011r12-enhanced-undo','a011r13-base','a011r13-enhanced-undo'):
            with self.assertRaises(ValueError):
                pin(new,name)

    def test_repeat_only_uses_changed_restored_chain(self):
        from check_a011_lineage import R13_RETURN
        p='a011r13-enhanced-repeat-undo'
        self.assertEqual(r1.A011_MATCH[r1.A011_REPEAT_REAR],(p,'original','26','path'))
        with TemporaryDirectory() as tmp,patch.object(r1,'HOME',Path(tmp)):
            first=Path(tmp)/'A011-R13-enhanced-cycle1'
            first.mkdir()
            (first/'restore-cold.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'cold phase'):
                chain(p)
        proof=dict(receipt=R13_RETURN,media=dict(runs=[[1,2],[4,3]]))
        cold=dict(app_count=119,raw=dict(differing=0),marker=None,cold_menu=True,
                  overlay_sectors=[0,0,1],media=dict(runs=[[4,3],[1,2]]))
        r1.changed_return(proof,cold)
        for change in (dict(media=proof['media']),dict(marker='01'),dict(app_count=125),
                       dict(raw=dict(differing=1)),dict(cold_menu=False),
                       dict(overlay_sectors=[]),dict(overlay_sectors=[1,0]),dict(overlay_sectors=[0,1])):
            with self.assertRaises(ValueError):
                r1.changed_return(proof,cold|change)
        with self.assertRaises(ValueError):
            r1.changed_return(dict(proof,receipt='0'*64),cold)

    def test_r14_repeat_requires_own_first_return_and_distinct_chain(self):
        from check_a011_lineage import R13_RETURN
        p='a011r14-enhanced-repeat-undo'
        self.assertEqual(r1.A011_MATCH[r1.R14_REPEAT_REAR],(p,'original','26','path'))
        proof=dict(receipt='e'*64,media=dict(runs=[[2,3],[9,3]]))
        cold=dict(app_count=119,raw=dict(members=119,differing=0),marker=None,cold_menu=True,
                  overlay_sectors=[0,0,2],media=dict(runs=[[9,3],[2,3]]))
        r1.repeat14_origin(proof,cold,proof['receipt'])
        for invalid in (dict(media=proof['media']),dict(cold_menu=False),dict(marker='01'),
                        dict(overlay_sectors=[0,1]),dict(raw=dict(members=119,differing=1))):
            with self.assertRaises(ValueError):r1.repeat14_origin(proof,cold|invalid,proof['receipt'])
        for pin in (R13_RETURN,'f'*64,'X'*64):
            with self.assertRaises(ValueError):r1.repeat14_origin(proof,cold,pin)
        with self.assertRaises(ValueError):r1.repeat14_origin(dict(proof,receipt=R13_RETURN),cold,R13_RETURN)

    def test_two_digit_revision_does_not_match_r1(self):
        from check89_live import A011_ENHANCED
        self.assertIn('a011r14-enhanced-reinstall',A011_ENHANCED)
        self.assertNotIn('a011r14-enhanced-repeat-undo',A011_ENHANCED)
        self.assertIn('a011r10-enhanced',A011_ENHANCED)
        self.assertNotIn('a011r10-enhanced-undo',A011_ENHANCED)
        self.assertEqual(r1.revision('a011r14-base'),'A011-R14')
        for name in ('a011r1-enhanced','a011r15-base','a011r10-enhanced-extra'):
            with self.assertRaises(ValueError):
                r1.revision(name)
        import check_a011_wait as delay
        with patch.object(delay,'installed') as load:
            delay.evaluate(['--r10-undo'])
            load.assert_called_once_with('r10',restored=True)
        with patch.object(delay,'installed') as load:
            delay.evaluate(['--r11-undo'])
            load.assert_called_once_with('r11',restored=True)
        with patch.object(delay,'installed') as load:
            delay.evaluate(['--r12-undo'])
            load.assert_called_once_with('r12',restored=True)
        with patch.object(delay,'installed') as load:
            delay.evaluate(['--r13-undo'])
            load.assert_called_once_with('r13',restored=True)
        for args in (['--r10-undo-undo'],['--r10','--r6'],['--r14'],['r10'],['--r1']):
            with self.assertRaises(ValueError):
                delay.evaluate(args)

    def test_mismatched_media_bytes(self):
        with patch.object(r1,'read',return_value=()), \
                patch.object(r1,'app_files',return_value=[(r1.TARGET,b'wrong')]), \
                patch.object(r1,'folder',return_value=Path(__file__).resolve().parent):
            with self.assertRaises(AssertionError):
                r1.enhanced_media()


if __name__=='__main__':
    unittest.main()
