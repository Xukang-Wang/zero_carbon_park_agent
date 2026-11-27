"""Tests for Frontier Grid-Forming (GFM), SOP 3-Feeder Voltage Optimizer, Hybrid BESS + PINN & Multi-Agent Debate SSE."""
import json
import unittest

from fastapi.testclient import TestClient

from backend.local_app import app


class FrontierLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_gfm_beats_gfl_on_weak_grid_disturbance(self):
        resp = self.client.post("/api/v1/frontier/gfm", json={
            "disturbance_pct": 35.0, "inertia_h": 8.0, "damping_d": 22.0, "scr": 1.5,
        })
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertGreater(body["gfm_nadir_hz"], body["gfl_nadir_hz"])
        self.assertLess(body["gfm_max_rocof_hz_s"], body["gfl_max_rocof_hz_s"])
        self.assertEqual(len(body["series"]), 61)

    def test_sop_reduces_line_loss_and_eliminates_overvoltage(self):
        resp = self.client.post("/api/v1/frontier/sop", json={"pv_surge_pct": 160.0, "sop_enabled": True})
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertGreater(body["sop_transfer_mw"], 0)
        self.assertLess(body["loss_sop_kw"], body["loss_open_kw"])
        self.assertLessEqual(body["sop_violations"], body["open_violations"])

    def test_hybrid_bess_and_pinn_micro_short_early_warning(self):
        healthy = self.client.post("/api/v1/frontier/hybrid-bess", json={"fault_mode": "healthy", "v2g_ev_count": 120}).json()
        faulty = self.client.post("/api/v1/frontier/hybrid-bess", json={"fault_mode": "micro_short", "v2g_ev_count": 200}).json()
        self.assertEqual(len(healthy["hybrid_layers"]), 5)
        self.assertIsNone(healthy["pinn_bms"]["early_warn_hour"])
        self.assertIsNotNone(faulty["pinn_bms"]["early_warn_hour"])
        self.assertGreater(faulty["pinn_bms"]["max_residual_c"], 3.0)
        self.assertGreater(faulty["spot_market"]["est_spot_extra_revenue_cny"], 0)

    def test_multi_agent_debate_sse_stream(self):
        resp = self.client.post("/api/v1/frontier/debate/stream", json={
            "scenario_key": "negative_lmp_overvoltage", "use_llm": False,
        })
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/event-stream", resp.headers.get("content-type", ""))
        self.assertIn("event: debate_init", resp.text)
        self.assertEqual(resp.text.count("event: debate_turn"), 3)
        self.assertIn("event: debate_consensus", resp.text)
        blocks = [b for b in resp.text.strip().split("\n\n") if "event: debate_consensus" in b]
        data_line = [ln for ln in blocks[0].splitlines() if ln.startswith("data: ")][0]
        consensus = json.loads(data_line[6:])
        self.assertEqual(consensus["scores"]["物理安全"], 100)


if __name__ == "__main__":
    unittest.main()
