"""Compare isolated packaging sources with the previously exercised ARM runs."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import shutil
import unittest

import oasis_a011_receiver as kit
from check_a011_moves import select,ce
from check_a011_merged import guard


class Composition(unittest.TestCase):
    def tree(self):
        scratch=TemporaryDirectory(prefix='receiver188-')
        self.addCleanup(scratch.cleanup)
        work=Path(scratch.name).resolve(strict=True)
        for item in kit.PINS:
            path=work/'src/ce'/item
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(kit.ROOT/'src/ce'/item,path)
        return work

    @staticmethod
    def state(work):
        return {k:(work/'src/ce'/k).read_bytes() for k in kit.PINS}

    def test_only_exercised_changes(self):
        work=self.tree()
        control=self.tree()
        with patch.object(ce,'ROOT',control):
            select(guard(lambda:None))()
        changes=kit.prepare(work)
        self.assertEqual(self.state(work),self.state(control))
        self.assertEqual(set(changes),{kit.VIDEO,kit.WINDOW,kit.UNIT})
        for k,v in changes.items():
            self.assertNotEqual(v,kit.PINS[k])
        with self.assertRaises(ValueError):
            kit.prepare(work)
        self.assertEqual(self.state(work),self.state(control))

    def test_exact_last_window_composition(self):
        from check_a011_late_touch import place_pump
        work=self.tree()
        control=self.tree()
        with patch.object(ce,'ROOT',control):
            select(place_pump(guard(lambda:None),before=True,limited=True,last_window=True))()
        kit.prepare(work,r8=True)
        self.assertEqual(self.state(work),self.state(control))
        with self.assertRaises(ValueError):
            kit.last_window(self.state(work)[kit.UNIT])

    def test_guide_release_uses_the_unmodified_driver_checks(self):
        work=self.tree()
        kit.prepare(work,r8=True)
        raw=self.state(work)[kit.UNIT]
        changed=kit.returned_guide(raw)
        self.assertEqual(kit.digest(changed),'8c7fbac872490342a302936a9aa3b6f0a3a14c5c975e4a0a6b7feddfc86b0cb2')
        def predicate(source,name):
            body=source.split(b'static int '+name+b'(Projection *v)\n{\n')[1]
            return body.split(b'    }\n',1)[0]
        self.assertEqual(predicate(changed,b'guide_returnable191'),
                         predicate(raw,b'drain_guide191').replace(b'return 1;',b'return 0;'))
        self.assertEqual(self.state(work)[kit.UNIT],raw)
        for stale in (changed,raw+b' ',raw.replace(b'WHDR_DONE',b'WHDR_PREPARED')):
            with self.assertRaises(ValueError):
                kit.returned_guide(stale)

    def test_completed_guide_and_recovered_input_are_a_single_change(self):
        from check188_worker import _build
        control=self.tree()
        work=self.tree()
        before=self.state(work)
        with self.assertRaisesRegex(ValueError,'complete R8'):
            kit.prepare(work,r9=True)
        self.assertEqual(self.state(work),before)
        with self.assertRaisesRegex(ValueError,'complete R8'):
            _build({},True,True,True,True,False,None,handoff=True,r7=True,r9=True)
        kit.prepare(control,r8=True)
        expected=self.state(control)
        raw=expected[kit.UNIT]
        for stale in (raw,kit.returned_guide(raw)+b' ',before[kit.UNIT]):
            with self.assertRaises(ValueError):
                kit.recover_input(stale)
        expected[kit.UNIT]=kit.recover_input(kit.returned_guide(raw))
        self.assertEqual(kit.digest(expected[kit.UNIT]),'b6e1bf7a4aa724e02be0eeefa84f658504bab178164cd3076f889fe1470e1a77')
        self.assertEqual(kit.prepare(work,r8=True,r9=True)[kit.UNIT],kit.digest(expected[kit.UNIT]))
        self.assertEqual(self.state(work),expected)

    def test_wide_window_and_receiver_in_isolation(self):
        from test_ce_audio_preemption import AudioPreemption
        work=self.tree()
        with self.assertRaisesRegex(ValueError,'requires R9'):
            kit.prepare(work,r8=True,swipe=True)
        source=work/'src/ce'
        shutil.copytree(kit.ROOT/'src/ce',source,dirs_exist_ok=True)
        test=work/'tests'
        test.mkdir()
        for name in ('ce_manual_disconnect.cpp','ce_a011_moves.c'):
            shutil.copyfile(kit.ROOT/'tests'/name,test/name)
        original=(source/kit.SWIPE).read_bytes()
        (source/kit.SWIPE).write_bytes(original+b' ')
        before=self.state(work)
        with self.assertRaisesRegex(ValueError,'modified CE source'):
            kit.prepare(work,r8=True,r9=True,swipe=True)
        self.assertEqual(self.state(work),before)
        (source/kit.SWIPE).write_bytes(original)
        changes=kit.prepare(work,r8=True,r9=True,swipe=True)
        self.assertEqual(changes[kit.WINDOW],'c8e85a4a51f1d686a6ebcd9ee6503f3881a3d6fbcacc37c7561202687d9914d8')
        self.assertEqual(changes[kit.READER],'f47863de5c8a27baa699b99bd7df61137b0fbcbd4e41cbf0b1dd8536c5a5f27f')
        self.assertEqual(changes[kit.SWIPE],kit.SWIPE_PIN)
        runner=AudioPreemption()
        runner.run_arm(test/'ce_a011_moves.c','-DCHECK_A011_WIDE')
        flags=('-fno-exceptions','-fno-rtti',
                       '-DI30_CE_DDRAW_OUTPUT','-DOASIS_GRACE19','-DOASIS_OWNER54',
                       '-DOASIS_EXIT55','-DOASIS_RECHECK55','-DOASIS_CLAIM56',
                       '-DOASIS_CONTACT_RELEASE','-DOASIS_ROUTE62','-DOASIS_TRANSITION83',
                       '-DOASIS_PRESENT109','-DCHECK_A011_BURST','-DCHECK_A011_MOVES')
        runner.run_arm(test/'ce_manual_disconnect.cpp',*flags,'-DCHECK_A011_WIDE')
        runner.run_arm(test/'ce_manual_disconnect.cpp',*flags)

    def test_display_retry_matches_all_three_arm_trials(self):
        from check188_worker import _build
        from check_a011_r10_pressure import reference
        for swipe,retry in ((False,True),(True,False),(False,False)):
            work=self.tree()
            before=self.state(work)
            options=dict(r8=True,r9=True,swipe=swipe,retry=retry,display_retry=True)
            with self.assertRaisesRegex(ValueError,'complete R10'):
                kit.prepare(work,**options)
            with self.assertRaisesRegex(ValueError,'complete R10'):
                _build({},True,True,True,True,False,None,handoff=True,r7=True,**options)
            self.assertEqual(self.state(work),before)
        for enabled in (False,True):
            work=self.tree()
            for name in (*kit.RETRY_PINS,kit.SWIPE):
                path=work/'src/ce'/name
                path.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(kit.ROOT/'src/ce'/name,path)
            actual=kit.prepare(work,r8=True,r9=True,swipe=True,retry=True,display_retry=enabled)
            if enabled:
                for name in ('guide-display','display-wrap','yield-rear'):
                    self.assertEqual(actual,reference('r10-'+name)['composition'])
                with self.assertRaises(ValueError):
                    kit.display_rearm(self.state(work))
            else:
                self.assertEqual(actual,reference('r10-sizing')['sources'])

    def test_recovery_read_requires_tested_display_and_output(self):
        from check188_worker import _build
        from check_a011_r10_pressure import reference
        work=self.tree()
        before=self.state(work)
        selected=dict(r8=True,r9=True,swipe=True,retry=True,retry_read=True)
        with self.assertRaisesRegex(ValueError,'display retry'):
            kit.prepare(work,**selected)
        with self.assertRaisesRegex(ValueError,'display retry'):
            _build({},True,True,True,True,False,None,handoff=True,r7=True,**selected)
        self.assertEqual(self.state(work),before)
        with self.assertRaises(ValueError):
            kit.recovery_read(before)
        for name in (*kit.RETRY_PINS,kit.SWIPE):
            path=work/'src/ce'/name
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(kit.ROOT/'src/ce'/name,path)
        actual=kit.prepare(work,display_retry=True,**selected)
        self.assertEqual(actual,reference('r10-retry-input')['composition'])
        with self.assertRaises(ValueError):
            kit.recovery_read(self.state(work))

    def test_open_observation_requires_complete_r11(self):
        from check188_worker import _build
        from check_a011_r10_pressure import reference
        baseline=reference('r11-sizing')['sources']
        selected=dict(r8=True,r9=True,swipe=True,retry=True,display_retry=True)
        for mode in ('disabled','enabled','damaged'):
            work=self.tree()
            for name in (*kit.RETRY_PINS,kit.SWIPE,kit.ACQUIRE):
                path=work/'src/ce'/name
                path.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(kit.ROOT/'src/ce'/name,path)
            before=self.state(work)
            with self.assertRaisesRegex(ValueError,'requires R11'):
                kit.prepare(work,wave_open=True,**selected)
            with self.assertRaisesRegex(ValueError,'requires R11'):
                _build({},True,True,True,True,False,None,handoff=True,r7=True,wave_open=True,**selected)
            self.assertEqual(self.state(work),before)
            if mode=='damaged':
                (work/'src/ce'/kit.ACQUIRE).write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError,'modified CE source'):
                    kit.prepare(work,wave_open=True,retry_read=True,**selected)
                self.assertEqual(self.state(work),before)
                continue
            actual=kit.prepare(work,wave_open=mode=='enabled',retry_read=True,**selected)
            if mode=='disabled':
                self.assertEqual(actual,baseline)
                continue
            raw=self.state(work)[kit.UNIT]
            self.assertEqual(actual,baseline|{kit.UNIT:kit.digest(raw),kit.ACQUIRE:kit.ACQUIRE_PIN})
            self.assertEqual(raw.count(b'acquire_route(video, video->external91);'),2)
            self.assertEqual(raw.count(b'acquire_route(video, 0);'),1)
            self.assertEqual(raw.count(b'acquire_route(v, 0);'),1)
            self.assertNotIn(b'i30_playback_acquire',raw)
            with self.assertRaises(ValueError):
                kit.observe_acquire(raw)

    def test_usb_return_guard_is_bound_to_the_tested_receiver(self):
        from check188_worker import _build
        from check_a011_handoff import reference
        selected=dict(r8=True,r9=True,swipe=True,retry=True,display_retry=True,retry_read=True)
        work=self.tree()
        for name in (*kit.RETRY_PINS,kit.SWIPE,kit.ACQUIRE,kit.CLIENT):
            path=work/'src/ce'/name
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(kit.ROOT/'src/ce'/name,path)
        before=self.state(work)
        with self.assertRaisesRegex(ValueError,'observed opens'):
            kit.prepare(work,version_return=True,**selected)
        with self.assertRaisesRegex(ValueError,'observed opens'):
            _build({},True,True,True,True,False,None,handoff=True,r7=True,version_return=True,**selected)
        client=work/'src/ce'/kit.CLIENT
        raw=client.read_bytes()
        client.write_bytes(raw+b' ')
        with self.assertRaisesRegex(ValueError,'modified CE source'):
            kit.prepare(work,wave_open=True,version_return=True,**selected)
        self.assertEqual(self.state(work),before)
        client.write_bytes(raw)
        actual=kit.prepare(work,wave_open=True,version_return=True,**selected)
        self.assertEqual(actual,reference('r11-usb-limit')['sources'])
        self.assertEqual(client.read_bytes(),b'#define OASIS_VERSION_RETURN 1\n'+raw)

    def test_spacing_is_opt_in_and_changes_only_one_anchored_site(self):
        from check188_worker import _build
        from check_a011_pair import sizing12
        from check_a011_handoff import reference
        selected=dict(r8=True,r9=True,swipe=True,retry=True,display_retry=True,
                      retry_read=True,wave_open=True)
        work=self.tree()
        for name in (*kit.RETRY_PINS,kit.SWIPE,kit.ACQUIRE,kit.CLIENT):
            path=work/'src/ce'/name
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(kit.ROOT/'src/ce'/name,path)
        before=self.state(work)
        with self.assertRaisesRegex(ValueError,'spacing requires R12'):
            kit.prepare(work,space_read=True,**selected)
        with self.assertRaisesRegex(ValueError,'spacing requires R12'):
            _build({},True,True,True,True,False,None,handoff=True,r7=True,space_read=True,**selected)
        self.assertEqual(before,self.state(work))
        actual=kit.prepare(work,space_read=True,version_return=True,**selected)
        prior=sizing12()['sources']
        self.assertEqual(actual,prior|{kit.UNIT:reference('r12-ui-spacing')['source']})
        raw=(work/'src/ce'/kit.UNIT).read_bytes()
        change=b'            if (!video->busy_deadline)\n                video->next_poll = GetTickCount() + 20U;\n'
        self.assertEqual(raw.count(change),1)
        self.assertEqual(kit.digest(raw.replace(change,b'')),prior[kit.UNIT])
        with self.assertRaises(ValueError):kit.space_failed_read(raw)

    def test_contact_return_preserves_deadline_and_all_other_sources(self):
        from check188_worker import _build
        from check_a011_pair import sizing12
        from check_a011_ui_yield import contact_boundary
        flags=dict(r8=True,r9=True,swipe=True,retry=True,display_retry=True,retry_read=True,
                   wave_open=True,contact_return=True)
        work=self.tree()
        for name in (*kit.RETRY_PINS,kit.SWIPE,kit.ACQUIRE,kit.CLIENT):
            path=work/'src/ce'/name
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(kit.ROOT/'src/ce'/name,path)
        before=self.state(work)
        for conflict in ({},{'version_return':True,'space_read':True},
                         {'version_return':True,'media_head':True}):
            with self.assertRaisesRegex(ValueError,'standalone R12'):
                kit.prepare(work,**flags,**conflict)
            with self.assertRaisesRegex(ValueError,'standalone R12'):
                _build({},True,True,True,True,False,None,handoff=True,r7=True,**flags,**conflict)
        self.assertEqual(before,self.state(work))
        got=kit.prepare(work,version_return=True,**flags)
        self.assertEqual(got,sizing12()['sources']|{kit.UNIT:kit.CONTACT_PROJECTION})
        actual=(work/'src/ce'/kit.UNIT).read_bytes()
        with self.assertRaises(ValueError):kit.return_after_contact(actual)
        self.assertNotIn(b'video->next_poll = GetTickCount() + 20U;',actual)
        other=self.tree()
        for name in (*kit.RETRY_PINS,kit.SWIPE,kit.ACQUIRE,kit.CLIENT):
            path=other/'src/ce'/name
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(kit.ROOT/'src/ce'/name,path)
        flags.pop('contact_return')
        self.assertEqual(kit.prepare(other,version_return=True,**flags),sizing12()['sources'])
        self.assertEqual(contact_boundary((other/'src/ce'/kit.UNIT).read_bytes()),actual)

    def test_drained_music_is_opt_in_only(self):
        from check188_worker import _build
        from check_a011_pair import sizing12
        flags=dict(r8=True,r9=True,swipe=True,retry=True,display_retry=True,retry_read=True,
                   wave_open=True,media_head=True)
        work=self.tree()
        for name in (*kit.RETRY_PINS,kit.SWIPE,kit.ACQUIRE,kit.CLIENT,kit.DRAINED_FILE):
            path=work/'src/ce'/name
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(kit.ROOT/'src/ce'/name,path)
        before=self.state(work)
        for conflict in ({},{'version_return':True,'space_read':True}):
            with self.assertRaisesRegex(ValueError,'unchanged R12'):
                kit.prepare(work,**flags,**conflict)
            with self.assertRaisesRegex(ValueError,'unchanged R12'):
                _build({},True,True,True,True,False,None,handoff=True,r7=True,**flags,**conflict)
        self.assertEqual(before,self.state(work))
        pins=kit.prepare(work,version_return=True,**flags)
        self.assertEqual(pins,sizing12()['sources']|{kit.UNIT:kit.DRAINED_PROJECTION})
        with self.assertRaises(ValueError):
            kit.drained_head((work/'src/ce'/kit.UNIT).read_bytes(),b'')

    def test_full_mix_requires_exact_queue_and_independent_profile(self):
        from check188_worker import _build
        from check_a011_pair import sizing12
        flags=dict(r8=True,r9=True,swipe=True,retry=True,display_retry=True,retry_read=True,
                   wave_open=True,full_mix=True)
        work=self.tree()
        for name in (*kit.RETRY_PINS,kit.SWIPE,kit.ACQUIRE,kit.CLIENT,*kit.MIX_PINS):
            path=work/'src/ce'/name
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(kit.ROOT/'src/ce'/name,path)
        before=self.state(work)
        for conflict in ({},{'version_return':True,'space_read':True},
                         {'version_return':True,'contact_return':True},
                         {'version_return':True,'media_head':True}):
            with self.assertRaisesRegex(ValueError,'mix requires standalone R12'):
                kit.prepare(work,**flags,**conflict)
            with self.assertRaisesRegex(ValueError,'mix requires standalone R12'):
                _build({},True,True,True,True,False,None,handoff=True,r7=True,**flags,**conflict)
        queue,body=[work/'src/ce'/name for name in (kit.QUEUE,kit.FULL_MIX)]
        original=body.read_bytes()
        body.write_bytes(original+b' ')
        with self.assertRaisesRegex(ValueError,'modified CE source'):
            kit.prepare(work,**flags,version_return=True)
        self.assertEqual(before,self.state(work))
        body.write_bytes(original)
        raw=queue.read_bytes()
        with self.assertRaises(ValueError):kit.complete_blocks(raw+b' ',original)
        result=kit.prepare(work,version_return=True,**flags)
        self.assertEqual(result,sizing12()['sources']|{kit.QUEUE:kit.MIX_COMPOSED})
        self.assertEqual(queue.read_bytes(),kit.complete_blocks(raw,original))

    def test_version_event_exclusive_and_pinned(self):
        from check188_worker import _build
        from check_a011_pair import sizing12
        flags=dict(r8=True,r9=True,swipe=True,retry=True,display_retry=True,retry_read=True,
                   wave_open=True,version_event=True)
        work=self.tree()
        for name in (*kit.RETRY_PINS,kit.SWIPE,kit.ACQUIRE,kit.CLIENT,kit.VERSION_EVENT):
            path=work/'src/ce'/name
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(kit.ROOT/'src/ce'/name,path)
        before=self.state(work)
        for key in (None,'full_mix','space_read','media_head','contact_return'):
            conflict={key:True,'version_return':True} if key else {}
            with self.assertRaisesRegex(ValueError,'version event requires standalone R12'):
                kit.prepare(work,**flags,**conflict)
            with self.assertRaisesRegex(ValueError,'version event requires standalone R12'):
                _build({},True,True,True,True,False,None,handoff=True,r7=True,**flags,**conflict)
        client,body=[work/'src/ce'/name for name in (kit.CLIENT,kit.VERSION_EVENT)]
        template=body.read_bytes()
        body.write_bytes(template+b' ')
        with self.assertRaisesRegex(ValueError,'modified CE source'):
            kit.prepare(work,**flags,version_return=True)
        body.write_bytes(template)
        self.assertEqual(before,self.state(work))
        raw=b'#define OASIS_VERSION_RETURN 1\n'+client.read_bytes()
        with self.assertRaises(ValueError):kit.version_event_guard(raw+b' ',template)
        result=kit.prepare(work,version_return=True,**flags)
        self.assertEqual(result,sizing12()['sources']|{kit.CLIENT:kit.GUARDED_VERSION})
        self.assertEqual(client.read_bytes(),kit.version_event_guard(raw,template))

    def test_switch_event_requires_exact_version_guard(self):
        from check188_worker import _build
        from check_a011_pair import sizing12
        flags=dict(r8=True,r9=True,swipe=True,retry=True,display_retry=True,retry_read=True,
                   wave_open=True,version_return=True,switch_event=True)
        work=self.tree()
        for name in (*kit.RETRY_PINS,kit.SWIPE,kit.ACQUIRE,kit.CLIENT,kit.VERSION_EVENT,kit.SWITCH_EVENT):
            path=work/'src/ce'/name
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(kit.ROOT/'src/ce'/name,path)
        before=self.state(work)
        with self.assertRaisesRegex(ValueError,'switch event requires R13'):
            kit.prepare(work,**flags)
        with self.assertRaisesRegex(ValueError,'switch event requires R13'):
            _build({},True,True,True,True,False,None,handoff=True,r7=True,**flags)
        client,version,body=[work/'src/ce'/name for name in (kit.CLIENT,kit.VERSION_EVENT,kit.SWITCH_EVENT)]
        raw=b'#define OASIS_VERSION_RETURN 1\n'+client.read_bytes()
        template=body.read_bytes()
        with self.assertRaises(ValueError):kit.switch_event_guard(raw,template)
        body.write_bytes(template+b' ')
        with self.assertRaisesRegex(ValueError,'modified CE source'):
            kit.prepare(work,**flags,version_event=True)
        body.write_bytes(template)
        self.assertEqual(before,self.state(work))
        base=kit.version_event_guard(raw,version.read_bytes())
        result=kit.prepare(work,**flags,version_event=True)
        self.assertEqual(result,sizing12()['sources']|{kit.CLIENT:kit.GUARDED_SWITCH})
        self.assertEqual(client.read_bytes(),kit.switch_event_guard(base,template))

    def test_prior_terminal_poll_is_scoped_to_retry_candidate(self):
        from check188_worker import EnrolledUsb
        client=object.__new__(EnrolledUsb)
        client.events={4:'Ready',5:'Failure',6:'Switch'}
        for h in (4,5,6):
            with self.assertRaises(AssertionError):client.WaitForSingleObject(h,0)
        with patch.object(EnrolledUsb,'drain_fixture',True):
            for h in (4,5):
                self.assertEqual(client.WaitForSingleObject(h,0),258)
                with self.assertRaises(AssertionError):client.WaitForSingleObject(h,1)
            with self.assertRaises(AssertionError):client.WaitForSingleObject(6,0)
        self.assertFalse(client.drain_fixture)

    def test_prior_result_gate_requires_both_previous_guards(self):
        from check188_worker import _build
        from check_a011_pair import sizing12
        opts=dict(r8=True,r9=True,swipe=True,retry=True,display_retry=True,retry_read=True,
                  wave_open=True,version_return=True,version_event=True,drain_event=True)
        work=self.tree()
        for name in (*kit.RETRY_PINS,kit.SWIPE,kit.ACQUIRE,kit.CLIENT,kit.VERSION_EVENT,
                     kit.SWITCH_EVENT,kit.DRAIN_EVENT):
            path=work/'src/ce'/name
            path.parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(kit.ROOT/'src/ce'/name,path)
        before=self.state(work)
        with self.assertRaisesRegex(ValueError,'drain requires START'):
            kit.prepare(work,**opts)
        with self.assertRaisesRegex(ValueError,'drain requires START'):
            _build({},True,True,True,True,False,None,handoff=True,r7=True,**opts)
        client,version,switch,body=[work/'src/ce'/name for name in
                                 (kit.CLIENT,kit.VERSION_EVENT,kit.SWITCH_EVENT,kit.DRAIN_EVENT)]
        src=b'#define OASIS_VERSION_RETURN 1\n'+client.read_bytes()
        template=body.read_bytes()
        with self.assertRaises(ValueError):kit.drain_guard(src,template)
        body.write_bytes(template+b' ')
        with self.assertRaisesRegex(ValueError,'modified CE source'):
            kit.prepare(work,**opts,switch_event=True)
        body.write_bytes(template)
        self.assertEqual(before,self.state(work))
        start=kit.switch_event_guard(kit.version_event_guard(src,version.read_bytes()),switch.read_bytes())
        result=kit.prepare(work,**opts,switch_event=True)
        self.assertEqual(result,sizing12()['sources']|{kit.CLIENT:kit.DRAINED_ATTACH})
        self.assertEqual(client.read_bytes(),kit.drain_guard(start,template))

    def test_partial_profiles_never_start(self):
        from check188_worker import _build
        with self.assertRaisesRegex(ValueError,"complete"):
            _build({},True,True,True,True,False,None,handoff=True,r8=True)
        for index in range(6):
            options=[True,True,True,True,False,True]
            options[index]=not options[index]
            with self.subTest(option=index),self.assertRaisesRegex(ValueError,'complete'):
                _build({},*options[:-1],None,handoff=options[-1],r7=True)

    def test_drift_and_wrong_directory(self):
        with self.assertRaises(ValueError):
            kit.prepare(kit.ROOT)
        for item in kit.PINS:
            with self.subTest(item=item):
                work=self.tree()
                path=work/'src/ce'/item
                path.write_bytes(path.read_bytes()+b'\n')
                before=self.state(work)
                with self.assertRaises(ValueError):
                    kit.prepare(work)
                self.assertEqual(self.state(work),before)

    def test_shared_file_rejected_before_writes(self):
        work=self.tree()
        path=work/'src/ce'/kit.WINDOW
        (work/'copy.cpp').hardlink_to(path)
        before=self.state(work)
        with self.assertRaisesRegex(ValueError,'unlinked'):
            kit.prepare(work)
        self.assertEqual(self.state(work),before)
