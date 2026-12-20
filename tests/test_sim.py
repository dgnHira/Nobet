"""Regression suite for pytest and unittest discovery."""
import inspect
import unittest
from dataclasses import replace

import numpy as np
from sim import (Config, METHODS, make_scenario, run, route_mask, select_target,
                 segment_blocked, spread_sources, OFFS)


def experiment(events, **options):
    cfg = Config(n_drones=0, external_rate=0, sim_hours=1, **options)
    sc = make_scenario(cfg, 3)
    sc["candidates"] = events
    return cfg, sc


class Reliability(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = Config(sim_hours=6, p_false=0.3)
        cls.sc = make_scenario(cls.cfg, 4)
        cls.runs = {m: run(cls.cfg, cls.sc, m, 4, True) for m in METHODS}

    def test_battery(self):
        for o in self.runs.values():
            self.assertGreaterEqual(o["res"]["min_batt"], self.cfg.reserve_min-1e-9)
            self.assertEqual(o["res"]["energy_errors"], 0)
            self.assertEqual(o["res"]["forced_landings"], 0)

    def test_dispatch_budget(self):
        for o in self.runs.values():
            for e in o["audit"]:
                if e["kind"] == "dispatch":
                    a,b,h = self.sc["centers"][[e["start"],e["cell"],50]]
                    km = np.linalg.norm(a-b) + np.linalg.norm(b-h)
                    self.assertAlmostEqual(e["need"], (km/0.75+3)*1.12+5)
                    self.assertLessEqual(e["need"],e["battery"])
        cfg = replace(self.cfg, endurance_min=10.)
        self.assertEqual(run(cfg,self.sc,"random",4)["res"]["flight_km"],0)

    def test_repeat(self):
        o = run(self.cfg,make_scenario(self.cfg,4),"random",4,True)
        for key in ("res","fires","events","audit","final_state"):
            np.testing.assert_equal(o[key],self.runs["random"][key])

    def test_common_scenario(self):
        self.assertTrue(self.sc["candidates"])
        self.assertEqual(len({o["res"]["scenario_hash"] for o in self.runs.values()}),1)
        for o in self.runs.values():
            self.assertEqual(tuple((int(e["t"]/2),e["cell"]) for e in o["events"]),
                             self.sc["candidates"])

    def test_targets(self):
        self.assertTrue(self.sc["restricted"].any())
        for o in self.runs.values():
            for e in o["audit"]:
                if e["kind"]=="dispatch":
                    self.assertFalse(e["forbidden"] & (1 << e["cell"]))

    def check_routes(self,kind):
        for o in self.runs.values():
            legs = [e for e in o["audit"] if e["kind"]==kind]
            self.assertTrue(legs)
            for e in legs:
                a,b = self.sc["centers"][[e["start"],e["cell"]]]
                self.assertFalse(segment_blocked(a,b,10,e["forbidden"]))
                if kind=="return":
                    self.assertEqual(e["cell"],50)

    def test_outbound(self):
        self.check_routes("fly")
        self.assertTrue(route_mask(10,50,59) & (1<<54))
        self.assertTrue(route_mask(10,0,11) & (1<<1))

    def test_return(self):
        self.check_routes("return")
        self.assertTrue(route_mask(10,59,50) & (1<<54))

    def test_hidden_fire(self):
        cfg = Config(sim_hours=2,p_spread=0,p_detect=0,p_false=0,external_rate=0)
        sc = make_scenario(cfg,0)
        for m in METHODS:
            def choices(events):
                o = run(cfg,dict(sc,candidates=events),m,0,True)
                return [e for e in o["audit"] if e["kind"]=="dispatch"]
            self.assertEqual(choices(()),choices(((0,51),(1,52))))

    def test_planner_inputs(self):
        self.assertEqual(list(inspect.signature(select_target).parameters),
                         "method feasible risk age cost snake cursor rng".split())
        self.assertFalse(select_target.__closure__)
        sc = dict(self.sc,share=1-self.sc["share"],top20=~self.sc["top20"])
        self.assertEqual(run(self.cfg,sc,"hazard_age",4,True)["audit"],
                         self.runs["hazard_age"]["audit"])

    def test_censoring(self):
        c,s = experiment(((0,22),(10,33)),p_spread=0,burn_min=4)
        o=run(c,s,"fixed",3)
        self.assertEqual(o["res"]["mean_delay_censored_min"],50)
        self.assertTrue(np.isnan(o["res"]["mean_area_at_detection"]))
        self.assertEqual(o["res"]["uav_share"],0)

    def test_no_double_count(self):
        c,s = experiment(((0,54),(0,56),(1,55),(2,54)))
        for p in s["P"]:
            p.fill(0.99)
        o=run(c,s,"fixed",3,True)
        self.assertEqual(o["res"]["n_fires"],2)
        self.assertEqual(sum(f["area_end"] for f in o["fires"]),o["res"]["burned_cells"])
        self.assertEqual(o["res"]["n_blocked"],2)
        self.assertTrue(np.all(o["owners"][o["final_state"]>0]>=0))

    def test_interval(self):
        last = {}
        repeats = 0
        for e in self.runs["risk_interval"]["audit"]:
            c=e["cell"]
            if e["kind"]=="dispatch" and c in last:
                self.assertGreaterEqual(e["t"]-last[c],60)
                repeats+=1
            if e["kind"]=="visit":
                last[c]=e["t"]
        self.assertGreater(repeats,0)

    def test_active_vs_total(self):
        c,s = experiment(((0,54),),burn_min=4)
        for p in s["P"]:
            p.fill(0.)
        s["P"][OFFS.index((0,1))][5,5]=0.9
        s["rnd"]["spread"][1,5,5]=0
        s["rnd"]["ext"][:]=1
        s["rnd"]["ext"][2,0]=0
        r=run(replace(c,external_rate=0.1),s,"fixed",3)["res"]
        self.assertEqual(r["mean_area_at_detection"],1)
        self.assertEqual(r["burned_cells"],2)
        self.assertEqual(r["mean_delay_censored_min"],4)

    def test_source_lottery(self):
        ids=np.full((3,3),-1)
        ids[1,0],ids[1,2]=0,1
        hazards=[np.zeros((3,3)) for _ in OFFS]
        hazards[OFFS.index((0,-1))][1,1]=1
        hazards[OFFS.index((0,1))][1,1]=3
        for u,winner in [(0.2,1),(0.3,0)]:
            _,owner=spread_sources(ids>=0,ids,hazards,np.zeros((3,3)),np.full((3,3),u))
            self.assertEqual(owner[1,1],winner)

    def test_energy_balance(self):
        for o in self.runs.values():
            r=o["res"]
            self.assertAlmostEqual(r["energy_min"],r["flight_km"]/0.75*1.12+
                                   r["scan_energy"]+r["verify_energy"])
            self.assertGreater(r["verify_energy"],0)
            self.assertGreaterEqual(r["scan_energy"]+1e-8,r["scans"]*3*1.12)
            self.assertLessEqual(r["scan_energy"],(r["scans"]+3)*3*1.12+1e-8)

    def test_dynamic_priority(self):
        c=Config(sim_hours=1,external_rate=1,p_spread=0)
        s=make_scenario(c,1)
        s["candidates"]=((1,50),)
        s["rnd"]["ext"][1,0]=0
        o=run(c,s,"fixed",1,True)
        self.assertGreater(o["res"]["hold_steps"],0)
        self.assertFalse(any(2<=e["t"]<22 and e["kind"] in ("fly","return","visit")
                             for e in o["audit"]))

    def test_spent_cell(self):
        c,s=experiment(((0,22),(1,22),(3,22)),p_spread=0,burn_min=4)
        self.assertEqual([e["status"] for e in run(c,s,"fixed",3)["events"]],
                         ["ignited","burning","spent"])

    def test_scan_finish_time(self):
        c=Config(n_drones=1,sim_hours=6/60,airspace=False,p_false=0,ign_per_day=0)
        s=make_scenario(c,5)
        s["lam_hat"][:]=0
        s["lam_hat"][51]=1
        # 1 km / 0.75 + 3 minutes > 4. At t=4 scan is still incomplete.
        self.assertEqual(run(c,s,"risk_only",5)["res"]["scans"],0)
        c=replace(c,sim_hours=8/60)
        s=make_scenario(c,5)
        s["lam_hat"][:]=0
        s["lam_hat"][51]=1
        r=run(c,s,"risk_only",5)["res"]
        self.assertEqual(r["scans"],1)
        self.assertAlmostEqual(r["scan_energy"],3*1.12)

    def test_verify_preserves_reserve(self):
        c=Config(n_drones=1,sim_hours=0.5,airspace=False,p_false=1,ign_per_day=0,
                 endurance_min=19.,reserve_min=7.)
        o=run(c,make_scenario(c,1),"risk_only",1)
        self.assertGreater(o["res"]["false_alarms"],0)
        self.assertEqual(o["res"]["verify_energy"],0)
        self.assertGreaterEqual(o["res"]["min_batt"],7)

    def test_mixed_censoring(self):
        c,s=experiment(((0,11),(5,22)),p_spread=0)
        s["rnd"]["ext"][:]=1
        s["rnd"]["ext"][2,0]=0
        r=run(replace(c,external_rate=0.1),s,"fixed",3)["res"]
        self.assertEqual(r["mean_delay_censored_min"],(4+50)/2)
        self.assertEqual(r["n_undetected"],1)
        self.assertEqual(r["mean_area_at_detection"],1)
