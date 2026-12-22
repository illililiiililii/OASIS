"""Negative control for the offline CE Home harness only. No phone attached."""
from oasis_aa_safety import SafetyMixin

# Absolute offsets in guest ticks from uiB's navigation_ready. Do not
# equate 'media' (A5 on this model) with USB storage or with a real key.
READY = 16389133
PLAN = (
    (16894334,'radio'), (17749035,'tap 548 440'), (18523224,'tap 749 35'),
    (19259391,'tap 551 437'), (19625905,'dmb'), (20648373,'rear'),
    (20974779,'clear'), (21439868,'probe-ipod58'), (22053170,'menu'),
    (26040321,'nav'), (30092047,'radio'), (31001169,'nav'),
    (33771788,'rear'), (34755621,'clear'), (36457210,'end'),
)


class SourceTrial:
    plan=PLAN
    def __init__(self, now):
        self.zero = now
        self.i = 0
        self.cameras = []
        self.active = False
        self.next_check = 0

    def step(self, m):
        if self.i==len(self.plan):
            return
        now = m.clock_ticks()
        if self.active and now>=self.next_check:
            self.next_check = now+4096
            number = SafetyMixin.safety_number(m)
            if number is not None:
                self.cameras[-1].add(number)
        due,op = self.plan[self.i]
        if now-self.zero < due-READY:
            return
        self.i+=1
        m.save('before%02d'%self.i)
        if op=='rear':
            self.active=True
            self.cameras.append(set())
        if op=='clear':
            self.active=False
        print('replay58',op,now-self.zero-(due-READY),len(m.micom.uart.input),
              m.rear_camera.frames,list(map(len,self.cameras)),flush=True)
        if op=='end':
            m.replay_ok58=len(self.cameras)==sum(op=="rear" for _,op in self.plan) and all(len(s)>=2 for s in self.cameras)
        return op.split()


class Direct59(SourceTrial):
    # Keep both original reverse edges. Add one during iPod loading,
    # before requesting Menu. Preserve the subsequent inter-command gaps.
    plan=PLAN[:8]+((21699000,'rear'), (22029000,'clear'))+tuple(
        (tick+700000,op) for tick,op in PLAN[8:])
