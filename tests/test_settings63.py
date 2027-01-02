import unittest

import test_ce_audio_preemption as arm


@unittest.skipUnless(arm.CC.is_file(), 'ARM GNU required')
class Settings63(unittest.TestCase):
    def test_r16_persistent_lab(self):
        arm.AudioPreemption.run_arm(self,'ce_oasis94_disk.c')

    def test_pc_dsp_replay_and_quarantine(self):
        path=arm.CC.parents[3]/'i30-gd13my/aare-build/h264bsd/src'
        if not (path/'h264bsd_byte_stream.h').is_file():
            self.skipTest('PC model decoder headers unavailable')
        arm.AudioPreemption.run_arm(self,'ce_lab94_retire.c','-I'+str(path))

    def test_only_pc_dsp_model_can_consume_the_preference(self):
        arm.AudioPreemption.run_arm(self,'ce_lab94_decoder.c')

    def test_r16_lab_registry(self):
        arm.AudioPreemption.run_arm(self,'ce_oasis94_lab.c')

    def test_gnss_speed_requires_its_own_valid_sample(self):
        arm.AudioPreemption.run_arm(self,'ce_speed115.c')

    def test_full_home_repaint_and_preemption(self):
        arm.AudioPreemption.run_arm(self,'ce_panel103.c')
        arm.AudioPreemption.run_arm(self,'ce_panel103.c','-DOASIS_FOOTER174')

    def test_home_and_native_hit_zones(self):
        arm.AudioPreemption.run_arm(self, 'ce_settings63.c')

    def test_wave_observer_handles(self):
        arm.AudioPreemption.run_arm(self, 'ce_wave77.c')

    def test_close_in_progress_does_not_advertise_free(self):
        arm.AudioPreemption.run_arm(self,'ce_wave77.c','-DOASIS_LEASE78')

    def test_audio_lease_and_navigation(self):
        arm.AudioPreemption.run_arm(self, 'ce_settings63.c', '-DOASIS_MEDIA77')

    def test_audio_lease_races(self):
        arm.AudioPreemption.run_arm(self, 'ce_settings63.c', '-DOASIS_MEDIA77','-DOASIS_ROUTE78')

    def test_route_publisher_exit(self):
        arm.AudioPreemption.run_arm(self, 'ce_settings63.c', '-DOASIS_MEDIA77', '-DOASIS_ROUTE78',
                                    '-DOASIS_SNAPSHOT80', '-DOASIS_BOUND79', '-DOASIS_TOUCH78')

    def test_route_auto_refresh(self):
        arm.AudioPreemption.run_arm(self, 'ce_settings63.c', '-DOASIS_MEDIA77', '-DOASIS_ROUTE78',
                                    '-DOASIS_SNAPSHOT80', '-DOASIS_BOUND79', '-DOASIS_TOUCH78',
                                    '-DOASIS_REFRESH80')

    def test_status92_memory_service_and_lease(self):
        arm.AudioPreemption.run_arm(self, 'ce_settings63.c', '-DOASIS_MEDIA77', '-DOASIS_ROUTE78',
                                    '-DOASIS_SNAPSHOT80', '-DOASIS_BOUND79', '-DOASIS_TOUCH78',
                                    '-DOASIS_REFRESH80', '-DOASIS_STATUS92')

    def test_session_route_close_and_wave_failure(self):
        arm.AudioPreemption.run_arm(self,'ce_wave77.c','-DOASIS_LEASE78','-DOASIS_ROUTE96_PUBLISH')

    def test_session_route_refresh_and_conflict(self):
        arm.AudioPreemption.run_arm(self,'ce_settings63.c','-DOASIS_MEDIA77','-DOASIS_ROUTE78',
                                    '-DOASIS_SNAPSHOT80','-DOASIS_BOUND79','-DOASIS_TOUCH78',
                                    '-DOASIS_REFRESH80','-DOASIS_STATUS92','-DOASIS_CHIME66','-DOASIS_ROUTE96_VIEW')

    def test_parked_home_baseline(self):
        arm.AudioPreemption.run_arm(self, 'ce_target78.c')

    def test_home_launch_with_stale_window(self):
        arm.AudioPreemption.run_arm(self, 'ce_target78.c', '-DOASIS_SNAPSHOT80', '-DOASIS_LAUNCH81')

    def test_camera_during_home_owner_snapshot(self):
        arm.AudioPreemption.run_arm(self, 'ce_target78.c', '-DOASIS_SNAPSHOT80',
                                    '-DOASIS_LAUNCH81', '-DOASIS_LAST85')

    def test_menu_return_after_synchronous_hide(self):
        arm.AudioPreemption.run_arm(self,'ce_target78.c','-DOASIS_SNAPSHOT80',
                                    '-DOASIS_LAUNCH81','-DOASIS_LAST85','-DOASIS_TEST86',
                                    '-DOASIS_POST86')

    def test_active_shot_and_exact_parked_renderer(self):
        arm.AudioPreemption.run_arm(self,'ce_render89.c')

    def test_sibling_map_origin(self):
        arm.AudioPreemption.run_arm(self,'ce_render89.c','-DOASIS_SIBLING89')

    def test_parked_home_session(self):
        arm.AudioPreemption.run_arm(self,'ce_render89.c','-DOASIS_SESSION89')

    def test_pc_trace_does_not_accept_replaced_windows(self):
        arm.AudioPreemption.run_arm(self,'ce_render89.c','-DOASIS_SESSION89','-DOASIS_TRACE100')

    def test_new_map_requires_stock_clock_and_fresh_gesture(self):
        arm.AudioPreemption.run_arm(self,'ce_render89.c','-DOASIS_SESSION89',
                                   '-DOASIS_TRACE100','-DOASIS_REENTRY110')

    def test_only_cancelled_dead_map_repaint_is_retired(self):
        arm.AudioPreemption.run_arm(self,'ce_render89.c','-DOASIS_SESSION89',
                                   '-DOASIS_TRACE100','-DOASIS_REENTRY110','-DOASIS_RETIRE112')

    def test_settings_controls_gdi_bounds_and_cleanup(self):
        arm.AudioPreemption.run_arm(self,'ce_controls113.c')

    def test_controls_keep_all_existing_hit_zones(self):
        arm.AudioPreemption.run_arm(self,'ce_settings63.c','-DOASIS_CONTROLS111')

    def test_player_card_uses_literal_titles_and_suppresses_stale_metadata(self):
        arm.AudioPreemption.run_arm(self,'ce_player89.c')

    def test_distinguish_output_preference_from_observed_wave(self):
        arm.AudioPreemption.run_arm(self,'ce_soundcard89.c')

    def test_home_current_route_changes_with_same_device_lease(self):
        arm.AudioPreemption.run_arm(self,'ce_card96.c')

    def test_next_connection_only_for_a_confirmed_music_change(self):
        arm.AudioPreemption.run_arm(self,'ce_card96.c','-DOASIS_NEXT99')

    def test_parked_home_target(self):
        arm.AudioPreemption.run_arm(self, 'ce_target78.c', '-DOASIS_SNAPSHOT80')

    def test_startup_guard_on_integrated_build(self):
        arm.AudioPreemption.run_arm(self, 'ce_startup62.c', '-DOASIS_HOME62',
                                    '-DOASIS_SETTINGS63', '-DNATIVE_SETTINGS', '-O3', '-flto')
