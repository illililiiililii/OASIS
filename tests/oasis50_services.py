"""Synthetic strict peer. Test sink omission without touching a real audio route."""
from tempfile import TemporaryDirectory
from pathlib import Path
from oasis41_chain import run
from oasis48_pipeline import Current, BASE, DEPS


class Services(Current):
    def dispatch_secure(self,ch,flags,msg):
        from i30_receiver import schema
        if ch==0 and msg[:2]==bytes([0,6]):
            self.services=schema.parse(schema.CTL+'ServiceDiscoveryResponse',msg[2:])
            ids=[item.id for item in self.services.channels]
            print('SDP channels',ids,flush=True)
            assert sorted(ids)==[1,2,3,5,6]
            assert bytes.fromhex('0a1108061a0d080110011a0708807d10101801') in msg
            self.service_frame(bytes([0,15,8,1]))
            return
        if ch==0 and msg==bytes([0,16]):
            self.replied=True
            return
        return super().dispatch_secure(ch,flags,msg)


def test_peer(dll,creds,ctx,frames):
    g=Services(dll,creds,ctx,frames,False,False)
    g.user_exit,g.slot_count,g.mode=True,4,'scalar'
    g.bt_mic_format=True
    g.mount()
    g.attach()
    assert g.run(g.entry,(BASE,0,0))==1
    print('auth,reply,live',g.authenticated,g.replied,len(g.allocations))
    assert g.authenticated and g.services and g.replied and not g.allocations


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        run(Path(tmp),DEPS,True,candidate=test_peer,dev49=True,audio50='bt')
