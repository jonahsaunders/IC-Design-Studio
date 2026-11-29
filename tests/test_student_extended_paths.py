"""Progression, model targets and RTL fixtures for the eight extended paths."""
import tempfile
import unittest
from pathlib import Path

from icstudio.digital_design import config
from icstudio.student_extension import PATHS, RTL_KEYS
from icstudio.student_hub import curriculum, evaluate, lesson_stamp
from icstudio.student_learning import review_course, study_guide
from icstudio.student_path_experiments import fields, update
from icstudio.student_paths import ROUTES, next_extended_stage
from icstudio.student_projects import create, digital_project
from tests.test_student_hub import engines, execute


SOLUTIONS = {
    'bridge-zero': (1000,), 'bridge-gain': (23,), 'bridge-servo': (1,), 'bridge-ratio': (1,),
    'rail-budget': (3,), 'rail-soft-start': (3,), 'rail-limit': (160,), 'rail-recovery': (15,),
    'adc-alias': (700,), 'adc-antialias': (800,), 'adc-oversample': (4,),
    'io-translate': (1,), 'io-isolate': (1,), 'io-interrupt': (2,), 'io-cycle': (5,),
    'kelvin-pickup': (1,), 'kelvin-extract': (16,), 'kelvin-return': (9,), 'kelvin-repair': (1,),
    'rf-reflection': (-1/3,), 'rf-match': (39.8, 31.8), 'rf-loss': (20,), 'rf-deembed': (1.2, 1.5),
}


class ExtendedPathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = curriculum()
        cls.lessons = {lesson['id']: lesson for lesson in cls.data['lessons']
                       if lesson.get('extension_route') in PATHS}

    def test_every_path_uses_four_linked_milestones(self):
        self.assertEqual(len(self.lessons), 32)
        material = study_guide(self.data)
        review = review_course()
        for route_id in PATHS:
            with self.subTest(route=route_id):
                milestones = ROUTES[route_id].milestones
                self.assertEqual(len(milestones), 4)
                prior = None
                for milestone in milestones:
                    lesson = self.lessons[milestone.lesson]
                    self.assertIn(lesson['id'], material['lessons'])
                    self.assertIn(lesson['id'], review)
                    self.assertEqual(lesson['extension_route'], route_id)
                    if prior:
                        self.assertIn(prior, lesson['requires'])
                    prior = lesson['id']

    def test_continue_path_opens_missing_prerequisite_then_requires_reflection(self):
        route = ROUTES['rail-protection']
        by_id = {lesson['id']: lesson for lesson in self.data['lessons']}
        state = {'lessons': {}}
        self.assertEqual(next_extended_stage(route, state, by_id), ('f-first', True))

        def record(key, steps):
            lesson = by_id[key]
            state['lessons'][key] = dict(stamp=lesson_stamp(lesson),
                                         steps={step['id']: {'evidence': {'sequence_summary': 'passed'}}
                                                for step in steps})

        record('f-first', by_id['f-first']['steps'])
        first = by_id['ext-rail-budget']
        record(first['id'], first['steps'][:1])
        self.assertEqual(next_extended_stage(route, state, by_id), (first['id'], False))
        record(first['id'], first['steps'])
        self.assertEqual(next_extended_stage(route, state, by_id), ('ext-rail-soft-start', False))

    def test_model_starters_fail_and_solutions_build_on_saved_settings(self):
        known = set()
        for path in PATHS:
            projects = {}
            for stage in ROUTES[path].milestones:
                lesson = self.lessons[stage.lesson]
                step = next(item for item in lesson['steps'] if item['id'] == stage.checkpoint)
                if step['rule']['type'] != 'path_experiment':
                    continue
                experiment = step['rule']['experiment']
                with self.subTest(experiment=experiment):
                    known.add(experiment)
                    starter = lesson['starter']
                    if starter not in projects:
                        projects[starter] = create(starter)
                    project = projects[starter]
                    with self.assertRaisesRegex(ValueError, 'Edit and measure'):
                        evaluate(step, lesson, project)
                    values = {field[0]: value for field, value in zip(fields(experiment), SOLUTIONS[experiment], strict=True)}
                    update(project, experiment, values)
                    evidence = evaluate(step, lesson, project)
                    self.assertTrue(all(row['passed'] for row in evidence['experiment_readings']))
        self.assertEqual(known, SOLUTIONS.keys())

    def test_rtl_starters_keep_the_independent_reference_benches(self):
        known = set()
        for lesson in self.lessons.values():
            step = lesson['steps'][0]
            if step['rule']['type'] != 'digital':
                continue
            key = step['rule']['design']
            known.add(key.removeprefix('ext_'))
            with self.subTest(key=key):
                starter = config(create(lesson['starter']))
                repaired = config(digital_project(key))
                self.assertNotEqual(starter['files'][0], repaired['files'][0])
                self.assertEqual(starter['files'][1:], repaired['files'][1:])
                self.assertIn('STUDENT_CHECKS PASS '+key, starter['files'][1]['text'])
        self.assertEqual(known, RTL_KEYS)

    def test_rtl_faults_and_repairs_in_icarus(self):
        tools = engines()
        if not all(tools[name] for name in ('iverilog', 'vvp')):
            self.skipTest('Native Icarus and vvp are required.')
        with tempfile.TemporaryDirectory() as tmp:
            for lesson in self.lessons.values():
                step = lesson['steps'][0]
                if step['rule']['type'] != 'digital':
                    continue
                name = step['rule']['design']
                with self.subTest(lesson=name):
                    with self.assertRaisesRegex(RuntimeError, 'FATAL:'):
                        execute(create(lesson['starter']), Path(tmp)/(name+'-fault'), tools)
                    project = digital_project(name)
                    row = execute(project, Path(tmp)/(name+'-repair'), tools)
                    self.assertIn('sequence_summary', evaluate(step, lesson, project, [row]))
