"""Regressions for the authored prediction, evidence and teaching readouts."""
import html
import unittest

from icstudio.student_hub import curriculum
from icstudio.student_learning import lesson_practice, notes_html, review_course, solution_html, study_guide, task_html
from icstudio.student_path_experiments import measure
from icstudio.student_projects import create
from icstudio.student_reasoning import cases
from icstudio.student_study import catalog_snapshot
from icstudio.student_sequence_checks import ADC_BIN, ADC_COUNT, ADC_PERIODS, ADC_STRIDE, adc_record
from icstudio.student_workshop_models import timing_paths


class StudentReasoningTests(unittest.TestCase):
    def test_every_new_lesson_has_distinct_reasoning_and_evidence(self):
        data = curriculum()
        lessons = [lesson for lesson in data['lessons'] if lesson.get('sequence_material')]
        guide = study_guide(data)
        snapshot = catalog_snapshot(data, guide, {'lessons': []}, review_course())
        self.assertEqual(len(snapshot), len(data['lessons']))
        self.assertEqual(len(lessons),156)
        self.assertEqual(set(cases()),{lesson['id'] for lesson in lessons})
        self.assertEqual(len({case.prediction for case in cases().values()}),156)
        for lesson in lessons:
            key = lesson['id']
            with self.subTest(lesson=key):
                measure_step, reflection = lesson['steps']
                note = guide['lessons'][key]
                practice = lesson_practice(lesson)
                case = cases()[key]
                guided = task_html(measure_step,practice,True)
                independent = task_html(measure_step,practice,False)
                self.assertIn(html.escape(case.prediction),guided)
                self.assertIn(html.escape(case.prediction),independent)
                self.assertIn(html.escape(case.evidence),task_html(reflection,practice,True))
                self.assertIn(html.escape(case.principle),notes_html(note,lesson))
                self.assertEqual(note['worked_example'],lesson['sequence_material']['solution'])
                if repair := practice.get('code', {}).get('measure'):
                    self.assertNotIn(html.escape(repair),guided)
                    self.assertIn(html.escape(repair),solution_html(measure_step,practice,note))

    def test_display_reports_signed_explanatory_quantities(self):
        trim = create('ext-path-trim')
        rows = {row['name']:row['value'] for row in measure(trim,'trim-measure')}
        self.assertEqual(rows['Trip midpoint'], (rows['Rising input crossing']+rows['Falling input crossing'])/2)
        self.assertEqual(rows['Hysteresis span'],rows['Rising input crossing']-rows['Falling input crossing'])
        buck = create('ext-path-buck')
        rows = {row['name']:row['value'] for row in measure(buck,'buck-cycle')}
        on = rows['On-interval inductor-current change']
        off = rows['Off-interval inductor-current change']
        self.assertGreater(on,0)
        self.assertLess(off,0)
        self.assertAlmostEqual(rows['Inductor-current change over one cycle'],abs(on+off))

    def test_teaching_timing_distinguishes_excluded_and_missing_paths(self):
        baseline = dict(exception=1,output_delay=0)
        scoped = dict(exception=2,output_delay=0)
        repaired = dict(exception=2,output_delay=1)
        self.assertEqual(dict(timing_paths(baseline))['u_sync0/Q → u_sync1/D'],'Excluded')
        self.assertEqual(dict(timing_paths(scoped))['u_sync0/Q → u_sync1/D'],'Timed')
        self.assertEqual(dict(timing_paths(scoped))['u_shift/Q → tx'],'Unconstrained')
        self.assertEqual(dict(timing_paths(repaired))['u_shift/Q → tx'],'Timed')
        model = create('ext-path-clocks')
        model['student_path_study']['settings'].update(exception=1,output_delay=1)
        self.assertFalse(all(r['passed'] for r in measure(model,'clocks-coverage')))

    def test_adc_reports_hold_error_at_the_aperture(self):
        import math

        period = ADC_PERIODS['fast']
        x, vin, held = [], [], []
        for index in range(1,ADC_COUNT+1):
            end = index*ADC_STRIDE*period
            sample = .9+.65*math.sin(math.tau*ADC_BIN*index/ADC_COUNT)
            x.extend((end-period/80,(index*ADC_STRIDE+.125)*period))
            vin.extend((sample,sample+.01))
            held.extend((sample-.002,sample-.002))
        traces = dict(vin=vin,held=held)
        reading = adc_record(dict(x=x,traces=traces),'fast')
        self.assertAlmostEqual(reading['acquisition_rms_mv'],2)
        self.assertEqual(len(reading['codes']),ADC_COUNT)
