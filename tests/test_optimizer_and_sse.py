"""Tests for LP-MPC optimizer, Pareto frontier, Conformal UQ, Reflexion, and SSE streaming."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.operations import router
from backend.services import operations as op
from backend.services import operations_workflow as wf
from backend.services import optimizer


class OptimizerAndSSETests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = op.read_source()
        cls.rows, _ = op.select_rows(cls.data)
        app = FastAPI()
        app.include_router(router)
        cls.client = TestClient(app)

    def test_lp_mpc_physics_and_beats_heuristics(self):
        self.assertTrue(optimizer.HAS_SCIPY)
        a = self.data["assumptions"]
        opt_plan = op.dispatch(self.rows, a, strategy="optimal", carbon_price_cny_t=0.0)
        opt_sum = op.summarize(opt_plan)
        cap = a["battery_capacity_kwh"]
        energy = cap * a["soc_initial"]
        for r in opt_plan:
            self.assertAlmostEqual(r["balance_error_kw"], 0.0, places=6)
            self.assertLessEqual(max(r["charge_kw"], r["discharge_kw"]), a["battery_power_kw"] + 1e-6)
            self.assertAlmostEqual(r["charge_kw"] * r["discharge_kw"], 0.0, places=6)
            energy += r["charge_kw"] * a["charge_efficiency"] - r["discharge_kw"] / a["discharge_efficiency"]
            self.assertAlmostEqual(energy, r["soc"] / 100.0 * cap, places=5)
            self.assertGreaterEqual(r["soc"], 20.0 - 1e-5)
            self.assertLessEqual(r["soc"], 90.0 + 1e-5)
        self.assertAlmostEqual(energy, cap * a["soc_initial"], places=5)

        # LP-MPC at carbon_price=0 must achieve cost <= every heuristic strategy
        for strat in ("balanced", "economic", "carbon"):
            h_sum = op.summarize(op.dispatch(self.rows, a, strategy=strat))
            self.assertLessEqual(opt_sum["cost_cny"], h_sum["cost_cny"] + 1e-3)

    def test_pareto_endpoint_and_tradeoff(self):
        resp = self.client.post("/api/v1/operations/pareto", json={"capacity_kwh": 5000})
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["solver_available"])
        self.assertGreaterEqual(len(body["frontier"]), 2)
        self.assertEqual(len(body["benchmarks"]), 4)
        # First point (lambda=0) should have lowest cost, last point should have <= carbon
        self.assertLessEqual(body["frontier"][0]["cost_cny"], body["frontier"][-1]["cost_cny"] + 1e-3)
        self.assertGreaterEqual(body["frontier"][0]["carbon_t"], body["frontier"][-1]["carbon_t"] - 1e-4)

    def test_conformal_intervals_and_reflexion_workflow(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(wf, "DB", Path(directory) / "runs.db"):
            result = wf.execute(strategy="balanced", reflexion=True)
            self.assertEqual(result["status"], "completed")
            fc = result["outputs"]["forecast"]
            self.assertIn("conformal", fc)
            self.assertGreaterEqual(fc["conformal"]["load_band_half_width_kw"], 0)
            for rec in fc["records"]:
                self.assertLessEqual(rec["load_p10_kw"], rec["load_kw"] + 1e-6)
                self.assertGreaterEqual(rec["load_p90_kw"], rec["load_kw"] - 1e-6)
            # Reflexion should trigger LP-MPC upgrade when heuristic has cost gap
            self.assertTrue(result["reflexion_triggered"])
            self.assertTrue(any(e["status"] == "reflexion" for e in result["events"]))

    def test_sse_stream_endpoint(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(wf, "DB", Path(directory) / "runs.db"):
            resp = self.client.get("/api/v1/operations/runs/stream?strategy=balanced&reflexion=true")
            self.assertEqual(resp.status_code, 200)
            self.assertIn("text/event-stream", resp.headers.get("content-type", ""))
            text = resp.text
            self.assertIn("event: agent_event", text)
            self.assertIn("event: run_complete", text)
            # Extract run_complete payload
            blocks = [b for b in text.strip().split("\n\n") if "event: run_complete" in b]
            self.assertEqual(len(blocks), 1)
            data_line = [ln for ln in blocks[0].splitlines() if ln.startswith("data: ")][0]
            payload = json.loads(data_line[6:])
            self.assertEqual(payload["status"], "completed")
            self.assertEqual(len(payload["outputs"]), 7)


if __name__ == "__main__":
    unittest.main()
