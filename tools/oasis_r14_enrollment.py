"""Public-only preparation of a newly issued R14 receiver identity.

Does not issue credentials, read a private key, or change the phone trust anchor.
Use the issuer's independent SHA-256 receipt for the assigned public leaf.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re

from cryptography import x509
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import Encoding
from cryptography.x509.oid import ExtendedKeyUsageOID
from cryptography.x509.verification import PolicyBuilder, Store, VerificationError

from build_ce_usb import device_identity_header
from oasis40_package import BINDING

ROOT = Path(__file__).resolve().parents[2]
ANCHOR = '49e52efc13ad2ed09f204c3b10698bd84bb7105f510558aa14b8119a5c4ad17f'
REFERENCE = 'e323cc6dd52d1f2a280360a0e92efa04ab3664dd68fab3dd187f03d663feed6d'
PEM = re.compile(rb'-----BEGIN CERTIFICATE-----\r?\n[A-Za-z0-9+/=\r\n]+-----END CERTIFICATE-----')


def public_chain(data):
    if not 0 < len(data) <= 12288:
        raise ValueError('invalid CE certificate file size')
    if data.startswith(b'\x30'):
        if len(data) > 8192:
            raise ValueError('CE decoded certificate limit')
        cert = x509.load_der_x509_certificate(data)
        if cert.public_bytes(Encoding.DER) != data:
            raise ValueError('single DER certificate required')
        return [cert]
    chunks = PEM.findall(data)
    if not 1 <= len(chunks) <= 4 or PEM.sub(b'', data).strip(b'\r\n'):
        raise ValueError('expected only leaf-first public PEM certificates')
    chain = [x509.load_pem_x509_certificate(c) for c in chunks]
    if sum(len(c.public_bytes(Encoding.DER)) for c in chain) > 8192:
        raise ValueError('CE decoded certificate limit')
    return chain


def _verify_chain(data, root_der, expected):
    if not re.fullmatch('[0-9a-f]{64}', expected) or expected == REFERENCE:
        raise ValueError('new issuer-confirmed receiver SHA-256 required')
    root = x509.load_der_x509_certificate(root_der)
    chain = public_chain(data)
    leaf = chain[0]
    if sha256(leaf.public_bytes(Encoding.DER)).hexdigest() != expected:
        raise ValueError('assigned receiver fingerprint differs')
    key = leaf.public_key()
    if not isinstance(key, rsa.RSAPublicKey) or key.key_size < 2048:
        raise ValueError('unsupported CE RSA client key')
    now = datetime.now(timezone.utc)
    for cert in [root]+chain:
        if not cert.not_valid_before_utc <= now <= cert.not_valid_after_utc:
            raise ValueError('certificate outside UTC validity')
    try:
        eku = leaf.extensions.get_extension_for_class(x509.ExtendedKeyUsage).value
        if ExtendedKeyUsageOID.CLIENT_AUTH not in eku:
            raise ValueError('client certificate required')
        check = PolicyBuilder().store(Store([root])).time(now).build_client_verifier()
        rest = chain[1:-1] if chain[-1] == root else chain[1:]
        verified = check.verify(leaf, rest)
    except (x509.ExtensionNotFound, VerificationError) as exc:
        raise ValueError('issuer or client profile not verified') from exc
    if verified.chain != [leaf, *rest, root] or len(set(chain)) != len(chain):
        raise ValueError('chain order or duplicate certificate')
    return dict(client=expected, service='CarService', ca=sha256(root_der).hexdigest(),
                ca_der=root_der.hex())


def approved_profile(cert_path, expected):
    """Use only the already approved public CA from the verified A010 profile."""
    original = ROOT/'Workspace/astra41/offline.json'
    if original.resolve(strict=True) != original:
        raise ValueError('unexpected public binding path')
    snapshot = original.read_bytes()
    if (sha256(device_identity_header(original).encode('ascii')).hexdigest()!=BINDING
            or original.read_bytes()!=snapshot):
        raise ValueError('public binding mismatch')
    old = json.loads(snapshot)
    root = bytes.fromhex(old['ca_der'])
    if old['client'] != REFERENCE or sha256(root).hexdigest()!=ANCHOR or old['ca']!=ANCHOR:
        raise ValueError('unexpected reference profile')
    if (cert_path.name not in ('receiver-chain.pem','receiver-chain.der')
            or cert_path.resolve(strict=True)!=cert_path or not cert_path.is_file()
            or cert_path.stat().st_size > 12288):
        raise ValueError('expected issuer public certificate file')
    data = cert_path.read_bytes()
    if data.startswith(b'\x30') != (cert_path.suffix=='.der'):
        raise ValueError('unexpected public certificate encoding')
    return _verify_chain(data,root,expected)
