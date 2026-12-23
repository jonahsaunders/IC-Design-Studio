"""Download a desktop release into a user-selected file, including multipart Windows and Linux packages."""
import hashlib
import json
from pathlib import Path
import re
import sys

from PySide6.QtCore import QIODevice, QSaveFile, QStandardPaths, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel,
                               QProgressBar, QPushButton, QVBoxLayout)

from . import __version__
from .transfer_progress import ProgressRate, size

REPO = 'jonahsaunders/IC-Design-Studio'
RELEASE = f'https://github.com/{REPO}/releases'
METADATA = f'https://api.github.com/repos/{REPO}/releases/tags/v{__version__}'


def packages(release, windows):
    prefix = 'IC-Design-Studio-' + __version__ + '-'
    choices, groups = {}, {}
    allowed = ('Windows-x64-Setup.exe', 'Windows-x64-Portable.zip') if windows else ('Linux-x86_64.tar.gz',)
    for asset in release.get('assets', []):
        name = asset['name']
        if asset.get('browser_download_url') != RELEASE + '/download/v' + __version__ + '/' + name:
            continue
        if not name.startswith(prefix):
            continue
        suffix = name[len(prefix):]
        if suffix in allowed:
            choices[name] = [asset]
            continue
        match = re.fullmatch(r'(.+)\.part([0-9]{3})', suffix)
        if match and match[1] in allowed:
            parts = groups.setdefault(prefix + match[1], {})
            index = int(match[2])
            if index in parts:
                raise ValueError('Duplicate desktop part.')
            parts[index] = asset
    for name, parts in groups.items():
        if len(parts) >= 2 and sorted(parts) == list(range(1, len(parts) + 1)):
            choices.setdefault(name, [parts[i] for i in sorted(parts)])
    return choices


class DownloadDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle('Download Studio Complete')
        self.resize(520, 180)
        self.network = QNetworkAccessManager(self)
        self.reply = self.output = None
        self.options = {}
        layout = QVBoxLayout(self)
        self.choice = QComboBox()
        self.choice.setAccessibleName('Desktop package')
        layout.addWidget(self.choice)
        self.bar = QProgressBar()
        self.bar.setAccessibleName('Package download progress')
        layout.addWidget(self.bar)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        row = QHBoxLayout()
        layout.addLayout(row)
        releases = QPushButton('Release page')
        releases.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(RELEASE)))
        row.addWidget(releases)
        row.addStretch()
        self.action = QPushButton('Download…')
        self.action.clicked.connect(self.start)
        row.addWidget(self.action)
        self.dismiss = QPushButton('Close')
        self.dismiss.clicked.connect(self.reject)
        row.addWidget(self.dismiss)
        self.timer = QTimer(self, interval=500)
        self.timer.timeout.connect(self.update_progress)
        self.lookup()

    def request(self, url):
        request = QNetworkRequest(QUrl(url))
        request.setTransferTimeout(60000)
        request.setRawHeader(b'User-Agent', b'IC-Design-Studio')
        self.reply = self.network.get(request)
        self.reply.setReadBufferSize(1024 * 1024)
        return self.reply

    def lookup(self):
        self.action.setEnabled(False)
        self.bar.setRange(0, 0)
        self.status.setText('Finding desktop packages…')
        self.archive_digests = {}
        self.read_json(METADATA, self.found_release)

    def read_json(self, url, callback, digest=None):
        self.json_callback = callback
        self.json_digest = digest
        self.json_data = bytearray()
        reply = self.request(url)
        reply.readyRead.connect(self.read_metadata)
        reply.finished.connect(self.finish_metadata)

    def read_metadata(self):
        reply = self.sender()
        if self.reply is reply:
            self.json_data.extend(bytes(reply.readAll()))
            if len(self.json_data) > 4 * 1024 * 1024:
                self.options = {}
                self.fail('The release information is too large.')

    def finish_metadata(self):
        reply = self.sender()
        if self.reply is not reply:
            return
        self.reply = None
        reply.deleteLater()
        callback, self.json_callback = self.json_callback, None
        try:
            if reply.error() != QNetworkReply.NoError:
                if reply.attribute(QNetworkRequest.HttpStatusCodeAttribute) == 404 and reply.url().toString() == METADATA:
                    raise ValueError(f'No public download for {__version__} yet. Use Release page to see published versions.')
                raise ValueError(reply.errorString())
            self.json_data.extend(bytes(reply.readAll()))
            if self.json_digest and 'sha256:'+hashlib.sha256(self.json_data).hexdigest() != self.json_digest:
                raise ValueError('The release manifest checksum does not match.')
            callback(json.loads(self.json_data))
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            self.options = {}
            self.fail('Could not load the release. ' + str(exc))

    def found_release(self, release):
        if sys.platform not in ('win32','linux'):
            raise ValueError('Desktop packages are available for Windows x64 and Linux x86_64.')
        self.options = packages(release, sys.platform == 'win32')
        if not self.options:
            raise ValueError('No desktop package for this system in the release.')
        self.pending_manifests = []
        for name, assets in self.options.items():
            for asset in assets:
                if not re.fullmatch(r'sha256:[0-9a-f]{64}', asset.get('digest') or ''):
                    raise ValueError('Missing or invalid package checksum for ' + asset['name'])
                if type(asset.get('size')) is not int or asset['size'] <= 0:
                    raise ValueError('Missing or invalid package size for ' + asset['name'])
            if len(assets) > 1:
                url = RELEASE + '/download/v' + __version__ + '/' + name + '.parts.json'
                manifest = next((a for a in release['assets'] if a['browser_download_url'] == url), None)
                if not manifest:
                    raise ValueError('The split archive manifest is missing.')
                if not re.fullmatch(r'sha256:[0-9a-f]{64}', manifest.get('digest') or ''):
                    raise ValueError('Missing or invalid release manifest checksum.')
                self.pending_manifests.append((name, url, manifest['digest']))
        self.next_manifest()

    def next_manifest(self):
        if not self.pending_manifests:
            self.show_choices()
            return
        self.manifest_name, url, digest = self.pending_manifests.pop()
        self.read_json(url, self.check_manifest, digest)

    def check_manifest(self, manifest):
        name = self.manifest_name
        assets = self.options[name]
        parts = [dict(name=a['name'], bytes=a['size'], sha256=a['digest'].removeprefix('sha256:')) for a in assets]
        archive = manifest['archive']
        expected = 'split-tar-gz' if name.endswith('.tar.gz') else 'split-desktop'
        if (manifest['format'] != expected or manifest['schema'] != 1 or manifest['parts'] != parts
                or archive['name'] != name or archive['bytes'] != sum(a['size'] for a in assets)
                or not re.fullmatch('[0-9a-f]{64}', archive['sha256'])):
            raise ValueError('The release archive and its parts do not match.')
        self.archive_digests[name] = archive['sha256']
        self.next_manifest()

    def show_choices(self):
        self.choice.clear()
        for name, assets in sorted(self.options.items(), key=lambda item: not item[0].endswith('.exe')):
            self.choice.addItem(name + '  (' + size(sum(a['size'] for a in assets)) + ')', name)
        self.status.setText('Choose a package and where to save it.')
        self.idle()

    def idle(self):
        self.timer.stop()
        self.action.setEnabled(True)
        self.action.setText('Download…' if self.options else 'Retry')
        self.choice.setEnabled(True)
        self.dismiss.setText('Close')
        self.bar.setRange(0, 100)

    def start(self):
        if self.reply:
            return
        if not self.options:
            self.lookup()
            return
        name = self.choice.currentData()
        folder = QStandardPaths.writableLocation(QStandardPaths.DownloadLocation)
        filename, _ = QFileDialog.getSaveFileName(self, 'Save desktop package', str(Path(folder) / name))
        if not filename:
            return
        self.output = QSaveFile(filename)
        if not self.output.open(QIODevice.WriteOnly):
            self.status.setText(self.output.errorString())
            self.output = None
            return
        self.assets = iter(self.options[name])
        self.total = sum(a['size'] for a in self.options[name])
        self.received = 0
        self.rate = ProgressRate()
        self.archive_digest = self.archive_digests.get(name)
        self.archive_hash = hashlib.sha256() if self.archive_digest else None
        self.choice.setEnabled(False)
        self.action.setEnabled(False)
        self.dismiss.setText('Cancel download')
        self.bar.setRange(0, 100 if self.total else 0)
        self.update_progress()
        self.timer.start()
        self.next_part()

    def update_progress(self):
        if self.output is None:
            return
        self.status.setText(self.rate.describe(self.received, self.total))
        if self.total:
            self.bar.setValue(min(99, self.received * 100 // self.total))

    def next_part(self):
        asset = next(self.assets, None)
        if asset is None:
            if self.archive_hash and self.archive_hash.hexdigest()!=self.archive_digest:
                self.fail('The assembled archive checksum does not match the release.')
                return
            if not self.output.commit():
                self.fail(self.output.errorString())
                return
            self.status.setText('Saved ' + self.output.fileName())
            self.output = None
            self.idle()
            self.bar.setValue(100)
            return
        self.asset = asset
        self.part_hash = hashlib.sha256()
        self.part_start = self.received
        reply = self.request(asset['browser_download_url'])
        reply.readyRead.connect(self.read_part)
        reply.finished.connect(self.finish_part)

    def read_part(self):
        if self.sender() is self.reply:
            self.write_part()

    def write_part(self):
        block = bytes(self.reply.readAll())
        if self.output.write(block) != len(block):
            self.fail(self.output.errorString())
            return
        self.part_hash.update(block)
        if self.archive_hash:self.archive_hash.update(block)
        self.received += len(block)

    def finish_part(self):
        reply = self.sender()
        if self.reply is not reply:
            return
        self.write_part()
        if self.reply is not reply:
            return
        self.reply = None
        reply.deleteLater()
        if reply.error() != QNetworkReply.NoError:
            self.fail(reply.errorString())
        elif self.received - self.part_start != self.asset['size']:
            self.fail('The package transfer was incomplete.')
        elif self.asset['digest'] != 'sha256:' + self.part_hash.hexdigest():
            self.fail('The package checksum does not match the release.')
        else:
            self.next_part()

    def fail(self, reason):
        self.json_callback = None
        reply, self.reply = self.reply, None
        if reply is not None:
            reply.abort()
            reply.deleteLater()
        if self.output is not None:
            self.output.cancelWriting()
            self.output = None
        self.idle()
        self.bar.setValue(0)
        self.status.setText(reason)

    def reject(self):
        if self.reply is not None:
            downloading = self.output is not None
            if not downloading:self.options = {}
            self.fail('Download cancelled.')
            if downloading:
                return
        super().reject()


def show(parent):
    dialog = getattr(parent, '_package_download', None)
    if dialog is None:
        dialog = DownloadDialog(parent)
        parent._package_download = dialog
    dialog.show()
    dialog.raise_()
    dialog.activateWindow()
