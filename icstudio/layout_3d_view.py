"""Interactive mesh rendering with a depth-buffered OpenGL desktop path."""
from array import array
import math

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (QColor, QImage, QMatrix4x4, QPainter, QPen, QPolygonF,
                          QPalette, QVector3D, QOpenGLContext, QOffscreenSurface, QSurfaceFormat)
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtOpenGL import (QOpenGLBuffer, QOpenGLFramebufferObject,
                             QOpenGLFramebufferObjectFormat, QOpenGLShader,
                             QOpenGLShaderProgram)
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from .view_screenshot import screenshot_size

BACKGROUND = QColor('#101b2c')
PRESETS = {'Isometric': (-35., 55.), 'Top': (0., 0.),
           'Front': (0., 90.), 'Right': (-90., 90.)}
PRESET_KEYS = dict(zip((Qt.Key_1, Qt.Key_2, Qt.Key_3, Qt.Key_4), PRESETS))
ARROWS = {Qt.Key_Left: (-1, 0), Qt.Key_Right: (1, 0), Qt.Key_Up: (0, -1), Qt.Key_Down: (0, 1)}
NAVIGATION_HELP = ('Drag or use the arrow keys to orbit. Shift-drag, right-drag or Shift-arrow to pan. '
                   'Scroll, pinch or use + and − to zoom. F fits. Keys 1–4 select a camera view.')


class Camera:
    """Shared orthographic camera and interactions for both renderers."""
    def setup_camera(self):
        self.mesh = None
        self.yaw, self.pitch = PRESETS['Isometric']
        self.direction = 'Isometric'
        self.zoom, self.z_scale, self.explode = 1., 1., 0.
        self.pan = QPointF()
        self.radius, self.center_z = 1., 0.
        self.center_xy = (0., 0.)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(320, 280)
        self.setAccessibleName('3D layout canvas')
        self.setAccessibleDescription(NAVIGATION_HELP)
        self.setToolTip(NAVIGATION_HELP)

    def set_mesh(self, mesh, refit=True):
        self.mesh = mesh
        self.dirty = True
        if refit:
            self.fit()
        else:
            self.update()

    def copy_camera(self, other):
        self.yaw, self.pitch, self.direction = other.yaw, other.pitch, other.direction
        self.zoom, self.pan = other.zoom, QPointF(other.pan)
        self.z_scale, self.explode = other.z_scale, other.explode
        self.radius, self.center_xy, self.center_z = other.radius, other.center_xy, other.center_z
        self.update()

    def layer_z(self, index, layer):
        return ((layer.z_um + index * self.explode) * self.z_scale,
                layer.thickness_um * self.z_scale)

    def visible_bounds(self):
        if self.mesh:
            for i, layer in enumerate(self.mesh.layers):
                if layer.visible and layer.triangles:
                    x0, y0, x1, y1 = layer.bounds_um or self.mesh.bounds_um
                    z, thickness = self.layer_z(i, layer)
                    yield x0, y0, z, x1, y1, z + thickness

    def fit(self):
        self.zoom, self.pan = 1., QPointF()
        bounds = list(self.visible_bounds())
        if bounds:
            x0, y0, z0 = (min(b[i] for b in bounds) for i in range(3))
            x1, y1, z1 = (max(b[i] for b in bounds) for i in range(3, 6))
            self.center_xy = ((x0 + x1) / 2, (y0 + y1) / 2)
            self.center_z = (z0 + z1) / 2
            self.radius = max(.1, math.dist((x0, y0, z0), (x1, y1, z1)) / 2) * 1.12
        self.update()

    def preset(self, name):
        self.yaw, self.pitch = PRESETS[name]
        self.direction = name
        self.direction_changed.emit(name)
        self.update()

    def orbit(self, yaw, pitch):
        self.yaw = (self.yaw + yaw) % 360
        self.pitch = max(0., min(180., self.pitch + pitch))
        if self.direction:
            self.direction = ''
            self.direction_changed.emit('')
        self.update()

    def zoom_at(self, log_factor, position=None):
        zoom = min(100., max(.05, self.zoom * math.exp(max(-8., min(8., log_factor)))))
        center = QPointF(self.width() / 2, self.height() / 2)
        anchor = (position if position is not None else center) - center
        self.pan = anchor + (self.pan - anchor) * (zoom / self.zoom)
        self.zoom = zoom
        self.update()

    def rotation(self):
        matrix = QMatrix4x4()
        matrix.rotate(-self.pitch, 1, 0, 0)
        matrix.rotate(self.yaw, 0, 0, 1)
        return matrix

    def matrix(self):
        r = self.radius / self.zoom
        aspect = max(1, self.width()) / max(1, self.height())
        rx, ry = r * max(1, aspect), r * max(1, 1 / aspect)
        matrix = QMatrix4x4()
        cx, cy = self.center_xy
        center = (cx, cy, self.center_z)
        # Keep depth clipping independent of the on-screen framing so display
        # edits can move solids toward or away from the camera without refitting.
        depth = max((math.hypot(*(max(abs(b[i] - c), abs(b[i + 3] - c))
                                  for i, c in enumerate(center)))
                     for b in self.visible_bounds()), default=self.radius)
        depth = max(depth, self.radius) * 1.12
        matrix.ortho(-rx, rx, -ry, ry, -depth, depth)
        matrix.translate(self.pan.x() * 2 * rx / max(1, self.width()),
                         -self.pan.y() * 2 * ry / max(1, self.height()), 0)
        matrix *= self.rotation()
        matrix.translate(-cx, -cy, -self.center_z)
        return matrix

    def event(self, event):
        if event.type() == QEvent.NativeGesture and event.gestureType() == Qt.ZoomNativeGesture:
            self.zoom_at(math.log1p(max(-.99, event.value())), event.position())
            event.accept()
            return True
        return super().event(event)

    def mousePressEvent(self, event):
        self.last_pos = event.position()
        self.setFocus()
        event.accept()

    def mouseMoveEvent(self, event):
        if not event.buttons() or not hasattr(self, 'last_pos'):
            return
        delta = event.position() - self.last_pos
        self.last_pos = event.position()
        if event.buttons() & (Qt.RightButton | Qt.MiddleButton) or event.modifiers() & Qt.ShiftModifier:
            self.pan += delta
            self.update()
        elif event.buttons() & Qt.LeftButton:
            self.orbit(delta.x() * .5, delta.y() * .5)

    def wheelEvent(self, event):
        pixels, angle = event.pixelDelta().y(), event.angleDelta().y()
        self.zoom_at(pixels / 300 if pixels else angle / 120 * math.log(1.15), event.position())
        event.accept()

    def keyPressEvent(self, event):
        key = event.key()
        if event.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier):
            return super().keyPressEvent(event)
        if key == Qt.Key_F:
            self.fit()
        elif key in PRESET_KEYS:
            self.preset(PRESET_KEYS[key])
        elif key in ARROWS:
            x, y = ARROWS[key]
            if event.modifiers() & Qt.ShiftModifier:
                self.pan += QPointF(x * 20, y * 20)
                self.update()
            else:
                self.orbit(x * 10, y * 10)
        elif key in (Qt.Key_Plus, Qt.Key_Equal, Qt.Key_Minus):
            self.zoom_at(math.log(1.15) * (-1 if key == Qt.Key_Minus else 1))
        else:
            return super().keyPressEvent(event)
        event.accept()

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        self.update()

    def hud(self, painter):
        if self.hasFocus():
            painter.setBrush(Qt.NoBrush)
            painter.setPen(QPen(self.palette().color(QPalette.Highlight), 2))
            painter.drawRect(self.rect().adjusted(1, 1, -2, -2))
        if not self.mesh or not self.mesh.triangle_count or not any(self.visible_bounds()):
            if self.mesh:
                painter.setPen(QColor('#c6d5e8'))
                message = ('No layout geometry in this region' if not self.mesh.triangle_count
                           else 'All populated layers are hidden')
                painter.drawText(self.rect().adjusted(20, 20, -20, -20),
                                 Qt.AlignCenter | Qt.TextWordWrap, message)
            return
        center = QPointF(38, self.height() - 38)
        rotation = self.rotation()
        for label, vector, color in [('X', QVector3D(1, 0, 0), '#fa8b8b'),
                                     ('Y', QVector3D(0, 1, 0), '#7cd7a9'),
                                     ('Z', QVector3D(0, 0, 1), '#85baff')]:
            v = rotation.mapVector(vector)
            if math.hypot(v.x(), v.y()) < .1:
                continue  # A head-on axis has no screen direction.
            end = center + QPointF(v.x() * 27, -v.y() * 27)
            painter.setPen(QPen(QColor(color), 2))
            painter.drawLine(center, end)
            painter.drawText(end + QPointF(4, -4), label)


def shade(color, normal):
    light = max(0, sum(a * b for a, b in zip(normal, (.3, -.4, .8660254))))
    factor = .48 + .52 * light
    return QColor.fromRgbF(color.redF() * factor, color.greenF() * factor, color.blueF() * factor)


class SoftwareView(Camera, QWidget):
    """Portable painter fallback; intersecting solids can have ordering artifacts."""
    direction_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_camera()

    def paintEvent(self, event):
        painter = QPainter(self)
        self.draw_scene(painter, self.width(), self.height())
        painter.setRenderHint(QPainter.Antialiasing)
        self.hud(painter)
        painter.end()

    def draw_scene(self, painter, width, height):
        bounds = QRectF(0, 0, width, height)
        painter.fillRect(bounds, BACKGROUND)
        if self.mesh:
            matrix, rotation, faces = self.matrix(), self.rotation(), []
            for i, layer in enumerate(self.mesh.layers):
                if not layer.visible:
                    continue
                z, thickness = self.layer_z(i, layer)
                color = QColor(layer.color)
                colors = {}
                for a, b, c, normal in layer.triangles:
                    if rotation.mapVector(QVector3D(*normal)).z() <= 0:
                        continue
                    points = [matrix.map(QVector3D(v[0], v[1], z + v[2] * thickness)) for v in (a, b, c)]
                    screen = QPolygonF([QPointF((v.x() + 1) * width / 2,
                                                (1 - v.y()) * height / 2) for v in points])
                    if not screen.boundingRect().intersects(bounds):
                        continue
                    if normal not in colors:
                        colors[normal] = shade(color, normal)
                    faces.append((sum(v.z() for v in points), screen, colors[normal]))
            painter.setPen(Qt.NoPen)
            # Orthographic NDC depth increases away from the viewer.
            for _, screen, color in sorted(faces, key=lambda f: f[0], reverse=True):
                painter.setBrush(color)
                painter.drawPolygon(screen)

    def screenshot_image(self, scale=2):
        """Render the current viewport at export resolution without its HUD."""
        size = screenshot_size(self.width(), self.height(), scale)
        # Antialias the finished scene, rather than each triangle: blending
        # shared triangle edges independently leaves seams across solid faces.
        # The same size limit bounds temporary memory for large viewports.
        render_size = screenshot_size(size.width(), size.height(), 2)
        image = QImage(render_size, QImage.Format_ARGB32_Premultiplied)
        if image.isNull():
            raise RuntimeError('Unable to allocate the screenshot image.')
        painter = QPainter(image)
        try:
            self.draw_scene(painter, render_size.width(), render_size.height())
        finally:
            painter.end()
        return image if render_size == size else image.scaled(size, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)


def gl_format():
    fmt = QSurfaceFormat()
    fmt.setVersion(2, 1)
    fmt.setDepthBufferSize(24)
    fmt.setSamples(4)
    return fmt


def opengl_available():
    if QApplication.platformName() in ('offscreen', 'minimal'):
        return False
    surface = QOffscreenSurface()
    surface.setFormat(gl_format())
    surface.create()
    context = QOpenGLContext()
    context.setFormat(surface.format())
    ok = context.create() and context.makeCurrent(surface)
    if ok:
        context.doneCurrent()
    surface.destroy()
    return bool(ok)


class OpenGLView(Camera, QOpenGLWidget):
    failed = Signal(str)
    direction_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFormat(gl_format())
        self.setup_camera()
        self.buffers, self.program, self.error = [], None, ''
        self.dirty = True

    def initializeGL(self):
        self.context().aboutToBeDestroyed.connect(self.cleanup)
        self.program = QOpenGLShaderProgram()
        vertex = '''
            attribute vec3 position;
            attribute vec3 normal;
            uniform mat4 mvp;
            uniform float elevation;
            uniform float thickness;
            varying float illumination;
            void main() {
                vec3 p = vec3(position.xy, elevation + position.z * thickness);
                gl_Position = mvp * vec4(p, 1.0);
                illumination = 0.48 + 0.52 * max(0.0, dot(normal, vec3(0.3, -0.4, 0.8660254)));
            }
        '''
        fragment = '''
            #ifdef GL_ES
            precision mediump float;
            #endif
            uniform vec3 color;
            varying float illumination;
            void main() { gl_FragColor = vec4(color * illumination, 1.0); }
        '''
        if not (self.program.addShaderFromSourceCode(QOpenGLShader.Vertex, vertex)
                and self.program.addShaderFromSourceCode(QOpenGLShader.Fragment, fragment)
                and self.program.link()):
            self.error = self.program.log()
            QTimer.singleShot(0, lambda: self.failed.emit(self.error))
        self.dirty = True

    def cleanup(self):
        self.makeCurrent()
        for buffer, _ in self.buffers:
            buffer.destroy()
        self.buffers = []
        self.program = None
        self.dirty = True
        self.doneCurrent()

    def upload(self):
        for buffer, _ in self.buffers:
            buffer.destroy()
        self.buffers = []
        if self.mesh:
            for layer in self.mesh.layers:
                values = array('f')
                for a, b, c, normal in layer.triangles:
                    for vertex in (a, b, c):
                        values.extend((*vertex, *normal))
                buffer = QOpenGLBuffer(QOpenGLBuffer.VertexBuffer)
                if not buffer.create() or not buffer.bind():
                    raise RuntimeError('Unable to allocate an OpenGL mesh buffer.')
                data = values.tobytes()
                buffer.allocate(data, len(data))
                buffer.release()
                self.buffers.append((buffer, len(values) // 6))
        self.dirty = False

    def draw_scene(self):
        """Draw solids into the current framebuffer, without widget overlays."""
        gl = self.context().functions()
        gl.glClearColor(BACKGROUND.redF(), BACKGROUND.greenF(), BACKGROUND.blueF(), 1.)
        gl.glDepthMask(True)
        gl.glDisable(0x0BE2)  # GL_BLEND; reset state after the QPainter overlay
        gl.glDisable(0x0C11)  # GL_SCISSOR_TEST
        gl.glEnable(0x0B71)  # GL_DEPTH_TEST
        gl.glDepthFunc(0x0203)  # GL_LEQUAL
        gl.glClear(0x00004000 | 0x00000100)
        if self.dirty:
            self.upload()
        program = self.program
        program.bind()
        program.setUniformValue('mvp', self.matrix())
        for i, (buffer, count) in enumerate(self.buffers):
            layer = self.mesh.layers[i]
            if not layer.visible or not count:
                continue
            z, thickness = self.layer_z(i, layer)
            color = QColor(layer.color)
            # PySide6 exposes scalar named uniforms through the explicit
            # 1f overload; setUniformValue(name, float) is not supported.
            program.setUniformValue1f(program.uniformLocation('elevation'), float(z))
            program.setUniformValue1f(program.uniformLocation('thickness'), float(thickness))
            program.setUniformValue('color', QVector3D(color.redF(), color.greenF(), color.blueF()))
            buffer.bind()
            for name, offset in [('position', 0), ('normal', 12)]:
                location = program.attributeLocation(name)
                program.enableAttributeArray(location)
                program.setAttributeBuffer(location, 0x1406, offset, 3, 24)  # GL_FLOAT
            gl.glDrawArrays(0x0004, 0, count)  # GL_TRIANGLES
            for name in ('position', 'normal'):
                program.disableAttributeArray(program.attributeLocation(name))
            buffer.release()
        program.release()
        gl.glDisable(0x0B71)

    def paintGL(self):
        if self.error or not self.program:
            return
        try:
            self.draw_scene()
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing)
            self.hud(painter)
            painter.end()
        except Exception as exc:
            self.error = str(exc)
            QTimer.singleShot(0, lambda: self.failed.emit(self.error))

    def screenshot_image(self, scale=2):
        """Render a depth-buffered image without resizing or grabbing the widget."""
        if not self.isValid() or self.error or not self.program:
            raise RuntimeError('The 3D renderer is not ready. Try again after the view appears.')
        size = screenshot_size(self.width(), self.height(), scale)
        self.makeCurrent()
        gl = self.context().functions()
        framebuffer = None
        try:
            fmt = QOpenGLFramebufferObjectFormat()
            fmt.setAttachment(QOpenGLFramebufferObject.CombinedDepthStencil)
            fmt.setSamples(4)
            framebuffer = QOpenGLFramebufferObject(size, fmt)
            if not framebuffer.isValid():
                # Some drivers support the widget's framebuffer but cannot
                # allocate a multisample export target at this size.
                framebuffer = None
                fmt.setSamples(0)
                framebuffer = QOpenGLFramebufferObject(size, fmt)
            if not framebuffer.isValid() or not framebuffer.bind():
                raise RuntimeError('Unable to allocate the 3D screenshot framebuffer.')
            gl.glViewport(0, 0, size.width(), size.height())
            self.draw_scene()
            image = framebuffer.toImage()
            if image.isNull():
                raise RuntimeError('Unable to read the 3D screenshot image.')
            return image
        finally:
            gl.glBindFramebuffer(0x8D40, self.defaultFramebufferObject())  # GL_FRAMEBUFFER
            ratio = self.devicePixelRatioF()
            gl.glViewport(0, 0, round(self.width() * ratio), round(self.height() * ratio))
            # Destroy the export's GPU resources while this context is current.
            framebuffer = None
            self.doneCurrent()
            self.update()
