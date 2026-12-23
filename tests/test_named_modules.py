"""Keep the documented one-module test commands importable."""
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NamedModuleTests(unittest.TestCase):
    def load(self, names):
        env = {k: v for k, v in os.environ.items() if k != 'PYTHONPATH'}
        code = 'import importlib,sys\nfor name in sys.argv[1:]: importlib.import_module(name)'
        return subprocess.run([sys.executable, '-c', code, *names], cwd=ROOT,
                              env={**env, 'QT_QPA_PLATFORM': 'offscreen'},
                              capture_output=True, text=True, timeout=120)

    def test_every_existing_module_named_by_a_task_brief_imports_alone(self):
        # Briefs may also name tests their own task will create.
        names = {name for brief in (ROOT / 'tasks').glob('*.md')
                 for name in re.findall(r'\btests\.test_\w+', brief.read_text(encoding='utf-8'))
                 if (ROOT / (name.replace('.', '/') + '.py')).is_file()}
        self.assertIn('tests.test_rc_hierarchy', names)
        self.assertIn('tests.test_physical_extraction', names)
        for name in sorted(names):
            with self.subTest(name):
                result = self.load([name])
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_missing_sibling_still_fails(self):
        self.assertNotEqual(self.load(['tests.test_absent_module']).returncode, 0)


if __name__ == '__main__':
    unittest.main()
