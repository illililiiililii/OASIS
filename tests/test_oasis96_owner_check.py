"""Compatibility status only. The input is always a fresh, isolated test pair."""
from unittest import TestCase
from unittest.mock import patch

from cryptography import x509
from cryptography.hazmat.primitives import serialization as ser
from check89_identity import certificates
from oasis96_owner_check import evaluate, ENROLLED
from oasis_r14_enrollment import REFERENCE


class OwnerCheck(TestCase):
    @classmethod
    def setUpClass(cls):
        profile,_,files=certificates(verify_public=True)
        _,_,other=certificates(verify_public=True)
        cls.pin=bytes.fromhex(profile['client'])
        cls.other=other['i30-aare-client-key.pem']
        cls.leaf=x509.load_der_x509_certificate(files['i30-aare-client.der']).public_bytes(ser.Encoding.PEM)
        cls.parent=x509.load_der_x509_certificate(bytes.fromhex(profile['ca_der'])).public_bytes(ser.Encoding.PEM)
        cls.key=files['i30-aare-client-key.pem']

    def check(self,cert,key):
        table={'cert.pem':cert,'privkey.pem':key}
        with patch('oasis96_owner_check.load',side_effect=AssertionError):
            return evaluate(table.__getitem__,self.pin)

    def test_bound(self):
        self.assertEqual(ENROLLED,bytes.fromhex(REFERENCE))
        attempts=[]
        def only_public(name):
            attempts.append(name)
            return self.leaf
        self.assertEqual(evaluate(only_public,ENROLLED),'ENROLLMENT_MISMATCH')
        self.assertEqual(attempts,['cert.pem'])

    def test_chain(self):
        self.assertEqual(self.check(self.leaf+self.parent,self.key),'LOCAL_PAIR_MATCH_ONLY')
        self.assertEqual(self.check(self.leaf+self.leaf,self.key),'CHAIN_INVALID')
        self.assertEqual(self.check(self.leaf+self.key,self.key),'CERT_FORMAT')

    def test_key(self):
        self.assertEqual(self.check(self.leaf,self.other),'KEY_MISMATCH')
        self.assertEqual(self.check(self.leaf,self.key+self.key),'KEY_FORMAT')
        self.assertEqual(self.check(self.leaf,b'bad'),'KEY_FORMAT')

    def test_pkcs8(self):
        key=ser.load_pem_private_key(self.key,password=None)
        pem=key.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.NoEncryption())
        self.assertEqual(self.check(self.leaf,pem),'LOCAL_PAIR_MATCH_ONLY')

    def test_no_values(self):
        def fail(name):raise ValueError('sensitive')
        self.assertEqual(evaluate(fail,self.pin),'CERT_OR_CHAIN_ERROR')
