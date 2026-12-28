import unittest
from oasis89_delta import MANAGER, CHANGES, OWNED, TARGET, BACKGROUND, verify, CONSENT
from check89_minimal import peak, LIMIT, FLOOR


class Delta(unittest.TestCase):
    def setUp(self):
        self.original = {p: 'stock' for p in [*CHANGES, TARGET, BACKGROUND, *range(109)]}
        self.patches = {p: 'candidate' for p in CHANGES | OWNED}
        self.patches[MANAGER] = CONSENT
        self.final = self.original | self.patches
        self.previous = self.final | {MANAGER: 'raised', BACKGROUND: 'previous'}

    def check(self, changes):
        verify(changes, self.final, self.original, self.previous)

    def test_scope_and_retained_data(self):
        self.check(self.patches)
        for name in CHANGES | OWNED:
            copy = self.patches.copy()
            copy.pop(name)
            with self.assertRaises(ValueError):
                self.check(copy)
        for name in (TARGET, BACKGROUND):
            with self.assertRaises(ValueError):
                self.check(self.patches | {name: 'stock'})
        self.original[TARGET] = 'different'
        with self.assertRaises(ValueError):
            self.check(self.patches)

    def test_checked_order_and_backup(self):
        base = {n: 1 for n in self.original}
        nav = '/application/navi/nfdnavigui_lit.gcf'
        base[MANAGER] = 967
        base[nav] = LIMIT - FLOOR - 3200
        patch = {n: base.get(n, 200) for n in self.patches}
        patch[nav] -= 1800
        self.assertLess(peak(base, {nav: patch[nav]} | patch), LIMIT - FLOOR)
        with self.assertRaises(ValueError):
            peak(base, {n: patch[n] for n in OWNED} | patch)
        patch[MANAGER] += 4000
        with self.assertRaises(ValueError):
            peak(base, {nav: patch[nav]} | patch)

    def test_exact_matched_restore(self):
        from check89_factory_cycle import check,CHANGED
        from check89_factory import RSC,LCS
        up={k:v for k,v in self.patches.items() if k not in {RSC,LCS}}
        down={k:self.original[k] for k in CHANGED}
        current=self.original|up
        check(self.original,current,up,down)
        for k in self.original:
            with self.assertRaises(ValueError):
                check(self.original,current|{k:'corrupt'},up,down)
            with self.assertRaises(ValueError):
                check(self.original,current,up,down|{k:'wrong'})
        for k in up:
            with self.assertRaises(ValueError):
                check(self.original,current,{n:v for n,v in up.items() if n!=k},down)
        with self.assertRaises(ValueError):
            check(self.original,current,up,down|{TARGET:self.original[TARGET]})

    def test_independent_cold_reference(self):
        from av11_cold import reference
        from oasis88_package import DOC
        path=DOC/'oasis89/menu-factory89.png'
        self.assertEqual(len(reference('factory89',path)),12)
        for other in ('rollback','candidate'):
            with self.assertRaises(ValueError):
                reference(other,path)
