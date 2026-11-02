import unittest
from unittest.mock import patch
import httpx
from backend.services import mission_llm as llm


class ModelTransportTests(unittest.TestCase):
    config = {'key': 'private-test-credential', 'url': 'https://example.test/v1', 'model': 'test-model'}

    def test_http_errors_are_useful_without_disclosing_response(self):
        for code in (400, 401, 402, 403, 404, 429, 503):
            response = httpx.Response(code, request=httpx.Request('POST', 'https://example.test/v1/chat/completions'), text='private-test-credential')
            with patch.object(llm, 'settings', return_value=self.config), patch.object(llm.httpx, 'Client') as client:
                client.return_value.__enter__.return_value.post.return_value = response
                with self.assertRaises(ValueError) as caught:
                    llm.ask('system', {'test': True})
            self.assertIn(str(code), str(caught.exception))
            self.assertNotIn('private-test-credential', str(caught.exception))

    def test_success_and_invalid_json(self):
        for content, valid in (('{"ok":true}', True), ('not json', False)):
            response = httpx.Response(200, request=httpx.Request('POST', 'https://example.test'), json={'choices': [{'message': {'content': content}}]})
            with patch.object(llm, 'settings', return_value=self.config), patch.object(llm.httpx, 'Client') as client:
                client.return_value.__enter__.return_value.post.return_value = response
                if valid:
                    self.assertTrue(llm.ask('system', {})['ok'])
                else:
                    with self.assertRaises(ValueError):
                        llm.ask('system', {})

    def test_configuration_does_not_expose_secrets(self):
        for url, expected in (('http://127.0.0.1:11434/v1', True), ('https://example.test/v1', True),
                              ('http://example.test/v1', False), ('https://user:password@example.test/v1', False),
                              ('http://[bad', False), ('https://example.test/v1?key=secret', False)):
            with patch.object(llm, 'settings', return_value={**self.config, 'url': url}):
                public = llm.public_config()
            self.assertEqual(public['configured'], expected)
            self.assertNotIn('key', public)
