"""The live verifier must inspect selected releases, not obsolete asset URLs."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('sidebar_promote', Path(__file__).with_name('promote.py'))
promote = importlib.util.module_from_spec(spec)
spec.loader.exec_module(promote)


class SelectedFrontendChecks(unittest.TestCase):
    def test_selected_indexes_replace_only_hot_app_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / 'frontends.json'
            original = {'studio': '/qualified/studio', 'session': '/preserved/session',
                        'apps': {'map': '/obsolete/map', 'cad': '/obsolete/cad', 'drive': '/qualified/drive'}}
            manifest.write_text(json.dumps(original))
            config = {'environment': {'AETHER_NATIVE_FRONTENDS': str(manifest),
                                      'AETHER_NATIVE_APP_UPDATES': str(root / 'updates'),
                                      'AETHER_NATIVE_PUBLIC_ORIGIN': 'https://studio.example:8780'}}
            status = {'apps': [{'app': 'map', 'current': 'alpha-0.1.12'},
                               {'app': 'cad', 'current': 'alpha-0.1.34'},
                               {'app': 'drive', 'current': 'bundled-current'}]}

            def check(selected):
                env = selected['environment']
                self.assertEqual(env['AETHER_NATIVE_PUBLIC_ORIGIN'], config['environment']['AETHER_NATIVE_PUBLIC_ORIGIN'])
                front = json.loads(Path(env['AETHER_NATIVE_FRONTENDS']).read_text())
                self.assertEqual(front['studio'], original['studio'])
                self.assertEqual(front['session'], original['session'])
                self.assertEqual(front['apps']['drive'], '/qualified/drive')
                self.assertEqual(front['apps']['map'], str(root / 'updates/packages/map/alpha-0.1.12/frontend'))
                self.assertEqual(front['apps']['cad'], str(root / 'updates/packages/cad/alpha-0.1.34/frontend'))
                return {'passed': True}

            with patch.object(promote, 'http_checks', side_effect=check):
                self.assertEqual(promote.selected_http_checks(config, status), {'passed': True})
            self.assertEqual(json.loads(manifest.read_text()), original)
            self.assertEqual(config['environment']['AETHER_NATIVE_FRONTENDS'], str(manifest))


if __name__ == '__main__':
    unittest.main()
