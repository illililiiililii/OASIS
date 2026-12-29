"""Read-only routing history. Never acquire a real audio endpoint."""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock,patch

from oasis92_levels import Recent,Window,lane_summary,summary_text,signals,timeline


class RecentTest(TestCase):
    def test_all_combinations_include_an_unmatched_edge(self):
        for field in range(8):
            test=[tuple(int(bool(bits&(1<<k))) for k in range(3)) for bits in (5,)*19+(field,)]
            counts=signals(test)
            trace=timeline(test)
            for k,key in enumerate(('bt','ce','device')):
                paired=(counts['bt_out']+counts['ce_out']-counts['both_out'] if k==2 else counts[key+'_out'])
                self.assertEqual(lane_summary(trace,k),(counts[key],counts[key]-paired))
        h=Recent()
        h.add('receiver',0,1,(5,)*19+(1,))
        self.assertIn('BT 수신만 1회',summary_text(h.rows))
        self.assertIn('BT 20/20  단독 1회',summary_text(h.rows,1))

    def test_bounded_and_discarded(self):
        h=Recent()
        for i in range(45):
            h.add('a',i,i+1,(7,)*20)
        self.assertEqual([t for t,_ in h.rows],list(range(16,46)))
        self.assertIn('29구간 전',summary_text(h.rows,16))
        h.add('b',45,46,(1,)*20)
        self.assertEqual(len(h.rows),1)
        h.add('b',47,48,(2,)*20)
        self.assertEqual(h.rows,((48,(2,)*20),))
        for t in ((3,)*19,(8,)*20,(-1,)*20):
            h.add('b',48,49,(0,)*20)
            with self.assertRaises(ValueError):
                h.add('b',49,50,t)
            self.assertFalse(h.rows)

    def test_session_discontinuity(self):
        w=Window(object(),object())
        meters=[Mock() for _ in range(3)]
        for m in meters:
            m.GetPeakValue.return_value=.2
        for start,stop,n in [('a','a',1),('a','a',2),('b','b',1),('b','c',0)]:
            with patch('oasis92_levels.open_meters',return_value=(start,meters)), \
                 patch('oasis92_levels.current',return_value=(stop,None,None)), \
                 patch('oasis92_levels.monotonic',side_effect=(n-1,n)):
                for _ in range(19):
                    self.assertIsNone(w.poll())
                if n:
                    self.assertEqual(w.poll()['both_out'],20)
                else:
                    self.assertRaises(ValueError,w.poll)
                self.assertEqual(len(w.recent.rows),n)

    def test_worker_retains_history_while_ui_is_stalled(self):
        import sys,threading
        from oasis92_levels import Monitor,Protected
        operations=[]
        def record(name):
            operations.append((name,threading.get_ident()))
        com=SimpleNamespace(CoInitializeEx=lambda n:record('init'),CoUninitialize=lambda:record('end'))
        delivered=threading.Event()
        third=threading.Event()
        def create(pid):
            record('locate')
            return object(),object()
        class Source:
            def __init__(self,*args):
                self.count=0
                self.trace=(5,)*20
                self.recent=Recent()
            def poll(self):
                record('poll')
                self.count+=1
                if self.count==3:
                    delivered.set()
                    third.wait(2)
                    raise Protected()
                self.recent.add('id',self.count,self.count+1,self.trace)
                return signals([(1,0,1)]*20)
        with patch.dict(sys.modules,comtypes=com),patch('oasis92_levels.locate',create), \
             patch('oasis92_levels.Window',Source):
            q=Monitor(15)
            try:
                self.assertTrue(delivered.wait(2))
                self.assertEqual(q.poll()['bt_out'],20)
                self.assertEqual(len(q.rows),2)
                self.assertIsNone(q.poll())
                q.publish(Protected)
                self.assertRaises(Protected,q.poll)
                self.assertFalse(q.rows or q.trace)
                with patch('oasis92_levels.monotonic',side_effect=(1,5)):
                    q.publish(({},(),()))
                    self.assertRaises(ValueError,q.poll)
            finally:
                q.close()
                third.set()
                q.thread.join(2)
            self.assertFalse(q.thread.is_alive())
            self.assertIsNone(q.poll())
            self.assertEqual([k for k,_ in operations],['init','locate','poll','poll','poll','end'])
            self.assertEqual(len(set(t for _,t in operations)),1)
            self.assertNotEqual(operations[0][1],threading.get_ident())

    def test_side_placement_respects_monitor_and_ce(self):
        from oasis92_levels import beside
        work=(0,0,1920,1032)
        self.assertEqual(beside(work,(104,104,920,774),(816,385)),(930,104))
        self.assertEqual(beside(work,(970,200,1786,870),(816,385)),(144,200))
        self.assertEqual(beside((-1920,0,0,1032),(-1816,104,-1000,774),(816,385)),(-990,104))
        self.assertEqual(beside((0,0,1000,1200),(120,10,936,680),(816,385)),(120,690))
        self.assertIsNone(beside((0,0,1000,800),(120,10,936,680),(816,385)))

    def test_review_follows_a_segment_and_clears(self):
        import tkinter as tk
        from oasis92_levels import Panel
        root=tk.Tk()
        root.withdraw()
        panel=Panel(root,None)
        self.addCleanup(panel.close)
        root.after_cancel(panel.task)
        panel.task=None
        row=(5,)*19+(1,)
        data=signals([(1,0,1)]*19+[(1,0,0)])
        rows=((1,row),(2,row))
        with patch.object(panel.chart,'winfo_width',return_value=654):
            panel.show('test','',data,row,rows)
            items=len(panel.chart.find_all())
            panel.select(SimpleNamespace(x=615))
            self.assertEqual(panel.selection,1)
            self.assertEqual(panel.chart.itemcget(panel.marker,'state'),'normal')
            panel.show('test','',data,row,rows+((3,row),))
            self.assertIn('2구간 전',panel.summary.cget('text'))
            panel.show('test','',data,row,rows[1:])
            self.assertIsNone(panel.selection)
            self.assertEqual(len(panel.chart.find_all()),items)
            panel.toggle()
            self.assertFalse(panel.rows)
            self.assertFalse(panel.trace)
            self.assertEqual(panel.chart.itemcget(panel.marker,'state'),'hidden')
