"""Course integration, numerical checks, handoff integrity and short RTL tests."""
from pathlib import Path
import tempfile
import unittest

from icstudio.digital_vga import preview_inputs
from icstudio.student_hub import curriculum, evaluate
from icstudio.student_learning import review_course, study_guide
from icstudio.student_path_experiments import fields, update
from icstudio.student_paths import ROUTES
from icstudio.student_projects import create
from icstudio.student_workshops import ANALYTICAL, RTL, config, lessons, project, route_id
from icstudio.student_workshop_package import bundle, clocks_sdc, inspect, with_altered_stream
from tests.test_student_hub import engines, execute


SOLUTIONS = {
    'sram-hold':(2,), 'sram-read':(1.2,), 'sram-write':(.8,), 'sram-size':(.8,),
    'trim-measure':(22,), 'trim-dac':(.8,), 'trim-search':(7,), 'trim-validate':(.4,),
    'buck-cycle':(24,), 'buck-filter':(10,22), 'buck-dcm':(91.2,), 'buck-load':(.1,),
    'clocks-generated':(4,), 'clocks-related':(5.1,), 'clocks-audit':(2,), 'clocks-coverage':(1,),
    'handoff-freeze':(1,), 'handoff-evidence':(1,), 'handoff-reopen':(1,), 'handoff-reproduce':(1,),
}


class StudentWorkshopTests(unittest.TestCase):
    def test_all_workshops_are_linked_to_the_catalog_and_guide(self):
        data = curriculum()
        material = study_guide(data)
        review = review_course()
        authored = {lesson['id']: lesson for lesson in lessons()}
        self.assertEqual(len(authored), 40)
        for path in (*ANALYTICAL, *(route_id(key) for key in RTL)):
            stages = ROUTES[path].milestones
            self.assertEqual(len(stages), 4)
            previous = None
            for stage in stages:
                lesson = authored[stage.lesson]
                self.assertIn(stage.lesson, material['lessons'])
                self.assertIn(stage.lesson, review)
                if previous:
                    self.assertIn(previous, lesson['requires'])
                previous = stage.lesson

    def test_analytical_starters_and_worked_values(self):
        checked, projects = set(), {}
        for lesson in lessons():
            step = lesson['steps'][0]
            if step['rule']['type']!='path_experiment':
                continue
            key = step['rule']['experiment']
            with self.subTest(key=key):
                checked.add(key)
                starter = lesson['starter']
                if starter not in projects:
                    projects[starter]=create(starter)
                design = projects[starter]
                with self.assertRaisesRegex(ValueError,'Edit and measure'):
                    evaluate(step, lesson, design)
                values = {f[0]: value for f,value in zip(fields(key),SOLUTIONS[key],strict=True)}
                update(design, key, values)
                result = evaluate(step, lesson, design)
                self.assertTrue(all(row['passed'] for row in result['experiment_readings']))
        self.assertEqual(checked, SOLUTIONS.keys())

    def test_reference_sources_are_excluded_from_preview(self):
        for key in RTL:
            with self.subTest(key=key):
                ready = config(key, completed=4)
                expected = ready['files'][-1]
                payload = preview_inputs(ready)
                self.assertEqual(payload['topModule'], RTL[key][1])
                self.assertNotIn('workshop_tb.sv',payload['sources'])
                for count in range(5):
                    candidate = config(key, completed=count)
                    self.assertEqual(candidate['files'][-1],expected)
                    if count:
                        self.assertNotEqual(previous,candidate['files'][0]['text'])
                    previous=candidate['files'][0]['text']
                self.assertEqual(expected['text'].count('STUDENT_CHECKS PASS'),4)
                if key in ('tiles','audio'):
                    self.assertIn('arcade_game',payload['sources']['arcade_logic.v'])

    def test_handoff_reopens_exact_geometry_and_rejects_changed_stream(self):
        settings = dict(locked=1,fresh=1,stable=1)
        first,second = (bundle(settings,run_label=value) for value in ('one','two'))
        self.assertEqual(first,second)
        checked=inspect(first)
        self.assertEqual(checked['members'],5)
        self.assertEqual(checked['vertices'],5)
        with self.assertRaises(ValueError):
            inspect(with_altered_stream(first))
        with self.assertRaises(ValueError):
            inspect(bundle({**settings,'fresh':0}))

    def test_constraint_source_keeps_the_exception_and_io_scope(self):
        sdc = clocks_sdc(dict(divide=4,exception=2,output_delay=1))
        self.assertIn('-divide_by 4',sdc)
        self.assertIn('-to [get_pins u_sync0/D]',sdc)
        self.assertNotIn('set_false_path -to [get_clocks slow]',sdc)
        self.assertIn('set_output_delay -min',sdc)
        self.assertIn('set_output_delay -max',sdc)

    def test_native_benches_grade_cumulative_repairs(self):
        tools=engines()
        if not all(tools[name] for name in ('iverilog','vvp')):
            self.skipTest('Native Icarus and vvp are required.')
        by_id={lesson['id']:lesson for lesson in lessons()}
        with tempfile.TemporaryDirectory() as work:
            for key in RTL:
                stages=ROUTES[route_id(key)].milestones
                for count in range(5):
                    with self.subTest(key=key,repairs=count):
                        design=project(key,completed=count)
                        row=execute(design,Path(work)/(key+str(count)),tools)
                        for stage in stages[:count]:
                            lesson=by_id[stage.lesson]
                            evaluate(lesson['steps'][0],lesson,design,[row])
                        if count<4:
                            lesson=by_id[stages[count].lesson]
                            with self.assertRaisesRegex(ValueError,'reference testbench'):
                                evaluate(lesson['steps'][0],lesson,design,[row])
