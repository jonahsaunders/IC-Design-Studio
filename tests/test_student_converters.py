"""Exercise the five converter paths and their captured numerical checkpoints."""

import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest

from icstudio import job_store, student_signal_labs as labs
from icstudio.model import atomic_write, clone
from icstudio.student_converter_checks import CONTROLS, _set, validate_field
from icstudio.student_converter_course import PATHS, lesson_id
from icstudio.student_hub import curriculum, evaluate, tools_for_lesson
from icstudio.student_learning import review_course, study_guide
from icstudio.student_paths import ROUTES
from icstudio.student_projects import create


EXE = os.environ.get('ICSTUDIO_TEST_NGSPICE', '')
SOLUTIONS = {
    'pwm-dac': ('.25', '33n', '100'),
    'string-dac': ('2', '10k', '10'),
    'dual-slope-adc': ('20m', '1meg', '100m'),
    'flash-adc': ('0', '2', '1'),
    'current-steering-dac': ('10u', '8', '1k'),
}


class StudentConverterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = curriculum()
        cls.by_id = {lesson['id']: lesson for lesson in cls.catalog['lessons']}

    def test_routes_share_schematics_and_have_complete_teaching_material(self):
        guide = study_guide(self.catalog)
        for lab, (_, _, first, stages) in PATHS.items():
            prerequisite = first
            route = ROUTES[lab]
            self.assertEqual(len(route.milestones), 3)
            workspaces = set()
            for stage, milestone in zip(stages, route.milestones, strict=True):
                key = lesson_id(lab, stage)
                front = self.by_id[key]
                self.assertEqual((milestone.lesson, milestone.checkpoint), (key, stage.key))
                self.assertEqual(front['requires'], [prerequisite])
                self.assertEqual(tools_for_lesson(front), ('ngspice',))
                self.assertIn(stage.key, guide['practice'][key]['tasks'])
                self.assertEqual(len(guide['hints'][key]['predict']), 4)
                self.assertIn(key, review_course())
                workspaces.add(front['workspace'])
                prerequisite = key
            self.assertEqual(len(workspaces), 1)
            p = create(workspaces.pop())
            labs._contract(p, lab)

    def test_controls_accept_zero_and_reject_fractional_digital_settings(self):
        self.assertEqual(validate_field('flash-adc', 'thresholds', '0'), 0)
        self.assertLess(validate_field('flash-adc', 'thresholds', '-5m'), 0)
        for lab, step, bad in (('string-dac', 'tap', '2.5'), ('flash-adc', 'bubble', '.5'),
                               ('dual-slope-adc', 'reject', '101m'), ('pwm-dac', 'duty', '2')):
            with self.subTest(lab=lab, step=step), self.assertRaises(ValueError):
                validate_field(lab, step, bad)

    def capture(self, project, lesson, step, path):
        from icstudio.worker import main

        job = labs.prepare(project, lesson, step, {'ngspice': EXE})
        inp, out = path / 'input.json', path / 'result.json'
        atomic_write(inp, json.dumps(job))
        log = io.StringIO()
        with redirect_stdout(log):
            status = main(inp, out)
        self.assertEqual(status, 0, log.getvalue())
        result = json.loads(out.read_text(encoding='utf-8'))
        self.assertFalse(result['student_signal']['issue'], result['student_signal']['issue'])
        job_store.state(path, 'complete')
        return dict(job=job, result=result, state='Complete', path=path)

    @unittest.skipUnless(Path(EXE).is_file(), 'Set ICSTUDIO_TEST_NGSPICE to the native ngspice executable')
    def test_each_fault_fails_then_its_worked_repair_earns_evidence(self):
        with tempfile.TemporaryDirectory() as root:
            for lab, (_, _, _, stages) in PATHS.items():
                p = create(self.by_id[lesson_id(lab, stages[0])]['starter'])
                for stage, solution in zip(stages, SOLUTIONS[lab], strict=True):
                    with self.subTest(lab=lab, stage=stage.key):
                        lesson = self.by_id[lesson_id(lab, stage)]
                        checkpoint = next(s for s in lesson['steps'] if s['id'] == stage.key)
                        path = Path(root) / lab / stage.key
                        starter = self.capture(p, lesson, stage.key, path/'fault')
                        with self.assertRaises(ValueError):
                            evaluate(checkpoint, lesson, p, [starter])
                        _, device, field, *_ = CONTROLS[lab, stage.key]
                        previous = clone(p)
                        _set(next(c for c in p['cells'] if c['id'] == p['top']), device, field, solution)
                        repaired = self.capture(p, lesson, stage.key, path/'repaired')
                        evidence = evaluate(checkpoint, lesson, p, [repaired])
                        self.assertTrue(evidence['signal_measurements'])
                        self.assertTrue(evidence['sequence_summary'])
                        with self.assertRaises(ValueError):
                            evaluate(checkpoint, lesson, previous, [repaired])


if __name__ == '__main__':
    unittest.main()
