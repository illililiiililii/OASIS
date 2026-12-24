"""Stock CE, offline enhanced UI, no playback or USB passthrough."""
import json
import sys
from types import SimpleNamespace
from oasis77_media import Route77, home, phone
from oasis74_camera import state
from oasis75_camera import FirstField, acquisition


class Rear78(Route77):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.plan=self.plan[:14]+[(25002815,'rear'),(26702815,'clear'),
            (28702815,'tap 580 246'),(29302815,'tap 124 107'),(29902815,'tap 630 433'),
            (30502815,'tap 630 244'),(31102815,'tap 630 433'),(32002815,'end')]
        self.rows78=[]

    def add78(self,event,**kw):
        entry=dict(event=event,ticks=self.clock_ticks(),**kw)
        with (self.output.parent/'camera78.jsonl').open('a',encoding='ascii') as f:
            f.write(json.dumps(entry)+'\n')
        self.rows78.append(entry)

    def issue65(self):
        if (self.output.parent/'input').exists():return
        op=self.plan[0][1]
        if op=='rear':
            self.reverse64=True
            self.camera64=[set()]
            self.add78('capture74',edge='request',epoch=1,isp=state(self.rear_camera))
            proxy=SimpleNamespace(rear_camera=self.rear_camera,display=self.display,
                starts=1,record=self.add78,clock_ticks=self.clock_ticks,cpu=self.cpu,
                args=SimpleNamespace(ddi76=True),contains_ram=self.contains_ram)
            self.rear_camera.frame_observer=FirstField(proxy,trace_frames=64)
        if op=='clear':
            self.reverse64=False
            self.add78('clear',numbers=len(self.camera64[0]),isp=state(self.rear_camera))
        super().issue65()

    def run_window(self,seconds):
        result=super().run_window(seconds)
        self.add78('end',isp=state(self.rear_camera))
        # Evaluate the complete trace after run_card also checks the release.
        return result


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2 or not sys.argv[1].isalnum():
        raise ValueError('fresh offline tag required')
    tag=sys.argv[1]
    home.Home=Rear78
    sys.argv[1:]=['--preview66',tag]
    phone.main(audio50='claim56',offline55=tag,map65=18)
    # Keep the original eight-pair verdict independent of the extra observations.
    path=home.lab.WORK/'astra62'/tag/'camera78.jsonl'
    rows=[json.loads(s) for s in path.read_text(encoding='ascii').splitlines()]
    from oasis78_composite import explain
    print(explain(rows))
    acquisition([r for r in rows if r.get('seq',0)<=8])
    acquisition(rows)
