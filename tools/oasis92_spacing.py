"""Wall-time observation of AA picture acceptance and unique LCD publications."""


class Intervals:
    __slots__=('count','last','longest')

    def __init__(self,start):
        self.count=0
        self.last=start
        self.longest=0

    def observed(self,now):
        self.longest=max(self.longest,now-self.last)
        self.last=now
        self.count+=1

    def state(self,now):
        # Keep the in-flight interval separate. An unchanged LCD can simply
        # be a static map. Neither value is a disconnection diagnosis.
        return self.count,round(self.longest*1000,3),round((now-self.last)*1000,3)


class Spacing:
    __slots__=('epoch','picture','lcd','started')

    def __init__(self):
        self.epoch=0
        self.picture=self.lcd=None
        self.started=None

    def begin(self,now):
        if self.started is not None:
            return
        self.epoch+=1
        self.started=now
        self.picture=Intervals(now)
        self.lcd=Intervals(now)

    def sample(self,now,end=False):
        if self.started is None:
            return None
        values=(self.epoch,int(end),round((now-self.started)*1000,3),
                *self.picture.state(now),*self.lcd.state(now))
        if end:
            self.started=self.picture=self.lcd=None
        return values
