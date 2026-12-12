"""Evaluate large saved groups without blocking the event loop or mutating live run rows."""
from copy import copy
from PySide6.QtCore import QObject,Slot
from . import model,studio_api,studio_graph
from .verification_center_ui import Task


class Evidence(QObject):
    def __init__(self,window):
        super().__init__(window)
        self.window=window
        self.worker=None
        self.ready=None
        self.generation=0

    def invalidate(self):
        self.generation+=1
        self.ready=None

    def stamp(self):
        w=self.window
        p=w.s.project
        return (self.generation,p['id'],p['revision'],id(p),model.digest(p.get('waivers',[])),
                id(w.baseline),str(w.s.path),
                tuple((id(r),r['id'],r['state']) for r in w.s.run_manager.rows))

    def get(self):
        w=self.window
        key=self.stamp()
        if self.ready and self.ready[0]==key:
            return self.ready[1]
        self.ready=None
        if self.worker:
            return None
        rows=w.s.run_manager.rows
        large=sum(len(items) for groups in studio_graph.grouped(rows).values()
                  for items in groups.values())>8
        # A history commit replaces the document. Keep an independent copy for
        # background analysis, including waiver edits that may occur in place.
        project=model.clone(w.s.project) if large else w.s.project
        baseline=w.baseline
        busy=w.s.run_manager.busy
        records=[copy(r) for r in rows] if large else rows
        def evaluate():
            report=studio_graph.assess(project,records,baseline)
            captured=None if busy else studio_api.capture(project,records,report)
            return report,captured
        if not large:
            result=evaluate()
            self.ready=(key,result)
            return result
        self.worker=Task(evaluate,self)
        self.pending=key
        self.worker.finished.connect(self.complete)
        self.worker.start()
        return None

    @Slot()
    def complete(self):
        task=self.worker
        self.worker=None
        task.deleteLater()
        w=self.window
        if self.pending==self.stamp():
            if task.error:
                w.note.setText(task.error)
                return
            self.ready=(self.pending,task.value)
        if w.isVisible():
            w.call(w.reload)

    def captured(self):
        result=self.get()
        if not result or result[1] is None:
            raise ValueError('Wait for the queue and evidence checks to finish before reviewing.')
        return result[1]
