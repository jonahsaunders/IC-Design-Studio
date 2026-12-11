"""Small constructed archive for the portable amplifier reader. No process claims."""
import itertools
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from icstudio import amplifier_review as review
from icstudio import model
from icstudio.analog_debug import comparison_rows


class AmplifierReviewTests(unittest.TestCase):
    def test_full_matrix_rejects_repeated_and_missing_cases(self):
        rows = [dict(index=i, testbench=bench, condition=dict(corner=c, temperature=t, voltage=v))
                for i, (bench, (c,t,v)) in enumerate(itertools.product(review.BENCHES, review.CONDITIONS), 1)]
        self.assertEqual(len(rows), 108)
        review.matrix(rows)
        for invalid in (rows[:-1], [*rows[:-1], rows[0]]):
            with self.assertRaises(ValueError):
                review.matrix(invalid)

    def test_portable_report_binds_phases_geometry_and_waveforms(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        def write(path, value):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(value), encoding='utf-8')
            return model.file_digest(path)
        benches = [dict(id=n, name=n, analysis=dict(corner='nominal', temperature=27), bench_cell='fixture')
                   for n in sorted(review.BENCHES)]
        lock = dict(id='sky130A', revision='synthetic')
        report = dict(status='passed', process_lock=lock, extraction='rc', phases=[],
                      requirements_sha256=model.digest(benches), scope='synthetic',
                      implementation_integrity=dict(status='passed', changed=[]),
                      eco=dict(device_ids_preserved=True, requirements_preserved=True))
        summary = dict(status='passed', phases=[])
        for phase in review.PHASES:
            base = root / phase
            design = dict(name=phase, testbenches=benches, pdk=dict(package_lock=lock),
                          cells=[dict(id='fixture', devices=[dict(name='VDD', value='1.8')])])
            write(base/'design.icproj', design)
            files = {p:write(base/'physical'/p, phase)
                     for p in ('layout.gds', 'schematic.spice', 'parasitics/extracted.spice')}
            stages = [dict(name=k, status='passed') for k in review.STAGES]
            physical = dict(status='passed', stages=stages, design_hash=model.design_digest(design),
                            physical_extraction=dict(mode='rc'), provenance=dict(files=files))
            checksum = write(base/'physical'/'report.json', physical)
            summary['phases'].append(dict(name=phase, physical=dict(sha256=checksum)))
            cases = []
            for i, bench in enumerate(benches, 1):
                waves, stages = {}, []
                for name, value, stage in [('schematic', 2, 'schematic_simulation'),
                                           ('post-layout', 3, 'post_layout_simulation')]:
                    path = base/'cases'/f'{i:04d}'/name/'result.json'
                    metrics = [dict(name='sample', value=value, status='passed')]
                    wave = dict(testbench_id=bench['id'], settings=bench['analysis'],
                                design_hash=model.design_digest(design),
                                measurements=dict(status='passed', measurements=metrics))
                    waves[name] = dict(path=path.relative_to(root).as_posix(), sha256=write(path, wave))
                    stages.append(dict(name=stage, evidence=dict(measurements=metrics)))
                cases.append(dict(index=i, testbench=bench['name'], condition=dict(corner='nominal',
                                  temperature=27, voltage=1.8), status='passed', waveforms=waves,
                                  requirements=comparison_rows(dict(stages=stages))))
            report['phases'].append(dict(name=phase, status='passed', cases=cases, design_hash=model.digest(design)))
        summary['full_report_sha256'] = write(root/'report.json', report)
        write(root/'summary.json', summary)
        with patch.object(review, 'CONDITIONS', {('nominal', 27, 1.8)}):
            result = review.review(root, model.digest(design))
            self.assertEqual(result['active_phase'], 'after-eco')
            self.assertEqual(result['phases'][0]['largest_changes'][0]['delta'], 1)
            write(path, {})
            with self.assertRaisesRegex(ValueError, 'Modified artifact'):
                review.review(root)
            write(root/'initial'/'physical'/'layout.gds', 'wrong layout')
            with self.assertRaisesRegex(ValueError, 'Physical file changed'):
                review.review(root)
