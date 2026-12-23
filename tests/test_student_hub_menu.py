"""Run Qt signal regression checks in fresh application processes."""
import importlib.util
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'PySide6 is required for menu signal regression')
class StudentHubMenuRegressionTests(unittest.TestCase):
    def run_half(self, half):
        """Each child keeps the original 30-second limit and opens half of the windows."""
        root = Path(__file__).resolve().parents[1]
        source = (root / 'tests/gui_student_hub_menu.py').read_text(encoding='utf-8')
        names = re.findall(r'^    def (test_\w+)\(', source, re.M)
        self.assertEqual(len(names), len(set(names)))
        self.assertIn('test_world_map_uses_earned_progress_and_shares_selection_with_list', names)
        selected = names[half::2]
        env = {**os.environ, 'QT_QPA_PLATFORM': 'offscreen'}
        result = subprocess.run([sys.executable, '-m', 'unittest', '-v',
                                 *('tests.gui_student_hub_menu.StudentHubMenuTests.' + n for n in selected)],
                                cwd=root, env=env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertRegex(result.stderr, rf'Ran {len(selected)} tests')
        for name in selected:
            self.assertIn(name, result.stderr)

    def test_more_menu_callbacks_and_text_sizes(self):
        self.run_half(0)

    def test_remaining_menu_and_lesson_checks(self):
        self.run_half(1)


if __name__ == '__main__':
    unittest.main()
