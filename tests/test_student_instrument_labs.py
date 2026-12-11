"""Starter, repair and stale-evidence checks for the instrument labs."""

import io
import json
import math
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest

from icstudio import student_instrument_labs as labs
from icstudio import student_instrument_physical as physical


class InstrumentModelTests(unittest.TestCase):
    def test_challenge_states_target_and_guided_mode_gives_a_workflow(self):
        from icstudio.student_learning import task_html

        for lesson in labs.lessons():
            practice = labs.practice(lesson)
            for step in lesson['steps'][:-1]:
                with self.subTest(lesson=lesson['id'], step=step['id']):
                    challenge = task_html(step, practice, guided=False)
                    guided = task_html(step, practice, guided=True)
                    self.assertIn(step['instructions'], challenge)
                    self.assertNotIn('<ol>', challenge)
                    self.assertIn('<ol>', guided)
                    self.assertIn('Choose Check this step', guided)

    def test_clock_phase_sampling_discriminates_close_and_repaired_layout(self):
        times = [t * 1e-9 for t in physical.APERTURES_NS]
        zero = dict(x=times, traces={'sense': [0.0] * len(times)})
        close = dict(x=times, traces={'sense': [0, .20, .12, .08, .002]})
        repaired = dict(x=times, traces={'sense': [0, .026, .015, .006, .001]})
        before = physical.phase_sweep(zero, close, 'close', coupling_ff=5)
        after = physical.phase_sweep(zero, repaired, 'space', coupling_ff=1.1)
        self.assertEqual(before['Extracted codes'], [6, 8, 7, 7, 6])
        self.assertEqual(after['Extracted codes'], [6] * 5)
        self.assertLess(before['Minimum upper-boundary margin (mV)'], 0)
        self.assertGreater(after['Minimum upper-boundary margin (mV)'], 0)
        with self.assertRaisesRegex(ValueError, 'separation'):
            physical.phase_sweep(zero, close, 'space', coupling_ff=5)
        with self.assertRaisesRegex(ValueError, 'close clock'):
            physical.phase_sweep(zero, zero, 'close', coupling_ff=5)
        with self.assertRaisesRegex(ValueError, 'extractor reported no'):
            physical.phase_sweep(zero, zero, 'space', coupling_ff=0)

    def test_filter_loss_and_bandwidth_from_complex_impedance(self):
        grid = [1e9 + i * 1e7 for i in range(201)]
        inductance = 2e-9
        capacitance = 1 / ((2 * math.pi * physical.TUNE_HZ)**2 * inductance)
        for resistance in (1, 3):
            with self.subTest(resistance=resistance):
                z = [complex(resistance, 2 * math.pi * f * inductance) for f in grid]
                peak, loss, width = physical.filter_response(grid, z, capacitance)
                self.assertEqual(peak, physical.TUNE_HZ)
                total_r = 2 * physical.PORT_OHM + resistance
                self.assertAlmostEqual(loss, 20 * math.log10(total_r / (2 * physical.PORT_OHM)), places=8)
                self.assertAlmostEqual(width, total_r / (2 * math.pi * inductance), delta=2e6)
                with self.assertRaisesRegex(ValueError, 'crossings'):
                    physical.filter_response(grid[90:111], z[90:111], capacitance)


class InstrumentIntegrationTests(unittest.TestCase):
    def test_lessons_are_discoverable_and_have_working_starters(self):
        from icstudio.digital_vga import preview_inputs
        from icstudio.student_hub import curriculum, tools_for_lesson
        from icstudio.student_learning import lesson_practice, review_course, study_guide
        from icstudio.student_projects import create, lesson_workspace

        data = curriculum()
        guide = study_guide(data)
        by_id = {lesson['id']: lesson for lesson in data['lessons']}
        for authored in labs.lessons():
            with self.subTest(lesson=authored['id']):
                lesson = by_id[authored['id']]
                self.assertIn(lesson['id'], guide['lessons'])
                self.assertIn(lesson['id'], review_course())
                self.assertEqual(set(lesson_practice(lesson)['tasks']),
                                 {step['id'] for step in lesson['steps'] if step['kind'] == 'check'})
                project = create(lesson['starter'])
                key = lesson['id'].removeprefix(labs.STARTER)
                if key in labs.RTL:
                    cfg = project['cells'][0]['digital']
                    self.assertIn('Icarus Verilog', tools_for_lesson(lesson))
                    if key in ('spectrum', 'button'):
                        preview = preview_inputs(cfg)
                        self.assertIn('workshop_video.v', preview['sources'])
                        self.assertFalse(any(path.endswith('_tb.sv') for path in preview['sources']))
                if key == 'spiral-filter':
                    cid, view = lesson_workspace(project, lesson, 'compare')
                    self.assertEqual((cid, view), (physical.filter_cell(project)['id'], 'schematic'))

    def test_icarus_grades_starter_faults_and_repairs(self):
        from icstudio.student_hub import evaluate
        from tests.test_student_hub import engines, execute

        tools = engines()
        if not all(tools[k] for k in ('iverilog', 'vvp')):
            self.skipTest('Native Icarus and vvp are required.')
        by_id = {lesson['id'].removeprefix(labs.STARTER): lesson for lesson in labs.lessons()}
        with tempfile.TemporaryDirectory() as folder:
            for key in labs.RTL:
                lesson = by_id[key]
                for repaired in (False, True):
                    with self.subTest(lesson=key, repaired=repaired):
                        project = labs.project(key, repaired=repaired)
                        row = execute(project, Path(folder) / f'{key}-{repaired}', tools)
                        for step in lesson['steps'][:-1]:
                            if repaired or (key, step['id']) == ('spectrum', 'single'):
                                evaluate(step, lesson, project, [row])
                            else:
                                with self.assertRaisesRegex(ValueError, 'reference testbench'):
                                    evaluate(step, lesson, project, [row])

            # Plausible near-misses must fail their own checks.
            for key, checkpoint, original, fault in (
                ('spectrum', 'two-tone', 'strength <= 0;', 'strength <= strength;'),
                ('button', 'hysteresis', 'RISE = 160', 'RISE = 161'),
                ('button', 'one-move', 'LAST_SAMPLE = 3;', 'LAST_SAMPLE = 2;'),
                ('delta-sigma', 'decimation', 'valid <= 0;\n      if (tick) begin',
                 'valid <= 0;\n      if (1\'b1) begin'),
            ):
                with self.subTest(lesson=key, near_miss=checkpoint):
                    lesson = by_id[key]
                    step = next(s for s in lesson['steps'] if s['id'] == checkpoint)
                    project = labs.project(key, repaired=True)
                    rtl = project['cells'][0]['digital']['files'][0]
                    self.assertEqual(rtl['text'].count(original), 1)
                    rtl['text'] = rtl['text'].replace(original, fault, 1)
                    row = execute(project, Path(folder) / f'{key}-{checkpoint}-near-miss', tools)
                    with self.assertRaisesRegex(ValueError, 'reference testbench'):
                        evaluate(step, lesson, project, [row])

    def test_native_clock_route_changes_sampled_codes_and_invalidates_old_run(self):
        from icstudio.model import atomic_write
        from icstudio.student_hub import evaluate
        from icstudio.student_layout_labs import focus, prepare, set_clock_spacing
        from icstudio.student_projects import create
        from icstudio.worker import main

        lesson = next(l for l in labs.lessons() if l.get('layout_lab') == 'clock-in-adc')
        close, space = lesson['steps'][:2]
        project = create(lesson['starter'])
        captured = []
        with tempfile.TemporaryDirectory() as folder:
            for spacing, step in ((1400, close), (5000, space), (7000, space)):
                if step == space:
                    cid = focus(project, lesson['layout_lab'], step['id'])
                    set_clock_spacing(project, cid, spacing)
                    with self.assertRaisesRegex(ValueError, 'latest edits'):
                        evaluate(step, lesson, project, captured)
                directory = Path(folder) / f'{step["id"]}-{spacing}'
                job = prepare(project, lesson, step['id'], {})
                inp, out = directory / 'input.json', directory / 'result.json'
                atomic_write(inp, json.dumps(job))
                log = io.StringIO()
                with redirect_stdout(log):
                    self.assertEqual(main(inp, out), 0, log.getvalue())
                from icstudio import job_store
                job_store.state(directory, 'complete')
                row = dict(job=job, state='Complete', path=directory, result=json.loads(out.read_text(encoding='utf-8')))
                captured.append(row)
                if spacing == 7000:
                    with self.assertRaisesRegex(ValueError, 'extractor reported no'):
                        evaluate(step, lesson, project, captured)
                else:
                    values = evaluate(step, lesson, project, captured)['layout_study']
                    self.assertEqual(values['Extracted codes'] == [6] * 5, step == space)
                    self.assertGreater(values['Clock-to-sense coupling (fF)'], 0)

    def test_spiral_filter_uses_current_verified_sweeps_and_tuning_capacitor(self):
        from icstudio import inductor_em, openems_backend, openems_waves
        from icstudio.student_layout_signoff import tune_spiral
        from icstudio.student_projects import create

        project = create('layout-study-spiral-filter')
        reference, candidate = (physical.spiral_focus(project, step) for step in ('reference', 'candidate'))
        tune_spiral(project, candidate, 'width', 12000)
        grid = [1e9 + i * 1e7 for i in range(201)]

        with self.assertRaisesRegex(ValueError, 'Verified result'):
            physical.spiral_check(project, 'reference')
        for cid, resistance, inductance in ((reference, 3, 2e-9), (candidate, 1, 2.1e-9)):
            coil = next(c for c in project['cells'] if c['id'] == cid)
            did = coil['parametric_devices'][0]['device_id']
            manifest = inductor_em.manifest(project, cid, did)
            self.assertEqual(len(openems_backend.model(manifest, {})['ports']), 2)
            run = dict(backend='openEMS', wave_basis=openems_waves.BASIS, run_hash=f'{resistance:064x}', driver_sha256='b'*64,
                       settings=openems_backend.settings({'margin_um': 120.} if cid == candidate else {}),
                       convergence=dict(mesh_checked=True, passivity=dict(
                           check=openems_waves.PASSIVITY_CHECK, reference_ohm=50., sample_count=len(grid),
                           maximum_scattering_gain=.9, frequency_hz=grid[0],
                           roundoff_allowance=openems_waves.PASSIVITY_ALLOWANCE, passed=True)))
            inductor_em.install_results(project, cid, did, dict(
                schema=1, scope=manifest['scope'], fingerprint=manifest['fingerprint'],
                port_definition=manifest['port_definition'], source='Synthetic impedance for a unit test',
                frequency_hz=grid, z_real_ohm=[resistance] * len(grid),
                z_imag_ohm=[2 * math.pi * f * inductance for f in grid], solver_run=run))

        with self.assertRaisesRegex(ValueError, 'boundary'):
            physical.spiral_check(project, 'candidate')
        from icstudio.model import clone
        candidate_cell = next(c for c in project['cells'] if c['id'] == candidate)
        spiral = candidate_cell['parametric_devices'][0]
        candidate_data = clone(spiral['em_characterization']['evidence'])
        candidate_data['solver_run']['settings']['margin_um'] = 100.
        inductor_em.install_results(project, candidate, spiral['device_id'], candidate_data)
        self.assertAlmostEqual(physical.spiral_check(project, 'candidate')['Candidate X at 2 GHz (Ω)'],
                               2 * math.pi * 2e9 * 2.1e-9, places=2)

        with self.assertRaisesRegex(ValueError, 'crossings'):
            physical.spiral_check(project, 'compare')
        next(d for d in physical.filter_cell(project)['devices'] if d['name'] == 'CTUNE')['value'] = '3.1p'
        metrics = physical.spiral_check(project, 'compare')
        self.assertLess(metrics['Candidate insertion loss (dB)'], metrics['Reference insertion loss (dB)'])
        self.assertLess(metrics['Candidate 3 dB bandwidth (MHz)'], metrics['Reference 3 dB bandwidth (MHz)'])
        tune_spiral(project, candidate, 'width', 13000)
        with self.assertRaisesRegex(ValueError, 'Verified result'):
            physical.spiral_check(project, 'compare')


if __name__ == '__main__':
    unittest.main()
