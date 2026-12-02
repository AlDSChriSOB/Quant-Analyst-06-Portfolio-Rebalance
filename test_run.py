import json,unittest
from run import ROOT,CAP,W,move,valid,render
class TestRebalance(unittest.TestCase):
 def test_turnover_limit_and_weight_gates(self):
  w,t,state=move((.74,.20,.06),W,.035,CAP)
  self.assertTrue(valid(w));self.assertAlmostEqual(sum(w),1);self.assertAlmostEqual(t,.15);self.assertEqual(state,'rebalance')
 def test_infeasible_proposal_is_not_a_trade(self):
  w=(.99,.01,0)
  self.assertEqual(move(w,W,.035,.01),(w,0,'manual review'))
 def test_published_run(self):
  d=json.loads((ROOT/'report.json').read_text(encoding='utf-8'))
  self.assertEqual(len(d['scenarios']),6)
  self.assertTrue(all(r['months']==312 for r in d['scenarios']))
  self.assertEqual(d['scenarios'][1]['rebalances'],18)
  self.assertGreater(d['scenarios'][0]['cagr_pct'],d['scenarios'][1]['cagr_pct'])
  self.assertGreater(d['scenarios'][1]['cagr_pct'],d['scenarios'][2]['cagr_pct'])
  self.assertEqual((ROOT/'index.html').read_text(encoding='utf-8'),render(d))
