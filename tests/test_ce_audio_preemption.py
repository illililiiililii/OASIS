"""Run isolated native projection checks with ARM GNU and Unicorn."""
import os
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory
import unittest

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_SP

ROOT = Path(__file__).resolve().parents[1]
CC = Path(os.environ.get('LOCALAPPDATA', '')) / 'i30-phase5-tools/arm-gnu-14.2/bin/arm-none-eabi-gcc.exe'


class AudioPreemption(unittest.TestCase):
    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_two_predecessors_actually_returned_once(self):
        from check96_start import FLAGS,trial,validate
        from check96_returned import AHEAD,PAIR
        self.run_arm('ce_flow94.c',*FLAGS,AHEAD,PAIR,'-DGUARDS94')
        for wake,n,accepted,events in ((48,3,40,1),(64,3,40,1),(48,4,13,1),(48,99,13,1),
                                       (48,1,40,0),(16,3,40,0)):
            data=trial(self,wake,AHEAD,PAIR,f'-DREJECT94={n}')
            row=validate(data[:31],wake,0)
            self.assertEqual((row['accepted'],row['driver_full'],data[-1]),(accepted,0,events))
            if accepted==13:
                self.assertEqual((row['credits'],row['blocks'],row['remaining']),(5,17,16384))

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_first_serial_header_has_time_to_finish(self):
        from check96_start import FLAGS,trial,validate
        delay='-DOASIS_AHEAD96'
        self.run_arm('ce_flow94.c',*FLAGS,delay,'-DGUARDS94')
        for wake in (4,16,32,48):
            data=trial(self,wake,delay,'-DHOLD95=140')
            verify=validate(data,wake,140)
            self.assertEqual(data[:3],(40,40,128))
            self.assertEqual(verify['first_pressure'][12:],[912,932,872,892])
        for rejects,expected in ((2,(40,40,128)),(3,(13,5,17)),(99,(13,5,17))):
            data=trial(self,48,delay,f'-DREJECT94={rejects}')
            self.assertEqual(data[:3],expected)
            self.assertEqual(data[7:9],(0,0))
            self.assertEqual(data[5],0 if rejects==2 else 16384)
            self.assertLessEqual(data[14],21)

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_late_serial_completion_at_full_prompt_pressure(self):
        from check95_ring import trial,check,options
        flags=options(True)+['-DOASIS_RING95']
        self.run_arm('ce_flow94.c',*flags,'-DGUARDS94')
        for wake,hold in ((48,80),(64,100),(4,140)):
            for candidate in (False,True):
                data=trial(self,wake,hold,candidate)
                check(data,wake,hold)
                expected=(12,4,14) if hold==140 else (40,40,128) if candidate else (13,5,18)
                self.assertEqual(data[:3],expected)
        for option,expected in (('-DPRIOR95=99',12),('-DREJECT94=2',40),('-DREJECT94=3',12)):
            wake=4 if option=='-DPRIOR95=99' else 48
            data=self.run_arm('ce_flow94.c',*flags,option,f'-DWAKE94={wake}','-DTRACE95')
            self.assertEqual(data[:3],(40,40,128) if expected==40 else (12,4,14))
            self.assertEqual(data[7:9],(0,0))
            self.assertLessEqual(data[14],21)

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_two_wave_rejections_on_a_serial_prompt_ring(self):
        from check95_prime import options
        self.run_arm('ce_flow94.c',*options(True),'-DGUARDS94')
        for enabled in (False,True):
            result=self.run_arm('ce_flow94.c',*options(enabled),'-DWAKE94=48','-DREJECT94=2','-DTRACE95')
            self.assertEqual(result[:3],(40,40,128) if enabled else (12,4,14))
            self.assertEqual(result[3],8)
            self.assertEqual(result[7:9],(0,0))
            self.assertLessEqual(result[14],21)

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_guidance_copy_loss_and_next_navigation_pcm(self):
        for flags in ((), ('-DOASIS_STAGE95','-DOASIS_PRIME95','-DOASIS_COMBINED95')):
            self.run_arm('ce_reopen183.c',*flags)

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_reacquired_output_after_camera_does_not_block_the_next_prompt(self):
        for extra in ((), ('-DOASIS_STAGE95','-DOASIS_PRIME95','-DOASIS_COMBINED95')):
            self.run_arm('ce_navi95.c','-DCHECK_REACQUIRE182','-DOASIS_REACQUIRE182','-DOASIS_NAVI95',*extra)

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_navigation_focus_on_an_established_external_media_lease(self):
        self.run_arm('ce_navi95.c')
        self.run_arm('ce_navi95.c','-DOASIS_NAVI95')
        self.run_arm('ce_navi95.c','-DOASIS_NAVI95','-DOASIS_STAGE95','-DOASIS_PRIME95','-DOASIS_COMBINED95')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_inline90_retains_publication_barrier(self):
        self.run_arm('ce_inline90.c')
        self.run_arm('ce_inline90.c','-DOASIS_FAIR90')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_join89_stale_job_wake(self):
        self.run_arm('ce_join89.c')
        self.run_arm('ce_join89.c','-DOASIS_JOIN89')
        self.run_arm('ce_join89.c','-DOASIS_JOIN89','-DOASIS_YIELD89')
        self.run_arm('ce_join89.c','-DOASIS_JOIN89','-DOASIS_PRIME92')
        self.run_arm('ce_join89.c','-DOASIS_JOIN89','-DOASIS_GAP92')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_packed106_worker_snapshot_and_lossless_fallback(self):
        self.run_arm('ce_pack106.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_split70_snapshot(self):
        self.run_arm('ce_snapshot70.c')
        self.run_arm('ce_snapshot70.c','-DOASIS_PC_SW88','-DOASIS_SPLIT70','-DOASIS_PLANE89')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_guidance_trial_real_projection_wire_dispatch(self):
        self.run_arm('ce_guidance_wire.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_trial_guidance_service_descriptor_bounds(self):
        self.run_arm('ce_guidance_services.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_trial_shared_output_lifecycle(self):
        self.run_arm('ce_guidance_trial.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_trial_channels_hold_credit_until_bounded_copy(self):
        self.run_arm('ce_guidance_channels.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_trial_guidance_tail_wait_busy_and_stop(self):
        self.run_arm('ce_guidance_tail.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_full_pcm_masked_render_is_byte_identical(self):
        self.run_arm('ce_pcm_prepare_equivalence.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_a011_startup_music_limit_and_retry(self):
        self.run_arm('ce_a011_startup.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_reverse_panel_isolated_media_and_retry(self):
        self.run_arm('ce_a011_reverse.c')
        # The optional renderer at 100% must retain the original output,
        # including saturating addition and the normal ownership rules.
        for fixture in ('ce_pcm_prepare_equivalence.c','ce_pcm_queue.c'):
            self.run_arm(fixture,'-DOASIS_REVERSE_LEVEL')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_trial_transactional_pcm_queue(self):
        self.run_arm('ce_pcm_queue.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_guidance_resampling_packet_boundaries_and_reset(self):
        self.run_arm('ce_guidance_resample.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_three_source_pcm_render(self):
        self.run_arm('ce_pcm_mix.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_busy_pcm_credit_after_wave_retry(self):
        self.run_arm('ce_audio_preemption.c', '-DI30_PCM_CREDIT_TRIAL')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_device_pcm_backpressure_and_revoke(self):
        self.run_arm('ce_audio_preemption.c', '-DI30_DEVICE_BUILD')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_native_pcm_and_focus_after_stock_preemption(self):
        self.run_arm('ce_audio_preemption.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_a011_open_observer(self):
        self.run_arm('ce_a011_route_open.c','-DCHECK_OPEN_OBSERVER')
        self.run_arm('ce_a011_route_open.c','-DCHECK_OPEN_OBSERVER','-DCHECK_SPLIT_OPEN')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_device_session_route_observer(self):
        self.run_arm('ce_route165.c')
        self.run_arm('test_ce_wave.c', '-DI30_WAVE_ARM_TEST', '-DI30_DEVICE_BUILD',
                     '-DOASIS_PLAYBACK_FOUR=1', '-DOASIS_WAVE_SOAK158', '-DI30_DEVICE_ROUTE_STATUS')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_sw_copy_lease_during_camera_preemption(self):
        self.run_arm('ce_copy173.c','-DOASIS_SW_COPY173')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_device_prompt_gap_camera_keeps_resume_eligibility(self):
        self.run_arm('ce_camera161.c','-DOASIS_MEDIA_BURST','-DOASIS_MEDIA_REJOIN',
                     '-DOASIS_PROMPT_GAP','-DCHECK_GAP184')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_device_camera_preempts_shared_data_and_credit(self):
        for flags in ((), ('-DOASIS_MEDIA_BURST', '-DOASIS_MEDIA_REJOIN')):
            self.run_arm('ce_camera161.c', *flags)

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_device_paired_wave_disconnect_soak(self):
        self.run_arm('test_ce_wave.c', '-DI30_WAVE_ARM_TEST', '-DI30_DEVICE_BUILD',
                     '-DOASIS_PLAYBACK_FOUR=1', '-DOASIS_WAVE_SOAK158')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_device_wave_retries_heap_cleanup_without_reopening_closed_objects(self):
        for flags in ((), ('-DOASIS_PLAYBACK_FOUR=1',)):
            self.run_arm('test_ce_wave.c', '-DI30_WAVE_ARM_TEST', '-DI30_DEVICE_BUILD', *flags)

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_wave_retries_pending_closes_without_acquiring_or_touching_active_leases(self):
        self.run_arm('test_ce_wave.c', '-DI30_WAVE_ARM_TEST')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_closed_guidance_device_keeps_output_lease_and_microphone(self):
        self.run_arm('test_ce_wave.c', '-DI30_WAVE_ARM_TEST', '-DOASIS_PLAYBACK_FOUR=1',
                     '-DOASIS_FUSION58', '-DOASIS_CLOSED117')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_deep121_wave_ownership_and_teardown(self):
        self.run_arm('test_ce_wave.c', '-DI30_WAVE_ARM_TEST', '-DOASIS_PLAYBACK_FOUR=1',
                     '-DOASIS_FUSION58', '-DOASIS_CLOSED117', '-DOASIS_DEEP121')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_extended_output_ring_preserves_driver_ownership(self):
        self.run_arm('test_ce_wave.c', '-DI30_WAVE_ARM_TEST', '-DOASIS_PLAYBACK_FOUR=1')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_rejected_video_worker_revocation_releases_only_its_audio(self):
        self.run_arm('ce_worker_wave_preemption.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_compact54_one_hour_pcm_order(self):
        self.run_arm('ce_compact54_soak.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_isolated_reverse58(self):
        self.run_arm('ce_reverse58.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_audio54_ownership(self):
        self.run_arm('ce_audio54.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_a011_slow_touch_preemption_boundaries(self):
        self.run_arm('ce_a011_post.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_a011_sound_requires_positive_route_proof(self):
        self.run_arm('ce_a011_authority.c')

    def test_a011_source_volume_observations(self):
        self.run_arm('ce_a011_volume.c')
        self.run_arm('ce_a011_volume.c','-DCHECK_PREVIOUS_OWNER')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_a011_volume_delayed_report(self):
        self.run_arm('ce_a011_volume.c','-DCHECK_VOLUME_LATE')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_a011_volume_invalid_power(self):
        self.run_arm('ce_a011_volume.c','-DCHECK_VOLUME_POWER')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_preferences54(self):
        self.run_arm('ce_preferences54.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_checked_home54_options(self):
        self.run_arm('ce_oasis54_options.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_expired_stop_rechecks_picture_at_signal(self):
        self.run_arm('ce_manual_disconnect.cpp','-fno-exceptions','-fno-rtti',
                     '-DOASIS_GRACE19','-DOASIS_OWNER54','-DOASIS_EXIT55','-DOASIS_RECHECK55')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_stop_claim56_both_orderings(self):
        self.run_arm('ce_manual_disconnect.cpp','-fno-exceptions','-fno-rtti',
                     '-DOASIS_GRACE19','-DOASIS_OWNER54','-DOASIS_EXIT55','-DOASIS_RECHECK55','-DOASIS_CLAIM56')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_manual_usb_export_and_review(self):
        self.run_arm('ce_settings55.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_exit55_stop_before_signal(self):
        self.run_arm('ce_manual_disconnect.cpp','-fno-exceptions','-fno-rtti',
                     '-DOASIS_GRACE19','-DOASIS_OWNER54','-DOASIS_EXIT55')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_covered_map_is_not_app_list_exit(self):
        self.run_arm('ce_manual_disconnect.cpp','-fno-exceptions','-fno-rtti',
                     '-DOASIS_GRACE19','-DOASIS_OWNER54')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_manual_disconnect_after_frame_and_rear_priority(self):
        self.run_arm('ce_manual_disconnect.cpp', '-fno-exceptions', '-fno-rtti')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_local_exit_deadline_and_camera_override(self):
        self.run_arm('ce_manual_disconnect.cpp', '-fno-exceptions', '-fno-rtti', '-DOASIS_GRACE19')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_crossed_goodbye_retires_only_the_locally_closing_listener(self):
        self.run_arm('ce_audio_preemption.c', '-DOASIS_GRACE19')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_goodbye_drops_held_pcm_and_does_not_ack_a_closing_stream(self):
        self.run_arm('ce_audio_preemption.c', '-DOASIS_GRACE19', '-DI30_PCM_CREDIT_TRIAL')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_first_ddraw_frame_followed_by_terminal_before_timer(self):
        flags=('-fno-exceptions','-fno-rtti','-DI30_CE_DDRAW_OUTPUT',
               '-DI30_DDRAW_RECHECK_TRIAL','-DCHECK_PRESENT109')
        self.run_arm('ce_manual_disconnect.cpp',*flags)
        self.run_arm('ce_manual_disconnect.cpp',*flags,'-DOASIS_PRESENT109')
        self.run_arm('ce_manual_disconnect.cpp',*flags,'-DOASIS_PRESENT109',
                     '-DOASIS_GRACE19','-DOASIS_OWNER54','-DOASIS_EXIT55',
                     '-DOASIS_RECHECK55','-DOASIS_CLAIM56')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_ddraw_queued_recheck_at_current_owner(self):
        self.run_arm('ce_manual_disconnect.cpp', '-fno-exceptions', '-fno-rtti',
                     '-DI30_CE_DDRAW_OUTPUT', '-DI30_DDRAW_RECHECK_TRIAL')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_virtual_direct_mic_open_only_with_active_projection(self):
        self.run_arm('ce_audio_preemption.c', '-DI30_MIC_DIRECT_TRIAL', '-DI30_FIELD_DIAGNOSTICS',
                     '-DI30_FIELD_ACCEL_DETAIL')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_native_pcm_counters_and_mic_ack(self):
        self.run_arm('ce_audio_preemption.c', '-DI30_FIELD_DIAGNOSTICS', '-DI30_FIELD_ACCEL_DETAIL')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_field_log_disable_quota_and_short_write(self):
        self.run_arm('ce_field_diag.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_extended_field_sample_stays_together_after_rotation(self):
        self.run_arm('ce_field_diag.c', '-DI30_FIELD_ACCEL_DETAIL')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_diagnostic_video_wait_preserves_handshake_output_poll_and_cancel(self):
        self.run_arm('ce_usb_wait.c')
        self.run_arm('ce_usb_wait.c', '-DI30_VIDEO_FAST_POLL')
        self.run_arm('ce_usb_wait.c', '-DI30_VIDEO_BATCH_READ')
        self.run_arm('ce_usb_wait.c', '-DOASIS_PCM_WINDOW')
        self.run_arm('ce_usb_wait.c', '-DOASIS_PCM_WINDOW', '-DOASIS_PCM_SPAN_TRIAL')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_reconnect_version_ready_preserves_auth_errors_across_attempts(self):
        self.run_arm('ce_usb_reconnect.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_projection_waits_only_for_cancelled_gate_to_drain(self):
        self.run_arm('ce_usb_gate_drain.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_cancelled_win_ce_usb_listener_does_not_claim_new_pipes(self):
        self.run_arm('ce_usb_pipe_cancel.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_win_ce_usb_failure_event_cannot_cross_a_retiring_gate(self):
        self.run_arm('ce_usb_status_owner.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_projection_cancel_during_driver_registration(self):
        self.run_arm('ce_usb_cancel_registration.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_win_ce_usb_listener_can_restart_after_partial_driver_registration(self):
        self.run_arm('ce_usb_registry_reopen.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_render_pending_hidden_surface_cannot_authorize_capture(self):
        self.run_arm('ce_mic_surface.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_delayed_stop_after_regrant(self):
        for mode in ((), ('-DI30_RETURN15_TRIAL',)):
            self.run_arm('ce_audio_preemption.c','-DI30_RETURN15_CASES',*mode)
        self.run_arm('ce_audio_preemption.c','-DI30_RETURN15_TRIAL')

    def test_oasis40_passive_trial(self):
        self.run_arm('ce_oasis40_trial.c')

    def test_oasis42_poc(self):
        src = Path(os.environ.get('LOCALAPPDATA', '')) / 'i30-gd13my/aare-build/h264bsd/src'
        if not src.is_dir():
            self.skipTest('local h264bsd source required')
        from build_ce_usb import prepare_h264_poc
        with TemporaryDirectory() as tmp:
            current = prepare_h264_poc(src, Path(tmp))
            old = Path(tmp) / 'previous.o'
            name = 'h264bsd_pic_order_cnt.c'
            subprocess.run([CC, '-mcpu=cortex-a8', '-marm', '-Os', '-fshort-wchar',
                            '-Dh264bsdDecodePicOrderCnt=previous_poc', '-c', src/name, '-o', old], check=True)
            self.run_arm('ce_oasis42_poc.c', '-I', str(current), str(old), str(current/name))

    def test_oasis42_drain(self):
        self.run_arm('ce_oasis42_drain.c')
        self.run_arm('ce_guidance_wire.c', '-DOASIS_A009=1', '-DOASIS_MEDIA_BURST=1',
                     '-DOASIS_PROMPT_GAP=1', '-DOASIS_PLAYBACK_FOUR=1', '-DOASIS_MEDIA_REJOIN=1',
                     '-DI30_RETURN15_TRIAL=1', '-DOASIS_DRAIN_TRIAL=1')

    def test_oasis42_head(self):
        self.run_arm('ce_oasis42_start.c', '-DOASIS_MUSIC_HEAD=1')

    def test_oasis42_start(self):
        self.run_arm('ce_oasis42_start.c')
        self.run_arm('ce_oasis38_soak.c', '-DOASIS_A009=1', '-DOASIS_PROMPT_GAP=1', '-DOASIS_PLAYBACK_FOUR=1',
                     '-DOASIS_CYCLES=1000')
        self.run_arm('ce_guidance_wire.c', '-DOASIS_A009=1', '-DOASIS_MEDIA_BURST=1',
                     '-DOASIS_PROMPT_GAP=1', '-DOASIS_PLAYBACK_FOUR=1', '-DOASIS_MEDIA_REJOIN=1')

    def test_oasis40_gap(self):
        self.run_arm('ce_oasis40_gap.c')

    def test_oasis38_soak(self):
        self.run_arm('ce_oasis38_soak.c')

    def test_chime66(self):
        self.run_arm('ce_chime66.c')

    def test_body66_borrowed_record_publication(self):
        self.run_arm('ce_publish66.c')

    def test_stop65_with_uncredited_tail(self):
        self.run_arm('ce_stop65.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_usb_folder88_display(self):
        self.run_arm('ce_folder88.c')

    def test_station87_frequency_history(self):
        self.run_arm('ce_station87.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_fence87_stop_after_uncertain_callback(self):
        self.run_arm('ce_fence87.c','-DOASIS_PCM_WINDOW','-DOASIS_PEER70',
                     '-DOASIS_PREFIX81','-DOASIS_BORROW83','-DOASIS_BORROW85',
                     '-DOASIS_POLL86','-DOASIS_SETUP86','-DOASIS_FENCE87')

    def test_setup86_retirement(self):
        self.run_arm('ce_setup86.c','-DOASIS_PCM_WINDOW','-DOASIS_PEER70',
                     '-DOASIS_PREFIX81','-DOASIS_BORROW83','-DOASIS_BORROW85',
                     '-DOASIS_POLL86','-DOASIS_SETUP86')

    def test_poll86_retirement(self):
        for extra in ((), ('-DPOLL86_NOTIFY',)):
            with self.subTest(extra=extra):
                self.run_arm('ce_poll86.c','-DOASIS_PCM_WINDOW','-DOASIS_PEER70',
                             '-DOASIS_PREFIX81','-DOASIS_BORROW83','-DOASIS_BORROW85','-DOASIS_POLL86',*extra)

    def test_borrow85_notified(self):
        flags=('-DOASIS_PCM_WINDOW','-DOASIS_PEER70','-DOASIS_PREFIX81',
               '-DOASIS_BORROW83','-DOASIS_BORROW85')
        for case,extra in (('ce_notify65.c',()), ('ce_stream84.c',()),
                           ('ce_stream84.c',('-DSTREAM84_LARGE',)),
                           ('ce_stream84.c',('-DSTREAM84_LARGE','-DOASIS_PCM_SPAN_TRIAL'))):
            with self.subTest(case=case,extra=extra):
                self.run_arm(case,*flags,*extra)

    def test_borrow85_without_event(self):
        self.run_arm('ce_borrow85.c','-DOASIS_PCM_WINDOW','-DOASIS_PEER70',
                     '-DOASIS_PREFIX81','-DOASIS_BORROW83','-DOASIS_BORROW85')

    def test_stream84_mixed_prefetch(self):
        for flags in ((),('-DOASIS_BORROW83',)):
            with self.subTest(flags=flags):
                self.run_arm('ce_stream84.c','-DOASIS_PCM_WINDOW','-DOASIS_PEER70','-DOASIS_PREFIX81',*flags)

    def test_stream84_large_requests(self):
        for span in ((), ('-DOASIS_PCM_SPAN_TRIAL',)):
            for borrow in ((), ('-DOASIS_BORROW83',)):
                with self.subTest(span=span, borrow=borrow):
                    self.run_arm('ce_stream84.c', '-DOASIS_PCM_WINDOW', '-DOASIS_PEER70',
                                 '-DOASIS_PREFIX81', '-DSTREAM84_LARGE', *span, *borrow)

    def test_sat84_signed_boundaries(self):
        self.run_arm('ce_clip79.c','-DOASIS_SAT84')

    def test_stream84_absolute_deadline(self):
        self.run_arm('ce_stream84.c','-DOASIS_PCM_WINDOW','-DOASIS_PEER70','-DOASIS_PREFIX81',
                     '-DOASIS_BORROW83','-DSTREAM84_RESIDENT=0')

    def test_borrow83_split_and_cancel(self):
        self.run_arm('ce_notify65.c','-DOASIS_PCM_WINDOW','-DOASIS_PEER70','-DOASIS_PREFIX81','-DOASIS_BORROW83')

    def test_prefix81_deferred_suffix(self):
        self.run_arm('ce_notify65.c','-DOASIS_PCM_WINDOW','-DOASIS_PEER70','-DOASIS_PREFIX81')

    def test_peer70_callback_during_interrupted_poll(self):
        self.run_arm('ce_notify65.c','-DOASIS_PCM_WINDOW','-DOASIS_PEER70')

    def test_duplex65_notification_ownership(self):
        self.run_arm('ce_notify65.c','-DOASIS_PCM_WINDOW')

    def test_one_pending_music_read(self):
        self.run_arm('ce_usb_wait.c','-DOASIS_PCM_WINDOW','-DOASIS_PACE51','-DOASIS_STAGE64',
                     '-DOASIS_FUSION58','-DOASIS_OVERLAP64')

    def test_aac_tail59(self):
        self.run_arm('ce_usb_wait.c','-DOASIS_PCM_WINDOW','-DOASIS_PACE51','-DOASIS_TAIL59')

    def test_pace51_short_polls_and_backoff(self):
        self.run_arm('ce_usb_wait.c','-DOASIS_PCM_WINDOW','-DOASIS_PACE51')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_oasis38_rejoin(self):
        self.run_arm('ce_guidance_wire.c', '-DOASIS_MEDIA_BURST', '-DOASIS_MEDIA_REJOIN')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_oasis53_preempted_video_is_not_restart_picture(self):
        self.run_arm('ce_oasis53_tail.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_oasis53_night_sensor_and_clock_fallback(self):
        self.run_arm('ce_oasis53_night.c')
        self.run_arm('ce_oasis53_night.c', '-DOASIS_ILLUMINATION53')

    def test_cadence51_fractional_poll_lateness(self):
        self.run_arm('ce_guidance_wire.c','-DOASIS_MEDIA_BURST',
                     '-DOASIS_CHECK_CADENCE51','-DOASIS_CADENCE51')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_prompt92_external_poll_lateness(self):
        initial = self.run_arm('ce_prompt92.c')
        paced = self.run_arm('ce_prompt92.c','-DOASIS_PROMPT92')
        self.assertEqual(initial[0]-initial[1],8)
        self.assertEqual(initial[3:6],(8,1,16384))
        self.assertEqual(paced[:3],(40,40,128))
        self.assertLess(paced[3],8)
        self.assertEqual(paced[4:6],(2,0))
        self.assertEqual((initial[7],paced[7]),(0,0))

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_short120_refill_after_ownership_transfer(self):
        flags=('-DOASIS_SHORT120','-DOASIS_PLAYBACK_FOUR','-DOASIS_TEST_SLOTS93',
               '-DOASIS_PROMPT92','-DOASIS_READY95','-DOASIS_FLOW94',
               '-DOASIS_RETRY94','-DOASIS_CARRY93')
        for kind,elapsed,lag in [((),240,0),(('-DBUSY120',),244,1)]:
            for enabled in (False,True):
                opts=('-DOASIS_REFILL120',) if enabled else ()
                got=self.run_arm('ce_prompt92.c',*flags,*kind,*opts)
                # Count arrivals still lacking their credit at the end of
                # that service, not elapsed guest time or packet loss.
                self.assertEqual(got,(12,12,12,lag if enabled else 11,
                                      int(bool(lag) or not enabled),0,elapsed,0,0))
        self.run_arm('ce_prompt92.c',*flags,'-DOASIS_REFILL120','-DLOSS120')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_long_prompt_stops_on_aligned_credit(self):
        flags=('-DOASIS_LAST151','-DOASIS_TEST_SLOTS93','-DOASIS_PLAYBACK_FOUR',
               '-DOASIS_PROMPT92','-DOASIS_CARRY93','-DOASIS_FLOW94','-DOASIS_RETRY94',
               '-DOASIS_READY95','-DOASIS_REFILL120','-DOASIS_COMMIT123')
        def trial(*opts):
            return self.run_arm('ce_prompt92.c',*flags,*opts)
        # Control leaves a refusal unconsumed because it credits before
        # even attempting the last write. Never call that recovery.
        self.assertEqual(trial(),(5,5,15,15,0,0,544,0,0))
        self.assertEqual(trial('-DREJECT151'),(5,5,15,15,3,0,544,0,0))
        fix='-DOASIS_BOUNDARY151'
        self.assertEqual(trial(fix),(5,5,16,16,0,0,560,0,0))
        self.assertEqual(trial(fix,'-DREJECT151'),(5,5,16,16,1,0,564,0,0))
        trial(fix,'-DREJECT151','-DCANCEL151')
        trial(fix,'-DFAIL151')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_commit123_prompt_stop_at_final_credit(self):
        flags=('-DOASIS_FIXTURE123','-DOASIS_TEST_SLOTS93','-DOASIS_PLAYBACK_FOUR',
               '-DOASIS_PROMPT92','-DOASIS_CARRY93','-DOASIS_FLOW94','-DOASIS_RETRY94',
               '-DOASIS_READY95','-DOASIS_REFILL120')
        def trial(*extra):
            return self.run_arm('ce_prompt92.c',*flags,*extra)
        self.assertEqual(trial()[:3],(12,12,11))
        gate='-DOASIS_COMMIT123'
        self.assertEqual(trial(gate)[:3],(12,12,12))
        self.assertEqual(trial(gate,'-DREFUSE123')[:4],(12,12,12,1))
        for stop in ('-DREVOKE123','-DCANCEL123'):
            self.assertEqual(trial(gate,'-DREFUSE123',stop)[:4],(12,11,11,1))
        trial(gate,'-DFAIL123')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_prime125_serial_queue_ownership(self):
        from check96_drain import FLAGS,AHEAD,PAIR,DRAIN
        for ring in [(),('-DOASIS_FUSION58','-DOASIS_CLOSED117','-DOASIS_DEEP121',
                         '-DOASIS_RETIRE100','-DOASIS_BOTH97','-DOASIS_OPEN87',
                         '-DOASIS_LATE71','-DOASIS_RESUME61','-DOASIS_PEER70','-DOASIS_GUIDE60',
                         '-DI30_RUNTIME_ACCELERATION','-DI30_VID1_STREAM23')]:
            self.run_arm('ce_prime125.c',*FLAGS,AHEAD,PAIR,DRAIN,*ring)
            for extra,delayed in [((),12),(('-DOASIS_PRIME125',),1)]:
                result=self.run_arm('ce_prompt92.c',*FLAGS,AHEAD,PAIR,DRAIN,*ring,*extra,
                                    '-DOASIS_PROMPT92','-DOASIS_CARRY93','-DOASIS_TEST_SLOTS93',
                                    '-DOASIS_PLAYBACK_FOUR','-DOASIS_REFILL120','-DOASIS_COMMIT123',
                                    '-DOASIS_FIXTURE123','-DSERIAL126')
                self.assertEqual(result[:6],(12,12,12,0,delayed,0))
                self.assertEqual(result[7:],(0,0))

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_serial128_full_ring_and_preemption(self):
        self.serial_ring()

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_packet196_header_lengths_and_ownership(self):
        self.run_arm('test_ce_wave.c','-DI30_WAVE_ARM_TEST','-DOASIS_PLAYBACK_FOUR=1',
                     '-DOASIS_PC_PACKET196','-DOASIS_PC_IDLE191','-DOASIS_PC_SPLIT190',
                     '-DOASIS_PC_A010_SW')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_queue132_full_ring_and_preemption(self):
        self.run_arm('test_ce_wave.c', '-DI30_WAVE_ARM_TEST', '-DOASIS_PLAYBACK_FOUR=1',
                     '-DOASIS_FUSION58', '-DOASIS_CLOSED117', '-DOASIS_DEEP121','-DOASIS_QUEUE132')
        self.serial_ring('-DOASIS_QUEUE132')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_nine135_full_ring_and_preemption(self):
        self.run_arm('test_ce_wave.c', '-DI30_WAVE_ARM_TEST', '-DOASIS_PLAYBACK_FOUR=1',
                     '-DOASIS_FUSION58','-DOASIS_CLOSED117','-DOASIS_DEEP121',
                     '-DOASIS_QUEUE132','-DOASIS_NINE135')
        self.serial_ring('-DOASIS_QUEUE132','-DOASIS_NINE135')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_full_wave_ring_bounds_display_deferral(self):
        for slots in [(),('-DOASIS_NINE135',)]:
            self.serial_ring('-DOASIS_QUEUE132','-DOASIS_FAIR144',*slots,gate_only=True)

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_display_deferral_after_successful_reuse(self):
        for slots in [(),('-DOASIS_NINE135',)]:
            ring=('-DOASIS_QUEUE132','-DOASIS_RECYCLE147',*slots)
            self.run_arm('test_ce_wave.c','-DI30_WAVE_ARM_TEST','-DOASIS_PLAYBACK_FOUR=1',
                         '-DOASIS_FUSION58','-DOASIS_CLOSED117','-DOASIS_DEEP121',*ring)
            self.serial_ring('-DOASIS_FAIR144',*ring,gate_only=True)

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_display_deferral_within_last_owned_poll(self):
        for slots in [(),('-DOASIS_NINE135',)]:
            self.serial_ring('-DOASIS_QUEUE132','-DOASIS_RECYCLE147','-DOASIS_FAIR144',
                             '-DOASIS_LOOK149',*slots,gate_only=True)

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_large_prompt_serial_reuse(self):
        self.serial_ring('-DOASIS_QUEUE132','-DOASIS_BOUNDARY151','-DOASIS_LONG152',gate_only=True)

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_prompt_short_remainder(self):
        self.serial_ring('-DOASIS_QUEUE132','-DOASIS_BOUNDARY151','-DOASIS_LONG152',
                         '-DOASIS_SLICE154',gate_only=True)

    def serial_ring(self,*depth,gate_only=False):
        from check96_drain import FLAGS,AHEAD,PAIR,DRAIN
        flags=(*FLAGS,AHEAD,PAIR,DRAIN,'-DOASIS_FUSION58','-DOASIS_CLOSED117','-DOASIS_DEEP121',
               '-DOASIS_RETIRE100','-DOASIS_BOTH97','-DOASIS_OPEN87','-DOASIS_LATE71',
               '-DOASIS_RESUME61','-DOASIS_PEER70','-DOASIS_GUIDE60','-DI30_RUNTIME_ACCELERATION',
               '-DI30_VID1_STREAM23','-DOASIS_SERIAL128',*depth)
        self.run_arm('ce_prime125.c',*flags)
        if gate_only:return
        serial=(*flags,'-DOASIS_PRIME125','-DOASIS_PROMPT92','-DOASIS_CARRY93','-DOASIS_TEST_SLOTS93',
                '-DOASIS_PLAYBACK_FOUR','-DOASIS_REFILL120','-DOASIS_COMMIT123','-DOASIS_FIXTURE123',
                '-DSERIAL126')
        for opt in ((),('-DBACKLOG128',)):
            result=self.run_arm('ce_prompt92.c',*serial,*opt)
            self.assertEqual(result[:3],(12,12,12))
            self.assertEqual((result[5],result[7],result[8]),(0,0,0))
        self.run_arm('ce_prompt92.c',*serial,'-DBACKLOG128','-DREVERSE128')

    def test_external_guidance_jitter_keeps_wire_and_wave_bounded(self):
        slots=('-DOASIS_PROMPT92','-DOASIS_PLAYBACK_FOUR','-DOASIS_TEST_SLOTS93','-DOASIS_JITTER93=6')
        old=self.run_arm('ce_prompt92.c',*slots)
        self.assertEqual(old[:6],(19,11,38,8,2,16384))
        new=self.run_arm('ce_prompt92.c',*slots,'-DOASIS_CARRY93')
        self.assertEqual(new[:6],(40,40,128,4,2,0))
        self.assertEqual(new[7],0)

    def test_prompt59_burst_and_original_rejection(self):
        self.run_arm('ce_prompt59.c')
        self.run_arm('ce_prompt59.c','-DOASIS_PROMPT59')

    def test_reclaim59_late_driver_completion(self):
        self.run_arm('ce_guidance_wire.c', '-DOASIS_MEDIA_BURST', '-DOASIS_RECLAIM59')

    def test_a011_handoff_and_manual_exit(self):
        # CHECK79 returns after its 16 switch cycles, so run the first-frame
        # disconnect cases separately with the very same product flags.
        flags=('-fno-exceptions','-fno-rtti','-DI30_CE_DDRAW_OUTPUT',
               '-DOASIS_GRACE19','-DOASIS_OWNER54','-DOASIS_EXIT55',
               '-DOASIS_RECHECK55','-DOASIS_CLAIM56','-DOASIS_CONTACT_RELEASE')
        self.run_arm('ce_manual_disconnect.cpp',*flags,'-DCHECK_A011_MISSING_ROUTE')
        flags+=('-DOASIS_ROUTE62','-DOASIS_TRANSITION83','-DOASIS_PRESENT109')
        for scenario in ('-DOASIS_CHECK79','-DCHECK_PRESENT109','-DCHECK_A011_BURST'):
            with self.subTest(scenario=scenario):
                self.run_arm('ce_manual_disconnect.cpp',*flags,scenario)

    def test_a011_wide_swipe_boundaries(self):
        # Keep the same per-run instruction limit for every shard.
        for part in range(16):
            with self.subTest(part=part):
                self.run_arm('ce_a011_swipe.c',f'-DSWIPE_PART={part}')

    def test_a011_move_reply_boundaries(self):
        self.run_arm('ce_a011_moves.c')

    def test_a011_move_pairs_with_legacy_and_rear(self):
        self.run_arm('ce_manual_disconnect.cpp','-fno-exceptions','-fno-rtti',
                     '-DI30_CE_DDRAW_OUTPUT','-DOASIS_GRACE19','-DOASIS_OWNER54',
                     '-DOASIS_EXIT55','-DOASIS_RECHECK55','-DOASIS_CLAIM56',
                     '-DOASIS_CONTACT_RELEASE','-DOASIS_ROUTE62','-DOASIS_TRANSITION83',
                     '-DOASIS_PRESENT109','-DOASIS_MOVE_PAIR','-DCHECK_A011_BURST',
                     '-DCHECK_A011_MOVES')

    def test_home79_window_route_and_camera(self):
        self.run_arm('ce_manual_disconnect.cpp','-fno-exceptions','-fno-rtti',
                     '-DOASIS_GRACE19','-DOASIS_OWNER54','-DOASIS_EXIT55',
                     '-DOASIS_RECHECK55','-DOASIS_CLAIM56','-DOASIS_ROUTE62',
                     '-DOASIS_CHECK79')

    def test_resume83_stop_during_visibility(self):
        self.run_arm('ce_manual_disconnect.cpp','-fno-exceptions','-fno-rtti',
                     '-DOASIS_GRACE19','-DOASIS_OWNER54','-DOASIS_EXIT55',
                     '-DOASIS_RECHECK55','-DOASIS_CLAIM56','-DOASIS_ROUTE62',
                     '-DOASIS_CHECK79','-DOASIS_TRANSITION83')

    def test_clip79_signed_boundaries(self):
        self.run_arm('ce_clip79.c', '-mcpu=arm926ej-s', '-O3')

    def test_lc78_bounds(self):
        self.run_arm('ce_lc78.c')

    @unittest.skipUnless(CC.is_file(), 'ARM GNU compiler required')
    def test_oasis36_burst(self):
        self.run_arm('ce_oasis36_burst.c')
        self.run_arm('ce_guidance_wire.c', '-DOASIS_MEDIA_BURST')

    def test_oasis34_stream(self):
        self.run_arm('ce_oasis34_soak.c')

    def run_arm(self, source, *defines):
        with TemporaryDirectory() as folder:
            elf = Path(folder) / 'audio.elf'
            binary = elf.with_suffix('.bin')
            subprocess.run([CC, '-mcpu=cortex-a8', '-marm', '-Os', '-ffunction-sections',
                            '-fdata-sections', '-fshort-wchar', '-nostartfiles',
                            '-Wl,--gc-sections,-e,exercise,-Ttext=0x10000',
                            *defines, ROOT / 'tests' / source, '-o', elf], check=True)
            subprocess.run([CC.with_name('arm-none-eabi-objcopy.exe'), '-O', 'binary', elf, binary], check=True)
            entry, = struct.unpack_from('<I', elf.read_bytes(), 24)
            cpu = Uc(UC_ARCH_ARM, UC_MODE_ARM)
            cpu.mem_map(0x10000, 0x100000)
            cpu.mem_write(0x10000, binary.read_bytes())
            cpu.reg_write(UC_ARM_REG_SP, 0xff000)
            cpu.reg_write(UC_ARM_REG_LR, 0xfe000)
            # The batch fixture fills and verifies several 4 KiB buffers byte by byte.
            limit = 500000 if set(defines) & {'-DI30_VIDEO_BATCH_READ','-DOASIS_PCM_WINDOW'} else 100000
            if source in ('ce_preferences54.c', 'ce_backup61.c', 'ce_pcm_mix.c', 'ce_pcm_queue.c', 'ce_a011_reverse.c', 'ce_a011_startup.c', 'ce_guidance_trial.c',
                          'ce_guidance_channels.c', 'ce_guidance_tail.c', 'ce_oasis36_burst.c',
                          'ce_pcm_prepare_equivalence.c', 'ce_guidance_wire.c', 'ce_oasis40_gap.c', 'ce_oasis40_trial.c', 'ce_oasis42_start.c',
                          'ce_terra_mix_wire.c', 'ce_terra_rear_wave.c', 'ce_stop65.c',
                          'ce_terra_duck_wire.c', 'ce_reverse58.c', 'test_ce_wave.c', 'ce_camera161.c', 'ce_route165.c', 'ce_reopen183.c'):
                limit = 5000000
            if source == 'test_ce_wave.c' and '-DOASIS_WAVE_SOAK158' in defines:
                limit = 75_000_000  # 256 output/input pairs with driver and heap failures
            if source=='ce_prime125.c':
                # Four checks for each of 10,240 (ten headers), 4,608 (nine) or 2,048 (eight) cases.
                limit=50_000_000 if '-DOASIS_QUEUE132' in defines else 8_000_000
            if source=='ce_controls113.c':
                limit=5_000_000  # 210 renders with bounds checked on every GDI call
            if '-DCHECK_PRESENT109' in defines:
                limit = 1_000_000  # 28 independent terminal/frame orderings plus teardown
            if "-DOASIS_CHECK79" in defines:
                limit = 16 * 100000  # sixteen independent map/projection round trips
            if source in ('ce_prompt92.c','ce_flow94.c'):
                limit = 50_000_000  # 128 verified PCM blocks and endpoint contention
            if source == 'ce_prompt59.c':
                limit = 10000000  # 55 stereo blocks plus per-sample verification
            if "-DOASIS_CHECK_CADENCE51" in defines:
                limit = 50_000_000  # 160 stereo renders
            if source == 'ce_pack106.c':
                cpu.mem_map(0x200000, 0x200000)
                limit = 50_000_000  # three full packs, recovery and all 576,000 bytes
            if source == 'ce_snapshot70.c':
                cpu.mem_map(0x200000, 0x200000)
                limit = 5_000_000
            if source == 'ce_stream84.c':
                limit = 75_000_000
            if source == 'ce_station87.c':
                limit = 3_000_000  # 5,403 radio samples, bounded text conversion for every value
            if source == 'ce_chime66.c':
                limit = 45_000_000
            if source in ('ce_compact54_soak.c', 'ce_oasis42_poc.c', 'ce_oasis34_soak.c', 'ce_oasis38_soak.c'):
                cpu.emu_start(entry, 0xfe000, timeout=600_000_000)
            else:
                cpu.emu_start(entry, 0xfe000, count=limit)
            self.assertEqual(cpu.reg_read(UC_ARM_REG_PC), 0xfe000)
            self.assertEqual(cpu.reg_read(UC_ARM_REG_R0), 0)
            if source == 'ce_flow94.c':
                result=struct.unpack('<13I',cpu.mem_read(0x10a000,52))
                if '-DTRACE95' in defines:
                    depth=[int(s.split('=')[1]) for s in defines if s.startswith('-DDEPTH140=')]
                    self.assertIn(depth,([], [4], [9], [10]))
                    words=8+2*(depth[0] if depth else 4)
                    trace=result+struct.unpack('<2I',cpu.mem_read(0x10a034,8))+struct.unpack(f'<{words}I',cpu.mem_read(0x10a100,4*words))
                    if '-DOASIS_RETURNED96' in defines:
                        if '-DTRACE_BUSY96' in defines:
                            row=trace+struct.unpack('<I',cpu.mem_read(0x10a03c,4))+struct.unpack('<12I',cpu.mem_read(0x10a200,48))
                            if '-DOASIS_BOTH97' in defines:
                                row+=struct.unpack('<I',cpu.mem_read(0x10a040,4))
                            if depth:row+=struct.unpack('<I',cpu.mem_read(0x10a050,4))
                            if '-DPERSIST163' in defines or '-DFINITE164' in defines:row+=struct.unpack('<8I',cpu.mem_read(0x10a300,32))
                            return row
                        return trace+struct.unpack('<I',cpu.mem_read(0x10a03c,4))
                    return trace
                return result
            if source == 'ce_prompt92.c':
                if '-DOASIS_TEST_SLOTS93' in defines:
                    return struct.unpack('<9I',cpu.mem_read(0x10a000,36))
                return struct.unpack('<8I',cpu.mem_read(0x10a000,32))
            if source == 'ce_terra_duck_wire.c' and '-DOASIS_HOST_CAPTURE' in defines:
                return bytes(cpu.mem_read(0x10a000, 3840))
