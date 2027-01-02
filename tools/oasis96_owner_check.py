"""Local, owner-initiated compatibility check. No data export, binding changes or key conversion."""
import sys
from datetime import datetime, timezone
from pathlib import Path
import stat
import re
import warnings

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID

# Public reference from the approved receiver profile. No trust-on-first-use.
ENROLLED = bytes.fromhex('e323cc6dd52d1f2a280360a0e92efa04ab3664dd68fab3dd187f03d663feed6d')
ROOT=Path('D:/GD13MY-Dev-Interim/ce_tls')
CERT=re.compile(rb'-----BEGIN CERTIFICATE-----\r?\n[A-Za-z0-9+/=\r\n]+-----END CERTIFICATE-----')
KEY=re.compile(rb'-----BEGIN (RSA PRIVATE KEY|PRIVATE KEY)-----\r?\n[A-Za-z0-9+/=\r\n]+-----END \1-----')


def load(path):
    meta=path.lstat()
    if (not stat.S_ISREG(meta.st_mode) or meta.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or meta.st_nlink != 1 or not 0<meta.st_size<=12288 or path.resolve(strict=True)!=path):
        raise ValueError
    with path.open('rb') as stream:
        data=stream.read(12289)
    if len(data)!=meta.st_size:
        raise ValueError
    return data


def evaluate(read, expected):
    try:
        data=read('cert.pem')
        chunks=CERT.findall(data)
        if not 0<len(data)<=12288 or not 1<=len(chunks)<=4 or CERT.sub(b'',data).strip(b'\r\n'):
            return 'CERT_FORMAT'
        chain=[x509.load_pem_x509_certificate(c) for c in chunks]
        leaf=chain[0]
        if leaf.fingerprint(hashes.SHA256())!=expected:
            return 'ENROLLMENT_MISMATCH'
        now=datetime.now(timezone.utc)
        if any(not c.not_valid_before_utc<=now<=c.not_valid_after_utc for c in chain):
            return 'UTC_RANGE'
        if sum(len(c.public_bytes(serialization.Encoding.DER)) for c in chain)>8192:
            return 'CERT_SIZE'
        public=leaf.public_key()
        if not isinstance(public,rsa.RSAPublicKey) or not 2048<=public.key_size<=4096:
            return 'RSA_REQUIRED'
        if len(set(chain))!=len(chain):
            return 'CHAIN_INVALID'
        for child,parent in zip(chain,chain[1:]):
            if not parent.extensions.get_extension_for_class(x509.BasicConstraints).value.ca:
                return 'CHAIN_INVALID'
            child.verify_directly_issued_by(parent)
        try:
            if ExtendedKeyUsageOID.CLIENT_AUTH not in leaf.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value:
                return 'CLIENT_USAGE'
        except x509.ExtensionNotFound:
            pass
    except Exception:
        return 'CERT_OR_CHAIN_ERROR'
    try:
        data=read('privkey.pem')
        if not 0<len(data)<=12288 or not KEY.fullmatch(data.strip(b'\r\n')):
            return 'KEY_FORMAT'
        private=serialization.load_pem_private_key(data,password=None)
        if not isinstance(private,rsa.RSAPrivateKey) or private.public_key().public_numbers()!=public.public_numbers():
            return 'KEY_MISMATCH'
    except Exception:
        return 'KEY_CHECK_ERROR'
    return 'LOCAL_PAIR_MATCH_ONLY'


def main():
    if not sys.flags.isolated or not sys.dont_write_bytecode or sys.argv[1:]!=['--owner-check']:
        return 2
    warnings.simplefilter('ignore')
    try:
        if ROOT.resolve(strict=True)!=ROOT or ROOT.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError
        result=evaluate(lambda name:load(ROOT/name),ENROLLED)
    except Exception:
        result='LOCAL_ACCESS_ERROR'
    print(result)
    return 0 if result=='LOCAL_PAIR_MATCH_ONLY' else 1


if __name__=='__main__':
    sys.exit(main())
