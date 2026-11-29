"""Postfix calculator entry with recall into a selected expression panel."""
from PySide6.QtWidgets import QDialog,QHBoxLayout,QLabel,QListWidget,QPushButton,QVBoxLayout
from .analog_widgets import actions


class StackDialog(QDialog):
    def __init__(self,parent,state,read,write):
        super().__init__(parent)
        self.setWindowTitle('Calculator stack and history');self.resize(660,400)
        root=QVBoxLayout(self);columns=QHBoxLayout();root.addLayout(columns,1)
        self.state=state;self.read=read;self.write=write
        self.stack=QListWidget();self.recent=QListWidget()
        for title,widget in [('Stack · top first',self.stack),('Expression history',self.recent)]:
            layout=QVBoxLayout();columns.addLayout(layout);label=QLabel(title)
            widget.setAccessibleName(title);layout.addWidget(label);layout.addWidget(widget)
        commands=[('Push selected panel',lambda:state.push(read())),('Push from history',self.recall),
                  ('Use stack top in panel',self.use)]
        commands.extend((op,lambda op=op:state.apply(op)) for op in ('+','-','*','/','**','Duplicate','Swap','Drop'))
        self.note=QLabel();self.note.setWordWrap(True)
        actions(root,commands,self.invoke);root.addWidget(self.note)
        self.recent.itemDoubleClicked.connect(lambda item:self.invoke(lambda:state.push(item.text())))
        self.refresh()

    def recall(self):
        item=self.recent.currentItem()
        if not item:raise ValueError('Select a history entry.')
        self.state.push(item.text())

    def use(self):
        if not self.state.stack:raise ValueError('Push an expression first.')
        self.write(self.state.stack[-1])

    def refresh(self):
        self.stack.clear();self.stack.addItems(list(reversed(self.state.stack)))
        self.recent.clear();self.recent.addItems(self.state.history)

    def invoke(self,fn):
        try:fn();self.note.clear();self.refresh()
        except ValueError as exc:self.note.setText(str(exc))
