"""Separate PC replay of existing .061 actions from the preview's adaptive wall clock.

Never advance guest time, requeue a gesture, or wait for a better camera frame.
The existing camera acquisition and early-gear interlocks stay in the superclass.
"""
CONTACT=6748686  # first observed consent touch, compare89gc89hold20


FACTORY_CONTACT=7586601  # consent in stock26.out, unmodified stock .061


# The first sampled PC52 live14 tick containing the real consent touch.
# Distinct user-order scenario, not a replacement for the .061 gate.
DESKTOP_CONTACT93=12159542


class Replay:
    def __init__(self,contact=CONTACT):
        if contact not in (CONTACT,FACTORY_CONTACT,DESKTOP_CONTACT93):raise ValueError('unrecorded contact')
        self.contact=contact
        self.log=[]

    def observe(self,g):
        pass  # Home publishes the unmodified display before asking about consent.

    def accept_consent(self,g):
        t=g.clock_ticks()
        if t<self.contact:return False
        if self.log:raise ValueError('repeated consent')
        self.log.append(['consent',self.contact,t])
        return True

    def due(self,g):
        if g.closing.is_set():return
        t=g.clock_ticks()
        if not g.consent and t>=self.contact:
            # Use the existing display and NAVI registration test. Fail rather
            # than wait if the captured consent point is not enabled.
            g.publish_frame()
            if not g.consent:raise RuntimeError('consent missing at fixed input')
        if g.step<len(g.commands) and t>=g.commands[g.step][0]:
            g.operator_input()

    def verify(self,g):
        assert [(event,target) for event,target,tick in self.log]==[
            ('consent',self.contact),*((op,t) for t,name,op in g.commands)]
        assert all(tick>=target for _,target,tick in self.log)
        return self.log


class Inputs:
    def poll_devices(self,cpu):
        due=self.clock_units>=self.next_poll_units
        super().poll_devices(cpu)
        # Equipment and IRQ sampling retain the original order. If an existing
        # preview already issued an event, step/consent have advanced.
        if due:self.early.due(self)

    def operator_input(self):
        if self.closing.is_set():return
        old=self.step
        t=self.clock_ticks()
        super().operator_input()
        if self.step!=old:
            target,_,action=self.commands[old]
            assert self.step==old+1 and t>=target
            self.early.log.append([action,target,t])


class SerialInputs(Inputs):
    """Only in the disconnected A010 experiment. Never change any CE timer.

    The host's serial status poll also checks NAVI acknowledgement and can
    queue the initial gear state. Schedule that poll by elapsed guest seconds.
    All status checks still run in the base class, in the original order.
    Leave wall-clock UI preview, panel, DMA, IRQ, and touch sampling alone.
    """
    serial_second=-1
    seeded_at=None

    def poll_devices(self,cpu):
        if self.clock_units<self.next_poll_units:
            return super().poll_devices(cpu)
        if self.phone_port is not None or not self.wait_for_navigation:
            raise ValueError('serial fixture requires disconnected map boot')
        tick=self.clock_ticks()
        second=tick//32768
        if second<self.serial_second:raise RuntimeError('clock regressed')
        due=second!=self.serial_second
        self.next_serial_time=float('-inf') if due else float('inf')
        prior=self.navigation_ready
        self.serial_second=second
        super().poll_devices(cpu)
        if not prior and self.navigation_ready:
            assert due and self.ready_ticks==tick and self.seeded_at is None
            self.seeded_at=tick

    def serial_proof(self):
        assert self.seeded_at and self.navigation_ready and self.micom.reverse_reported
        return dict(period=32768,ready=self.seeded_at,last=self.serial_second)


class CadenceInputs(SerialInputs):
    """PC replay only. Compare the actual observer sequence as well as DMA.

    At normal polling boundaries schedule one preview per 1/4 guest second.
    The stock idle, consent and final publications are still unconditional.
    """
    summary_period=0
    preview_slot=-1
    preview_ticks=8192

    def poll_devices(self,cpu):
        if self.clock_units>=self.next_poll_units:
            slot=self.clock_ticks()//self.preview_ticks
            if slot<self.preview_slot:raise RuntimeError('preview clock regressed')
            self.next_frame_time=float('-inf') if slot!=self.preview_slot else float('inf')
            self.preview_slot=slot
        return super().poll_devices(cpu)

    def save(self,name):
        super().save(name)
        if name=='lcd':
            from hashlib import sha256
            dest=self.output.parent/'lcd.png'
            # Include missing/blank boot publications explicitly. Never count
            # a previous file as a newly observed numbered camera frame.
            digest=sha256(dest.read_bytes()).hexdigest() if dest.is_file() else None
            self.preview_rows.append((self.clock_ticks(),digest))

    def preview_proof(self):
        from hashlib import sha256
        import json
        rows=self.preview_rows
        assert rows and self.preview_slot>=0
        trace=(json.dumps(rows,separators=(',',':'))+'\n').encode()
        with (self.output.parent/'samples89.json').open('xb') as f:f.write(trace)
        return dict(period=self.preview_ticks,count=len(rows),digest=sha256(trace).hexdigest(),
                    numbers=sorted(self.camera64[0]))
