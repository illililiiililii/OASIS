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


class TailPreview(Preview):
    """Offline PC trial. Reuse counts only for a byte-exact append."""
    def __init__(self):
        super().__init__()
        # count() is non-overlapping. A suffix scan is equivalent only for
        # tokens which cannot overlap a previous match of the same token.
        if any(word.endswith(word[:n]) for word in STAGES+MARKS for n in range(1,len(word))):
            raise ValueError('overlapping UART token')
        if DRAW.pattern!=rb'O54 D[0-9]{4} B[0-9]{4}':
            raise ValueError('fixed, non-overlapping draw record required')
        self.appends=self.prefix_bytes=0

    def observe(self,u):
        # The guest UART is owned by this PC thread. Take an immutable
        # snapshot once, including when the source is a mutable bytearray.
        snapshot=bytes(u)
        old=self.stream
        if old is None or len(snapshot)<=len(old) or not snapshot.startswith(old):
            return super().observe(snapshot)
        def extend(words,counts):
            # A new match can start no earlier than len(word)-1 bytes
            # before the join. A complete old match cannot start there.
            return tuple(total+snapshot.count(word,max(0,len(old)-len(word)+1))
                         for word,total in zip(words,counts))
        self.stages=extend(STAGES,self.stages)
        self.marks=extend(MARKS,self.marks)
        start=max(0,len(old)-len(b'O54 D0000 B0000')+1)
        self.draws=self.draws+DRAW.findall(snapshot,start)
        self.stream=snapshot
        self.uart_total+=1
        self.appends+=1
        self.prefix_bytes+=len(old)
        return self.stages,self.marks,self.draws

    def report(self):
        return dict(super().report(),appends=self.appends,prefix_bytes=self.prefix_bytes)
