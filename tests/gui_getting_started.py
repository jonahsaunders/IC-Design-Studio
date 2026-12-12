"""Exercise the release's new-user flow through Qt and real short worker runs."""
import argparse
import json
import os
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--evidence', type=Path, default=ROOT / 'build/getting-started-evidence')
    parser.add_argument('--pdk-packages', type=Path)
    parser.add_argument('--full', action='store_true', help='Also run long characterization examples')
    parser.add_argument('--first-wave-only', action='store_true', help='Run the offline gallery and worker smoke test')
    args = parser.parse_args(); out = args.evidence.resolve(); out.mkdir(parents=True, exist_ok=True)
    os.environ['XDG_DATA_HOME'] = str(out / 'profile/data')
    os.environ['XDG_CONFIG_HOME'] = str(out / 'profile/config')
    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QTest
    from PySide6.QtCore import QSettings,QStandardPaths
    from icstudio.gui import Studio
    from icstudio.model import digest, file_digest
    from icstudio.getting_started import examples
    from icstudio.spice_program import find_ngspice
    from icstudio import __version__
    errors = []
    def exception(t, v, tb):
        errors.append(str(v)); sys.__excepthook__(t, v, tb)
    sys.excepthook = exception
    app = QApplication([]); app.setStyle('Fusion')
    QSettings.setDefaultFormat(QSettings.IniFormat)
    QSettings.setPath(QSettings.IniFormat,QSettings.UserScope,str(out/'profile/settings'))
    QStandardPaths.writableLocation=staticmethod(lambda kind:str(out/'profile/data'/str(kind.value)))
    w = Studio(recover=False); w.error = errors.append; w.resize(1500, 960); w.show()
    exe = find_ngspice(os.environ.get('ICSTUDIO_TEST_NGSPICE', ''))
    if not exe and not args.first_wave_only: raise RuntimeError('Set ICSTUDIO_TEST_NGSPICE to a real simulator.')
    if exe: w.settings.setValue('engine/ngspice', exe)
    w.jobs_dir = out / 'runs with spaces'
    def wait(predicate, timeout=90):
        deadline = time.monotonic() + timeout
        while predicate() and time.monotonic() < deadline:
            app.processEvents(); time.sleep(.01)
        assert not predicate(), 'Operation timed out'
        assert not errors, errors
    dlg = w.start_here(); QTest.qWait(80)
    assert dlg.example_list.count() == len(examples())
    dlg.grab().save(str(out / 'start-here.png'))
    from PySide6.QtCore import QTimer
    from icstudio.studio_tour import SCENES
    visited = []
    def check_tour():
        tour = app.activeModalWidget()
        try:
            assert tour and tour.timer.isActive()
            tour.play.click()
            assert not tour.timer.isActive()
            for index, (_, title, caption, _) in enumerate(SCENES):
                assert title in tour.heading.text() and caption == tour.caption.text()
                assert not tour.preview.pixmap().isNull()
                visited.append(index)
                tour.forward.click()
            assert tour.index == 0 and tour.timer.isActive()
        except Exception as exc:
            errors.append('Tour check failed ' + repr(exc))
        finally:
            if tour:
                tour.accept()
    QTimer.singleShot(50, check_tour)
    dlg.tour.click()
    assert not errors and visited == list(range(len(SCENES))), (errors, visited)
    dlg.search.setText('nothing matches this phrase'); assert dlg.example_list.count() == 0; assert not dlg.open_button.isEnabled()
    dlg.search.setText('01 ·'); assert dlg.example_list.count() == 1
    dlg.open_button.click(); assert not dlg.isVisible(); assert w.path is None
    w.saved_hash = digest(w.project)
    previous = w.project['id']
    dlg = w.start_here()
    started = time.monotonic()
    dlg.first_wave.click()
    assert w.project['id'] != previous and not dlg.isVisible()
    wait(lambda: w.run_manager.busy)
    first = w.run_manager.rows[-1]
    assert first['state'] == 'Complete' and max(first['result']['traces']['vout']) > 1
    elapsed = time.monotonic() - started
    (out / 'first-waveform.json').write_text(json.dumps(
        dict(seconds=elapsed, scope='Gallery button through completed built-in RC worker',
             version=__version__, samples=len(first['result']['x']))))
    if args.first_wave_only:
        assert elapsed < 120, 'First gallery waveform exceeded two minutes'
        w.saved_hash = digest(w.project)
        w.close()
        print('Gallery RC worker completed in', round(elapsed, 2), 'seconds')
        return
    outcomes = []
    for entry in examples():
        w.saved_hash = digest(w.project)
        assert w.open_gallery_example(entry)
        original = ROOT / 'examples' / entry['file']; before = file_digest(original)
        if entry.get('long_running') and not args.full:
            outcomes.append({'example': entry['id'], 'status': 'Opened; long simulation covered by verify_bundled_simulation.py --full'})
            continue
        if entry['engine'] != 'none':
            count = len(w.run_manager.rows); w.quick_run()
            assert len(w.run_manager.rows) == count + 1, (entry['id'], w.analysis_error.text())
            wait(lambda: w.run_manager.busy, timeout=3600 if entry.get('long_running') else 90)
            row = w.run_manager.rows[-1]
            assert row['state'] == 'Complete', (entry['id'], row['log'])
            result = row['result']; assert result['traces']
            if entry['id'] == 'native-divider': assert abs(result['traces']['out'][-1] - .5) < 1e-8
            outcomes.append({'example': entry['id'], 'engine': entry['engine'], 'samples': len(result['x']), 'status': row['state']})
            if entry['id'] == 'inverter':
                w.mode_combo.setCurrentIndex(2); w.schematic.fit(); w.layout.fit(); QTest.qWait(100)
                w.grab().save(str(out / 'workspace.png'))
        else: outcomes.append({'example': entry['id'], 'status': 'Opened and validated; placement exercise'})
        assert file_digest(original) == before
    setup = w.pdk_manager(); setup.start_operation('discover', [ROOT / 'examples/pdk-educational'])
    wait(lambda: setup.worker.isRunning()); QTest.qWait(30)
    assert setup.candidates.count() == 1
    setup.register_selected(); wait(lambda: setup.worker.isRunning()); QTest.qWait(30)
    assert setup.last_result['registered'] and not setup.last_result['errors']
    w.saved_hash = digest(w.project); setup.link_revision(True)
    assert w.project['pdk']['package_lock']['id'] == 'icstudio-educational'
    if args.pdk_packages:
        setup.start_operation('discover', [args.pdk_packages]); wait(lambda: setup.worker.isRunning()); QTest.qWait(30)
        setup.tabs.setCurrentIndex(0); setup.grab().save(str(out / 'pdk-setup.png'))
        setup.register_selected(); wait(lambda: setup.worker.isRunning(), 600); QTest.qWait(30)
        assert not setup.last_result['errors'], setup.last_result
        assert len(setup.last_result['registered']) == setup.candidates.count()
    else:
        setup.grab().save(str(out / 'pdk-setup.png'))
    package_results = setup.last_result
    from PySide6.QtWidgets import QPushButton
    included = next(b for b in setup.findChildren(QPushButton) if b.text() == 'Use included PDKs')
    included.click(); wait(lambda: setup.worker.isRunning(), 120); QTest.qWait(30)
    assert not setup.last_result['errors'], setup.last_result
    assert {w.pdk_registry.manifest(k)['family'] for k in setup.last_result['registered']} == {'sky130','gf180mcu','ihp-sg13g2'}
    package_results['included_packages'] = list(setup.last_result['registered'])
    bad = out / 'damaged-package'; bad.mkdir(exist_ok=True); (bad / 'package.json').write_text('{')
    setup.start_operation('register', [{'name': 'Damaged package', 'kind': 'package', 'path': str(bad)},
                                      {'name': 'Teaching package', 'kind': 'package', 'path': str(ROOT / 'examples/pdk-educational')}])
    wait(lambda: setup.worker.isRunning()); QTest.qWait(30)
    assert len(setup.last_result['errors']) == 1 and len(setup.last_result['registered']) == 1
    setup.close(); w.saved_hash = digest(w.project); w.close()
    report = {'version': __version__, 'status': 'passed', 'platform': sys.platform, 'examples': outcomes,
              'checks': ['Search and empty gallery state', 'Independent example copies', 'Short real worker runs including SKY130 and GF180', 'One-click offline installation of all four PDK packages',
                         'Expected divider voltage', 'Background PDK discovery and registration', 'New project linked to checksummed PDK'],
              'pdk_results': package_results, 'partial_failure_recovery': 'Valid package registered after a damaged package', 'errors': errors}
    (out / 'getting-started.json').write_text(json.dumps(report, indent=2)); print(json.dumps(report, indent=2))


if __name__ == '__main__': main()
