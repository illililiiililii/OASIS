"""Checks for offline R14 rebuild and the isolated post-restore camera control."""
import json
import unittest

from check_a011_r14_auth_path import negative, match_public
from check_a011_r14_rebuild import DOC, original, R14, folder, read, app_files
from check_a011_r14_tail_control import SOURCE, ORDER, plan, KEY, OLD, validate
from check89_layout import runs
from check89_sync import A011_MATCH, MATCH96
from oasis_a011_device_contract import imports, runtime_contract, NAVI


class CameraControl(unittest.TestCase):
    def test_distinct_from_installed(self):
        self.assertNotIn(KEY, A011_MATCH)
        self.assertEqual(MATCH96[KEY][1], 'tail14')
        self.assertEqual(MATCH96[OLD][1], 'original')
        self.assertEqual(MATCH96[KEY][0], MATCH96[OLD][0])

    def test_tail_metadata_is_not_an_installation_receipt(self):
        import copy
        from check96_acquisition import ROOT
        path=ROOT/('rear96'+KEY)/('compare89sync'+KEY)/'input89.json'
        meta=json.loads(path.read_bytes())
        validate(meta)
        for key,val in (('mode','original'),('physical',True),('files',125),
                        ('runs',list(map(list,SOURCE))),('at',20000000),('pins',meta['pins'][:-1])):
            with self.assertRaises(AssertionError):
                validate(dict(meta,**{key:val}))
        for key,val in (('sha256','0'*64),('allocation','0'*64),('after',meta['runs'][::-1])):
            bad=copy.deepcopy(meta)
            bad['layout_proof'][key]=val
            with self.assertRaises(AssertionError):
                validate(bad)

    def test_only_existing_clusters(self):
        raw=[p for first,n in SOURCE for p in range(first,first+n)]
        new=plan(raw)
        self.assertEqual(runs(new), ORDER)
        self.assertEqual(sorted(new), raw)
        self.assertEqual(raw[:73913], new[:73913])
        self.assertEqual(len(runs(new)),len(SOURCE))
        for bad in (raw[1:], raw[:-1]+[raw[0]],raw[::-1],new):
            with self.assertRaises(ValueError):
                plan(bad)


class Identity(unittest.TestCase):
    def test_public_pin_is_not_enrollment(self):
        profile=dict(ca_der='cc', ca='aa', client='bb')
        self.assertTrue(match_public(b'\xaa\xbb\xcc',profile))
        for blob in (b'\xaa\xcc', b'\xaa\xbb\xbb\xcc', b'\xaa\xbb'):
            self.assertFalse(match_public(blob,profile))
        with self.assertRaises(ValueError):
            negative(b'',{},'wrong')

    def test_recorded_status_is_not_media(self):
        r=json.loads((DOC/'oasis91/a011-r14-auth-path.json').read_bytes())
        self.assertEqual(len(r['cases']),5)
        for case in r['cases'].values():
            self.assertFalse(case['media'] or case['tls_started'])
            a,b,c=case['trials']
            self.assertEqual(a,c)
            self.assertEqual(a['events'],['Switch','Version','AuthRequired','Ready'])
            self.assertEqual(b['events'],['Switch','Failure'])


class InstalledRuntime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        item,_,cls.expected=original()
        pair=read(folder('enhanced',R14)/'USB/GD13MY',tuple(item['archive']))
        cls.files={k.casefold():v for k,v in app_files(*pair)}

    def test_rom_dependency_and_decoder_closure(self):
        contract=runtime_contract(self.files,self.expected)
        self.assertEqual(contract['checked'],178)
        self.assertFalse(contract['field_eligible'])
        self.assertFalse(contract['identity_in_payload'])
        with self.assertRaises(ValueError):
            imports(self.files[NAVI+'i30ddraw.dll'],{})

    def test_no_host_or_mixed_providers(self):
        for key in ('i30lc50.dll','i30sf9.dll','i30usb.dll'):
            files=self.files.copy()
            del files[NAVI+key]
            with self.assertRaises(ValueError):
                runtime_contract(files,self.expected)
            files[NAVI+key]=b'wrong module'
            with self.assertRaises(ValueError):
                runtime_contract(files,self.expected)
        with self.assertRaises(ValueError):
            runtime_contract(self.files|{NAVI+'i30-aare-client.pem':b''},self.expected)
