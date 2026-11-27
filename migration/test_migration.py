"""Safety and path-conversion regressions for extraction and delivery."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import extract,deliver

class MigrationTests(unittest.TestCase):
    def test_extraction_refuses_existing_user_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory);(path/'user.txt').write_text('keep')
            with self.assertRaises(ValueError):extract.extract(path)
            self.assertEqual((path/'user.txt').read_text(),'keep')

    def test_delivery_checks_all_destinations_before_copying(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);staging=root/'staging';target=root/'target'
            for name in deliver.PROJECTS:
                (staging/name).mkdir(parents=True);(staging/name/'source').write_text('new')
            (target/'aether-drive').mkdir(parents=True);(target/'aether-drive/user').write_text('keep')
            with self.assertRaises(ValueError):deliver.deliver(staging,target)
            self.assertFalse((target/'aether-platform').exists())
            self.assertEqual((target/'aether-drive/user').read_text(),'keep')

    def test_source_copy_excludes_environment_and_installed_dependencies(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source';source.mkdir()
            for name in ['main.ts','.env.local','node_modules/library/index.js','.venv/bin/python']:
                p=source/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('fixture')
            inventory={}
            with patch.object(extract,'ROOT',root):extract.copy_tree(source,root/'out',inventory)
            self.assertEqual(list(inventory),['source/main.ts'])

    def test_module_paths_convert_but_catalog_prefix_does_not(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);(root/'core/assets/icons').mkdir(parents=True);(root/'app').mkdir()
            original=root/'app/main.ts';target=root/'copy.ts'
            target.write_text('import x from "../core/ui/src/Button"; const base="../core/assets/icons";')
            with patch.object(extract,'ROOT',root):extract.transform_file(target,original,root/'core/assets')
            self.assertIn('"@aether/ui/Button"',target.read_text())
            self.assertIn('"../core/assets/icons"',target.read_text())

if __name__=='__main__':unittest.main()
