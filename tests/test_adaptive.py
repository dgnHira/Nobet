import unittest
import numpy as np
from sim import Config, make_scenario, run, adjusted_risk

class AdaptiveTests(unittest.TestCase):
    def test_shrinkage(self):
        risk=np.array([.1,.2,.7])
        np.testing.assert_array_equal(adjusted_risk(risk,0),risk)
        x=adjusted_risk(risk,3)
        self.assertAlmostEqual(x.sum(),1.)
        self.assertTrue(np.all(x>0))
        self.assertLess(np.ptp(x),np.ptp(adjusted_risk(risk,1)))
        for invalid in (-1,float('nan'),float('inf')):
            with self.assertRaises(ValueError): adjusted_risk(risk,invalid)

    def test_zero_uncertainty_matches_nobet(self):
        cfg=Config(risk_sigma=0,sim_hours=4)
        sc=make_scenario(cfg,12345)
        a=run(cfg,sc,"adaptive_nobet",12345,True)
        b=run(cfg,sc,"hazard_age",12345,True)
        for k in ("audit","events","fires","final_state"):
            np.testing.assert_equal(a[k],b[k])

    def test_repeat_and_hidden_truth(self):
        cfg=Config(sim_hours=4)
        sc=make_scenario(cfg,12346)
        a=run(cfg,sc,"adaptive_nobet",12346,True)
        b=run(cfg,sc,"adaptive_nobet",12346,True)
        for k in ("res","audit","events","fires","final_state"):
            np.testing.assert_equal(a[k],b[k])
        # Changing hidden truth cannot change decisions when risk and observed events are fixed.
        c=run(cfg,dict(sc,share=1-sc["share"],top20=~sc["top20"]),"adaptive_nobet",12346,True)
        self.assertEqual(a["audit"],c["audit"])

    def test_mismatch_same_environment(self):
        cfg=Config(risk_sigma=3,sim_hours=4)
        sc=make_scenario(cfg,12347)
        a=run(cfg,sc,"adaptive_nobet",12347,planning_sigma=1)
        b=run(cfg,sc,"adaptive_nobet",12347,planning_sigma=3)
        for k in ("scenario_hash","candidate_hash"):
            self.assertEqual(a["res"][k],b["res"][k])
        for r in (a["res"],b["res"]):
            self.assertGreaterEqual(r["min_batt"],cfg.reserve_min-1e-9)
            self.assertEqual(r["airspace_violations"],0)
