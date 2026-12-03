import unittest
import engine
from data import CANDIDATES,JOBS,GOLD
class TestHiringLoop(unittest.TestCase):
    def test_pool(self): self.assertEqual(len(CANDIDATES),30); self.assertEqual(len(set(c['id'] for c in CANDIDATES)),30)
    def test_before_after(self):
        before=engine.search('ai',True,False,False); self.assertFalse(set(c['id'] for c in before['candidates']) & GOLD['ai'] - {'A05'})
        after=engine.search('ai',True,True,True); self.assertEqual(set(c['id'] for c in after['candidates']),GOLD['ai'])
    def test_memory_not_recipe(self):
        for job in JOBS:
            result=engine.evaluate(job); self.assertGreater(result[-1]['recall'],result[0]['recall']); self.assertGreater(result[-1]['recall'],result[1]['recall']); self.assertEqual(result[-1]['recall'],1)
    def test_interview(self):
        x=engine.interview('ai','A04',True,True,True); self.assertEqual(x['duration'],45); self.assertEqual(len(x['questions']),3); self.assertIn('尚无明确证据',[q['status'] for q in x['questions']]); self.assertTrue(all(q['criteria'] for q in x['questions']))
    def test_evidence(self):
        lookup={c['id']:c['evidence'] for c in CANDIDATES}
        for j in JOBS:
            for m in (True,False):
                for r in (True,False):
                    for c in engine.search(j,m,r,True)['candidates']: self.assertEqual(c['evidence'],lookup[c['id']])
if __name__=='__main__':unittest.main()
