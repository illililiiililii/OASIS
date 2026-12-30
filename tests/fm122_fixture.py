"""Private FM1 station memory used only by the closed CE touch test.

The six frequencies are synthetic. The first and last are band edges.
No connection to a radio backend, physical MICOM or a write-capable device.
"""
from gd13my_radio import VirtualRadio

STATIONS=(87500,88100,94500,101100,107700,108000)
FM1=0x81


def status():
    # LibRadio .061 reads the band, 6 indexes, optional half-step mask,
    # 6 eight-byte station labels and 6 service fields. No metadata here.
    payload=bytes([FM1,*[(f-87500)//100 for f in STATIONS],0])+bytes(54)
    return bytes([FM1,1+len(payload),0x5a])+payload


class Presets:
    def __init__(self,radio):
        if type(radio) is not VirtualRadio or 'receive' in vars(radio):
            raise ValueError('fresh virtual tuner only')
        self.radio=radio
        self.reports=0
        self.choices=[]

    def receive(self,request):
        r=self.radio
        if r.band==FM1 and request==bytes((FM1,2,0x4a,FM1)):
            self.reports+=1
            return status()
        if (r.band==FM1 and len(request)==4 and request[:3]==bytes((FM1,2,0x2a))
                and request[3]<len(STATIONS)):
            slot=request[3]
            if len(self.choices)>=32:
                raise ValueError('unexpected preset traffic')
            self.choices.append(slot)
            if r.frequencies[FM1]!=STATIONS[slot]:
                r.frequencies[FM1]=STATIONS[slot]
                r.revision+=1
            return r.status_packet()
        return VirtualRadio.receive(r,request)
