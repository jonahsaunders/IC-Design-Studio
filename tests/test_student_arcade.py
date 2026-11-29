"""Arcade course integration, preview inputs and short per-game regressions."""
from pathlib import Path
import tempfile
import unittest

from icstudio.digital_vga import preview_inputs
from icstudio.student_arcade import GAMES, checkpoints, config, lessons, project, route_id
from icstudio.student_hub import curriculum, evaluate
from icstudio.student_learning import lesson_practice, review_course, study_guide
from icstudio.student_paths import ROUTES
from tests.test_student_hub import engines, execute


class StudentArcadeTests(unittest.TestCase):
    def test_games_are_linked_and_have_independent_workspaces(self):
        data = curriculum()
        material, review = study_guide(data), review_course()
        new = {lesson['id']: lesson for lesson in lessons()}
        self.assertEqual(len(new), 32)
        self.assertEqual(len({lesson['workspace'] for lesson in new.values()}), 8)
        for game in GAMES:
            path = ROUTES[route_id(game)]
            previous = 'vga-beacon-finish'
            self.assertEqual(len(path.milestones), 4)
            for milestone in path.milestones:
                lesson = new[milestone.lesson]
                self.assertIn(previous, lesson['requires'])
                self.assertEqual(lesson['arcade_game'], game)
                self.assertIn(milestone.lesson, material['lessons'])
                self.assertIn(milestone.lesson, review)
                self.assertIn('measure', lesson_practice(lesson)['code'])
                previous = milestone.lesson

    def test_completed_games_preview_without_the_bench(self):
        for game in GAMES:
            with self.subTest(game=game):
                ready = config(game, completed=4)
                expected_bench = ready['files'][-1]
                shown = preview_inputs(ready)
                self.assertEqual(shown['topModule'], 'arcade_video')
                self.assertEqual(set(shown['sources']), {'arcade_video.v', game+'.v'})
                for stage in range(5):
                    prepared = config(game, completed=stage)
                    self.assertEqual(prepared['files'][-1], expected_bench)
                    if stage:
                        self.assertNotEqual(previous, prepared['files'][1])
                    previous = prepared['files'][1]
                self.assertEqual(expected_bench['text'].count('STUDENT_CHECKS PASS'), 4)

    def test_native_bench_grades_each_cumulative_stage(self):
        tools = engines()
        if not all(tools[name] for name in ('iverilog', 'vvp')):
            self.skipTest('Native Icarus and vvp are required.')
        by_stage = {(lesson['arcade_game'], lesson['steps'][0]['rule']['checkpoint']): lesson
                    for lesson in lessons()}
        with tempfile.TemporaryDirectory() as root:
            for game in GAMES:
                keys = checkpoints(game)
                for count in range(5):
                    with self.subTest(game=game, repairs=count):
                        design = project(game, completed=count)
                        row = execute(design, Path(root)/(game+str(count)), tools)
                        for key in keys[:count]:
                            unit = by_stage[game, key]
                            try:
                                evaluate(unit['steps'][0], unit, design, [row])
                            except ValueError as exc:
                                tail=(row['path']/'engine.log').read_text(encoding='utf-8',errors='replace').splitlines()[-15:]
                                self.fail(f'{exc}\n'+ '\n'.join(tail))
                        if count < 4:
                            unit = by_stage[game, keys[count]]
                            with self.assertRaisesRegex(ValueError, 'reference testbench'):
                                evaluate(unit['steps'][0], unit, design, [row])
