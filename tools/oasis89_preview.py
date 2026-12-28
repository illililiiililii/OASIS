"""Opt-in cache for the PC viewer. Always sample RGB and process inputs before reuse."""
from io import BytesIO
import re


STAGES=(b'I30_HOME enter',b'I30_HOME leave',b'I30_HOME stock display preemption',
        b'I30_HOME release failed',b'FAULT:')
MARKS=tuple(b'O55 '+s for s in (b'down',b'up',b'request',b'opened',b'cancelled',b'no owner',b'priority'))
DRAW=re.compile(rb'O54 D[0-9]{4} B[0-9]{4}')


def publish(tmp,dest):
    """Offline replay only. A reader may hold the prior complete PNG on Windows."""
    from time import sleep
    attempts=0
    while True:
        try:
            tmp.replace(dest)
            return attempts
        except PermissionError as e:
            # Bounded backoff. Never substitute an old observation or delete
            # the destination. Raise on a persistent lock or any other error.
            if getattr(e,'winerror',None) not in (5,32,33) or attempts>=6:
                raise
            sleep(.001*(1<<attempts))
            attempts+=1


class Preview:
    def __init__(self):
        self.stream=self.rgb=self.png=None
        self.uart_hits=self.png_hits=self.uart_total=self.png_total=0

    def observe(self,u):
        self.uart_total+=1
        if u!=self.stream:
            # Compare bytes, never infer identity from length or a timestamp.
            self.stream=bytes(u)
            self.stages=tuple(u.count(s) for s in STAGES)
            self.marks=tuple(u.count(s) for s in MARKS)
            self.draws=DRAW.findall(u)
        else:
            self.uart_hits+=1
        return self.stages,self.marks,self.draws

    def save(self,pixels,image,tmp):
        self.png_total+=1
        if self.rgb!=pixels:
            encoded=BytesIO()
            image.save(encoded,format='PNG')
            self.png=encoded.getvalue()
            self.rgb=bytes(pixels)
        else:
            self.png_hits+=1
        tmp.write_bytes(self.png)

    def report(self):
        return dict(png=[self.png_hits,self.png_total],uart=[self.uart_hits,self.uart_total],
                    snapshot_bytes=sum(len(s) for s in (self.stream,self.png,self.rgb) if s is not None))
