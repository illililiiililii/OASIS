import unittest
from check_a011_rear_seek import span


class LogicalSeek(unittest.TestCase):
    def test_repeat_requires_every_journal_and_the_same_contact(self):
        from check_a011_repeat_rear import bind
        pins=list(range(13))
        data=dict(physical=False,mode='original',profile='repeat',at=26000000,files=119,
                  layout_proof=None,pins=pins,preference='same',dispatcher='stock')
        bind(data,'repeat',pins,data)
        for key,value in (('pins',pins[:7]),('pins',pins[::-1]),('layout_proof',{}),
                          ('mode','linear'),('at',26000001),('profile','first'),
                          ('dispatcher','altered'),('preference','other'),('files',125),
                          ('physical',True)):
            with self.subTest(key=key),self.assertRaises(ValueError):
                bind(data|{key:value},'repeat',pins,data)

    def test_predict_by_logical_high_water_and_include_the_last_cluster(self):
        from check_a011_repeat_rear import suffix
        layout=[(800,5),(127,2),(259,1)]
        self.assertEqual(suffix(layout,4),(5,[0,1,2]))
        self.assertEqual(suffix(layout,5),(7,[2]))
        self.assertEqual(suffix(layout,7),(8,[]))
        for value in (-1,8):
            with self.assertRaises(ValueError):suffix(layout,value)

    def test_cluster_boundaries(self):
        self.assertEqual(span([(127,130)],0,129),[(0,2)])
        self.assertEqual(span([(127,130)],1,128),[(1,1)])

    def test_wrap_and_subrange(self):
        layout=[(394752,941),(5,1501),(11480,1223)]
        self.assertEqual(span(layout,940,941),[(3091,3091),(0,0)])
        self.assertEqual(span(layout,941,2441),[(0,11)])
        self.assertEqual(span(layout,2442,2442),[(89,89)])

    def test_invalid_intervals(self):
        for lower,upper in ((-1,1),(0,9),(3,2)):
            with self.assertRaises(ValueError):
                span([(5,9)],lower,upper)
        with self.assertRaises(ValueError):
            span([(1,9)],0,1)
