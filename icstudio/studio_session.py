"""One window's command registry, navigation history and coalesced document events."""
from pathlib import Path
from PySide6.QtCore import QObject, Qt, QTimer, Signal, QSignalBlocker
from PySide6.QtWidgets import QTabBar, QApplication, QFileDialog, QToolButton

from .model import load_project


class Session(QObject):
    updated=Signal()

    def __init__(self,s):
        super().__init__(s)
        self.s=s
        self.window=None
        self.project_id=s.project['id']
        self.history=[]
        self.forward=[]
        self.current=None
        self.notifications=[]
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.deliver)
        self.tabs=QTabBar()
        self.tabs.setAccessibleName('Open cell documents')
        self.tabs.setDocumentMode(True)
        self.tabs.setMovable(True)
        self.tabs.setExpanding(False)
        self.tabs.setTabsClosable(True)
        self.tabs.setUsesScrollButtons(True)
        s.canvases.parentWidget().layout().insertWidget(0,self.tabs)
        self.tabs.currentChanged.connect(self.visit_tab)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.hide()
        s.mode_combo.currentChanged.connect(self.changed)
        s.run_manager.completed.connect(self.finished)
        s.run_manager.changed.connect(self.changed)
        self.commands={}
        for name,page in [('Project overview…','Overview'),('What changed…','Changes'),
                        ('Verify changed design…','Verification'),('Experiment lab…','Experiments'),
                        ('Waveform dashboard…','Waveforms'),('Process readiness…','Technology'),
                        ('Review and report…','Review'),('Learning portfolio…','Learning'),
                        ('Layout density and routes…','Layout'),('Design health…','Design health'),
                        ('Design library…','Design library')]:
            action=s.action(s.task_menus['Window'],name,lambda p=page:self.open(p))
            self.commands[page]=action
        for name,action in [('Previous cell view',lambda:self.travel(False)),
                            ('Next cell view',lambda:self.travel(True)),
                            ('Open project in another window…',self.new_window)]:
            s.action(s.task_menus['Window'],name,action)
        self.button=QToolButton()
        self.button.setAccessibleName('Open project overview')
        self.button.setText('Overview')
        self.button.setToolTip('Review changes, run checks and compare measurements')
        self.button.clicked.connect(lambda:self.open('Overview'))
        s.app_workspaces.navigation.addWidget(self.button)
        self.deliver()

    def changed(self,*_):
        if not self.timer.isActive():
            self.timer.start(35)

    def finished(self,row,result):
        status=row['state']
        physical=(result or {}).get('silicon_report') or {}
        if physical and physical.get('status')!='passed':
            status='Physical '+str(physical.get('status','incomplete'))
        else:
            measured=(result or {}).get('measurements') or []
            if isinstance(measured,dict):
                measured=measured.get('measurements',[])
            if any(isinstance(r,dict) and str(r.get('status','')).upper() in ('FAIL','FAILED')
                   for r in [*((result or {}).get('specifications') or []),*measured]):
                status='Limit failed'
        self.notifications.insert(0,(status,row['name'],row['id']))
        del self.notifications[100:]
        self.changed()

    def deliver(self):
        s=self.s
        ids={c['id']:c['name'] for c in s.project['cells']}
        if s.cid not in ids:
            return
        with QSignalBlocker(self.tabs):
            if self.project_id!=s.project['id']:
                self.project_id=s.project['id']
                self.current=None
                self.history.clear()
                self.forward.clear()
                self.notifications.clear()
                while self.tabs.count():
                    self.tabs.removeTab(0)
            active=(s.cid,s.mode_combo.currentIndex())
            if self.current and active!=self.current:
                self.history=(self.history+[self.current])[-100:]
                self.forward.clear()
            self.current=active
            for i in reversed(range(self.tabs.count())):
                key=self.tabs.tabData(i)
                if key not in ids:
                    self.tabs.removeTab(i)
                else:
                    self.tabs.setTabText(i,ids[key].replace('&','&&'))
            found=next((i for i in range(self.tabs.count()) if self.tabs.tabData(i)==s.cid),None)
            if found is None:
                found=self.tabs.addTab(ids[s.cid].replace('&','&&'))
                self.tabs.setTabData(found,s.cid)
            self.tabs.setCurrentIndex(found)
            self.tabs.setVisible(self.tabs.count()>1)
        self.updated.emit()

    def visit(self,cid,mode=None):
        s=self.s
        if not s.flush_inspector() or not s.leave_digital_workspace():
            return False
        pos=s.cell_combo.findData(cid)
        if pos<0:
            raise ValueError('That cell is no longer in this project.')
        s.show_design_workspace()
        if s.cid!=cid:
            s.cell_combo.setCurrentIndex(pos)
            if s.cid!=cid:
                s.switch_cell_combo(pos)
        if mode is not None:
            s.mode_combo.setCurrentIndex(mode)
        self.changed()
        return s.cid==cid

    def visit_tab(self,i):
        if i>=0:
            self.s.guard(lambda:self.visit(self.tabs.tabData(i)))
            self.changed()

    def close_tab(self,i):
        if self.tabs.count()<=1:
            return
        if self.tabs.currentIndex()==i:
            if not self.visit(self.tabs.tabData(1 if i==0 else i-1)):
                return
        with QSignalBlocker(self.tabs):
            self.tabs.removeTab(i)
        self.deliver()

    def travel(self,forward):
        if self.timer.isActive():
            self.timer.stop()
            self.deliver()
        items,other=(self.forward,self.history) if forward else (self.history,self.forward)
        while items:
            target=items[-1]
            if target[0] not in {c['id'] for c in self.s.project['cells']}:
                items.pop()
                continue
            if self.visit(*target):
                other.append(self.current)
                self.current=items.pop()
                self.timer.stop()
                self.deliver()
            return
        self.s.statusBar().showMessage('No more cell views in this direction.',3000)

    def new_window(self,path=None):
        if not path:
            path,_=QFileDialog.getOpenFileName(self.s,'Open another project','','Studio (*.icproj *.icstudio)')
        if not path:
            return
        project=load_project(Path(path))
        from .gui import Studio
        for window in QApplication.topLevelWidgets():
            if isinstance(window,Studio) and window.project['id']==project['id']:
                if window.path and Path(window.path).resolve()==Path(path).resolve():
                    window.showNormal()
                    window.raise_()
                    window.activateWindow()
                    return window
                raise ValueError('This project identity is already open. Duplicate it before opening an independent copy.')
        window=Studio(False)
        window.setAttribute(Qt.WA_DeleteOnClose)
        app=QApplication.instance()
        if not hasattr(app,'studio_windows'):
            app.studio_windows={}
        key=id(window)
        app.studio_windows[key]=window
        window.session.destroyed.connect(lambda *_:app.studio_windows.pop(key,None))
        try:
            window.finish_workspace_startup()
            window.set_project(project,Path(path))
            window.show()
            return window
        except Exception:
            window.deleteLater()
            raise

    def open(self,page='Overview'):
        def launch():
            self.s.finish_workspace_startup()
            if not self.s.flush_inspector():
                return
            if not self.window:
                from .studio_ui import Overview
                self.window=Overview(self)
            if self.current is None or self.project_id!=self.s.project['id']:
                self.deliver()
            self.window.select_page(page)
            self.window.show()
            self.window.raise_()
            self.window.activateWindow()
            return self.window
        return self.s.guard(launch)
