"""Separate PC replay of existing .061 actions from the preview's adaptive wall clock.

Never advance guest time, requeue a gesture, or wait for a better camera frame.
The existing camera acquisition and early-gear interlocks stay in the superclass.
"""
CONTACT=6748686  # first observed consent touch, compare89gc89hold20


FACTORY_CONTACT=7586601  # consent in stock26.out, unmodified stock .061


class Replay:
    def __init__(self,contact=CONTACT):
        if contact not in (CONTACT,FACTORY_CONTACT):raise ValueError('unrecorded contact')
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
