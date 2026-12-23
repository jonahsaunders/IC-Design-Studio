"""A shared contact graph must answer exactly like a new one after every edit."""
import unittest
from unittest.mock import patch

from icstudio import layout_graph
from icstudio.layout import rect
from icstudio.layout_graph import ContactSession
from icstudio.layout_repair import preview_open
from icstudio.layout_topology import partition, require_preserved
from icstudio.live_geometry import full
from icstudio.model import clone, uid
from icstudio.physical import connectivity
from tests.repair_cases import cases, cell_of
from tests.test_two_stage_opamp import technology


class SharedContacts(unittest.TestCase):
    def setUp(self):
        self.data = cases(technology())
        self.cid, self.layer = self.data['cid'], self.data['layer']
        self.clean = self.data['clean']['project']

    def variant(self, change):
        project = clone(self.clean)
        change(cell_of(project, self.cid))
        return project

    def same(self, session, project, cid=None):
        cid = cid or self.cid
        self.assertEqual(full(project, cid, session), full(project, cid))
        self.assertEqual(partition(project, cid, session), partition(project, cid))

    def test_every_edit_and_its_reversal(self):
        short = [s for s in cell_of(self.clean, self.cid)['shapes'] if s['layer'] == self.layer]
        box = [min(p[0] for s in short for p in s['points']), min(p[1] for s in short for p in s['points']),
               max(p[0] for s in short for p in s['points']), max(p[1] for s in short for p in s['points'])]
        variants = [
            self.data['cut']['project'], self.data['open']['project'], self.data['spacing']['project'],
            # One plate shorts every net on this layer. Its removal must split them again.
            self.variant(lambda c: c['shapes'].append(rect(self.layer, box[0], box[1], box[2] - box[0], box[3] - box[1]))),
            self.variant(lambda c: c['shapes'].clear()),
            self.variant(lambda c: c['shapes'].reverse()),
            self.variant(lambda c: [s.update(points=[[x + 5000, y] for x, y in s['points']]) for s in c['shapes'][::3]]),
        ]
        session = ContactSession()
        for project in [v for variant in variants for v in (self.clean, variant)] + variants:
            self.same(session, project)

    def test_other_limits_contacts_and_hierarchy(self):
        session = ContactSession()
        self.same(session, self.clean)
        tight = clone(self.clean)
        for layer in tight['pdk']['layers']:
            layer.update(width=400, space=400)
        self.same(session, tight)
        apart = clone(self.clean)
        apart['pdk']['connectivity']['vias'].pop()
        self.same(session, apart)
        self.same(session, self.clean)
        parent = clone(self.clean)
        parent['cells'].append({'id': 'parent', 'name': 'parent', 'ports': [], 'devices': [], 'shapes': [], 'layout_instances': [
            {'id': uid(), 'name': f'U{i}', 'cell': self.cid, 'x': x, 'y': 0, 'rotation': 0, 'mirror': False} for i, x in enumerate((0, 1200))]})
        self.same(session, parent, 'parent')
        self.same(session, self.clean)

    def test_a_refused_edit_leaves_the_session_usable(self):
        session = ContactSession()
        # A plate over the whole cell joins separate conductors.
        joined = self.variant(lambda c: c['shapes'].append(rect(self.layer, -20000, -20000, 60000, 60000)))
        for contacts in (session, None):
            with self.assertRaisesRegex(ValueError, 'join or separate'):
                require_preserved(self.clean, joined, self.cid, contacts)
        self.same(session, self.clean)
        with patch('icstudio.layout_limits.CONTACT_SHAPES', 1), self.assertRaisesRegex(ValueError, 'at most'):
            session.at(joined, self.cid)
        self.same(session, joined)

    def test_a_preview_builds_one_graph_and_then_only_updates_it(self):
        project = self.data['cut']['project']
        issue = next(i for i in connectivity(project, self.cid)['issues'] if i['code'] == 'LVS.OPEN')
        graphs, tested = set(), []
        sync = layout_graph.GeometryGraph.sync

        def record(graph, *args, **options):
            result = sync(graph, *args, **options)
            graphs.add(id(graph))
            tested.append(graph.stats['polygons_built'])
            return result
        with patch.object(layout_graph.GeometryGraph, 'sync', record):
            repair = preview_open(project, self.cid, issue)
        self.assertEqual(repair['after_groups'], 1)
        self.assertEqual(len(graphs), 1)
        self.assertEqual(sum(tested[1:]), 1)  # Only the new route.


if __name__ == '__main__':
    unittest.main()
