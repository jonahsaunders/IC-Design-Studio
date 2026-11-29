"""Regression coverage for the Student Hub design sequences."""
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from icstudio.student_hub import curriculum, evaluate
from icstudio.student_learning import study_guide
from icstudio.student_paths import ROUTES
from icstudio.student_projects import create, digital_project
from icstudio.student_sequence_checks import (
    ADC_BIN, ADC_COUNT, ADC_PERIODS, ADC_STRIDE, adc_case, adc_record, prepare_experiment, spectrum,
)
from icstudio.student_sequences import RTL, lessons

from tests.test_student_hub import engines, execute


class StudentSequenceTests(unittest.TestCase):
    def test_curriculum_exposes_material_and_prerequisite_progression(self):
        data = curriculum()
        material = study_guide(data)
        new = {lesson['id']: lesson for lesson in lessons()}
        self.assertEqual(len(new), 12)
        self.assertEqual(sum(lesson['path'] == 'digital' for lesson in new.values()), 10)
        self.assertLessEqual(new.keys(), material['lessons'].keys())
        for route_id in ('streaming', 'registers', 'uart-implementation'):
            stages = ROUTES[route_id].milestones
            for previous, current in zip(stages, stages[1:]):
                self.assertIn(previous.lesson, new[current.lesson]['requires'])
        self.assertEqual({new[stage.lesson]['workspace']
                          for stage in ROUTES['uart-implementation'].milestones},
                         {'uart-implementation'})
        self.assertIn('d-event-cdc', new['d-interrupt-status']['requires'])

    def test_rtl_starters_fail_and_repairs_earn_saved_evidence(self):
        tools = engines()
        if not all(tools[name] for name in ('iverilog', 'vvp')):
            self.skipTest('Native Icarus and vvp are required.')
        by_id = {lesson['id']: lesson for lesson in curriculum()['lessons']}
        with tempfile.TemporaryDirectory() as tmp:
            for name, fixture, *_ in RTL:
                with self.subTest(lesson=name):
                    with self.assertRaisesRegex(RuntimeError, 'FATAL:'):
                        execute(create(fixture), Path(tmp)/(fixture+'-fault'), tools)
                    p = digital_project(fixture)
                    row = execute(p, Path(tmp)/(fixture+'-repaired'), tools)
                    lesson = by_id[name]
                    evidence = evaluate(lesson['steps'][0], lesson, p, [row])
                    self.assertIn('Reference simulation passed', evidence['sequence_summary'])

    def test_adc_uses_coherent_bins_and_rejects_bad_records(self):
        p = create('sar-dynamic')
        nominal = adc_case(p, 'nominal')['analysis']
        fast = adc_case(p, 'fast')['analysis']
        self.assertAlmostEqual(nominal['stop']/nominal['step'], fast['stop']/fast['step'])
        self.assertGreater(nominal['stop'], fast['stop'])
        codes = [round(7.5 + 6*math.sin(math.tau*ADC_BIN*n/ADC_COUNT)) for n in range(ADC_COUNT)]
        period = ADC_PERIODS['nominal']
        result = dict(x=[(i*ADC_STRIDE + .125)*period for i in range(1, ADC_COUNT+1)],
                      traces=dict(held=[1.8*(code+.5)/16 for code in codes]))
        data = adc_record(result, 'nominal')
        self.assertEqual(data['codes'], codes)
        self.assertEqual(max(range(1, ADC_COUNT//2 + 1), key=lambda k:data['bin_power'][k-1]), ADC_BIN)
        self.assertGreater(data['sndr_db'], 15)
        self.assertAlmostEqual(data['enob'], (data['sndr_db'] - 1.76)/6.02)
        with self.assertRaises(ValueError):
            spectrum([0]*ADC_COUNT)

    def test_experiment_job_counts_are_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            executable = Path(tmp)/'ngspice'
            executable.touch()
            with (patch('icstudio.spice_program.find_ngspice', return_value=str(executable)),
                  patch('icstudio.run_environment.stamp', return_value={})):
                self.assertEqual(len(prepare_experiment(create('sar-dynamic'), 'adc', {})), 2)
                jobs = prepare_experiment(create('opamp-pvt'), 'pvt', {})
        self.assertEqual(len(jobs), 6)
        variants = {name: [job['case']['labels'] for job in jobs
                           if job['student_sequence']['variant'] == name]
                    for name in ('reduced', 'design')}
        self.assertEqual(variants['reduced'], variants['design'])
