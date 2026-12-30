from types import SimpleNamespace as NS
from threading import Event,Lock
from unittest import TestCase
from unittest.mock import Mock,patch

from oasis92_levels import Monitor,PathNotice,Unavailable,current,pick,signals
from test_output92 import session,volume


class Sessions(TestCase):
    def setUp(self):
        self.bt=session(2,'(phone A2DP SNK)','bt')
        self.ce=session(1,'','ce',0)
        self.endpoint=NS(id='a',EndpointVolume=volume())

    def test_selection(self):
        pair=[self.bt,self.ce]
        self.assertEqual(pick(pair,1,2),tuple(pair))
        for lane in (0,1):
            for count,reason in [(0,'missing'),(2,'multiple'),(1,'expired')]:
                rows=[pair[1-lane]]+[pair[lane]]*count
                pair[lane].State=2 if count==1 else 1
                with self.assertRaises(Unavailable) as error:
                    pick(rows,1,2)
                self.assertEqual(error.exception.notice,PathNotice(lane,reason))
                pair[lane].State=1

    def boundary(self,*,changed=False,restart=False,closed=False):
        a,b=Mock(pid=1),Mock()
        a.is_running.return_value=True
        b.is_running.side_effect=[True,not closed]
        d=self.endpoint
        with patch('oasis92_sink.default_output',side_effect=[d,NS(id='b') if changed else d]), \
             patch('psutil.win_service_get',side_effect=[Mock(pid=lambda:2),Mock(pid=lambda:3 if restart else 2)]), \
             patch('oasis92_sink.output_sessions',return_value=[self.bt,self.ce]):
            return current(a,b)[0]

    def test_change_at_final_boundary(self):
        self.assertEqual(self.boundary(),(2,('a','bt','ce')))
        for altered in ({'changed':True},{'restart':True}):
            with self.assertRaises(Unavailable) as error:
                self.boundary(**altered)
            self.assertEqual(error.exception.notice,PathNotice(2,'changed'))
        with self.assertRaises(ProcessLookupError):
            self.boundary(closed=True)
        self.endpoint.EndpointVolume=volume(True)
        with self.assertRaises(Unavailable) as error:
            self.boundary(changed=True)
        self.assertEqual(error.exception.notice,PathNotice(2,'changed'))

    def test_replacement_discards_twentieth_read_and_history(self):
        from oasis92_levels import Window
        first=(2,('a','bt','ce'))
        for replacement,lane in [((3,first[1]),2),((2,('b','bt','ce')),2),
                                 ((2,('a','bt2','ce')),0),((2,('a','bt','ce2')),1)]:
            meters=[Mock()for _ in range(3)]
            for m in meters:
                m.GetPeakValue.return_value=.1
            w=Window(None,None)
            w.recent.add(first,0,1,(7,)*20)
            with patch('oasis92_levels.open_meters',return_value=(first,meters)), \
                 patch('oasis92_levels.current',return_value=(replacement,None,None)):
                for _ in range(19):
                    self.assertIsNone(w.poll())
                with self.assertRaises(Unavailable) as error:
                    w.poll()
                reason='changed' if lane==2 else 'replaced'
                self.assertEqual(error.exception.notice,PathNotice(lane,reason))
                self.assertFalse(w.recent.rows or w.meters or w.trace or w.samples)

    def test_monitor_publishes_only_lane_and_reason(self):
        m=Monitor.__new__(Monitor)
        notice=PathNotice(1,'missing')
        m.stop=Mock()
        m.stop.is_set.side_effect=[False,False,True]
        with patch('oasis92_levels.locate',return_value=(None,None)), \
             patch('oasis92_levels.Window') as cls,patch.object(m,'publish') as pub:
            cls.return_value.poll.side_effect=Unavailable(notice)
            m.collect(1)
            pub.assert_called_once_with(notice)
        m.stop=Event()
        m.guard=Lock()
        m.trace=m.rows=(1,)
        m.publish(notice)
        with self.assertRaises(Unavailable):
            m.poll()
        self.assertFalse(m.trace or m.rows)
        with patch('oasis92_levels.monotonic',side_effect=[1,5]):
            m.publish(notice)
            with self.assertRaisesRegex(ValueError,'expired observation'):
                m.poll()
        ok=signals([(0,1,1)]*20)
        m.publish((ok,(6,)*20,((1,(6,)*20),)))
        self.assertEqual(m.poll(),ok)
        m.close()
