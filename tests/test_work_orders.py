import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.local_app import app
from backend.services import work_orders as service
from backend.services import operations


class WorkOrderTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        patcher = patch.object(service, 'DB', Path(self.directory.name) / 'orders.db')
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = TestClient(app)
        self.path = '/api/v1/operations/work-orders'
        self.source = operations.overview()
        # Inject a known actionable insight so tests do not depend on demonstration peaks.
        self.source['alerts'] = [{'title': '接入超限', 'detail': '购电超限 100 kW', 'severity': 'warning'}]
        patcher = patch('backend.api.operations.service.overview', return_value=self.source)
        patcher.start()
        self.addCleanup(patcher.stop)

    def create(self):
        response = self.client.post(self.path, json={'day': '2026-10-08', 'alert_index': 0, 'owner': '值班员'})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_idempotent_creation_and_restart_read(self):
        order = self.create()
        self.assertEqual(self.create()['id'], order['id'])
        self.assertEqual(len(service.list_orders()), 1)
        self.assertEqual(order['source_fingerprint'], self.source['fingerprint'])

    def test_evidence_state_machine_and_conflicts(self):
        order = self.create()
        path = self.path + '/' + order['id']
        body = {'status': 'closed', 'actor': '复核员', 'note': '已核验', 'version': 1}
        self.assertEqual(self.client.patch(path, json=body).status_code, 409)
        body.update(status='in_progress', note=' ')
        self.assertEqual(self.client.patch(path, json=body).status_code, 422)
        for version, status in enumerate(('in_progress', 'resolved', 'closed'), 1):
            body.update(status=status, note='人工检查记录', version=version)
            result = self.client.patch(path, json=body)
            self.assertEqual(result.status_code, 200)
            self.assertEqual(len(result.json()['events']), version + 1)
            self.assertEqual(self.client.patch(path, json=body).status_code, 409)
        self.assertEqual(service.list_orders()[0]['status'], 'closed')
        self.assertEqual(self.client.patch(self.path + '/missing', json=body).status_code, 404)

    def test_bad_input_and_unknown_api(self):
        for owner, index in ((' ', 0), ('a', -1), ('a', 99)):
            self.assertEqual(self.client.post(self.path, json={'day': '2026-10-08', 'owner': owner, 'alert_index': index}).status_code, 422)
        self.assertEqual(self.client.get('/api/v1/health').json()['mode'], 'local')
        self.assertEqual(self.client.get('/api/v1/unknown').status_code, 404)


class FeasibilityTests(unittest.TestCase):
    def test_grid_overload_is_explicit(self):
        source = operations.read_source()
        source['assumptions']['grid_limit_kw'] = 1
        with patch.object(operations, 'read_source', return_value=source):
            result = operations.scenario(None, 'balanced', 1, 1, 5000)
        self.assertFalse(result['feasibility']['passed'])
        self.assertTrue(result['feasibility']['violations'])
        for item in result['feasibility']['violations']:
            self.assertAlmostEqual(item['excess_kw'], item['import_kw'] - 1)
