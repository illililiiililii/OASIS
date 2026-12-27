"""Ensure every generated control corresponds to a real local PC check."""
import json
import re
import unittest
from oasis86_sheet import render, PAGES, LABELS
from oasis86_visit import PHASE, template


class Checklist(unittest.TestCase):
    def test_local_form_matches_reviewer_and_starts_unknown(self):
        page=render().decode('utf-8')
        data=json.loads(re.search('const data=(.*)',page)[1])
        self.assertEqual(data['forms'],{k:template(k) for k in PHASE})
        self.assertEqual(data['pages'],PAGES)
        self.assertEqual(data['labels'],LABELS)
        self.assertEqual(sum(len(f['observations']) for f in data['forms'].values()),76)
        for f in data['forms'].values():
            self.assertEqual(f['model'],'UNKNOWN')
            self.assertEqual(set(f['observations'].values()),{'UNKNOWN'})
        self.assertIn("default-src 'none'",page)
        self.assertNotRegex(page,r'https?:|fetch\(|localStorage|XMLHttpRequest|WebSocket')
        self.assertEqual(len(set(re.findall(r'<img src="([a-z0-9.-]+)"',page))),3)


if __name__=='__main__':
    unittest.main()
