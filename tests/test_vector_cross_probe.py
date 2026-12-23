"""Scalar net probes retain compact capture identity through vector hierarchy."""
import unittest
from icstudio.model import example, device, uid, validate
from icstudio.cross_probe import net_occurrences, net_names, resolve_net, search_nets
from icstudio.model import clone, flatten


class VectorCrossProbeTests(unittest.TestCase):
    def test_array_member_and_ordered_slice_reach_the_correct_child_terminal(self):
        p=example('empty');root=p['cells'][0]
        r=device('R','RLOAD',nets={'p':'a[1:0]','n':'0'});r['array']={'start':1,'end':0}
        child={'id':uid(),'name':'child','ports':['a[1:0]'],'devices':[r],'shapes':[]}
        p['cells'].append(child)
        x=device('X','XBANK',cell=child['id'],nets={'a[1:0]':'input[3:0]'})
        x['array']={'start':1,'end':0};root['devices']=[x];validate(p)
        self.assertEqual(net_names(p,root['id']),['input[0]','input[1]','input[2]','input[3]'])
        rows=net_occurrences(p,root['id'],'input[2]')
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['objects'],[x['id']])
        self.assertEqual(rows[0]['array_members'],{x['id']:[1]})
        selected=rows[1]
        self.assertEqual(selected['net'],'a[0]')
        self.assertEqual(selected['path'],[x['id']])
        self.assertEqual(selected['array_path'],[{'device_id':x['id'],'index':1}])
        self.assertEqual(selected['objects'],[r['id']])
        self.assertEqual(selected['array_members'],{r['id']:[0]})
        self.assertIn('XBANK__1',selected['name'])

    def test_global_bus_bit_is_global_in_each_repeated_child(self):
        p=example('empty');root=p['cells'][0]
        r=device('R','RLOAD',nets={'p':'a','n':'supply[1]'})
        child={'id':uid(),'name':'child','ports':['a'],'devices':[r],'shapes':[]}
        p['cells'].append(child)
        x=device('X','XBANK',cell=child['id'],nets={'a':'input[1:0]'})
        x['array']={'start':1,'end':0};root['devices']=[x]
        p['global_nets']=['supply[1:0]'];validate(p)
        self.assertIn('supply[1]',net_names(p,root['id']))
        rows=net_occurrences(p,root['id'],'supply[1]')
        self.assertEqual([row['net'] for row in rows],['supply[1]','supply[1]'])
        self.assertEqual({row['array_path'][0]['index'] for row in rows},{0,1})
        self.assertTrue(all(row['objects']==[r['id']] for row in rows))


class RepeatedNetTests(unittest.TestCase):
    def setUp(self):
        """Two plain copies and one array of a cell with a local net called sense."""
        p=self.p=example('empty');root=p['cells'][0];self.root=root['id']
        top_r=device('R','RTOP',nets={'p':'sense2','n':'0'})
        r1=device('R','R1',nets={'p':'in','n':'sense'});r2=device('R','R2',nets={'p':'sense','n':'VDD!'})
        bus=device('R','RBUS',nets={'p':'d[1]','n':'d[0]'})
        child={'id':uid(),'name':'child','ports':['in'],'devices':[r1,r2,bus],'shapes':[]}
        inner=device('X','XI',cell=child['id'],nets={'in':'mid'})
        parent={'id':uid(),'name':'parent','ports':['a'],'devices':[inner,device('R','RP',nets={'p':'a','n':'mid'})],'shapes':[]}
        p['cells']+=[child,parent];self.child=child
        self.x1=device('X','X1',cell=child['id'],nets={'in':'left'});self.x2=device('X','X2',cell=child['id'],nets={'in':'right'})
        self.bank=device('X','XB',cell=child['id'],nets={'in':'b[1:0]'});self.bank['array']={'start':1,'end':0}
        self.deep=device('X','XP',cell=parent['id'],nets={'a':'left'});self.inner=inner
        root['devices']=[self.x1,self.x2,self.bank,self.deep,top_r];p['global_nets']=['VDD!'];validate(p)

    def test_each_copy_resolves_only_itself(self):
        for x,signal in ((self.x1,'X1/sense'),(self.x2,'X2/sense')):
            found=resolve_net(self.p,self.root,'sense',[x['id']])
            self.assertEqual((found['state'],len(found['matches'])),('exact',1))
            row=found['matches'][0]
            self.assertEqual((row['path'],row['cell'],row['signal']),([x['id']],self.child['id'],signal))
            self.assertEqual(row['objects'],[d['id'] for d in self.child['devices'][:2]])
        nested=resolve_net(self.p,self.root,'sense',[self.deep['id'],self.inner['id']])
        self.assertEqual(nested['matches'][0]['signal'],'XP/XI/sense')

    def test_signals_match_the_flattened_netlist(self):
        names={n for d in flatten(self.p,self.root) for n in d['nets'].values()}
        for path in ([],[self.x1['id']],[self.deep['id']],[self.deep['id'],self.inner['id']]):
            for net in ('left','sense','in','mid','a','VDD!','d[1]'):
                for row in resolve_net(self.p,self.root,net,path)['matches']:self.assertIn(row['signal'],names)
        self.assertEqual(resolve_net(self.p,self.root,'in',[self.x1['id']])['matches'][0]['signal'],'left')

    def test_several_copies_and_array_members_are_ambiguous(self):
        found=resolve_net(self.p,self.root,'sense')
        self.assertEqual((found['state'],len(found['matches'])),('ambiguous',5))
        bank=resolve_net(self.p,self.root,'sense',[self.bank['id']])
        self.assertEqual((bank['state'],[r['array_path'][0]['index'] for r in bank['matches']]),('ambiguous',[1,0]))
        one=resolve_net(self.p,self.root,'sense',[self.bank['id']],[0])
        self.assertEqual((one['state'],one['matches'][0]['signal']),('exact','XB__0/sense'))

    def test_missing_net_never_selects_a_sibling(self):
        found=resolve_net(self.p,self.root,'mid',[self.x1['id']])
        self.assertEqual((found['state'],found['matches']),('missing',[]))
        self.assertEqual(resolve_net(self.p,self.root,'sense',[])['state'],'missing')

    def test_outdated_paths_and_bad_indices_are_rejected(self):
        for path,index in ((['gone'],None),([self.child['devices'][0]['id']],None),([self.x1['id'],self.x2['id']],None),
                           ([self.bank['id']],[2]),([self.bank['id']],['0']),([self.x1['id']],[0]),([self.x1['id']],[]),(None,[0])):
            with self.subTest(path=path,index=index),self.assertRaises(ValueError):resolve_net(self.p,self.root,'sense',path,index)
        changed=clone(self.p);changed['cells'][0]['devices'].pop(0)
        with self.assertRaisesRegex(ValueError,'no longer exists'):resolve_net(changed,self.root,'sense',[self.x1['id']])
        renamed=clone(self.p)
        for d in renamed['cells'][1]['devices']:d['nets']={k:'other' if v=='sense' else v for k,v in d['nets'].items()}
        self.assertEqual(resolve_net(renamed,self.root,'sense',[self.x1['id']])['state'],'missing')

    def test_typed_search_keeps_root_results_and_reaches_inside_blocks(self):
        self.assertEqual(search_nets(self.p,self.root,'left'),net_occurrences(self.p,self.root,'left'))
        self.assertEqual(search_nets(self.p,self.root,'VDD!'),net_occurrences(self.p,self.root,'VDD!'))
        self.assertEqual([r['label'] for r in search_nets(self.p,self.root,'X2/sense')],['X2/sense'])
        self.assertEqual(len(search_nets(self.p,self.root,'sense')),5)
        self.assertEqual(search_nets(self.p,self.root,'X3/sense'),[])
        self.assertEqual(search_nets(self.p,self.root,'d[1]')[0]['net'],'d[1]')


if __name__=='__main__':unittest.main()
