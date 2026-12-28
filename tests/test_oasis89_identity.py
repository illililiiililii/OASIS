"""Negative checks on the virtual endpoint and the isolated compiler output."""
from hashlib import sha256
from pathlib import Path
import ssl
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from cryptography.x509.oid import ExtendedKeyUsageOID as EKU
import build_ff10
from check89_identity import certificates


class TestBench(TestCase):
    def test_bindings(self):
        profile,server,files=certificates()
        self.assertEqual(server.verify_mode,ssl.CERT_REQUIRED)
        self.assertEqual(server.minimum_version,ssl.TLSVersion.TLSv1_2)
        self.assertEqual(server.maximum_version,ssl.TLSVersion.TLSv1_2)
        self.assertEqual(set(profile),{'client','ca','service','ca_der'})
        self.assertEqual(profile['service'],'CarService')
        issuer=bytes.fromhex(profile['ca_der'])
        self.assertEqual(sha256(issuer).hexdigest(),profile['ca'])
        self.assertEqual(sha256(files['i30-aare-client.der']).hexdigest(),profile['client'])
        leaf=x509.load_der_x509_certificate(files['i30-aare-client.der'])
        leaf.verify_directly_issued_by(x509.load_der_x509_certificate(issuer))
        self.assertEqual(list(leaf.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value),[EKU.CLIENT_AUTH])
        self.assertFalse(leaf.extensions.get_extension_for_class(x509.BasicConstraints).value.ca)
        key=serialization.load_pem_private_key(files['i30-aare-client-key.pem'],None)
        self.assertEqual(key.public_key(),leaf.public_key())
        self.assertNotEqual(certificates()[0]['ca'],profile['ca'])

    def test_isolation(self):
        with TemporaryDirectory() as scratch:
            w=Path(scratch).resolve()
            for path in ('astra88/sw3','astra89/production','astra89/mtls89-abc','other/mtls89-abc'):
                dest=w/path
                with patch.object(build_ff10,'WORK',w),patch.object(build_ff10,'OUT',dest):
                    for file,sw,pin in (('public89.json',False,w/'offline.json'),
                                        ('public89.json',True,None),('other.json',True,w/'offline.json')):
                        with self.assertRaises(ValueError):
                            build_ff10.compile_test('stream23',_bench89=dest/file,strict57=pin,sw88=sw)
                    if path!='astra89/mtls89-abc':
                        with self.assertRaises(ValueError):
                            build_ff10.compile_test('stream23',_bench89=dest/'public89.json',
                                                    strict57=w/'offline.json',sw88=True)
                    self.assertFalse(dest.exists())
