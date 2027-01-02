"""Synthetic negative controls for repeated R17 installation evidence."""
from copy import deepcopy
import unittest
from check_oasis95_repeat import checked_stage


class Repeat(unittest.TestCase):
    def setUp(self):
        self.first = {
            'install-prepared': dict(app_count=119, marker='01'),
            'install-applied': dict(app_count=126, marker=None),
            'install-cold': dict(app_count=126, marker=None)
        }
        self.rows = deepcopy(self.first)
        for key, row in self.rows.items():
            row.update(settings_count=18, overlay_sectors=[0, 0, 0])
            if key != 'install-prepared':
                row.update(raw=dict(stage='apply', members=126, owned=319749, differing=18),
                           media=dict(runs=[[14812, 152767]]))
        self.rows['install-applied'].update(
            completion=dict(commands=1019, post_marker=19, freed_per_fat=[967, 967]),
            tail=dict(deleted=1000, steps=[{}]*19, backup_clusters=967))
        self.rows['install-cold']['cold_menu'] = True

    def test_reject_stage_mix_and_map_write(self):
        for step, row in self.rows.items():
            checked_stage(step, row, self.first)
            with self.assertRaises(ValueError):
                checked_stage(step, dict(row, overlay_sectors=[0, 1, 0]), self.first)
        with self.assertRaises(ValueError):
            checked_stage('install-applied', self.rows['install-prepared'], self.first)

    def test_distinguish_incomplete_cleanup_from_changed_count(self):
        row = self.rows['install-applied']
        checked_stage('install-applied', row, self.first)
        for change in (dict(commands=1018), dict(post_marker=20), dict(freed_per_fat=[967, 966])):
            copy = deepcopy(row)
            copy['completion'].update(change)
            with self.assertRaises(ValueError):
                checked_stage('install-applied', copy, self.first)

    def test_restore_rejects_an_install_or_one_unrestored_file(self):
        first = dict(self.first, **{'restore-cold': dict(app_count=119, marker=None)})
        row = deepcopy(self.rows['install-cold'])
        with self.assertRaises(ValueError):
            checked_stage('restore-cold', row, first)
        row.update(app_count=119, raw=dict(stage='rollback', members=119, owned=322419, differing=0))
        checked_stage('restore-cold', row, first)
        row['raw']['differing'] = 1
        with self.assertRaises(ValueError):
            checked_stage('restore-cold', row, first)

    def test_restore_requires_all_seven_release_records(self):
        first = dict(self.first, **{'restore-applied': dict(app_count=119, marker=None)})
        row = deepcopy(self.rows['install-applied'])
        row.update(app_count=119, raw=dict(stage='rollback', members=119, owned=322419, differing=0))
        row['release'] = dict(events={})
        with self.assertRaises(ValueError):
            checked_stage('restore-applied', row, first)

    def test_wrong_media_or_missing_menu(self):
        row = self.rows['install-cold']
        for change in (dict(cold_menu=False), dict(media=dict(runs=[[14813, 152767]])),
                       dict(overlay_sectors=[1, 0, 0])):
            with self.assertRaises(ValueError):
                checked_stage('install-cold', dict(row, **change), self.first)
