"""Automated test suite for unified 90d SQLite DB, CQR forecasting, MILP/CVaR/DC-OPF,
direct-green 650/1192 + CBAM, SPV finance, spot backtest, EKF/FFT diagnostics,
closed-loop shadow governance, 20-card RAG, 9-tool Copilot, and AgentOps."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.local_app import app
from backend.services import (
    agent_ops,
    closed_loop,
    copilot,
    direct_green,
    forecasting_engine,
    knowledge_rag,
    operations as op,
    optimizer,
    park_db,
    project_finance,
    signal_diagnostics,
    spot_market,
)


class AdvancedPlatformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_unified_db_90d_and_scenarios(self):
        stats = park_db.database_stats()
        self.assertEqual(stats["total_days"], 90)
        self.assertEqual(stats["total_hours"], 2160)
        self.assertGreaterEqual(len(stats["scenario_days"]), 5)
        res = self.client.get("/api/v1/advanced/database/stats")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["total_hours"], 2160)

    def test_cqr_probabilistic_forecasting_monotone_and_metrics(self):
        res = forecasting_engine.run_probabilistic_forecast(day="2026-10-08", target="load_kw")
        self.assertEqual(len(res["series"]), 24)
        self.assertEqual(len(res["leaderboard"]), 3)
        for pt in res["series"]:
            self.assertLessEqual(pt["cqr_p10_kw"], pt["cqr_p50_kw"] + 1e-6)
            self.assertLessEqual(pt["cqr_p50_kw"], pt["cqr_p90_kw"] + 1e-6)
        api_res = self.client.get("/api/v1/advanced/forecast/probabilistic?day=2026-10-08&target=pv_kw")
        self.assertEqual(api_res.status_code, 200)
        self.assertEqual(api_res.json()["target"], "pv_kw")

    def test_milp_cvar_and_dc_opf_solvers(self):
        source = op.read_source()
        rows, _ = op.select_rows(source, "2026-09-26")  # negative LMP & surplus day
        series, meta = optimizer.solve_milp_dispatch(
            rows, source["assumptions"], electrolyzer_kw=800.0, anti_backflow_ratio=0.20,
        )
        self.assertIsNotNone(series)
        self.assertTrue(meta["exclusivity_verified"])
        for r in series:
            self.assertAlmostEqual(r["balance_error_kw"], 0.0, places=3)
            self.assertLess(r["charge_kw"] * r["discharge_kw"], 1e-4)

        cvar = optimizer.solve_stochastic_cvar(rows, source["assumptions"], beta=0.6)
        self.assertIsNotNone(cvar)
        self.assertEqual(len(cvar["selected"]["scenarios"]), 5)
        self.assertGreaterEqual(len(cvar["frontier"]), 4)

        # Trigger congestion via tighter thermal limits & higher load
        opf = optimizer.solve_dc_opf(load_multiplier=1.35, line_limit_scale=0.65)
        self.assertIsNotNone(opf)
        self.assertEqual(len(opf["buses"]), 6)
        self.assertGreaterEqual(opf["congested_lines"], 1)
        self.assertGreater(opf["lmp_spread_cny_kwh"], 0.0)

    def test_direct_green_finance_and_spot_backtest(self):
        dg = direct_green.evaluate_direct_green_and_cbam(day="2026-10-08", days=7)
        self.assertEqual(len(dg["redlines"]), 3)
        self.assertEqual(len(dg["cbam"]["products"]), 3)
        self.assertGreaterEqual(dg["dilution"]["end_battery_green_purity_pct"], 0.0)
        self.assertLessEqual(dg["dilution"]["end_battery_green_purity_pct"], 100.0)

        fin = project_finance.evaluate_project_finance()
        self.assertGreaterEqual(fin["p50"]["min_dscr"], fin["p90"]["min_dscr"])
        self.assertEqual(len(fin["waterfall_y1"]), 7)
        self.assertEqual(len(fin["sensitivity"]["cells"]), 25)

        sp = spot_market.run_spot_backtest(end_day="2026-10-08", days=30, cfd_ratio_pct=65.0)
        self.assertEqual(sp["window_days"], 30)
        self.assertTrue(sp["capacity_split"]["no_double_counting"])
        self.assertGreater(sp["kpis"]["neg_price_hours"], 0)

    def test_signal_diagnostics_ekf_fft_and_hysteresis(self):
        ekf_ok = signal_diagnostics.run_ekf_soc_estimation(day="2026-10-08", fault_mode="healthy", init_soc_error_pct=14.0)
        self.assertLess(ekf_ok["converged_rmse_pct"], 6.0)
        ekf_fault = signal_diagnostics.run_ekf_soc_estimation(day="2026-10-08", fault_mode="micro_short")
        self.assertTrue(ekf_fault["alarm_triggered"])

        fft_fault = signal_diagnostics.run_fft_bearing_diagnosis(fault_mode="outer_race_bpfo", rpm=1500.0)
        self.assertTrue(fft_fault["fault_detected"])
        self.assertGreaterEqual(fft_fault["bpfo_snr"], 6.0)

        hyst = signal_diagnostics.run_multivariate_anomaly_hysteresis(day="2026-09-22")
        self.assertEqual(len(hyst["timeline"]), 24)

    def test_closed_loop_state_machine_shadow_apply_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_db = Path(tmp) / "test_park.db"
            park_db.init_schema(tmp_db)
            act = closed_loop.create_action(
                source_module="signal_diagnostics",
                title="轴承外圈故障预警测试",
                detail="BPFO 峰值越限",
                day="2026-10-08",
                db_path=tmp_db,
            )
            self.assertEqual(act["status"], "detected")
            # Invalid jump rejected
            with self.assertRaises(ValueError):
                closed_loop.advance_action(act["id"], "approved_applied", "审核员", "跳步", 1, db_path=tmp_db)

            # Valid 4-stage transition to shadow apply
            a2 = closed_loop.advance_action(act["id"], "diagnosing", "AI 值班长", "完成根因研判", 1, db_path=tmp_db)
            a3 = closed_loop.advance_action(act["id"], "verified", "调度员", "沙盘验证零越限", 2, db_path=tmp_db)
            a4 = closed_loop.advance_action(act["id"], "approved_applied", "值班总工", "HITL 签字生效", 3, apply_shadow=True, db_path=tmp_db)
            self.assertTrue(a4["shadow_applied"])
            self.assertEqual(closed_loop.get_active_shadow(db_path=tmp_db)["id"], act["id"])

            # Optimistic lock conflict on stale version
            with self.assertRaises(ValueError):
                closed_loop.advance_action(act["id"], "approved_applied", "复核", "重复", 3, db_path=tmp_db)

            # Rollback clears active shadow
            closed_loop.rollback_shadow(db_path=tmp_db)
            self.assertIsNone(closed_loop.get_active_shadow(db_path=tmp_db))
            self.assertGreaterEqual(len(closed_loop.list_audit_events(db_path=tmp_db)), 4)

    def test_expanded_rag_copilot_and_agentops(self):
        knowledge_rag._CACHE = None
        cards = knowledge_rag.load_cards()
        self.assertEqual(len(cards), 20)
        hits = knowledge_rag.retrieve("绿电直连 650号文 CBAM 反送20%", top_k=3)
        self.assertTrue(any(h["id"] in ("KB-03", "KB-04") for h in hits))

        self.assertEqual(len(copilot.TOOL_CATALOG), 9)
        events = list(copilot.stream_copilot_turn("评估园区绿电直连 650 红线和 SPV 项目金融 WACC 与 DSCR", day="2026-10-08", use_llm=False))
        final_ev = [p for name, p in events if name == "final_answer"][0]
        self.assertIn("绿电直连", final_ev["answer"])
        self.assertIn("DSCR", final_ev["answer"])

        ops = agent_ops.build_agentops_summary()
        self.assertEqual(len(ops["radar"]), 6)


if __name__ == "__main__":
    unittest.main()
