"""Reject a focus-only return or stale frames even when the map matched."""
from copy import deepcopy
import unittest
from check89_map_report import validate


def completed():
    names=['home','before','map','second','granted','back']
    events=[dict(name=label,tick=tick,video=n,focus=f,parks=1,returns=1)
            for label,tick,n,f in zip(names,[1,10,20,14766,14800,14900],
                [0,30,30,30,30,42],[[],[1],[1,2],[1,2],[1,2,1],[1,2,1]])]
    route=dict(phase='end',returned=True,same_session=True,events=events,
               counts=[1,1,1,1,2,[0]*8,[1,2,1]])
    closed=dict(kind='retire',navi=route,stop='guest_stopped',tls=True,asc=True,
                media=True,restart=True,guest_version=True,audio_sent=66,guide=12,
                frames=42,video=42,goodbye=True,exit_seen=True,
                ack=[dict(keyframe=i in (0,30)) for i in range(42)],
                surfaces=[dict(n=i+1,ok=True) for i in range(42)])
    return route,closed,dict(tick_hz=32768,discovery=True,terminal_time_error=False,
                             elapsed_utc_ms=[[1270,1000]])


class Report(unittest.TestCase):
    def test_live_home_return_requires_contacts_and_one_hardkey(self):
        args=completed()
        o=args[0]
        events=o['events']
        events[3]['name']='map-home'
        events.insert(4,dict(events[3],name='home-aa',tick=27000))
        events[-2]['tick']=28000
        events[-1]['tick']=33000
        with self.assertRaises(AssertionError):validate(*args,touch=True)
        o['counts'][:5]=[2,2,1,1,1]
        self.assertTrue(validate(*args,touch=True))
        with self.assertRaises(AssertionError):validate(*args)
        events[4]['tick']=20000
        with self.assertRaises(AssertionError):validate(*args,touch=True)

    def test_reject_incomplete(self):
        data=completed()
        self.assertTrue(validate(*data))
        for path,value in [
                ((0,'events',3,'tick'),14765),((0,'events',4,'focus'),[1,2]),
                ((0,'same_session'),False),((0,'counts',5,0),1),
                ((1,'surfaces',30,'n'),30),((1,'surfaces',32,'ok'),False),
                ((1,'ack',30,'keyframe'),False),((1,'exit_seen'),False),
                ((1,'goodbye'),False),((1,'video'),41),((1,'guide'),11),
                ((2,'terminal_time_error'),True),((2,'elapsed_utc_ms'),[[3001,1000]])]:
            with self.subTest(path=path):
                args=deepcopy(data)
                node=args
                for k in path[:-1]:node=node[k]
                node[path[-1]]=value
                with self.assertRaises(AssertionError):validate(*args)
