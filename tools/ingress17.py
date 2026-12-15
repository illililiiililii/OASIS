"""OASIS bench timing only. Keep up to four AAP header bytes, never bodies."""
from time import perf_counter
import struct

class Meter:
    def __init__(self):
        self.header=bytearray()
        self.remaining=0
        self.bad=False

    def feed(self, packet, now, emit):
        i=0
        while i<len(packet) and not self.bad:
            if not self.remaining:
                if not self.header:
                    self.start=now
                n=min(4-len(self.header),len(packet)-i)
                self.header.extend(packet[i:i+n])
                i+=n
                if len(self.header)<4:
                    return
                self.channel,self.flags,self.size=struct.unpack('>BBH',self.header)
                self.header.clear()
                if not self.size or self.flags&0xf0:
                    self.bad=True
                    emit('OASIS17 invalid')
                    return
                self.remaining=self.size+(4 if self.flags&3==1 else 0)
            n=min(len(packet)-i,self.remaining)
            self.remaining-=n
            i+=n
            if not self.remaining and self.channel==3 and self.flags&8:
                emit(f'OASIS17 RX {self.start:.6f} {now:.6f} {self.flags} {self.size}')

def observe(port, version):
    read,write,close=port.read,port.write,port.close_device
    def sent(self,address,data):
        result=write(self,address,data)
        if data==version:
            self.meter17=Meter()
        return result
    def received(self,address,size):
        packet=read(self,address,size)
        meter=getattr(self,'meter17',None)
        if packet and meter:
            meter.feed(packet,perf_counter(),self.trace)
        return packet
    def release(self,*,keep_link=False):
        if not keep_link:
            self.meter17=None
        return close(self,keep_link=keep_link)
    port.read,port.write,port.close_device=received,sent,release
