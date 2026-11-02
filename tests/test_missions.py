import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.local_app import app
from backend.api.missions import Parameters
from backend.services import missions, operations as op
from backend.services.mission_tools import calculate


class ImmediatePool:
    def submit(self, fn):
        fn()


class MissionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        for target, attr, value in ((missions, 'DB', Path(temp.name) / 'tasks.db'), (missions, 'POOL', ImmediatePool())):
            p = patch.object(target, attr, value)
            p.start()
            self.addCleanup(p.stop)
        self.client = TestClient(app)
        self.body = {'kind': 'production', 'brief': '测试绿电协同排产', 'mode': 'local'}

    def create(self, body=None):
        result = self.client.post('/api/v1/missions', json=body or self.body)
        self.assertEqual(result.status_code, 202, result.text)
        return self.client.get('/api/v1/missions/' + result.json()['id']).json()

    def test_local_task_evidence_and_review(self):
        task = self.create()
        self.assertEqual(task['status'], 'needs_review')
        self.assertEqual(set(task['evidence']), {'production', 'budget'})
        self.assertIsNone(task['model'])
        self.assertTrue(task['evidence']['production']['recommended']['feasible'])
        self.assertEqual(task['source_fingerprint'], op.read_source()['fingerprint'])
        body = {'decision': 'accepted', 'actor': '测试复核人', 'note': '已核实假设与边界', 'version': 1}
        path = '/api/v1/missions/' + task['id'] + '/review'
        self.assertEqual(self.client.post(path, json=body).status_code, 200)
        self.assertEqual(self.client.post(path, json=body).status_code, 409)
        stats = self.client.get('/api/v1/missions/management').json()
        self.assertEqual(stats['counts']['accepted'], 1)
        self.assertEqual(stats['total'], 1)

    def test_invalid_window_and_missing_configuration(self):
        body = {**self.body, 'parameters': {'release_hour': 22, 'duration_hours': 4}}
        self.assertEqual(self.client.post('/api/v1/missions', json=body).status_code, 422)
        with patch.object(missions.llm, 'public_config', return_value={'configured': False}):
            self.assertEqual(self.client.post('/api/v1/missions', json={**self.body, 'mode': 'llm'}).status_code, 422)

    def test_real_model_path_with_stubbed_transport(self):
        responses = [{'tool_ids': ['production', 'hydrogen', 'budget'], 'rationale': '先评估新增生产和余电利用，再核对预算。'},
                     {'summary': '独立情景仅供评估，建议核对交期。', 'actions': ['核对机台占用与工艺约束'], 'evidence_ids': ['production', 'hydrogen']}]
        with patch.object(missions.llm, 'public_config', return_value={'configured': True, 'model': 'test-model'}), patch.object(missions.llm, 'ask', side_effect=responses) as mock:
            task = self.create({**self.body, 'mode': 'llm'})
        self.assertEqual(task['status'], 'needs_review')
        self.assertEqual(mock.call_count, 2)
        self.assertEqual(task['model'], 'test-model')
        self.assertIn('hydrogen', task['evidence'])

    def test_model_cannot_invoke_arbitrary_tools_or_fabricate_references(self):
        for responses in (
            [{'tool_ids': ['shell'], 'rationale': 'run'}],
            [{'tool_ids': ['production'], 'rationale': '排产'}, {'summary': 'test', 'actions': ['test'], 'evidence_ids': ['nonexistent']}],
        ):
            with patch.object(missions.llm, 'public_config', return_value={'configured': True, 'model': 'stub'}), patch.object(missions.llm, 'ask', side_effect=responses):
                task = self.create({**self.body, 'mode': 'llm'})
            self.assertEqual(task['status'], 'failed')
            self.assertIsNone(task['report'])

    def test_failure_is_not_silently_replaced_and_recovery(self):
        with patch.object(missions.llm, 'public_config', return_value={'configured': True, 'model': 'stub'}), patch.object(missions.llm, 'ask', side_effect=ValueError('模型调用失败')):
            task = self.create({**self.body, 'mode': 'llm'})
        self.assertEqual(task['status'], 'failed')
        task['status'] = 'running'
        missions.save(task)
        missions.recover()
        self.assertEqual(missions.get(task['id'])['status'], 'failed')
        self.assertIn('重启', missions.get(task['id'])['error'])

    def test_queue_limit(self):
        with patch.object(missions, 'SLOTS') as slots:
            slots.acquire.return_value = False
            self.assertEqual(self.client.post('/api/v1/missions', json=self.body).status_code, 429)


class ManufacturingPhysicsTests(unittest.TestCase):
    def setUp(self):
        self.source = op.read_source()
        self.rows, _ = op.select_rows(self.source)
        self.params = Parameters().model_dump()

    def test_batch_energy_window_and_cost(self):
        self.params.update(release_hour=8, deadline_hour=16, duration_hours=4, batch_kw=500)
        result = calculate('production', self.source, self.rows, self.params)
        self.assertEqual(len(result['candidates']), 5)
        self.assertEqual(result['batch_energy_kwh'], 2000)
        self.assertTrue(all(c['end_hour'] <= 16 and c['start_hour'] >= 8 for c in result['candidates']))
        selected = result['recommended']
        self.assertEqual(selected['cost_cny'], min(c['cost_cny'] for c in result['candidates'] if c['feasible']))
        self.source['assumptions']['grid_limit_kw'] = 1
        result = calculate('production', self.source, self.rows, self.params)
        self.assertIsNone(result['recommended'])

    def test_hydrogen_uses_only_surplus(self):
        result = calculate('hydrogen', self.source, self.rows, self.params)
        self.assertAlmostEqual(result['hydrogen_kg'], result['surplus_used_kwh'] / 55, places=2)
        self.assertLessEqual(result['surplus_used_kwh'], 24 * self.params['electrolyzer_kw'])
        rows = copy.deepcopy(self.rows)
        for row in rows:
            row.update(pv_kw=0, wind_kw=0)
        self.assertEqual(calculate('hydrogen', self.source, rows, self.params)['hydrogen_kg'], 0)

    def test_zero_flexibility_and_budget(self):
        self.params['flex_pct'] = 0
        self.assertEqual(calculate('flexibility', self.source, self.rows, self.params)['response_kwh'], 0)
        budget = calculate('budget', self.source, self.rows, self.params)
        self.assertAlmostEqual(budget['gap_t'], budget['carbon_t'] - budget['budget_t'], places=3)
