"""System path progression, analytical limits, and independently graded RTL."""
import tempfile
import unittest
from pathlib import Path

from icstudio.digital_design import config
from icstudio.student_hub import curriculum, evaluate
from icstudio.student_learning import review_course, study_guide
from icstudio.student_path_experiments import fields, update
from icstudio.student_paths import ROUTES
from icstudio.student_projects import create, digital_project
from icstudio.student_system_paths import PATHS
from icstudio.student_system_rtl import LABS
from tests.test_student_hub import engines, execute


WORKED = {
    'bringup-rails': (5,), 'bringup-clock': (69,), 'bringup-loopback': (1,), 'bringup-triage': (3,),
    'control-plant': (240,), 'control-pi': (1, 4), 'control-windup': (1,),
    'jitter-separate': (80,), 'jitter-measure': (8.3,), 'jitter-sample': (52.3,), 'jitter-budget': (12,),
    'receiver-mix': (100,), 'receiver-image': (90,), 'receiver-iq': (1,), 'receiver-tolerance': (.1, .8),
    'package-bond': (2,), 'package-ringing': (40,), 'package-damp': (16,), 'package-return': (1.2,),
}


class StudentSystemPathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = curriculum()
        cls.lessons = {l['id']: l for l in cls.data['lessons'] if l.get('extension_route') in PATHS}

    def test_catalog_and_prerequisites_cover_all_milestones(self):
        self.assertEqual(len(self.lessons), 40)
        material, review = study_guide(self.data), review_course()
        for path in PATHS:
            with self.subTest(path=path):
                prior = None
                self.assertEqual(len(ROUTES[path].milestones), 4)
                for stage in ROUTES[path].milestones:
                    lesson = self.lessons[stage.lesson]
                    self.assertIn(stage.lesson, material['lessons'])
                    self.assertIn(stage.lesson, review)
                    self.assertEqual(lesson['extension_route'], path)
                    if prior:
                        self.assertIn(prior, lesson['requires'])
                    prior = stage.lesson

    def test_analytical_starters_fail_and_solutions_pass_on_shared_projects(self):
        projects, checked = {}, set()
        for lesson in self.lessons.values():
            step = lesson['steps'][0]
            if step['rule']['type'] != 'path_experiment':
                continue
            key = step['rule']['experiment']
            checked.add(key)
            with self.subTest(key=key):
                group = lesson['starter']
                if group not in projects:
                    projects[group] = create(group)
                project = projects[group]
                with self.assertRaisesRegex(ValueError, 'Edit and measure'):
                    evaluate(step, lesson, project)
                update(project, key, {f[0]: value for f, value in zip(fields(key), WORKED[key], strict=True)})
                rows = evaluate(step, lesson, project)['experiment_readings']
                self.assertTrue(all(row['passed'] for row in rows))
        self.assertEqual(checked, WORKED.keys())

    def test_rtl_reference_benches_stay_fixed_after_repair(self):
        checked = set()
        for lesson in self.lessons.values():
            rule = lesson['steps'][0]['rule']
            if rule['type'] != 'digital':
                continue
            name = rule['design']
            checked.add(name.removeprefix('system_'))
            with self.subTest(name=name):
                starter, fixed = config(create(lesson['starter'])), config(digital_project(name))
                self.assertNotEqual(starter['files'][0]['text'], fixed['files'][0]['text'])
                self.assertEqual(starter['files'][1:], fixed['files'][1:])
                self.assertIn('STUDENT_CHECKS PASS '+name, fixed['files'][1]['text'])
        self.assertEqual(checked, LABS.keys())

    def test_native_rtl_rejects_faults_and_accepts_repairs(self):
        tools = engines()
        if not all(tools[name] for name in ('iverilog', 'vvp')):
            self.skipTest('Native Icarus and vvp are required.')
        with tempfile.TemporaryDirectory() as tmp:
            for lesson in self.lessons.values():
                step = lesson['steps'][0]
                if step['rule']['type'] != 'digital':
                    continue
                name = step['rule']['design']
                with self.subTest(name=name):
                    base = Path(tmp)
                    with self.assertRaisesRegex(RuntimeError, 'FATAL:'):
                        execute(create(lesson['starter']), base/(name+'-fault'), tools)
                    fixed = digital_project(name)
                    row = execute(fixed, base/(name+'-repaired'), tools)
                    self.assertIn('sequence_summary', evaluate(step, lesson, fixed, [row]))
