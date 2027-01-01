"""Both sides of an IHP transistor comparison must use one device class."""
from pathlib import Path
import unittest
from icstudio.ihp_mos_lvs import MODELS,reference_geometry,subcircuits
from icstudio.layout_verification import reference
from scripts.qualify_ihp_isolation_context import selected
from scripts.qualify_standard_mos import load_technology

ROOT=Path(__file__).resolve().parents[1]
IHP={'package_lock':{'id':'ihp-sg13g2'}}


def instances(text):
    return [line.split() for line in text.splitlines() if line and not line.startswith(('*','.'))]


class IhpMosReferenceTests(unittest.TestCase):
    def test_pinned_symbols_declare_both_forms(self):
        root=Path(load_technology('ihp-sg13g2')[0]['package_root'])/'libs.tech/xschem/sg13g2_pr'
        for model in sorted(MODELS):
            with self.subTest(model=model):
                text=(root/(model+'.sym')).read_text(encoding='utf-8')
                self.assertIn('lvs_format="M@name @pinlist @model',text)
                self.assertIn('spiceprefix=X',text)

    def test_reference_and_extraction_reach_the_same_class(self):
        for model in sorted(MODELS):
            with self.subTest(model=model):
                schematic=f'.subckt top D G S B\nM1 D G S B {model} w=0.3u l=0.45u ng=1 m=1\n.ends top\n'
                layout=f'.SUBCKT top D G S B\nM$1 D G S B {model} L=0.45u W=0.3u AS=.1p AD=.1p PS=1u PD=1u rfmode=0\n.ENDS top\n'
                left,changes=reference_geometry(schematic,IHP);right,_=subcircuits(layout)
                a,=instances(left);b,=instances(right)
                self.assertEqual((a[0][0].upper(),b[0][0].upper()),('X','X'))
                self.assertEqual(a[1:],['D','G','S','B',model,'w=0.3u','l=0.45u','ng=1','m=1'])
                self.assertEqual(b[1:6],a[1:6])
                self.assertEqual([c['instance'] for c in changes],['M1'])

    def test_generated_and_unrelated_netlists_are_unchanged(self):
        generated='.subckt top D G S B\nXM1 D G S B sg13_lv_nmos w=1u l=.13u ng=1 m=1 mm_ok=1\n.ends top\n'
        self.assertEqual(reference_geometry(generated,IHP),(generated,[]))
        other='.subckt top D G S B\nM1 D G S B sg13_lv_nmos_custom w=1u l=.13u\n.ends top\n'
        self.assertEqual(reference_geometry(other,IHP),(other,[]))
        primitive='.subckt top D G S B\nM1 D G S B sg13_lv_nmos w=1u l=.13u\n.ends top\n'
        self.assertEqual(reference_geometry(primitive,{'package_lock':{'id':'sky130A'}}),(primitive,[]))

    def test_names_stay_scoped_and_continuations_keep_every_value(self):
        text=('.subckt a D G S B\nM1 D G S B sg13_hv_pmos w=1u\n+ l=.4u ng=2 m=3\nX1 D G S B sg13_hv_pmos w=1u l=.4u\n.ends a\n'
              '.subckt b D G S B\nm1 D G S B SG13_HV_PMOS w=1u l=.4u\n.ends b\n')
        out,changes=reference_geometry(text,IHP);rows=instances(out)
        self.assertEqual([r[0] for r in rows],['XICSTUDIO_MOS_M1','X1','XICSTUDIO_MOS_m1'])
        self.assertEqual(rows[0][6:],['w=1u','l=.4u','ng=2','m=3']);self.assertEqual(len(changes),2)
        with self.assertRaisesRegex(ValueError,'Duplicate instance'):
            reference_geometry(text.replace('X1 D','M1 D'),IHP)

    def test_rf_reference_is_refused(self):
        for value in ('1','x'):
            with self.subTest(value=value),self.assertRaisesRegex(ValueError,'RF MOS'):
                reference_geometry(f'.subckt t D G S B\nM1 D G S B sg13_lv_nmos w=1u l=.13u rfmode={value}\n.ends t\n',IHP)

    def test_preflight_converts_the_qualified_isolation_reference(self):
        # The hosted IHP check compares this same circuit with real engines.
        out,_=reference_geometry(selected()['text'],IHP)
        self.assertIn('\nXICSTUDIO_MOS_M1 D G S IS sg13_lv_nmos w=0.15u l=0.13u ng=1 m=1\n',out)
        self.assertEqual(reference(out,'inmos')['ports'],['D','G','S','NW','B'])
        source=(ROOT/'icstudio/layout_verification.py').read_text(encoding='utf-8')
        extractor=source.index("if lvs_extractor=='ihp-klayout':\n            from .ihp_tap_lvs")
        self.assertLess(extractor,source.index('mos_reference(comparison'))
        self.assertLess(source.index('mos_reference(comparison'),source.index("atomic_write(out/'schematic-lvs.spice',comparison)"))


if __name__=='__main__':unittest.main()
