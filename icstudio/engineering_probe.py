"""Desktop acceptance for the coordinated workspace and blocked offline handoff."""
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QWidget

from . import engineering_dock, tapeout, tapeout_review
from .digital_examples import uart_project
from .model import digest
from .verification_center_ui import ReviewWindow


def run(studio, out):
    studio.finish_workspace_startup()
    before = digest(studio.project)
    state, mode = studio.saveState(), studio.mode_combo.currentIndex()
    results = studio.results_tabs.currentIndex()
    dock = engineering_dock.show(studio)
    try:
        dock.split()
        QTest.qWait(30)
        assert studio.mode_combo.currentIndex() == 2 and studio.results_dock.isVisible()
        assert dock.tabs.count() >= 4 and dock.status.rowCount() >= 6
        assert dock.grab().save(str(Path(out) / 'engineering-workspace.png'))
    finally:
        dock.hide()
        studio.mode_combo.setCurrentIndex(mode)
        studio.results_tabs.setCurrentIndex(results)
        assert studio.restoreState(state)
    assert digest(studio.project) == before

    overview=studio.session.open('Verification')
    try:
        assert overview and not overview.note.text()
        from .model import design_digest
        assert overview.report['design']==design_digest(studio.project)
        assert overview.grab().save(str(Path(out) / 'studio-verification.png'))
    finally:
        if overview:
            overview.hide()
    assert digest(studio.project)==before

    # An isolated project exercises the actual exporter and the offline review
    # dialog. Missing hardware evidence must never enable a handoff.
    owner = QWidget()
    owner.project = p = uart_project(sky26e=True)
    owner.cid = p['top']
    owner.guard = lambda fn: fn()
    with TemporaryDirectory(dir=out) as folder:
        root = Path(folder)
        data = tapeout.prepare(p, title=p['name'], author='IC Design Studio regression')
        package = tapeout.write_package(root/'UART source.zip', data)
        manifest, identity, top = tapeout_review.current_source(p, package, owner.cid)
        assert manifest['status']['shuttle_acceptance'] == 'not_run'
        review = ReviewWindow(owner, package)
        try:
            empty = root/'empty'
            empty.mkdir()
            review.present(tapeout_review.review(p, package, empty, owner.cid))
            assert review.report['status'] == 'blocked' and review.report['blockers']
            assert not review.bundle.isEnabled()
        finally:
            review.close()
            owner.close()
    return dict(checks=['Engineering workspace, split views and unchanged design',
                        'Revision-bound project verification overview',
                        'SKY 26e source identity and blocked incomplete review'],
                top=top, manifest=identity, shuttle_acceptance='not_run')
