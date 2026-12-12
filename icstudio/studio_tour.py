"""The desktop and captioned video use the same offline tour."""
from .getting_started import resource_root

# Duration in seconds, guide title, caption, path to an actual application capture.
SCENES = (
    (12, 'Run your first circuit',
     'Open the RC example. The input jumps to 1.8 V. The capacitor charges more slowly, rounding each edge.',
     'readme/simulation-dark.png'),
    (13, 'Try another design',
     'Keep a baseline and try a different component value. Compare measured performance before applying the change.',
     'analog-workspace/optimizer.png'),
    (12, 'Connect the two views',
     'Select a device in the schematic. Follow its connections into the physical layout and check the pins.',
     'readme/overvoltage-linked.png'),
    (13, 'Check the physical circuit',
     'Run verification with matching process files. Compare the extracted circuit against your schematic requirements.',
     'analog-closure/verification-campaign.png'),
    (13, 'Take RTL into layout',
     'Run a digital design with the included tools. Inspect the routed block and check timing at each required corner.',
     'digital-route.png'),
    (12, 'Continue in Student Hub',
     'Pick a lesson, make a prediction and test it in Studio. Return to the same project to investigate the result.',
     'student-hub-design-paths.png'),
)


def capture(index):
    return resource_root() / 'docs' / 'images' / SCENES[index][3]


def show_tour(parent):
    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtGui import QPixmap
    from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                                   QPushButton, QSizePolicy)

    class Tour(QDialog):
        def __init__(self):
            super().__init__(parent)
            self.setWindowTitle('Studio Complete · Guided tour')
            self.resize(1040, 750)
            layout = QVBoxLayout(self)
            self.heading = QLabel()
            self.heading.setStyleSheet('font-size: 20px; font-weight: 600;')
            layout.addWidget(self.heading)
            self.preview = QLabel()
            self.preview.setAlignment(Qt.AlignCenter)
            self.preview.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
            layout.addWidget(self.preview, 1)
            self.caption = QLabel()
            self.caption.setWordWrap(True)
            layout.addWidget(self.caption)
            controls = QHBoxLayout()
            layout.addLayout(controls)
            self.timer = QTimer(self)
            self.timer.setSingleShot(True)
            self.timer.timeout.connect(self.advance)
            self.previous = QPushButton('Previous')
            self.play = QPushButton('Pause')
            self.forward = QPushButton('Next')
            self.previous.clicked.connect(lambda: self.display(self.index - 1))
            self.play.clicked.connect(self.toggle)
            self.forward.clicked.connect(self.advance)
            close = QPushButton('Close tour')
            close.clicked.connect(self.accept)
            for button in (self.previous, self.play, self.forward, close):
                controls.addWidget(button)
            self.playing = True
            self.display(0)

        def display(self, index):
            self.timer.stop()
            self.index = index
            seconds, heading, caption, _ = SCENES[index]
            self.heading.setText(f'{index + 1} / {len(SCENES)}   {heading}')
            self.caption.setText(caption)
            self.preview.setAccessibleName(heading + '. ' + caption)
            self.original = QPixmap(str(capture(index)))
            self.fit()
            self.previous.setEnabled(index > 0)
            self.forward.setText('Replay' if index == len(SCENES) - 1 else 'Next')
            self.play.setText('Pause' if self.playing else 'Play')
            if self.playing:
                self.timer.start(seconds * 1000)

        def advance(self):
            if self.index == len(SCENES) - 1:
                if self.sender() is self.timer:
                    self.playing = False
                    self.play.setText('Play')
                else:
                    self.playing = True
                    self.display(0)
            else:
                self.display(self.index + 1)

        def toggle(self):
            self.playing = not self.playing
            self.display(0 if self.playing and self.index == len(SCENES) - 1 else self.index)

        def fit(self):
            if self.original.isNull():
                self.preview.setText('Capture unavailable. See the feature tour in Help.')
            else:
                self.preview.setPixmap(self.original.scaled(self.preview.size(), Qt.KeepAspectRatio,
                                                            Qt.SmoothTransformation))

        def resizeEvent(self, event):
            super().resizeEvent(event)
            if hasattr(self, 'original'):
                self.fit()

    dialog = Tour()
    try:
        return dialog.exec()
    finally:
        dialog.timer.stop()
        dialog.deleteLater()
