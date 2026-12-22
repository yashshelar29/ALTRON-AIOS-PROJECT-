import sys
import math
import threading
import sounddevice as sd
from PyQt6.QtCore import Qt, QPoint, QTimer, pyqtSignal, QObject
from PyQt6.QtWidgets import QApplication, QWidget
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QLinearGradient, QRadialGradient


class AudioBridge(QObject):
    volume_signal = pyqtSignal(float)


class ReactiveJarvisCapsule(QWidget):
    def __init__(self, parent_window=None):
        super().__init__()
        self.parent_window = parent_window
        self.drag_position = QPoint()

        # Frameless, transparent floating overlay
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(190, 44)

        # Dock near top-right corner
        screen = QApplication.primaryScreen().geometry()
        self.move(screen.width() - 220, 32)

        # Visual dynamics & state
        self.tick = 0.0
        self.current_volume = 0.0
        self.smooth_volume = 0.0
        self.bars = [0.2] * 12
        self.is_running = True
        self.hovered = False
        self.setMouseTracking(True)

        # Thread-safe audio signal
        self.bridge = AudioBridge()
        self.bridge.volume_signal.connect(self.handle_audio_level)

        self.audio_thread = threading.Thread(target=self._mic_worker, daemon=True)
        self.audio_thread.start()

        # Smooth 30 FPS render loop
        self.anim_timer = QTimer(self)
        self.anim_timer.timeout.connect(self.update_animation)
        self.anim_timer.start(33)

    def _mic_worker(self):
        def callback(indata, frames, time_info, status):
            if not self.is_running:
                return
            try:
                samples = indata[:, 0]
                sum_sq = sum(float(x) * float(x) for x in samples)
                rms = math.sqrt(sum_sq / len(samples))
                self.bridge.volume_signal.emit(rms)
            except Exception:
                pass

        try:
            with sd.InputStream(
                samplerate=16000, channels=1, dtype='float32',
                blocksize=1024, callback=callback
            ):
                while self.is_running:
                    sd.sleep(50)
        except Exception:
            pass

    def handle_audio_level(self, level: float):
        self.current_volume = min(1.0, level * 19.0)

    def update_animation(self):
        self.tick += 0.12
        self.smooth_volume += (self.current_volume - self.smooth_volume) * 0.35

        for i in range(len(self.bars)):
            idle = 0.18 + 0.14 * math.sin(self.tick * 2.4 + i * 0.55)
            curve = math.sin((i / (len(self.bars) - 1)) * math.pi)
            boost = self.smooth_volume * 0.78 * curve
            target = idle + boost
            self.bars[i] += (target - self.bars[i]) * 0.42
            self.bars[i] = max(0.12, min(0.95, self.bars[i]))

        self.update()

    def enterEvent(self, _):
        self.hovered = True
        self.update()

    def leaveEvent(self, _):
        self.hovered = False
        self.update()

    def restore_parent(self):
        if self.parent_window:
            self.parent_window.showNormal()
            self.parent_window.activateWindow()
            self.parent_window.raise_()
        self.close()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if event.position().toPoint().x() >= (self.width() - 26):
                self.restore_parent()
                event.accept()
                return
            self.drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton and not self.drag_position.isNull():
            self.move(event.globalPosition().toPoint() - self.drag_position)
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.restore_parent()
            event.accept()
        super().mouseDoubleClickEvent(event)

    def closeEvent(self, event):
        self.is_running = False
        event.accept()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect().adjusted(1, 1, -1, -1)
        w, h = self.width(), self.height()
        mid_y = h / 2

        # 1. Cyber Glass Background Gradient
        bg_grad = QLinearGradient(0, 0, 0, h)
        bg_grad.setColorAt(0.0, QColor(6, 16, 26, 240 if self.hovered else 225))
        bg_grad.setColorAt(1.0, QColor(2, 8, 14, 250 if self.hovered else 235))
        p.setBrush(QBrush(bg_grad))

        border_alpha = int(120 + self.smooth_volume * 135)
        if self.hovered:
            border_alpha = min(255, border_alpha + 30)
        p.setPen(QPen(QColor(0, 240, 255, border_alpha), 1.2))
        p.drawRoundedRect(rect, 22, 22)

        # 2. Glowing Arc Reactor Core
        core_x, core_y = 17.0, mid_y
        glow_rad = 12.0 + self.smooth_volume * 6.0
        glow_grad = QRadialGradient(core_x, core_y, glow_rad)
        glow_grad.setColorAt(0.0, QColor(0, 240, 255, int(180 + 75 * self.smooth_volume)))
        glow_grad.setColorAt(0.6, QColor(0, 180, 255, int(60 + 60 * self.smooth_volume)))
        glow_grad.setColorAt(1.0, QColor(0, 0, 0, 0))

        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(glow_grad))
        p.drawEllipse(QPoint(int(core_x), int(core_y)), int(glow_rad), int(glow_rad))

        # Core White Center
        p.setBrush(QBrush(QColor(255, 255, 255, 245)))
        p.drawEllipse(QPoint(int(core_x), int(core_y)), 3, 3)

        # 3. Dynamic Equalizer Waveform with Top-Down Shading
        bar_w = 4
        gap = 3
        wave_start_x = 38

        for i, val in enumerate(self.bars):
            bar_h = max(3, int(val * 26))
            bx = wave_start_x + i * (bar_w + gap)
            by = int(mid_y - bar_h / 2)

            bar_grad = QLinearGradient(bx, by, bx, by + bar_h)
            if 4 <= i <= 7 and self.smooth_volume > 0.2:
                bar_grad.setColorAt(0.0, QColor(255, 200, 80, 240))
                bar_grad.setColorAt(1.0, QColor(255, 85, 0, 200))
            else:
                bar_grad.setColorAt(0.0, QColor(140, 250, 255, 240))
                bar_grad.setColorAt(1.0, QColor(0, 140, 200, int(140 + self.smooth_volume * 100)))

            p.setBrush(QBrush(bar_grad))
            p.drawRoundedRect(bx, by, bar_w, bar_h, 1, 1)

        # 4. Interactive Close Cross (×)
        close_x = w - 16
        p.setPen(QPen(QColor(0, 240, 255, 180 if self.hovered else 110), 1.4))
        p.drawLine(int(close_x - 3), int(mid_y - 3), int(close_x + 3), int(mid_y + 3))
        p.drawLine(int(close_x - 3), int(mid_y + 3), int(close_x + 3), int(mid_y - 3))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    hud = ReactiveJarvisCapsule()
    hud.show()
    sys.exit(app.exec())