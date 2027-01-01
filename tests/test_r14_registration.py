"""Certificate admission and package boundary. No live device."""
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from cryptography import x509
from cryptography.hazmat.primitives.serialization import Encoding

from check89_identity import certificates
from check_r14_registration import public_hold
from oasis_r14_enrollment import (ANCHOR, REFERENCE, ROOT, _verify_chain,
                                 approved_profile, public_chain)


class Registration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        public, _, files = certificates(verify_public=True)
        cls.public = public
        cls.leaf = files['i30-aare-client.der']
        files.clear()
        cls.root = bytes.fromhex(public['ca_der'])
        cls.pem = x509.load_der_x509_certificate(cls.leaf).public_bytes(Encoding.PEM)
        cls.ca = x509.load_der_x509_certificate(cls.root).public_bytes(Encoding.PEM)

    def verify(self, data):
        return _verify_chain(data, self.root, self.public['client'])

    def test_windows_and_der(self):
        for data in (self.leaf, self.pem, self.pem+self.ca, self.pem.replace(b'\n',b'\r\n')):
            self.assertEqual(self.verify(data),self.public)

    def test_wrong_assignment(self):
        for digest in ('','0'*64,ANCHOR,REFERENCE):
            with self.assertRaises(ValueError):
                _verify_chain(self.leaf,self.root,digest)

    def test_issuer_order_and_format(self):
        for data in (self.ca+self.pem,self.pem+self.pem,self.pem+self.ca+self.ca,
                     self.leaf+b'\x00',self.pem+b'extra',self.pem*5,b'X'*12289,
                     self.pem+b'-----BEGIN PRIVATE KEY-----',b''):
            with self.assertRaises(ValueError):
                self.verify(data)

    def test_independent_authority(self):
        other, _, files = certificates(verify_public=True)
        files.clear()
        with self.assertRaisesRegex(ValueError,'issuer'):
            _verify_chain(self.leaf,bytes.fromhex(other['ca_der']),self.public['client'])

    def test_expired(self):
        with patch('oasis_r14_enrollment.datetime') as dt:
            dt.now.return_value=datetime(2099,1,1,tzinfo=timezone.utc)
            with self.assertRaisesRegex(ValueError,'UTC'):
                self.verify(self.leaf)

    def test_no_isolated_material_in_hold(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'Workspace/astra92') as t, \
                patch('check_r14_registration.integration') as compile_candidate:
            for name,data in [('receiver-chain.der',self.leaf), ('receiver-chain.pem',self.pem)]:
                path=Path(t)/name
                path.write_bytes(data)
                with self.assertRaisesRegex(ValueError,'issuer'):
                    public_hold(path,self.public['client'])
                path.write_bytes(self.pem if name.endswith('.der') else self.leaf)
                with self.assertRaisesRegex(ValueError,'encoding'):
                    public_hold(path,self.public['client'])
            with self.assertRaises(ValueError):
                approved_profile(Path(t)/'key.pem',self.public['client'])
            compile_candidate.assert_not_called()
