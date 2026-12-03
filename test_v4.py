"""Offline contract tests. SDK/LLM boundaries are mocked only in these tests."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch, Mock
import app
import cosens_live as live

class V4Contracts(unittest.TestCase):
    def test_search_passes_version_and_confirmed_text_even_with_memory(self):
        with patch.object(live,'live_search',return_value={'result':{}}) as call:
            app.action('search',dict(mode='live',job='ai',memory=True,recipe=True,recipe_id='r1',recipe_version='v1',local_approved='最新要求'))
            self.assertEqual(call.call_args.kwargs['recipe_version'],'v1')
            self.assertEqual(call.call_args.kwargs['revision']['approved'],'最新要求')
    def test_learn_passes_actual_version(self):
        with patch.object(live,'execution_submit') as call:
            app.action('learn',dict(mode='live',feedback='f',approved='a',initial={},final={'ok':1},previous_id='r1',previous_version='v1'))
            self.assertEqual(call.call_args.args[-2:],('r1','v1'))
    def test_learning_reads_exact_version_not_active(self):
        client=Mock()
        client.recipe_get.return_value={'id':'r1','active_version_id':'v2','selected_version':{'id':'v1','content':{'instructions':'REAL V1 CONTENT'}}}
        captured={}
        def submit(**kwargs):
            captured.update(kwargs)
            captured['reference_text']=Path(kwargs['recipe_reference']['path']).read_text()
            captured['files']={Path(x['path']).name:Path(x['path']).read_text() for x in kwargs['evidence']['files']}
            return {'id':'execution-test'}
        client.execution_create.side_effect=submit
        with patch.object(live,'config',return_value=client):
            live.execution_submit('ai','f','a',{'first':1},{'final':1},'r1','v1')
        client.recipe_get.assert_called_once_with('r1',version='v1')
        self.assertIn('REAL V1 CONTENT',captured['reference_text'])
        self.assertEqual(json.loads(captured['files']['previous_recipe_version.json']),{'recipe_id':'r1','version_id':'v1'})
    def test_learning_rejects_unversioned_reference(self):
        with patch.object(live,'config',return_value=Mock()):
            with self.assertRaisesRegex(ValueError,'版本'):
                live.execution_submit('ai','f','a',{}, {'ok':1},'r1')
    def test_version_mismatch_and_inactive_search_fail_closed(self):
        client=Mock();client.recipe_get.return_value={'id':'r1','active_version_id':'v2','selected_version':{'id':'v1','content':{'instructions':'v1'}}}
        with patch.object(live,'config',return_value=client):
            with self.assertRaises(RuntimeError):live.recipe_version_get('r1','v1',require_active=True)
            with self.assertRaises(RuntimeError):live.recipe_version_get('r1','missing')
    def test_no_fake_results_on_sdk_failure(self):
        with patch.object(live,'recall',side_effect=RuntimeError('network unavailable')):
            with self.assertRaisesRegex(RuntimeError,'network unavailable'):
                app.action('search',{'mode':'live','memory':True})
    def test_exact_version_search_trace(self):
        client=Mock();client.recipe_get.return_value={'id':'r1','active_version_id':'v1','selected_version':{'id':'v1','content':{'instructions':'v1'}}}
        with patch.object(live,'config',return_value=client), patch.object(live,'model_json',return_value={'strategy':'test','candidates':[]}):
            result=live.live_search('ai',False,'r1',recipe_version='v1')
        self.assertEqual(result['trace']['recipe']['version'],'v1')

if __name__=='__main__':unittest.main()
