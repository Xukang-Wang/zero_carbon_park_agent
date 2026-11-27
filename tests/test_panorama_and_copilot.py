"""Tests for National Zero-Carbon 910 Audit, 24/7 CFE, AIDC Compute-Power Synergy, Robust LP-MPC, RAG, Panorama & Copilot SSE."""
import json
import unittest

from fastapi.testclient import TestClient

from backend.local_app import app
from backend.services import domain_extensions as ext
from backend.services import knowledge_rag as rag
from backend.services import operations as op


class PanoramaAndCopilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.data = op.read_source()
        cls.rows, _ = op.select_rows(cls.data)

    def test_national_zero_carbon_equivalent_vs_calorific_trap(self):
        plan = op.dispatch(self.rows, self.data["assumptions"], "balanced")
        audit = ext.evaluate_national_zero_carbon(plan, self.data["assumptions"])
        core = audit["core_indicator"]
        # Equivalent coal conversion (0.300) must produce significantly lower tCO2/tce than calorific trap (0.1229)
        self.assertGreater(core["calorific_trap_value_tco2_tce"], core["value_tco2_tce"] * 1.5)
        self.assertGreater(core["trap_distortion_pct"], 50.0)
        self.assertEqual(len(audit["hourly_cfe"]), 24)
        self.assertGreaterEqual(audit["cfe_24_7_pct"], 0.0)
        self.assertLessEqual(audit["cfe_24_7_pct"], 100.0)

    def test_robust_lp_mpc_physics_and_grid_headroom(self):
        a = self.data["assumptions"]
        rob_plan = op.dispatch(self.rows, a, strategy="robust")
        rob_sum = op.summarize(rob_plan)
        for r in rob_plan:
            self.assertAlmostEqual(r["balance_error_kw"], 0.0, places=6)
            self.assertGreaterEqual(r["soc"], 20.0 - 1e-5)
            self.assertLessEqual(r["soc"], 90.0 + 1e-5)
        self.assertLessEqual(rob_sum["peak_kw"], a["grid_limit_kw"] + 1e-5)

    def test_aidc_compute_synergy_endpoint(self):
        resp = self.client.post("/api/v1/operations/aidc-synergy", json={
            "it_load_kw": 1000, "trainable_pct": 50, "dvfs_cap_pct": 15, "pue": 1.2, "liquid_heat_recovery": True
        })
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertGreater(body["total_saving_cny"], 0)
        self.assertGreater(body["total_carbon_saving_kg"], 0)
        self.assertGreater(body["gpu_dvfs"]["power_cut_pct"], 25.0)
        self.assertGreater(body["liquid_heat_recovery"]["gas_displaced_m3"], 0)

    def test_hybrid_rag_retrieval_precision(self):
        hits_910 = rag.retrieve("910号文 等价值 当量值 折标煤 零碳园区", top_k=2)
        self.assertEqual(hits_910[0]["id"], "KB-01")
        hits_aidc = rag.retrieve("智算中心 AIDC GPU DVFS Checkpoint 液冷余热", top_k=2)
        self.assertEqual(hits_aidc[0]["id"], "KB-02")

    def test_copilot_meta_and_sse_stream_local_grounded(self):
        meta = self.client.get("/api/v1/copilot/meta")
        self.assertEqual(meta.status_code, 200)
        self.assertGreaterEqual(meta.json()["knowledge_count"], 8)

        resp = self.client.post("/api/v1/copilot/stream", json={
            "query": "按 910 号文核验零碳达标，并评估 AIDC 算电协同与 LP-MPC 降本",
            "use_llm": False,
        })
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/event-stream", resp.headers.get("content-type", ""))
        self.assertIn("event: step", resp.text)
        self.assertIn("event: final_answer", resp.text)
        blocks = [b for b in resp.text.strip().split("\n\n") if "event: final_answer" in b]
        self.assertEqual(len(blocks), 1)
        data_line = [ln for ln in blocks[0].splitlines() if ln.startswith("data: ")][0]
        final = json.loads(data_line[6:])
        self.assertEqual(final["mode"], "local_grounded")
        self.assertTrue(final["citations"])
        self.assertTrue(final["ui_actions"])

    def test_panorama_lineage_and_work_order_sop(self):
        pano = self.client.get("/api/v1/operations/panorama")
        self.assertEqual(pano.status_code, 200)
        body = pano.json()
        self.assertEqual(len(body["graph"]["nodes"]), 16)
        self.assertTrue(body["sankey"]["links"])
        self.assertGreater(body["vpp"]["total_up_reserve_kw"], 0)
        self.assertEqual(len(body["water"]["series"]), 24)

        trace = self.client.get("/api/v1/operations/lineage-trace?node_id=WWTP-01")
        self.assertEqual(trace.status_code, 200)
        tr = trace.json()
        self.assertEqual(tr["center"]["id"], "WWTP-01")
        self.assertTrue(tr["upstream"])
        self.assertTrue(tr["downstream"])

        sop = self.client.post("/api/v1/operations/work-orders/ai-sop", json={
            "title": "电网接入容量接近边界", "detail": "峰值购电超 80%", "status": "pending"
        })
        self.assertEqual(sop.status_code, 200)
        self.assertIn("SOP-GRID", sop.json()["note_suggestion"])


if __name__ == "__main__":
    unittest.main()
