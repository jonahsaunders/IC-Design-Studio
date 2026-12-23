"""Fast project copies and undo steps must stay exact."""
import copy
import random
import threading
import unittest

from icstudio.history_delta import apply, difference, identical
from icstudio.layout import rect
from icstudio.model import History, clone, digest, example


def exact(value):
    """A comparison key that separates 1, 1.0 and True."""
    if isinstance(value, dict):
        return tuple(sorted((k, exact(v)) for k, v in value.items()))
    if isinstance(value, list):
        return ('list', *map(exact, value))
    return type(value).__name__, repr(value)


class CloneTests(unittest.TestCase):
    def test_copy_is_independent_and_keeps_shared_references(self):
        shape = rect('metal1', 0, 0, 100, 100)
        source = dict(a=shape, b=shape, c=(1, [2]))
        result = clone(source)
        self.assertEqual(result, source)
        self.assertIs(result['a'], result['b'])
        result['a']['points'][0][0] = 5
        result['c'][1].append(3)
        self.assertEqual((shape['points'][0][0], source['c']), (0, (1, [2])))

    def test_live_objects_use_the_general_path(self):
        handler = lambda: None
        result = clone(dict(rows=[1], handler=handler))
        self.assertIs(result['handler'], handler)
        self.assertEqual(result['rows'], [1])
        with self.assertRaises(TypeError):
            clone(dict(lock=threading.Lock()))


class DifferenceTests(unittest.TestCase):
    def test_type_only_changes_are_kept(self):
        for before, after in ((1, 1.0), (1, True), (0, False), (0.0, 0)):
            self.assertFalse(identical([before], [after]))
            delta = difference(dict(v=[before]), dict(v=[after]))
            self.assertEqual(exact(apply(dict(v=[before]), delta)), exact(dict(v=[after])))
            self.assertEqual(exact(apply(dict(v=[after]), delta, False)), exact(dict(v=[before])))

    def test_random_trees_round_trip(self):
        rnd = random.Random(4)

        def tree(depth=0):
            choice = rnd.random()
            if depth > 3 or choice < .4:
                return rnd.choice([0, 1, True, False, 1.0, None, 'a', 'é'])
            if choice < .7:
                return [tree(depth+1) for _ in range(rnd.randint(0, 4))]
            return {rnd.choice('abcdef'): tree(depth+1) for _ in range(4)}

        for _ in range(3000):
            before, after = dict(r=tree()), dict(r=tree())
            if rnd.random() < .5:
                after = dict(copy.deepcopy(before), extra=tree())
            delta = difference(before, after)
            self.assertEqual(exact(apply(before, delta)), exact(after))
            self.assertEqual(exact(apply(after, delta, False)), exact(before))

    def test_unchanged_layout_is_not_visited_shape_by_shape(self):
        p = example('empty')
        p['cells'][0]['shapes'] = [rect('metal1', i*1000, 0, 500, 500) for i in range(2000)]
        history = History(p)
        before = digest(history.project['cells'])
        history.commit(lambda q: q.update(name='Renamed'))
        delta = history.undo_stack[-1][0]
        self.assertEqual(set(delta[1]), {'name', 'revision'} | ({'modified'} & set(delta[1])))
        history.undo()
        self.assertEqual((history.project['name'], digest(history.project['cells'])), (p['name'], before))


if __name__ == '__main__':
    unittest.main()
