"""Ephemeral laboratory CA for the closed .061 guest. No device or session I/O."""
from contextlib import contextmanager
from datetime import datetime,timedelta,timezone
from hashlib import sha256
import json
from pathlib import Path
import ssl
import sys
from tempfile import TemporaryDirectory

from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization as ser
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtendedKeyUsageOID as EKU, NameOID
import build_sw88

WORK=build_sw88.b.WORK/'astra89'


def certificates(*, verify_public=False):
    now=datetime.now(timezone.utc)
    def issue(name,issuer=None,purpose=None):
        key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        subject=x509.Name([x509.NameAttribute(NameOID.ORGANIZATION_NAME,name)])
        signer,parent=(key,subject) if issuer is None else (issuer[0],issuer[1].subject)
        b=(x509.CertificateBuilder().subject_name(subject).issuer_name(parent)
           .public_key(key.public_key()).serial_number(x509.random_serial_number())
           .not_valid_before(now-timedelta(minutes=15)).not_valid_after(now+timedelta(days=1))
           .add_extension(x509.BasicConstraints(ca=issuer is None,path_length=None),critical=True))
        if verify_public and issuer is None:
            b = b.add_extension(x509.KeyUsage(False,False,False,False,False,True,True,False,False),True)
        if verify_public and purpose == EKU.CLIENT_AUTH:
            b = b.add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), False)
            b = b.add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(signer.public_key()),False)
            b = b.add_extension(x509.KeyUsage(True,False,False,False,False,False,False,False,False),True)
            b = b.add_extension(x509.SubjectAlternativeName([x509.DNSName('receiver.invalid')]),False)
        if purpose:
            b=b.add_extension(x509.ExtendedKeyUsage([purpose]),critical=False)
        return key,b.sign(signer,hashes.SHA256())
    ca=issue('R14 bench' if verify_public else 'Isolated 89 bench')
    client=issue('CE guest 89',ca,EKU.CLIENT_AUTH)
    server=issue('CarService',ca,EKU.SERVER_AUTH)
    der=lambda k:k[1].public_bytes(ser.Encoding.DER)
    private=lambda k:k[0].private_bytes(ser.Encoding.PEM,ser.PrivateFormat.TraditionalOpenSSL,ser.NoEncryption())
    public=dict(service='CarService',ca_der=der(ca).hex(),ca=sha256(der(ca)).hexdigest(),
                client=sha256(der(client)).hexdigest())
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version=ctx.maximum_version=ssl.TLSVersion.TLSv1_2
    ctx.verify_mode=ssl.CERT_REQUIRED
    ctx.load_verify_locations(cadata=der(ca))
    with TemporaryDirectory(prefix='o89-local-') as tmp:
        bundle=Path(tmp)/'endpoint.pem'
        bundle.write_bytes(private(server)+server[1].public_bytes(ser.Encoding.PEM))
        ctx.load_cert_chain(bundle)
    return public,ctx,{'i30-aare-client.der':der(client),'i30-aare-client-key.pem':private(client)}


@contextmanager
def bench(flow=None):
    if not __debug__ or WORK.resolve()!=WORK or not WORK.is_dir():
        raise ValueError('local PC path required')
    public,ctx,files=certificates()
    with TemporaryDirectory(prefix='mtls89-',dir=WORK) as tmp:
        profile=Path(tmp)/'public89.json'
        profile.write_text(json.dumps(public),encoding='ascii')
        old=build_sw88.b.build
        state=old.ROOT,old.VIDEO_API,old.DRIVER_API,old.NATIVE_API,sys.argv
        try:
            build_sw88.main(_bench89=profile,_flow89=flow)
        finally:
            old.ROOT,old.VIDEO_API,old.DRIVER_API,old.NATIVE_API,sys.argv=state
        dll=(Path(tmp)/'stream23/isolated-field-diagnostic-batch/i30usb.dll').read_bytes()
        assert b'CarService' in dll and bytes.fromhex(public['ca_der']) in dll
        assert bytes.fromhex(public['client']) in dll and all(v not in dll for v in files.values())
        assert all(n.encode('utf-16le') not in dll for n in ('VID1:', 'VID23.PC','Swap58.PC'))
    # Temporary PE and profile gone before opening any RAM image.
    try:
        yield ctx,files,dll
    finally:
        files.clear()


if __name__=='__main__':
    with bench() as (server,guest,driver):
        print('closed bench ready',len(driver),len(guest),server.verify_mode==ssl.CERT_REQUIRED)
