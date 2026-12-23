"""Source handoff coverage without a PDK install or network access."""

import io
import json
import tempfile
import unittest
import zipfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from icstudio import digital, tapeout
from icstudio.digital_cli import main
from icstudio.digital_examples import uart_project
from icstudio.model import save_project


class TinyTapeoutSourceTests(unittest.TestCase):
    def setUp(self):
        self.project = uart_project()
        self.metadata = {'title': 'UART: 8-bit', 'author': 'Renée', 'top': 'tt_um_uart_regression'}

    def test_reproducible_zip_and_shuttle_inputs(self):
        package = tapeout.prepare(self.project, **self.metadata)
        self.assertEqual(package, tapeout.prepare(self.project, **self.metadata))
        with zipfile.ZipFile(io.BytesIO(package)) as archive:
            info = json.loads(archive.read('info.yaml'))
            self.assertEqual(info['yaml_version'], 6)
            self.assertEqual(info['project']['author'], 'Renée')
            self.assertEqual(info['project']['source_files'], ['tt_wrapper.v', 'uart_tx.sv'])
            self.assertEqual(info['project']['clock_hz'], 100_000_000)
            self.assertEqual(info['pinout']['uio[0]'], 'send')
            self.assertEqual(info['pinout']['uo[1]'], 'busy')
            self.assertEqual(len(info['pinout']), 24)
            source, _, sdc = self.project['digital']['files']
            self.assertEqual(archive.read('src/uart_tx.sv'), source['text'].encode())
            self.assertEqual(archive.read('studio/constraints.sdc'), sdc['text'].encode())
            wrapper = archive.read('src/tt_wrapper.v')
            self.assertIn(b'.reset(!rst_n || !ena)', wrapper)
            self.assertIn(b'.tx(uo_out[0]), .busy(uo_out[1])', wrapper)
            config = json.loads(archive.read('src/config.json'))
            self.assertTrue(config['RUN_POST_GRT_DESIGN_REPAIR'])
            self.assertTrue(config['RUN_POST_GRT_RESIZER_TIMING'])
            self.assertEqual((config['CLOCK_PERIOD'], config['CLOCK_PORT'], config['IO_DELAY_CONSTRAINT']), (10, 'clk', 10))
            workflow = archive.read('.github/workflows/gds.yaml').decode()
            self.assertIn(f'TinyTapeout/tt-gds-action@{tapeout.ACTION}', workflow)
            self.assertIn(f'TinyTapeout/tt-gds-action/precheck@{tapeout.ACTION}', workflow)
            self.assertIn(f'TinyTapeout/tt-gds-action/gl_test@{tapeout.ACTION}', workflow)
            manifest = tapeout.verify_package(io.BytesIO(package))
            self.assertEqual(manifest['project']['rtl_config_sha256'], digital.source_hash(self.project['digital']))
            self.assertTrue(all(value == 'not_run' for value in manifest['status'].values()))

    def test_sky26e_timer_matches_the_original_uart(self):
        import shutil
        import subprocess
        original = self.project['digital']['files'][0]['text']
        compact = uart_project(sky26e=True)['digital']['files'][0]['text']
        example = Path(__file__).resolve().parents[1] / 'examples/digital-uart.icproj'
        self.assertEqual(json.loads(example.read_text(encoding='utf-8'))['digital']['files'][0]['text'], compact)
        self.assertIn('integer ticks;', original)
        self.assertIn('TIMER_BITS', compact)
        with zipfile.ZipFile(io.BytesIO(tapeout.prepare(self.project, **self.metadata))) as archive:
            self.assertEqual(archive.read('src/uart_tx.sv').decode(), original)
        if not shutil.which('iverilog') or not shutil.which('vvp'):
            self.skipTest('Icarus required')
        tb = """
module compare;
  parameter DIVISOR=4;
  reg clk=0, reset=1, send=0;
  reg [7:0] data=0;
  wire tx1, tx2, busy1, busy2;
  original #(.DIVISOR(DIVISOR)) a(clk,reset,send,data,tx1,busy1);
  uart_tx #(.DIVISOR(DIVISOR)) b(clk,reset,send,data,tx2,busy2);
  always #5 clk=~clk;
  always @(negedge clk) if ({tx1,busy1} !== {tx2,busy2}) $fatal(1, "divergence");
  integer i;
  initial begin
    repeat(2) @(negedge clk); reset=0;
    for (i=0;i<256;i=i+1) begin
      data=i; send=1; @(negedge clk); send=0;
      repeat(10*DIVISOR) @(negedge clk);
      if (busy1 || busy2) $fatal(1, "not idle");
    end
    repeat(2000) begin
      data=$random; send=$random; reset=($urandom_range(0,37)==0);
      @(negedge clk);
    end
    $finish;
  end
endmodule
"""
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / 'compare.sv'
            src.write_text(original.replace('module uart_tx ', 'module original ') + compact + tb)
            for divisor in (1, 3, 4, 9):
                subprocess.run(['iverilog','-g2012','-s','compare',f'-Pcompare.DIVISOR={divisor}',
                                '-o','sim',str(src)], cwd=tmp, check=True, timeout=30)
                subprocess.run(['vvp','sim'], cwd=tmp, check=True, timeout=30)

    def test_gate_power_connections_elaborate_with_inout_ports(self):
        import shutil
        import subprocess
        compiler = shutil.which('iverilog')
        if not compiler:
            self.skipTest('Icarus required')
        with tempfile.TemporaryDirectory() as tmp:
            package = tapeout.prepare(self.project, **self.metadata)
            with zipfile.ZipFile(io.BytesIO(package)) as archive:
                tb = archive.read('test/tb.v')
                wrapper = archive.read('src/tt_wrapper.v').replace(
                    b'input wire ena,', b'inout wire VPWR, VGND, input wire ena,')
                source = archive.read('src/uart_tx.sv')
            path = Path(tmp) / 'pins.sv'
            path.write_bytes(tb + wrapper + source)
            subprocess.run([compiler, '-g2012', '-DGL_TEST', '-s', 'tb', '-tnull', str(path)],
                           cwd=tmp, check=True, timeout=30)

    def test_release_metadata_and_scope_validation(self):
        for field, bad_value, message in (
            ('author', '   ', 'author'),
            ('title', 'one\ntwo', 'title'),
            ('top', 'top;invalid', 'top module'),
            ('cell_id', 'unknown-cell', 'digital cell'),
        ):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, message):
                tapeout.prepare(self.project, **{**self.metadata, field: bad_value})
        with self.assertRaisesRegex(ValueError, 'uart_tx'):
            tapeout.prepare(digital.counter_project(), **self.metadata)
        self.project['digital']['files'][0]['path'] = 'subdir/uart.sv'
        with self.assertRaisesRegex(ValueError, 'flat Verilog'):
            tapeout.prepare(self.project, **self.metadata)
        self.project['digital']['files'][0]['path'] = 'uart_tx.sv'
        self.project['digital']['files'][2]['text'] += 'set_false_path -from [get_ports reset]\n'
        with self.assertRaisesRegex(ValueError, '10 ns clock'):
            tapeout.prepare(self.project, **self.metadata)

    def test_missing_and_changed_members_fail_verification(self):
        package = tapeout.prepare(self.project, **self.metadata)
        with zipfile.ZipFile(io.BytesIO(package)) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        for name, changed, message in (
            ('src/uart_tx.sv', b'// changed', 'checksum differs'),
            ('test/tb.v', None, 'invalid file inventory'),
            ('../payload.v', b'// outside directory', 'invalid path'),
        ):
            with self.subTest(name=name):
                altered = io.BytesIO()
                with zipfile.ZipFile(altered, 'w') as archive:
                    for original_name, original_data in files.items():
                        if original_name != name:
                            archive.writestr(original_name, original_data)
                    if changed is not None:
                        archive.writestr(name, changed)
                with self.assertRaisesRegex(ValueError, message):
                    tapeout.verify_package(altered)

    def test_cli_export_verify_and_preserve_previous_zip_on_error(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            project_path = Path(folder) / 'source project.icproj'
            zip_path = Path(folder) / 'source export.zip'
            save_project(self.project, project_path)
            arguments = ['tapeout', str(project_path), '--output', str(zip_path), '--author', 'Studio Test']
            self.assertEqual(main(arguments), 0)
            initial = zip_path.read_bytes()
            self.assertIn('stream precheck are pending', out.getvalue())
            self.assertEqual(main(['verify-tapeout', str(zip_path)]), 0)
            self.assertEqual(main(arguments + ['--top-module', 'invalid']), 1)
            self.assertIn('tt_um_', err.getvalue())
            self.assertEqual(zip_path.read_bytes(), initial)
