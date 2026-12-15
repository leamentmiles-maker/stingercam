#!/usr/bin/env python3
# stingercam - screen + audio + webcam recorder with click FX, for Kali
# deps: sudo apt install -y ffmpeg python3-pyqt5 python3-xlib xinput pulseaudio-utils psmisc
import os, re, sys, json, time, math, struct, shutil, signal, subprocess, datetime, threading

from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtCore import Qt

try:
    from Xlib import display as xdisplay, X, XK
    HAVE_XLIB = True
except Exception:
    HAVE_XLIB = False

APP = "StingerCam"
CFG_DIR = os.path.expanduser("~/.config/stingercam")
CFG_FILE = os.path.join(CFG_DIR, "config.json")
DISP = os.environ.get("DISPLAY", ":0.0")
DONATE_URL = "https://buy.stripe.com/cNi5kD3wE9Vlb6CbqG4ko00"

ACTIONS = ["start", "stop", "pause", "screenshot", "snapshot"]

DEFAULTS = {
    "outdir": "~/Videos/StingerCam",
    "fps": 30, "crf": 20, "preset": "ultrafast",
    "region": "full", "custom_region": [0, 0, 1280, 720],
    "audio_system": True, "audio_mic": True,
    "system_src": "auto", "mic_src": "auto",
    "webcam": False, "webcam_dev": "auto",
    "webcam_size": [320, 180], "webcam_pos": "bottom-right",
    "clicks": True, "click_color": "#00f5d4", "click_size": 60,
    "countdown": 3,
    "hotkeys": {"start": "Ctrl+Alt+R", "stop": "Ctrl+Alt+S", "pause": "Ctrl+Alt+P",
                "screenshot": "Ctrl+Alt+X", "snapshot": "Ctrl+Alt+C"},
}

QSS = """
* { font-family: "DejaVu Sans", sans-serif; }
QMainWindow, QDialog {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #070812, stop:0.5 #0c0f24, stop:1 #140a26);
}
QWidget { color: #eaf2ff; font-size: 12px; }
QPushButton {
    background: #141836;
    border: 1px solid #2c3466;
    border-radius: 8px;
    padding: 10px 16px;
    color: #dce7ff;
    letter-spacing: 1px;
    font-weight: bold;
}
QPushButton:hover {
    background: #1d2350;
    border-color: #00f5d4;
    color: #ffffff;
}
QPushButton:pressed {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00f5d4, stop:1 #9b5de5);
    color: #060812;
}
QPushButton:disabled {
    color: #4b5378;
    border-color: #1b2040;
    background: #0b0e1e;
}
QPushButton#rec {
    background: #0a241c;
    border: 1px solid #00f5a0;
    color: #00f5a0;
}
QPushButton#rec:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #00f5a0, stop:1 #00d9f5);
    color: #05070f;
}
QPushButton#stop {
    background: #260b18;
    border: 1px solid #ff2a85;
    color: #ff2a85;
}
QPushButton#stop:hover {
    background: #ff2a85;
    color: #12030a;
}
QPushButton#donate {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ff2a85, stop:1 #ffbe0b);
    border: none;
    border-radius: 14px;
    color: #080510;
    font-weight: bold;
    letter-spacing: 1px;
    padding: 8px 18px;
}
QPushButton#donate:hover {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #ffbe0b, stop:1 #00f5d4);
    color: #05070f;
}
QLabel#title {
    color: #00f5d4;
    font-size: 24px;
    font-weight: bold;
    letter-spacing: 8px;
}
QLabel#sub {
    color: #7b6cf6;
    letter-spacing: 3px;
    font-size: 10px;
    font-weight: bold;
}
QLabel#rec {
    padding: 5px 14px;
    border-radius: 12px;
    font-weight: bold;
    letter-spacing: 2px;
    background: #151936;
    border: 1px solid #2c3466;
    color: #9aa6d1;
}
QLabel#stat { color: #8b97c2; }
QLabel#clock {
    color: #00f5d4;
    font-family: "DejaVu Sans Mono", monospace;
    font-size: 14px;
    font-weight: bold;
    background: #0f1226;
    border: 1px solid #252b54;
    border-radius: 8px;
    padding: 4px 12px;
}
QLineEdit, QSpinBox, QComboBox, QDoubleSpinBox {
    background: #0b0e1e;
    border: 1px solid #252b54;
    border-radius: 6px;
    padding: 6px 10px;
    color: #eaf2ff;
    min-height: 18px;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border-color: #00f5d4; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox::down-arrow { width: 10px; height: 10px; }
QComboBox QAbstractItemView {
    background: #0b0e1e;
    color: #eaf2ff;
    border: 1px solid #00f5d4;
    selection-background-color: #00f5d4;
    selection-color: #05070f;
    outline: 0;
}
QCheckBox { spacing: 8px; color: #dce7ff; }
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #39427a;
    border-radius: 4px;
    background: #0b0e1e;
}
QCheckBox::indicator:checked {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #00f5d4, stop:1 #9b5de5);
    border-color: #00f5d4;
}
QTabWidget::pane {
    border: 1px solid #252b54;
    border-radius: 8px;
    background: #0c0f22;
}
QTabBar::tab {
    background: #0c0f22;
    border: 1px solid #252b54;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 8px 16px;
    min-width: 86px;
    color: #7f8bb5;
    font-weight: bold;
}
QTabBar::tab:selected {
    color: #00f5d4;
    background: #151936;
    border-color: #00f5d4;
}
QPlainTextEdit {
    background: #04050c;
    border: 1px solid #1a1f3d;
    border-radius: 8px;
    color: #7dd3fc;
    font-family: "DejaVu Sans Mono", monospace;
    font-size: 10px;
    padding: 6px;
}
QScrollBar:vertical { background: #070812; width: 10px; border-radius: 5px; }
QScrollBar::handle:vertical { background: #2c3466; border-radius: 5px; }
QToolTip {
    background: #151936;
    color: #00f5d4;
    border: 1px solid #00f5d4;
    border-radius: 4px;
    padding: 4px;
}
"""


def cfg_load():
    os.makedirs(CFG_DIR, exist_ok=True)
    c = json.loads(json.dumps(DEFAULTS))
    try:
        with open(CFG_FILE) as f:
            d = json.load(f)
        for k, v in d.items():
            if k in c and isinstance(c[k], dict) and isinstance(v, dict):
                c[k].update(v)
            else:
                c[k] = v
    except Exception:
        pass
    if pulse_available():
        for key in ("mic_src", "system_src"):
            val = c.get(key, "auto")
            if isinstance(val, str) and (val.startswith("plughw:") or val.startswith("hw:")):
                c[key] = "auto"
    if c.get("webcam_dev") in (None, "", "auto"):
        c["webcam_dev"] = find_v4l2_capture_device() or "/dev/video0"
    return c


def cfg_save(c):
    os.makedirs(CFG_DIR, exist_ok=True)
    with open(CFG_FILE, "w") as f:
        json.dump(c, f, indent=2)


def which(n):
    return shutil.which(n)


def even(n):
    n = int(n)
    return n if n % 2 == 0 else n - 1


def pulse_available():
    if not which("pactl"):
        return False
    try:
        return subprocess.run(["pactl", "info"], capture_output=True, timeout=3).returncode == 0
    except Exception:
        return False


def pulse_sources():
    if not which("pactl"):
        return []
    try:
        out = subprocess.run(["pactl", "list", "short", "sources"],
                             capture_output=True, text=True, timeout=4).stdout
    except Exception:
        return []
    res = []
    for ln in out.splitlines():
        parts = ln.split()
        if len(parts) >= 2:
            name = parts[1].strip()
            if name and name not in res:
                res.append(name)
    return res


def default_sink_monitor():
    if pulse_available():
        try:
            ds = subprocess.run(["pactl", "get-default-sink"],
                                capture_output=True, text=True, timeout=3).stdout.strip()
            if ds:
                return ds + ".monitor"
        except Exception:
            pass
        return "@DEFAULT_MONITOR@"
    return ""


def default_mic_source():
    if pulse_available():
        try:
            ds = subprocess.run(["pactl", "get-default-source"],
                                capture_output=True, text=True, timeout=3).stdout.strip()
            if ds:
                return ds
        except Exception:
            pass
        return "default"
    alsa = alsa_capture_devs()
    if alsa:
        return alsa[0]
    return "default"


def alsa_capture_devs():
    devs = []
    if which("arecord"):
        try:
            out = subprocess.run(["arecord", "-l"], capture_output=True, text=True, timeout=4).stdout
            for ln in out.splitlines():
                m = re.match(r"card\s+(\d+):\s+\S+\s+\[.*?\],\s+device\s+(\d+):", ln)
                if m:
                    card, dev = m.group(1), m.group(2)
                    name = f"plughw:CARD={card},DEV={dev}"
                    if name not in devs:
                        devs.append(name)
        except Exception:
            pass
    if not devs and os.path.exists("/proc/asound/pcm"):
        try:
            with open("/proc/asound/pcm") as f:
                for ln in f:
                    if "capture" in ln.lower():
                        m = re.match(r"(\d+)-(\d+):", ln)
                        if m:
                            card, dev = int(m.group(1)), int(m.group(2))
                            name = f"plughw:CARD={card},DEV={dev}"
                            if name not in devs:
                                devs.append(name)
        except Exception:
            pass
    return devs


def detect_audio_devices():
    if pulse_available():
        srcs = pulse_sources()
        monitors = [s for s in srcs if s.endswith(".monitor")]
        mics = [s for s in srcs if not s.endswith(".monitor") and not s.startswith("auto_null")]
        if not monitors:
            monitors = ["@DEFAULT_MONITOR@"]
        if not mics:
            mics = ["default"]
        return monitors, mics
    monitors = []
    mics = alsa_capture_devs()
    if not mics:
        mics = ["default"]
    return monitors, mics


def source_protocol(src):
    if not src:
        return None
    if pulse_available():
        return "pulse"
    return "alsa"


def audio_input_args(src):
    if source_protocol(src) == "alsa":
        return ["-thread_queue_size", "2048", "-f", "alsa", "-i", src]
    return ["-thread_queue_size", "2048", "-f", "pulse", "-i", src]


def find_v4l2_capture_device():
    if which("v4l2-ctl"):
        try:
            out = subprocess.run(["v4l2-ctl", "--list-devices"],
                                 capture_output=True, text=True, timeout=4).stdout
            current = None
            for ln in out.splitlines():
                if ln.strip() and not ln.startswith(("\t", " ")):
                    current = ln.strip()
                elif current and ("capture" in current.lower() or "video" in current.lower()):
                    path = ln.strip()
                    if path.startswith("/dev/video") and os.path.exists(path):
                        return path
        except Exception:
            pass
    candidates = sorted([f"/dev/video{i}" for i in range(10) if os.path.exists(f"/dev/video{i}")],
                        key=lambda x: int(x.replace("/dev/video", "")))
    evens = [c for c in candidates if int(c.replace("/dev/video", "")) % 2 == 0]
    return (evens[0] if evens else (candidates[0] if candidates else None))


def v4l2_supports_mjpeg(dev):
    if not which("v4l2-ctl"):
        return False
    try:
        out = subprocess.run(["v4l2-ctl", "-d", dev, "--list-formats"],
                             capture_output=True, text=True, timeout=3).stdout
        return "MJPG" in out or "MJPEG" in out.upper()
    except Exception:
        return False


def pointer_pos():
    try:
        d = xdisplay.Display()
        r = d.screen().root.query_pointer()
        return r.root_x, r.root_y
    except Exception:
        return 0, 0


def release_webcam(skip_pids=None):
    skip = set(skip_pids or [])
    killed = []
    for i in range(10):
        dev = f"/dev/video{i}"
        if not os.path.exists(dev):
            continue
        try:
            r = subprocess.run(["fuser", dev], capture_output=True, text=True, timeout=2)
            for tok in r.stdout.replace("\n", " ").split():
                try:
                    pid = int(tok)
                    if pid in skip:
                        continue
                    os.kill(pid, signal.SIGTERM)
                    killed.append(pid)
                except Exception:
                    pass
        except Exception:
            pass
    return killed


def cleanup_orphan_ffmpeg():
    try:
        r = subprocess.run(["pgrep", "-af", "ffmpeg"],
                           capture_output=True, text=True, timeout=2)
        for line in r.stdout.splitlines():
            low = line.lower()
            if "v4l2" in low or "x11grab" in low:
                try:
                    pid = int(line.split()[0])
                    os.kill(pid, signal.SIGTERM)
                except Exception:
                    pass
    except Exception:
        pass


def grab_virtual_desktop():
    primary = QtWidgets.QApplication.primaryScreen()
    vs = primary.virtualGeometry()
    screens = QtWidgets.QApplication.screens()
    if len(screens) == 1:
        try:
            shot = primary.grabWindow(0)
            if not shot.isNull():
                if shot.width() != vs.width() or shot.height() != vs.height():
                    shot = shot.scaled(vs.size(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
                return shot, vs
        except Exception:
            pass
        return None, vs
    pm = QtGui.QPixmap(vs.width(), vs.height())
    pm.fill(QtGui.QColor("#0a0a18"))
    painter = QtGui.QPainter(pm)
    try:
        for screen in screens:
            try:
                sshot = screen.grabWindow(0)
                if not sshot.isNull():
                    sg = screen.geometry()
                    painter.drawPixmap(sg.x() - vs.x(), sg.y() - vs.y(), sshot)
            except Exception:
                pass
    except Exception:
        pass
    painter.end()
    return pm, vs


def probe_segment(path):
    """Return dict with w,h,fps,has_audio,dur or None."""
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height,r_frame_rate:format=duration",
             "-of", "json", path],
            capture_output=True, text=True, timeout=15)
        d = json.loads(r.stdout or "{}")
        st = (d.get("streams") or [{}])[0]
        w = int(st.get("width", 0))
        h = int(st.get("height", 0))
        fr = st.get("r_frame_rate", "30/1")
        try:
            num, den = fr.split("/")
            fps = float(num) / float(den) if float(den) != 0 else 30.0
        except Exception:
            fps = 30.0
        dur = float((d.get("format") or {}).get("duration", 0) or 0)
        ra = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a",
             "-show_entries", "stream=index", "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=15)
        has_a = bool(ra.stdout.strip())
        if w <= 0 or h <= 0:
            return None
        return {"w": w, "h": h, "fps": fps, "has_audio": has_a, "dur": dur}
    except Exception:
        return None


# ============================================================
# RegionPicker - reliable fullscreen selection overlay
# ============================================================
class RegionPicker(QtWidgets.QWidget):
    done = QtCore.pyqtSignal(object)

    def __init__(self, bg_pixmap, vs):
        flags = Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        super().__init__(None, flags)
        self.vs = vs
        self.bg = bg_pixmap
        self.start_local = None
        self.cur_local = None
        self.result_global = None
        self.has_result = False
        self._emitted = False
        self._kb_grabbed = False
        self._mouse = QtCore.QPoint(0, 0)

        self.setCursor(Qt.CrossCursor)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setGeometry(vs)
        self.setWindowTitle("StingerCam - Select Region")

    def start_picker(self):
        self.setGeometry(self.vs)
        self.show()
        self.raise_()
        self.activateWindow()
        self.setFocus()
        QtCore.QTimer.singleShot(50, self._enforce)
        QtCore.QTimer.singleShot(150, self._enforce)

    def _enforce(self):
        try:
            if not self.isVisible():
                return
            self.setGeometry(self.vs)
            self.raise_()
            self.activateWindow()
            self.setFocus()
            if not self._kb_grabbed:
                self.grabKeyboard()
                self._kb_grabbed = True
        except Exception:
            pass

    def _finish(self, rect_or_none):
        if self._emitted:
            return
        self._emitted = True
        if rect_or_none is not None:
            self.result_global = rect_or_none
            self.has_result = True
        else:
            self.has_result = False
        try:
            if self._kb_grabbed:
                self.releaseKeyboard()
                self._kb_grabbed = False
        except Exception:
            pass
        self.close()
        try:
            self.done.emit(self.result_global if self.has_result else None)
        except Exception:
            pass

    def closeEvent(self, e):
        if not self._emitted:
            self._finish(None)
        else:
            try:
                if self._kb_grabbed:
                    self.releaseKeyboard()
                    self._kb_grabbed = False
            except Exception:
                pass
        e.accept()

    def paintEvent(self, e):
        try:
            self._paint(e)
        except Exception:
            pass

    def _paint(self, e):
        p = QtGui.QPainter(self)
        full = self.rect()

        if self.bg is not None and not self.bg.isNull():
            p.drawPixmap(full, self.bg)
        else:
            p.fillRect(full, QtGui.QColor("#0a0a18"))

        cx, cy = self._mouse.x(), self._mouse.y()
        if 0 <= cx < self.width() and 0 <= cy < self.height():
            pen = QtGui.QPen(QtGui.QColor(0, 245, 212, 150), 1, Qt.DashLine)
            p.setPen(pen)
            p.drawLine(0, cy, self.width(), cy)
            p.drawLine(cx, 0, cx, self.height())

        if self.start_local is not None and self.cur_local is not None:
            r = QtCore.QRect(self.start_local, self.cur_local).normalized()
            if r.width() < 2:
                r.setWidth(2)
            if r.height() < 2:
                r.setHeight(2)

            overlay = QtGui.QColor(4, 6, 18, 190)
            p.fillRect(0, 0, self.width(), r.top(), overlay)
            p.fillRect(0, r.bottom() + 1, self.width(),
                       self.height() - r.bottom() - 1, overlay)
            p.fillRect(0, r.top(), r.left(), r.height(), overlay)
            p.fillRect(r.right() + 1, r.top(),
                       self.width() - r.right() - 1, r.height(), overlay)

            p.setBrush(Qt.NoBrush)
            p.setPen(QtGui.QPen(QtGui.QColor("#000000"), 7))
            p.drawRect(r)
            p.setPen(QtGui.QPen(QtGui.QColor("#00ffcc"), 4))
            p.drawRect(r)

            hs = 18
            for hx, hy in [(r.left(), r.top()), (r.right(), r.top()),
                           (r.left(), r.bottom()), (r.right(), r.bottom())]:
                p.fillRect(hx - hs // 2, hy - hs // 2, hs, hs,
                           QtGui.QColor("#00ffcc"))
                p.setPen(QtGui.QPen(QtGui.QColor("#000000"), 2))
                p.drawRect(hx - hs // 2, hy - hs // 2, hs, hs)

            gx = self.vs.x() + r.left()
            gy = self.vs.y() + r.top()
            text = f"{r.width()} × {r.height()} px   @  ({gx}, {gy})"
            p.setFont(QtGui.QFont("DejaVu Sans", 16, QtGui.QFont.Bold))
            fm = p.fontMetrics()
            tw = fm.horizontalAdvance(text) + 30
            th = fm.height() + 16
            lx = max(8, min(r.left(), self.width() - tw - 8))
            ly = r.top() - th - 10
            if ly < 75:
                ly = r.bottom() + 10
            ly = max(75, min(ly, self.height() - th - 8))

            p.fillRect(lx, ly, tw, th, QtGui.QColor(6, 8, 22, 240))
            p.setPen(QtGui.QPen(QtGui.QColor("#00ffcc"), 2))
            p.drawRect(lx, ly, tw, th)
            p.setPen(QtGui.QColor("#00ffcc"))
            p.drawText(lx + 15, ly + fm.ascent() + 8, text)
        else:
            p.fillRect(full, QtGui.QColor(4, 6, 18, 165))
            cw, ch = 620, 190
            cx1 = (self.width() - cw) // 2
            cy1 = (self.height() - ch) // 2
            p.fillRect(cx1, cy1, cw, ch, QtGui.QColor(10, 13, 32, 240))
            p.setPen(QtGui.QPen(QtGui.QColor("#00ffcc"), 3))
            p.drawRect(cx1, cy1, cw, ch)

            p.setPen(QtGui.QColor("#00ffcc"))
            p.setFont(QtGui.QFont("DejaVu Sans", 22, QtGui.QFont.Bold))
            p.drawText(cx1, cy1 + 20, cw, 45, Qt.AlignCenter,
                       "DRAG A BOX TO SELECT RECORDING REGION")

            p.setPen(QtGui.QColor("#eaf2ff"))
            p.setFont(QtGui.QFont("DejaVu Sans", 12))
            p.drawText(cx1, cy1 + 72, cw, 80, Qt.AlignCenter,
                       "Click and drag with left mouse button to draw your capture area.\n"
                       "Release mouse to confirm • Press ESC or Right-Click to cancel.")

        bh = 54
        p.fillRect(0, 0, self.width(), bh, QtGui.QColor(10, 13, 32, 245))
        p.setPen(QtGui.QPen(QtGui.QColor("#00ffcc"), 2))
        p.drawLine(0, bh, self.width(), bh)

        p.setPen(QtGui.QColor("#00ffcc"))
        p.setFont(QtGui.QFont("DejaVu Sans", 13, QtGui.QFont.Bold))
        if self.start_local is not None and self.cur_local is not None:
            r = QtCore.QRect(self.start_local, self.cur_local).normalized()
            banner = (f"DRAGGING SELECTION:  {r.width()} × {r.height()} px   |   "
                      f"RELEASE TO CONFIRM   |   ESC / RIGHT-CLICK TO CANCEL")
        else:
            banner = ("STINGERCAM REGION PICKER   •   CLICK & DRAG TO SELECT   •   "
                      "ESC / RIGHT-CLICK TO CANCEL")
        p.drawText(0, 0, self.width(), bh, Qt.AlignCenter, banner)

        sh = 34
        p.fillRect(0, self.height() - sh, self.width(), sh, QtGui.QColor(10, 13, 32, 235))
        p.setPen(QtGui.QPen(QtGui.QColor("#252b54"), 1))
        p.drawLine(0, self.height() - sh, self.width(), self.height() - sh)
        p.setPen(QtGui.QColor("#8b97c2"))
        p.setFont(QtGui.QFont("DejaVu Sans Mono", 11))
        gx = self.vs.x() + cx
        gy = self.vs.y() + cy
        p.drawText(16, self.height() - sh, self.width() - 32, sh,
                   Qt.AlignVCenter | Qt.AlignLeft,
                   f"Cursor: ({gx}, {gy})    Screen: {self.vs.width()}×{self.vs.height()}")
        p.end()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.start_local = e.pos()
            self.cur_local = e.pos()
            self._mouse = e.pos()
            self.update()
        elif e.button() == Qt.RightButton:
            self._finish(None)

    def mouseMoveEvent(self, e):
        self._mouse = e.pos()
        if self.start_local is not None:
            self.cur_local = e.pos()
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.start_local is not None and self.cur_local is not None:
            r = QtCore.QRect(self.start_local, self.cur_local).normalized()
            if r.width() >= 16 and r.height() >= 16:
                gp = self.mapToGlobal(r.topLeft())
                global_rect = QtCore.QRect(gp.x(), gp.y(), r.width(), r.height())
                self._finish(global_rect)
            else:
                self.start_local = None
                self.cur_local = None
                self.update()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self._finish(None)


class AudioMeter(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(20)
        self.setSizePolicy(QtWidgets.QSizePolicy.Expanding, QtWidgets.QSizePolicy.Fixed)
        self.level = 0.0
        self.peak = 0.0
        self.target = 0.0
        self.t = QtCore.QTimer(self)
        self.t.setInterval(33)
        self.t.timeout.connect(self.tick)

    def set_level(self, v):
        self.target = max(0.0, min(100.0, float(v)))
        if self.target > self.peak:
            self.peak = self.target
        if not self.t.isActive():
            self.t.start()

    def tick(self):
        old = (int(self.level), int(self.peak))
        self.level += (self.target - self.level) * 0.38
        self.peak = max(self.level, self.peak - 1.6)
        if self.target == 0 and self.level < 0.2:
            self.level = 0.0
        if self.level < 0.2 and self.peak <= 0.4 and self.target == 0:
            self.level = 0.0
            self.peak = 0.0
            self.t.stop()
            self.update()
            return
        if (int(self.level), int(self.peak)) != old:
            self.update()

    def paintEvent(self, e):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        r = self.rect().adjusted(0, 0, -1, -1)
        p.setPen(QtGui.QPen(QtGui.QColor("#252b54"), 1))
        p.setBrush(QtGui.QColor("#0b0e1e"))
        p.drawRoundedRect(r, 8, 8)
        inner = r.adjusted(2, 2, -2, -2)
        if inner.width() <= 0 or inner.height() <= 0:
            return
        p.setPen(QtGui.QPen(QtGui.QColor("#1a1f3d"), 1))
        for i in range(1, 10):
            x = inner.left() + int(inner.width() * i / 10.0)
            p.drawLine(x, inner.top() + 2, x, inner.bottom() - 2)
        w = int(inner.width() * self.level / 100.0)
        if w > 0:
            grad = QtGui.QLinearGradient(inner.left(), 0, inner.right(), 0)
            grad.setColorAt(0.0, QtGui.QColor("#00f5d4"))
            grad.setColorAt(0.55, QtGui.QColor("#9b5de5"))
            grad.setColorAt(0.85, QtGui.QColor("#ffbe0b"))
            grad.setColorAt(1.0, QtGui.QColor("#ff2a85"))
            p.setPen(Qt.NoPen)
            p.setBrush(grad)
            p.drawRoundedRect(inner.left(), inner.top(), w, inner.height(), 6, 6)
        pw = int(inner.width() * self.peak / 100.0)
        if self.peak > 0.5:
            p.setPen(QtGui.QPen(QtGui.QColor("#ffffff"), 2))
            x = inner.left() + min(inner.width() - 1, pw)
            p.drawLine(x, inner.top() + 1, x, inner.bottom() - 1)


class MicMonitor(QtCore.QThread):
    level = QtCore.pyqtSignal(int)
    status = QtCore.pyqtSignal(str)

    def __init__(self, src, proto):
        super().__init__()
        self.src = src
        self.proto = proto
        self.run_flag = True
        self.proc = None
        self._last_emit = 0.0

    def _cmd(self):
        if self.proto == "pulse":
            if which("parec"):
                dev = self.src
                if dev in ("@DEFAULT_SOURCE@", "default", ""):
                    dev = "@DEFAULT_SOURCE@"
                return ["parec", "--device", dev, "--format=s16le",
                        "--rate=16000", "--channels=1", "--latency-msec=20"]
            return ["ffmpeg", "-hide_banner", "-loglevel", "error",
                    "-f", "pulse", "-i", self.src,
                    "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
        if which("arecord"):
            return ["arecord", "-q", "-D", self.src,
                    "-f", "S16_LE", "-r", "16000", "-c", "1", "-t", "raw"]
        return ["ffmpeg", "-hide_banner", "-loglevel", "error",
                "-f", "alsa", "-i", self.src,
                "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]

    def run(self):
        cmd = self._cmd()
        try:
            self.proc = subprocess.Popen(cmd,
                                         stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL,
                                         bufsize=0)
        except Exception:
            self.status.emit("MIC ERR")
            return
        self.status.emit("LIVE")
        buf = b""
        try:
            while self.run_flag:
                try:
                    data = self.proc.stdout.read(1600)
                except Exception:
                    break
                if not data:
                    break
                buf += data
                n = (len(buf) // 2) * 2
                if n == 0:
                    continue
                raw = buf[:n]
                buf = buf[n:]
                count = n // 2
                try:
                    samples = struct.unpack("<" + str(count) + "h", raw)
                except Exception:
                    continue
                sumsq = 0
                for s in samples:
                    sumsq += s * s
                rms = math.sqrt(sumsq / count) if count else 0.0
                if rms < 1.0:
                    lvl = 0
                else:
                    db = 20.0 * math.log10(rms / 32768.0)
                    lvl = int(max(0, min(100, (db + 45.0) * (100.0 / 40.0))))
                now = time.time()
                if now - self._last_emit >= 0.03:
                    try:
                        self.level.emit(lvl)
                    except Exception:
                        break
                    self._last_emit = now
        except Exception:
            pass
        finally:
            try:
                if self.proc:
                    self.proc.terminate()
                    try:
                        self.proc.wait(timeout=0.5)
                    except Exception:
                        self.proc.kill()
            except Exception:
                pass
            if self.run_flag:
                try:
                    self.status.emit("MIC ERR")
                except Exception:
                    pass

    def halt(self):
        self.run_flag = False
        try:
            if self.proc:
                self.proc.terminate()
        except Exception:
            pass


class ClickOverlay(QtWidgets.QWidget):
    def __init__(self, color, size):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                         Qt.Tool | Qt.WindowTransparentForInput | Qt.X11BypassWindowManagerHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.col = QtGui.QColor(color)
        self.base = size
        self.rip = []
        self.t = QtCore.QTimer(self)
        self.t.setInterval(33)
        self.t.timeout.connect(self.tick)

    def set_color(self, color):
        try:
            self.col = QtGui.QColor(color)
        except Exception:
            pass

    def set_size(self, size):
        try:
            self.base = int(size)
        except Exception:
            pass

    def burst(self, x, y, btn):
        try:
            if not self.isVisible():
                self.show()
                self.raise_()
            col = QtGui.QColor(self.col) if btn == 1 else QtGui.QColor("#ff2a85")
            self.rip.append({
                "x": float(x), "y": float(y),
                "t0": time.time(),
                "life": 0.5 if btn == 1 else 0.7,
                "r": self.base,
                "col": col,
            })
            if not self.t.isActive():
                self.t.start()
            self.update()
        except Exception:
            pass

    def _calc_rect(self):
        rect = QtCore.QRect()
        for r in self.rip:
            rad = r["r"] * 2.0 + 12
            rect = rect.united(QtCore.QRect(int(r["x"] - rad),
                                            int(r["y"] - rad),
                                            int(rad * 2), int(rad * 2)))
        return rect

    def tick(self):
        try:
            now = time.time()
            old_rect = self._calc_rect()
            self.rip = [r for r in self.rip if now - r["t0"] < r["life"]]
            if not self.rip:
                self.t.stop()
                if not old_rect.isNull():
                    self.update(old_rect)
                QtCore.QTimer.singleShot(30, self._maybe_hide)
                return
            new_rect = self._calc_rect()
            dirty = old_rect.united(new_rect)
            self.update(dirty)
        except Exception:
            pass

    def _maybe_hide(self):
        try:
            if not self.rip and self.isVisible():
                self.hide()
        except Exception:
            pass

    def paintEvent(self, e):
        if not self.rip:
            return
        try:
            p = QtGui.QPainter(self)
            p.setRenderHint(QtGui.QPainter.Antialiasing)
            now = time.time()
            for r in self.rip:
                life = max(0.001, r["life"])
                a = max(0.0, 1.0 - (now - r["t0"]) / life)
                rad = r["r"] * 0.3 + r["r"] * 1.5 * (1 - a)
                c = QtGui.QColor(r["col"])
                c.setAlphaF(a * 0.9)
                p.setPen(QtGui.QPen(c, 3))
                p.setBrush(Qt.NoBrush)
                p.drawEllipse(QtCore.QPointF(r["x"], r["y"]), rad, rad)
                c2 = QtGui.QColor(r["col"])
                c2.setAlphaF(a)
                p.setBrush(c2)
                p.setPen(Qt.NoPen)
                p.drawEllipse(QtCore.QPointF(r["x"], r["y"]), 3.5, 3.5)
            p.end()
        except Exception:
            pass


class ClickWatcher(QtCore.QThread):
    clicked = QtCore.pyqtSignal(int, int, int)

    def __init__(self):
        super().__init__()
        self.proc = None
        self.run_flag = True

    def run(self):
        if not which("xinput"):
            return
        try:
            self.proc = subprocess.Popen(
                ["xinput", "test-xi2", "--root"],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True
            )
            current_type = None
            current_detail = None
            current_coords = None
            for line in self.proc.stdout:
                if not self.run_flag:
                    break
                line = line.strip()
                if not line:
                    continue
                if line.startswith("EVENT type"):
                    current_detail = None
                    current_coords = None
                    if "ButtonPress" in line or "button press" in line.lower():
                        current_type = "ButtonPress"
                    else:
                        current_type = None
                elif current_type == "ButtonPress":
                    if line.startswith("detail:"):
                        try:
                            current_detail = int(line.split(":")[1].strip())
                        except Exception:
                            pass
                    elif line.startswith("root:"):
                        try:
                            coords = line.split(":")[1].strip()
                            x, y = coords.split("/")
                            current_coords = (float(x), float(y))
                        except Exception:
                            pass
                    if current_detail is not None and current_coords is not None:
                        try:
                            self.clicked.emit(int(current_coords[0]),
                                              int(current_coords[1]),
                                              current_detail)
                        except Exception:
                            pass
                        current_detail = None
                        current_coords = None
        except Exception:
            pass
        finally:
            try:
                if self.proc:
                    self.proc.terminate()
                    try:
                        self.proc.wait(timeout=0.5)
                    except Exception:
                        self.proc.kill()
            except Exception:
                pass

    def halt(self):
        self.run_flag = False
        try:
            if self.proc:
                self.proc.terminate()
        except Exception:
            pass


class HotkeyThread(QtCore.QThread):
    fired = QtCore.pyqtSignal(str)
    MODS = {"ctrl": X.ControlMask, "alt": X.Mod1Mask,
            "shift": X.ShiftMask, "super": X.Mod4Mask} if HAVE_XLIB else {}

    def __init__(self, mapping):
        super().__init__()
        self.map = mapping
        self.run_flag = True

    def run(self):
        if not HAVE_XLIB:
            return
        try:
            d = xdisplay.Display()
            root = d.screen().root
            kc = {}
            for act, combo in self.map.items():
                raw = [p.strip() for p in combo.split("+") if p.strip()]
                if not raw:
                    continue
                mask = 0
                for p in raw[:-1]:
                    mask |= self.MODS.get(p.lower(), 0)
                keyname = raw[-1]
                sym = XK.string_to_keysym(keyname)
                if not sym:
                    sym = XK.string_to_keysym(keyname.lower())
                if not sym:
                    sym = XK.string_to_keysym(keyname.upper())
                code = d.keysym_to_keycode(sym)
                if code:
                    kc[act] = (code, mask)
            prev = set()
            while self.run_flag:
                try:
                    km = d.query_keymap()
                    state = root.query_pointer().mask
                    now = set()
                    for act, (code, mask) in kc.items():
                        if km[code // 8] & (1 << (code % 8)) and (state & mask) == mask:
                            now.add(act)
                    for act in now - prev:
                        try:
                            self.fired.emit(act)
                        except Exception:
                            pass
                    prev = now
                except Exception:
                    break
                time.sleep(0.06)
        except Exception:
            pass

    def stop(self):
        self.run_flag = False


class Countdown(QtWidgets.QWidget):
    def __init__(self):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint |
                         Qt.Tool | Qt.WindowTransparentForInput | Qt.BypassWindowManagerHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.n = 3

    def paintEvent(self, e):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        p.setPen(QtGui.QPen(QtGui.QColor("#00f5d4"), 8))
        f = QtGui.QFont("DejaVu Sans Mono", 150, QtGui.QFont.Bold)
        p.setFont(f)
        p.drawText(self.rect(), Qt.AlignCenter, str(self.n))


class HotkeyEdit(QtWidgets.QLineEdit):
    def __init__(self, val):
        super().__init__(val)
        self.setReadOnly(True)
        self.setPlaceholderText("click, then press keys")

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Control, Qt.Key_Alt, Qt.Key_Shift, Qt.Key_Meta):
            return
        if e.key() == Qt.Key_Backspace:
            self.setText("")
            return
        seq = QtGui.QKeySequence(int(e.modifiers()) | e.key())
        self.setText(seq.toString())


class Settings(QtWidgets.QDialog):
    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.cfg = json.loads(json.dumps(cfg))
        self._result_cfg = None
        self._picker = None
        self.setWindowTitle("STINGERCAM // CONFIG")
        self.setMinimumWidth(680)
        self.setStyleSheet(QSS)
        tabs = QtWidgets.QTabWidget()
        tabs.addTab(self.tab_capture(), "CAPTURE")
        tabs.addTab(self.tab_audio(), "AUDIO")
        tabs.addTab(self.tab_cam(), "WEBCAM")
        tabs.addTab(self.tab_fx(), "FX")
        tabs.addTab(self.tab_keys(), "HOTKEYS")
        tabs.addTab(self.tab_out(), "OUTPUT")
        row = QtWidgets.QHBoxLayout()
        ok = QtWidgets.QPushButton("SAVE")
        ok.setObjectName("rec")
        ok.clicked.connect(self.accept)
        cn = QtWidgets.QPushButton("CANCEL")
        cn.clicked.connect(self.reject)
        row.addStretch()
        row.addWidget(cn)
        row.addWidget(ok)
        lay = QtWidgets.QVBoxLayout(self)
        lay.addWidget(tabs)
        lay.addLayout(row)

    def get_cfg(self):
        return self._result_cfg

    def tab_capture(self):
        w = QtWidgets.QWidget()
        f = QtWidgets.QFormLayout(w)
        self.fps = QtWidgets.QSpinBox()
        self.fps.setRange(10, 120)
        self.fps.setValue(self.cfg["fps"])
        self.crf = QtWidgets.QSpinBox()
        self.crf.setRange(12, 40)
        self.crf.setValue(self.cfg["crf"])

        self.region = QtWidgets.QComboBox()
        self.region.addItems(["full", "custom"])
        self.region.setCurrentText(self.cfg["region"])
        self.region.currentTextChanged.connect(self._on_region_mode_changed)

        self.region_info = QtWidgets.QLabel("")
        self.region_info.setObjectName("stat")

        cr = self.cfg.get("custom_region", [0, 0, 1280, 720])
        self.reg_x = QtWidgets.QSpinBox()
        self.reg_x.setRange(0, 16384)
        self.reg_x.setValue(int(cr[0]))
        self.reg_y = QtWidgets.QSpinBox()
        self.reg_y.setRange(0, 16384)
        self.reg_y.setValue(int(cr[1]))
        self.reg_w = QtWidgets.QSpinBox()
        self.reg_w.setRange(16, 16384)
        self.reg_w.setValue(int(cr[2]))
        self.reg_h = QtWidgets.QSpinBox()
        self.reg_h.setRange(16, 16384)
        self.reg_h.setValue(int(cr[3]))

        self.reg_x.valueChanged.connect(self._on_spin_changed)
        self.reg_y.valueChanged.connect(self._on_spin_changed)
        self.reg_w.valueChanged.connect(self._on_spin_changed)
        self.reg_h.valueChanged.connect(self._on_spin_changed)

        coords_row = QtWidgets.QHBoxLayout()
        coords_row.addWidget(QtWidgets.QLabel("X"))
        coords_row.addWidget(self.reg_x)
        coords_row.addWidget(QtWidgets.QLabel("Y"))
        coords_row.addWidget(self.reg_y)
        coords_row.addWidget(QtWidgets.QLabel("W"))
        coords_row.addWidget(self.reg_w)
        coords_row.addWidget(QtWidgets.QLabel("H"))
        coords_row.addWidget(self.reg_h)

        pick = QtWidgets.QPushButton("SELECT REGION ON SCREEN (DRAG A BOX)")
        pick.setObjectName("rec")
        pick.clicked.connect(self.pick_region)

        self.cd = QtWidgets.QSpinBox()
        self.cd.setRange(0, 10)
        self.cd.setValue(self.cfg["countdown"])

        f.addRow("Frame rate", self.fps)
        f.addRow("Quality (lower = better)", self.crf)
        f.addRow("Region mode", self.region)
        f.addRow("Custom X / Y / W / H", coords_row)
        f.addRow("Selected", self.region_info)
        f.addRow("", pick)
        f.addRow("Countdown seconds", self.cd)

        note = QtWidgets.QLabel(
            "TIP: You can change the region, FPS, quality, webcam or audio WHILE RECORDING. "
            "Press SAVE and the capture hot-swaps live to the new region (segments are merged "
            "into one final MP4 automatically when you press STOP)."
        )
        note.setObjectName("stat")
        note.setWordWrap(True)
        f.addRow(note)

        self._update_region_info()
        return w

    def _on_spin_changed(self):
        if self.region.currentText() != "custom":
            self.region.blockSignals(True)
            self.region.setCurrentText("custom")
            self.region.blockSignals(False)
        self._update_region_info()

    def _on_region_mode_changed(self, text):
        if text == "full":
            vs = QtWidgets.QApplication.primaryScreen().virtualGeometry()
            self.reg_x.blockSignals(True)
            self.reg_y.blockSignals(True)
            self.reg_w.blockSignals(True)
            self.reg_h.blockSignals(True)
            self.reg_x.setValue(vs.x())
            self.reg_y.setValue(vs.y())
            self.reg_w.setValue(vs.width())
            self.reg_h.setValue(vs.height())
            self.reg_x.blockSignals(False)
            self.reg_y.blockSignals(False)
            self.reg_w.blockSignals(False)
            self.reg_h.blockSignals(False)
        self._update_region_info()

    def _update_region_info(self):
        if self.region.currentText() == "full":
            vs = QtWidgets.QApplication.primaryScreen().virtualGeometry()
            self.region_info.setText(f"full screen ({vs.width()}×{vs.height()})")
        else:
            x = self.reg_x.value()
            y = self.reg_y.value()
            w = even(self.reg_w.value())
            h = even(self.reg_h.value())
            self.region_info.setText(f"{w}×{h}  @  ({x},{y})")

    def pick_region(self):
        self.hide()
        QtCore.QTimer.singleShot(300, self._do_pick)

    def _do_pick(self):
        try:
            bg, vs = grab_virtual_desktop()
            p = RegionPicker(bg, vs)
            p.done.connect(self._got_region)
            self._picker = p
            p.start_picker()
            QtCore.QTimer.singleShot(300000, lambda: self._safe_close(p))
        except Exception as e:
            self._picker = None
            self.show()
            self.raise_()
            self.activateWindow()
            try:
                QtWidgets.QMessageBox.warning(
                    self, "Region Picker",
                    f"Could not open picker:\n{e}")
            except Exception:
                pass

    def _safe_close(self, p):
        try:
            if self._picker is p and p.isVisible():
                p._finish(None)
        except Exception:
            pass

    def _got_region(self, r):
        self._picker = None
        try:
            self.show()
            self.raise_()
            self.activateWindow()
        except Exception:
            pass
        if r and r.width() > 0 and r.height() > 0:
            ew, eh = even(r.width()), even(r.height())
            self.reg_x.blockSignals(True)
            self.reg_y.blockSignals(True)
            self.reg_w.blockSignals(True)
            self.reg_h.blockSignals(True)
            self.reg_x.setValue(int(r.x()))
            self.reg_y.setValue(int(r.y()))
            self.reg_w.setValue(int(ew))
            self.reg_h.setValue(int(eh))
            self.reg_x.blockSignals(False)
            self.reg_y.blockSignals(False)
            self.reg_w.blockSignals(False)
            self.reg_h.blockSignals(False)
            self.region.setCurrentText("custom")
            self.region_info.setText(f"{ew}×{eh}  @  ({r.x()},{r.y()})")

    def refresh_audio_combos(self):
        monitors, mics = detect_audio_devices()
        cur_sys = self.sys_src.currentText() or self.cfg.get("system_src", "auto")
        cur_mic = self.mic_src.currentText() or self.cfg.get("mic_src", "auto")
        self.sys_src.blockSignals(True)
        self.mic_src.blockSignals(True)
        self.sys_src.clear()
        self.mic_src.clear()
        self.sys_src.addItems(["auto"] + monitors)
        self.mic_src.addItems(["auto"] + mics)
        idx_s = self.sys_src.findText(cur_sys)
        self.sys_src.setCurrentIndex(idx_s if idx_s >= 0 else 0)
        idx_m = self.mic_src.findText(cur_mic)
        self.mic_src.setCurrentIndex(idx_m if idx_m >= 0 else 0)
        self.sys_src.blockSignals(False)
        self.mic_src.blockSignals(False)

    def tab_audio(self):
        w = QtWidgets.QWidget()
        f = QtWidgets.QFormLayout(w)
        self.sys_on = QtWidgets.QCheckBox("Record system / desktop audio")
        self.sys_on.setChecked(self.cfg["audio_system"])
        self.mic_on = QtWidgets.QCheckBox("Record microphone")
        self.mic_on.setChecked(self.cfg["audio_mic"])
        self.sys_src = QtWidgets.QComboBox()
        self.mic_src = QtWidgets.QComboBox()
        self.sys_src.setMinimumWidth(300)
        self.mic_src.setMinimumWidth(300)
        self.refresh_audio_combos()
        btn_ref = QtWidgets.QPushButton("REFRESH DEVICES")
        btn_ref.clicked.connect(self.refresh_audio_combos)
        f.addRow(self.sys_on)
        f.addRow("Monitor source", self.sys_src)
        f.addRow(self.mic_on)
        f.addRow("Microphone", self.mic_src)
        f.addRow("", btn_ref)
        note = QtWidgets.QLabel(
            "PulseAudio/PipeWire sources are preferred. 'auto' uses the system default microphone."
        )
        note.setObjectName("stat")
        note.setWordWrap(True)
        f.addRow(note)
        return w

    def tab_cam(self):
        w = QtWidgets.QWidget()
        f = QtWidgets.QFormLayout(w)
        self.cam_on = QtWidgets.QCheckBox("Enable webcam picture-in-picture")
        self.cam_on.setChecked(self.cfg["webcam"])
        self.cam_dev = QtWidgets.QComboBox()
        devs = [f"/dev/video{i}" for i in range(10) if os.path.exists(f"/dev/video{i}")]
        self.cam_dev.addItems(["auto"] + devs)
        if self.cfg["webcam_dev"] == "auto":
            self.cam_dev.setCurrentText("auto")
        else:
            self.cam_dev.setCurrentText(self.cfg["webcam_dev"])
        self.cam_size = QtWidgets.QComboBox()
        self.cam_size.addItems(["240x135", "320x180", "480x270", "640x360"])
        self.cam_size.setCurrentText("x".join(map(str, self.cfg["webcam_size"])))
        self.cam_pos = QtWidgets.QComboBox()
        self.cam_pos.addItems(["bottom-right", "bottom-left", "top-right", "top-left"])
        self.cam_pos.setCurrentText(self.cfg["webcam_pos"])
        release = QtWidgets.QPushButton("RELEASE WEBCAM (kill stuck processes)")
        release.clicked.connect(self.release_cam)
        f.addRow(self.cam_on)
        f.addRow("Device", self.cam_dev)
        f.addRow("Size", self.cam_size)
        f.addRow("Position", self.cam_pos)
        f.addRow("", release)
        note = QtWidgets.QLabel(
            "If the webcam indicator stays on after a crash, press RELEASE WEBCAM."
        )
        note.setObjectName("stat")
        note.setWordWrap(True)
        f.addRow(note)
        return w

    def release_cam(self):
        killed = release_webcam()
        if killed:
            QtWidgets.QMessageBox.information(
                self, "StingerCam",
                f"Killed {len(killed)} process(es) holding the webcam.")
        else:
            QtWidgets.QMessageBox.information(
                self, "StingerCam",
                "No processes holding the webcam were found.")

    def tab_fx(self):
        w = QtWidgets.QWidget()
        f = QtWidgets.QFormLayout(w)
        self.ck_on = QtWidgets.QCheckBox("Show click ripples in the recording")
        self.ck_on.setChecked(self.cfg["clicks"])
        self.ck_size = QtWidgets.QSpinBox()
        self.ck_size.setRange(20, 200)
        self.ck_size.setValue(self.cfg["click_size"])
        self.ck_col = QtWidgets.QPushButton(self.cfg["click_color"])
        self.ck_col.setStyleSheet(f"background:{self.cfg['click_color']}; color:#04080a;")
        self.ck_col.clicked.connect(self.pick_col)
        f.addRow(self.ck_on)
        f.addRow("Ripple size", self.ck_size)
        f.addRow("Ripple colour", self.ck_col)
        note = QtWidgets.QLabel(
            "Colour / size changes apply live — even while recording."
        )
        note.setObjectName("stat")
        note.setWordWrap(True)
        f.addRow(note)
        return w

    def pick_col(self):
        c = QtWidgets.QColorDialog.getColor(QtGui.QColor(self.cfg["click_color"]), self)
        if c.isValid():
            self.cfg["click_color"] = c.name()
            self.ck_col.setText(c.name())
            self.ck_col.setStyleSheet(f"background:{c.name()}; color:#04080a;")

    def tab_keys(self):
        w = QtWidgets.QWidget()
        f = QtWidgets.QFormLayout(w)
        self.key_edits = {}
        for a in ACTIONS:
            e = HotkeyEdit(self.cfg["hotkeys"].get(a, ""))
            self.key_edits[a] = e
            f.addRow(a.upper(), e)
        note = QtWidgets.QLabel("Backspace clears a binding. Combos work globally.")
        note.setObjectName("stat")
        f.addRow(note)
        return w

    def tab_out(self):
        w = QtWidgets.QWidget()
        f = QtWidgets.QFormLayout(w)
        self.outdir = QtWidgets.QLineEdit(self.cfg["outdir"])
        b = QtWidgets.QPushButton("BROWSE")
        b.clicked.connect(self.browse)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.outdir)
        row.addWidget(b)
        f.addRow("Save folder", row)
        return w

    def browse(self):
        d = QtWidgets.QFileDialog.getExistingDirectory(self, "Output folder",
                                                       os.path.expanduser(self.outdir))
        if d:
            self.outdir.setText(d)

    def accept(self):
        c = self.cfg
        c["fps"] = self.fps.value()
        c["crf"] = self.crf.value()
        mode = self.region.currentText()
        c["region"] = mode
        if mode == "custom":
            c["custom_region"] = [
                int(self.reg_x.value()),
                int(self.reg_y.value()),
                even(max(16, self.reg_w.value())),
                even(max(16, self.reg_h.value())),
            ]
        c["countdown"] = self.cd.value()
        c["audio_system"] = self.sys_on.isChecked()
        c["audio_mic"] = self.mic_on.isChecked()
        c["system_src"] = self.sys_src.currentText() or "auto"
        c["mic_src"] = self.mic_src.currentText() or "auto"
        c["webcam"] = self.cam_on.isChecked()
        c["webcam_dev"] = self.cam_dev.currentText() or "auto"
        c["webcam_size"] = [even(x) for x in self.cam_size.currentText().split("x")]
        c["webcam_pos"] = self.cam_pos.currentText()
        c["clicks"] = self.ck_on.isChecked()
        c["click_size"] = self.ck_size.value()
        c["click_color"] = self.cfg.get("click_color", "#00f5d4")
        c["outdir"] = self.outdir.text()
        for a, e in self.key_edits.items():
            c["hotkeys"][a] = e.text()
        self._result_cfg = c
        super().accept()


class Main(QtWidgets.QMainWindow):
    log_msg = QtCore.pyqtSignal(str)

    def __init__(self):
        super().__init__()
        cleanup_orphan_ffmpeg()

        self.cfg = cfg_load()
        self.proc = None
        self.rec_path = None
        self.segments = []
        self.paused = False
        self.elapsed = 0
        self.overlay = None
        self.watcher = None
        self.cd = None
        self.hotkeys = None
        self.mic_mon = None
        self._settings_dlg = None
        self._stopping = False
        self._swapping = False
        self._audio_plan = []
        self.log_msg.connect(self.say)

        self.setWindowTitle("STINGERCAM")
        self.setMinimumSize(920, 680)
        self.setStyleSheet(QSS)
        self.build()
        self.tick = QtCore.QTimer(self)
        self.tick.setInterval(1000)
        self.tick.timeout.connect(self.on_tick)
        self.prev = QtCore.QTimer(self)
        self.prev.setInterval(900)
        self.prev.timeout.connect(self.preview)
        self.prev.start()
        self.start_hotkeys()
        self.check_deps()
        self.set_status_mode("IDLE")
        self.start_mic_monitor()

    def build(self):
        root = QtWidgets.QWidget()
        self.setCentralWidget(root)
        v = QtWidgets.QVBoxLayout(root)
        v.setContentsMargins(18, 16, 18, 14)
        v.setSpacing(10)

        head = QtWidgets.QHBoxLayout()
        t = QtWidgets.QLabel("STINGERCAM")
        t.setObjectName("title")
        s = QtWidgets.QLabel("KALI // SCREEN + AUDIO + CAM")
        s.setObjectName("sub")
        col = QtWidgets.QVBoxLayout()
        col.setSpacing(0)
        col.addWidget(t)
        col.addWidget(s)
        head.addLayout(col)
        head.addStretch()
        self.b_donate = QtWidgets.QPushButton("♥ DONATE")
        self.b_donate.setObjectName("donate")
        self.b_donate.setCursor(Qt.PointingHandCursor)
        self.b_donate.clicked.connect(self.open_donate)
        head.addWidget(self.b_donate)
        head.addSpacing(10)
        self.dot = QtWidgets.QLabel("IDLE")
        self.dot.setObjectName("rec")
        head.addWidget(self.dot)
        v.addLayout(head)

        self.view = QtWidgets.QLabel("preview")
        self.view.setAlignment(Qt.AlignCenter)
        self.view.setMinimumHeight(330)
        self.view.setStyleSheet(
            "background:#04050c; border:1px solid #252b54; border-radius:10px; color:#39427a;"
        )
        v.addWidget(self.view, 1)

        mrow = QtWidgets.QHBoxLayout()
        mrow.setSpacing(8)
        mlab = QtWidgets.QLabel("MIC MONITOR")
        mlab.setStyleSheet(
            "color:#00f5d4; font-weight:bold; letter-spacing:2px; font-size:10px;"
        )
        self.mic_meter = AudioMeter()
        self.mic_db = QtWidgets.QLabel("— dB")
        self.mic_db.setObjectName("stat")
        self.mic_state = QtWidgets.QLabel("MIC OFF")
        self.mic_state.setStyleSheet("color:#8b97c2; font-weight:bold; letter-spacing:1px;")
        mrow.addWidget(mlab)
        mrow.addWidget(self.mic_meter, 1)
        mrow.addWidget(self.mic_db)
        mrow.addWidget(self.mic_state)
        v.addLayout(mrow)

        bar = QtWidgets.QHBoxLayout()
        bar.setSpacing(8)
        self.b_start = QtWidgets.QPushButton("START")
        self.b_start.setObjectName("rec")
        self.b_start.clicked.connect(self.start_rec)
        self.b_stop = QtWidgets.QPushButton("STOP")
        self.b_stop.setObjectName("stop")
        self.b_stop.clicked.connect(self.stop_rec)
        self.b_stop.setEnabled(False)
        self.b_pause = QtWidgets.QPushButton("PAUSE")
        self.b_pause.clicked.connect(self.pause_rec)
        self.b_pause.setEnabled(False)
        self.b_shot = QtWidgets.QPushButton("SCREENSHOT")
        self.b_shot.clicked.connect(self.screenshot)
        self.b_snap = QtWidgets.QPushButton("SNAPSHOT")
        self.b_snap.clicked.connect(self.snapshot)
        self.b_cfg = QtWidgets.QPushButton("SETTINGS")
        self.b_cfg.clicked.connect(self.settings)
        self.b_open = QtWidgets.QPushButton("FOLDER")
        self.b_open.clicked.connect(self.open_dir)
        for b in (self.b_start, self.b_stop, self.b_pause, self.b_shot,
                  self.b_snap, self.b_cfg, self.b_open):
            bar.addWidget(b)
        v.addLayout(bar)

        foot = QtWidgets.QHBoxLayout()
        self.stat = QtWidgets.QLabel("ready")
        self.stat.setObjectName("stat")
        foot.addWidget(self.stat)
        foot.addStretch()
        self.clock = QtWidgets.QLabel("00:00:00")
        self.clock.setObjectName("clock")
        foot.addWidget(self.clock)
        v.addLayout(foot)

        self.log = QtWidgets.QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setFixedHeight(74)
        v.addWidget(self.log)

    def open_donate(self):
        QtGui.QDesktopServices.openUrl(QtCore.QUrl(DONATE_URL))
        self.say("opening donate link -> " + DONATE_URL)

    def set_status_mode(self, mode):
        if mode == "REC":
            self.dot.setText("● REC")
            self.dot.setStyleSheet(
                "padding:5px 14px; border-radius:12px; font-weight:bold; letter-spacing:2px; "
                "background:#2a0d1f; border:1px solid #ff2a85; color:#ff2a85;"
            )
        elif mode == "PAUSED":
            self.dot.setText("● PAUSED")
            self.dot.setStyleSheet(
                "padding:5px 14px; border-radius:12px; font-weight:bold; letter-spacing:2px; "
                "background:#2a220d; border:1px solid #ffbe0b; color:#ffbe0b;"
            )
        else:
            self.dot.setText("● IDLE")
            self.dot.setStyleSheet(
                "padding:5px 14px; border-radius:12px; font-weight:bold; letter-spacing:2px; "
                "background:#151936; border:1px solid #2c3466; color:#9aa6d1;"
            )

    def show_rec_banner(self):
        w = max(640, self.view.width())
        h = max(330, self.view.height())
        pm = QtGui.QPixmap(w, h)
        pm.fill(QtGui.QColor("#04050c"))
        p = QtGui.QPainter(pm)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        p.setPen(QtGui.QPen(QtGui.QColor("#ff2a85"), 2))
        p.drawRoundedRect(10, 10, w - 20, h - 20, 12, 12)
        p.setBrush(QtGui.QColor("#ff2a85"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QtCore.QPointF(w / 2, h / 2 - 36), 9, 9)
        p.setPen(QtGui.QColor("#ff2a85"))
        f = QtGui.QFont("DejaVu Sans", 18, QtGui.QFont.Bold)
        f.setLetterSpacing(QtGui.QFont.AbsoluteSpacing, 4)
        p.setFont(f)
        p.drawText(QtCore.QRect(0, int(h / 2 - 20), w, 40),
                   Qt.AlignCenter, "LIVE CAPTURE ACTIVE")
        p.setPen(QtGui.QColor("#8b97c2"))
        f2 = QtGui.QFont("DejaVu Sans Mono", 10)
        p.setFont(f2)
        x, y, rw, rh = self.region()
        info = f"{self.cfg['fps']} FPS  |  CRF {self.cfg['crf']}  |  {rw}×{rh} @ ({x},{y})"
        p.drawText(QtCore.QRect(0, int(h / 2 + 24), w, 24), Qt.AlignCenter, info)
        if self.rec_path:
            p.setPen(QtGui.QColor("#00f5d4"))
            p.drawText(QtCore.QRect(0, int(h / 2 + 50), w, 24),
                       Qt.AlignCenter, os.path.basename(self.rec_path))
        p.end()
        self.view.setPixmap(pm)

    def check_deps(self):
        required_miss = []
        if not which("ffmpeg"):
            required_miss.append("ffmpeg")
        if required_miss:
            self.say("REQUIRED missing: " + ", ".join(required_miss) +
                     "  ->  sudo apt install -y " + " ".join(required_miss))
        else:
            self.say("core dependencies present")
        optional_miss = []
        if not which("xinput"):
            optional_miss.append("xinput (click FX)")
        if not HAVE_XLIB:
            optional_miss.append("python3-xlib (hotkeys)")
        if not which("parec"):
            optional_miss.append("parec (mic monitor)")
        if not which("fuser"):
            optional_miss.append("fuser (webcam release)")
        if optional_miss:
            self.say("optional missing: " + ", ".join(optional_miss) +
                     " — install: sudo apt install -y xinput python3-xlib pulseaudio-utils psmisc")

    def say(self, s):
        try:
            self.log.appendPlainText(s)
            self.stat.setText(s[:110])
        except Exception:
            pass

    def resolve_mic_for_monitor(self):
        choice = self.cfg.get("mic_src", "auto")
        if choice and choice not in ("auto", ""):
            if pulse_available() and (choice.startswith("plughw:") or choice.startswith("hw:")):
                return "default"
            return choice
        return default_mic_source()

    def start_mic_monitor(self):
        if self.mic_mon:
            try:
                self.mic_mon.halt()
                if not self.mic_mon.wait(3000):
                    self.mic_mon.terminate()
                    self.mic_mon.wait(500)
            except Exception:
                pass
            self.mic_mon = None
        src = self.resolve_mic_for_monitor()
        if not src:
            self.mic_state.setText("MIC OFF")
            self.mic_state.setStyleSheet("color:#8b97c2; font-weight:bold; letter-spacing:1px;")
            self.mic_db.setText("— dB")
            self.mic_meter.set_level(0)
            return
        proto = source_protocol(src)
        self.mic_mon = MicMonitor(src, proto)
        self.mic_mon.level.connect(self.on_mic_level)
        self.mic_mon.status.connect(self.on_mic_status)
        self.mic_mon.start()
        self.mic_state.setText("MIC INIT")

    def on_mic_status(self, s):
        try:
            self.mic_state.setText(s)
            if s == "LIVE":
                self.mic_state.setStyleSheet("color:#00f5d4; font-weight:bold; letter-spacing:1px;")
            elif "ERR" in s:
                self.mic_state.setStyleSheet("color:#ff2a85; font-weight:bold; letter-spacing:1px;")
            else:
                self.mic_state.setStyleSheet("color:#8b97c2; font-weight:bold; letter-spacing:1px;")
        except Exception:
            pass

    def on_mic_level(self, v):
        try:
            self.mic_meter.set_level(v)
            db = -48 + int(v * 0.45)
            self.mic_db.setText(f"{db} dB" if v > 0 else "-50 dB")
            if v > 2:
                self.mic_state.setText("LIVE")
                self.mic_state.setStyleSheet("color:#00f5d4; font-weight:bold; letter-spacing:1px;")
            else:
                if self.mic_state.text() == "LIVE":
                    self.mic_state.setText("SILENT")
                    self.mic_state.setStyleSheet("color:#8b97c2; font-weight:bold; letter-spacing:1px;")
        except Exception:
            pass

    def start_hotkeys(self):
        if not HAVE_XLIB:
            return
        if self.hotkeys:
            try:
                self.hotkeys.stop()
                if not self.hotkeys.wait(2000):
                    self.hotkeys.terminate()
                    self.hotkeys.wait(500)
            except Exception:
                pass
        self.hotkeys = HotkeyThread(dict(self.cfg["hotkeys"]))
        self.hotkeys.fired.connect(self.on_hotkey)
        self.hotkeys.start()

    def on_hotkey(self, act):
        if act == "start":
            self.start_rec()
        elif act == "stop":
            self.stop_rec()
        elif act == "pause":
            self.pause_rec()
        elif act == "screenshot":
            self.screenshot()
        elif act == "snapshot":
            self.snapshot()

    def preview(self):
        if self.proc or self.cd:
            return
        if self.isMinimized():
            return
        if self._settings_dlg and self._settings_dlg.isVisible():
            return
        if QtWidgets.QApplication.activeModalWidget() is not None:
            return
        try:
            g = self.view.geometry()
            if g.width() < 10:
                return
            pm = QtWidgets.QApplication.primaryScreen().grabWindow(0)
            if not pm.isNull():
                self.view.setPixmap(pm.scaled(self.view.size(), Qt.KeepAspectRatio,
                                              Qt.FastTransformation))
        except Exception:
            pass

    def outdir(self):
        d = os.path.expanduser(self.cfg["outdir"])
        os.makedirs(d, exist_ok=True)
        return d

    def region(self):
        vs = QtWidgets.QApplication.primaryScreen().virtualGeometry()
        if self.cfg["region"] == "custom":
            try:
                x, y, w, h = [int(v) for v in self.cfg["custom_region"]]
            except Exception:
                x, y, w, h = vs.x(), vs.y(), vs.width(), vs.height()
            x = max(vs.x(), min(x, vs.x() + vs.width() - 16))
            y = max(vs.y(), min(y, vs.y() + vs.height() - 16))
            w = max(16, min(w, vs.x() + vs.width() - x))
            h = max(16, min(h, vs.y() + vs.height() - y))
        else:
            x, y, w, h = vs.x(), vs.y(), vs.width(), vs.height()
        return int(x), int(y), even(max(16, w)), even(max(16, h))

    def build_cmd(self, out):
        c = self.cfg
        x, y, w, h = self.region()
        fps = int(c["fps"])
        self._audio_plan = []
        a = ["-hide_banner", "-loglevel", "error", "-y",
             "-thread_queue_size", "256",
             "-use_wallclock_as_timestamps", "1",
             "-f", "x11grab", "-framerate", str(fps),
             "-video_size", f"{w}x{h}", "-i", f"{DISP}+{x},{y}"]
        n = 1

        cam = None
        if c["webcam"]:
            dev = c.get("webcam_dev", "auto")
            if dev in ("auto", "", None):
                dev = find_v4l2_capture_device()
            if dev and os.path.exists(dev):
                a += ["-thread_queue_size", "64",
                      "-use_wallclock_as_timestamps", "1",
                      "-f", "v4l2"]
                if v4l2_supports_mjpeg(dev):
                    a += ["-input_format", "mjpeg"]
                a += ["-video_size", "640x480",
                      "-framerate", "30", "-i", dev]
                cam = n
                n += 1
                self._audio_plan.append("cam=" + dev)
            else:
                self._audio_plan.append("cam=NOT FOUND (recording without cam)")

        sys_idx = None
        sys_src = None
        if c["audio_system"]:
            choice = c.get("system_src", "auto")
            if choice in ("", "auto", None):
                sys_src = default_sink_monitor()
            else:
                if pulse_available() and (choice.startswith("plughw:") or choice.startswith("hw:")):
                    sys_src = default_sink_monitor()
                else:
                    sys_src = choice
            if not sys_src and pulse_available():
                sys_src = "@DEFAULT_MONITOR@"
            if sys_src:
                a += audio_input_args(sys_src)
                sys_idx = n
                n += 1
                self._audio_plan.append("sys=" + sys_src)
            else:
                self._audio_plan.append("sys=NOT FOUND")

        mic_idx = None
        mic_dev = None
        if c["audio_mic"]:
            choice = c.get("mic_src", "auto")
            if choice in ("", "auto", None):
                mic_dev = default_mic_source()
            else:
                if pulse_available() and (choice.startswith("plughw:") or choice.startswith("hw:")):
                    mic_dev = "default"
                else:
                    mic_dev = choice
            if not mic_dev and pulse_available():
                mic_dev = "default"
            if mic_dev:
                if sys_src and mic_dev == sys_src:
                    mic_idx = sys_idx
                    self._audio_plan.append("mic=" + mic_dev + " (shared)")
                else:
                    a += audio_input_args(mic_dev)
                    mic_idx = n
                    n += 1
                    self._audio_plan.append("mic=" + mic_dev)
            else:
                self._audio_plan.append("mic=NOT FOUND")

        fc = []
        if cam is not None:
            cw, ch = even(c["webcam_size"][0]), even(c["webcam_size"][1])
            pos = {"bottom-right": "W-w-24:H-h-24",
                   "bottom-left": "24:H-h-24",
                   "top-right": "W-w-24:24",
                   "top-left": "24:24"}[c["webcam_pos"]]
            fc.append(f"[0:v]fps={fps},format=yuv420p[scr]")
            fc.append(f"[{cam}:v]scale={cw}:{ch}:flags=fast_bilinear,"
                      f"fps={fps},format=yuv420p,setsar=1[cam]")
            fc.append(f"[scr][cam]overlay={pos}:format=yuv420:"
                      f"eof_action=pass:repeatlast=1,setpts=PTS-STARTPTS[v]")
            vm = "[v]"
        else:
            fc.append(f"[0:v]fps={fps},format=yuv420p,setpts=PTS-STARTPTS[v]")
            vm = "[v]"

        au = [i for i in (sys_idx, mic_idx) if i is not None]
        seen = set()
        au = [i for i in au if not (i in seen or seen.add(i))]

        am = None
        if len(au) == 2:
            s_i, m_i = au[0], au[1]
            fc.append(f"[{s_i}:a]aresample=async=1:first_pts=0,"
                      f"aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                      f"volume=1.0[a0]")
            fc.append(f"[{m_i}:a]aresample=async=1:first_pts=0,"
                      f"aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                      f"volume=2.2[a1]")
            fc.append("[a0][a1]amix=inputs=2:duration=longest:dropout_transition=0,"
                      "volume=1.5[a]")
            am = "[a]"
        elif len(au) == 1:
            idx = au[0]
            vol = "2.2" if mic_idx == idx else "1.0"
            fc.append(f"[{idx}:a]aresample=async=1:first_pts=0,"
                      f"aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
                      f"volume={vol}[a]")
            am = "[a]"

        if fc:
            a += ["-filter_complex", ";".join(fc)]
        a += ["-map", vm]
        if am:
            a += ["-map", am]
        a += ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency",
              "-crf", str(c["crf"]), "-pix_fmt", "yuv420p",
              "-g", str(fps * 2)]
        if am:
            a += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
        a += ["-max_muxing_queue_size", "1024", out]
        return a

    def start_rec(self):
        if self.proc or self.cd:
            return
        self.countdown(self.cfg["countdown"])

    def countdown(self, n):
        if n <= 0:
            self.begin()
            return
        if not self.cd:
            self.cd = Countdown()
            self.cd.setGeometry(QtWidgets.QApplication.primaryScreen().virtualGeometry())
            self.cd.showFullScreen()
        self.cd.n = n
        self.cd.update()
        QtCore.QTimer.singleShot(1000, lambda: self.countdown(n - 1))

    def begin(self):
        if self.cd:
            self.cd.close()
            self.cd = None
        self._stopping = False
        self._swapping = False
        stamp = datetime.datetime.now().strftime("stingercam_%Y%m%d_%H%M%S")
        self.rec_path = os.path.join(self.outdir(), stamp + ".mkv")
        self.segments = []
        self.elapsed = 0
        self.paused = False

        ok = self._start_segment()
        if not ok:
            self.say("failed to start ffmpeg")
            self.cleanup()
            return

        self.b_start.setEnabled(False)
        self.b_stop.setEnabled(True)
        self.b_pause.setEnabled(True)
        self.b_pause.setText("PAUSE")
        self.set_status_mode("REC")
        self.show_rec_banner()
        self.prev.stop()
        self.tick.start()

        if self.cfg["clicks"]:
            self.overlay = ClickOverlay(self.cfg["click_color"], self.cfg["click_size"])
            self.overlay.setGeometry(QtWidgets.QApplication.primaryScreen().virtualGeometry())
            self.watcher = ClickWatcher()
            self.watcher.clicked.connect(self.on_click_signal)
            self.watcher.start()

        self.say("recording -> " + self.rec_path)
        x, y, rw, rh = self.region()
        self.log.appendPlainText(f"region -> {rw}x{rh} @ ({x},{y})")
        if self._audio_plan:
            self.log.appendPlainText("inputs -> " + " | ".join(self._audio_plan))
        else:
            self.log.appendPlainText("inputs -> disabled / no devices")

    # ========================================================
    # Segment recording (supports live region hot-swap)
    # ========================================================
    def _start_segment(self):
        base_noext = os.path.splitext(os.path.basename(self.rec_path))[0]
        seg_path = os.path.join(os.path.dirname(self.rec_path),
                                f"{base_noext}_p{len(self.segments):03d}.mkv")
        args = self.build_cmd(seg_path)
        proc = QtCore.QProcess(self)
        proc.setProcessChannelMode(QtCore.QProcess.MergedChannels)
        proc.readyReadStandardOutput.connect(lambda p=proc: self.on_out_from(p))
        proc.finished.connect(lambda p=proc: self.on_seg_done(p))
        proc.start("ffmpeg", args)
        if not proc.waitForStarted(4000):
            try:
                proc.kill()
            except Exception:
                pass
            return False
        self.proc = proc
        self.segments.append(seg_path)
        return True

    def on_out_from(self, p):
        if p is not self.proc:
            return
        try:
            t = bytes(p.readAllStandardOutput()).decode(errors="ignore").strip()
        except Exception:
            return
        if not t:
            return
        lines = [ln for ln in t.splitlines()
                 if "not enough frames to estimate rate" not in ln.lower()
                 and "ioctl(vidioc_qbuf): bad file descriptor" not in ln.lower()
                 and "some buffers are still owned by the caller on close" not in ln.lower()]
        if not lines:
            return
        clean = "\n".join(lines)[-400:]
        self.log.appendPlainText(clean)
        self.stat.setText(lines[-1][:110])

    def on_seg_done(self, p):
        if p is not self.proc:
            return
        if self._swapping or self._stopping:
            return
        base = self.rec_path
        segs = list(self.segments)
        self.cleanup()
        if segs:
            self.say("saved " + base)
            threading.Thread(target=self.finalize_recording,
                             args=(base, segs), daemon=True).start()
        self.preview()

    def _swap_segment(self):
        """Hot-swap the ffmpeg capture to the current self.cfg (used when
        settings change while recording). Keeps timer / overlay / REC state."""
        if not self.proc or self._stopping:
            return
        self._swapping = True
        old = self.proc
        was_paused = self.paused
        if was_paused:
            try:
                os.kill(old.processId(), signal.SIGCONT)
            except Exception:
                pass
        try:
            old.write(b"q\n")
            if not old.waitForFinished(5000):
                old.kill()
                old.waitForFinished(1500)
        except Exception:
            try:
                old.kill()
            except Exception:
                pass
        self.proc = None
        try:
            old.deleteLater()
        except Exception:
            pass

        ok = self._start_segment()
        self._swapping = False
        if ok and was_paused:
            try:
                os.kill(self.proc.processId(), signal.SIGSTOP)
            except Exception:
                pass
        if ok:
            x, y, w, h = self.region()
            self.say(f"live region change -> {w}×{h} @ ({x},{y}) (new segment)")
            self.show_rec_banner()
            if self._audio_plan:
                self.log.appendPlainText("inputs -> " + " | ".join(self._audio_plan))
        else:
            self.say("failed to hot-swap segment")

    def _stop_current_proc(self, timeout_ms=8000):
        if not self.proc:
            return
        try:
            self.proc.write(b"q\n")
            if not self.proc.waitForFinished(timeout_ms):
                self.proc.kill()
                self.proc.waitForFinished(2000)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass

    def on_click_signal(self, x, y, btn):
        if not self.overlay:
            return
        try:
            g = self.overlay.geometry()
            self.overlay.burst(x - g.x(), y - g.y(), btn)
        except Exception:
            pass

    def pause_rec(self):
        if not self.proc:
            return
        try:
            pid = self.proc.processId()
            if self.paused:
                os.kill(pid, signal.SIGCONT)
                self.paused = False
                self.b_pause.setText("PAUSE")
                self.set_status_mode("REC")
            else:
                os.kill(pid, signal.SIGSTOP)
                self.paused = True
                self.b_pause.setText("RESUME")
                self.set_status_mode("PAUSED")
        except Exception as e:
            self.say("pause: " + str(e))

    def stop_rec(self):
        if not self.proc or self._stopping:
            return
        self._stopping = True
        if self.paused:
            try:
                os.kill(self.proc.processId(), signal.SIGCONT)
            except Exception:
                pass
            self.paused = False
        self._stop_current_proc(8000)
        base = self.rec_path
        segs = list(self.segments)
        self.cleanup()
        if segs:
            n = len(segs)
            self.say(f"saved {base}" + (f" ({n} segments merging...)" if n > 1 else ""))
            threading.Thread(target=self.finalize_recording,
                             args=(base, segs), daemon=True).start()

    def cleanup(self):
        try:
            self.tick.stop()
        except Exception:
            pass
        self.b_start.setEnabled(True)
        self.b_stop.setEnabled(False)
        self.b_pause.setEnabled(False)
        self.b_pause.setText("PAUSE")
        self.set_status_mode("IDLE")
        self.clock.setText("00:00:00")

        if self.watcher:
            try:
                self.watcher.halt()
                if not self.watcher.wait(2000):
                    self.watcher.terminate()
                    self.watcher.wait(500)
            except Exception:
                pass
            self.watcher = None

        if self.overlay:
            try:
                self.overlay.close()
            except Exception:
                pass
            self.overlay = None

        if self.proc:
            try:
                self.proc.deleteLater()
            except Exception:
                pass
        self.proc = None
        self.segments = []
        self._swapping = False
        if not self.prev.isActive():
            self.prev.start()

    # ========================================================
    # Finalize: merge segments into one MP4
    # ========================================================
    def finalize_recording(self, base, segs):
        segs = [s for s in (segs or []) if os.path.exists(s)]
        if not segs:
            return
        mp4 = (base[:-4] + ".mp4") if base.lower().endswith(".mkv") else (base + ".mp4")
        try:
            os.makedirs(os.path.dirname(mp4) or ".", exist_ok=True)
        except Exception:
            pass

        # Single segment: simple lossless remux
        if len(segs) == 1:
            try:
                r = subprocess.run(
                    ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                     "-i", segs[0], "-c", "copy", "-movflags", "+faststart", mp4],
                    capture_output=True, timeout=300)
                if r.returncode == 0 and os.path.exists(mp4) and os.path.getsize(mp4) > 1024:
                    try:
                        os.remove(segs[0])
                    except Exception:
                        pass
                    self.log_msg.emit("finalized -> " + mp4)
                    return
            except Exception as e:
                self.log_msg.emit("finalize error: " + str(e))
            self.log_msg.emit("segment kept: " + segs[0])
            return

        # Multiple segments
        infos = [probe_segment(s) for s in segs]
        valid = all(i is not None for i in infos)
        if valid:
            dims = {(i["w"], i["h"]) for i in infos}
            aud = {i["has_audio"] for i in infos}
            fps_set = {round(i["fps"], 2) for i in infos}
            if len(dims) == 1 and len(aud) == 1 and len(fps_set) == 1:
                # Lossless concat (all segments share dimensions/fps/audio)
                lst = base[:-4] + "_concat.txt"
                try:
                    with open(lst, "w") as f:
                        for s in segs:
                            safe = s.replace("'", "'\\''")
                            f.write(f"file '{safe}'\n")
                    r = subprocess.run(
                        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                         "-f", "concat", "-safe", "0", "-i", lst,
                         "-c", "copy", "-movflags", "+faststart", mp4],
                        capture_output=True, timeout=600)
                    if r.returncode == 0 and os.path.exists(mp4) and os.path.getsize(mp4) > 1024:
                        for s in segs:
                            try:
                                os.remove(s)
                            except Exception:
                                pass
                        try:
                            os.remove(lst)
                        except Exception:
                            pass
                        self.log_msg.emit(f"merged {len(segs)} segments -> {mp4}")
                        return
                except Exception:
                    pass
                try:
                    os.remove(lst)
                except Exception:
                    pass

        # Fallback: re-encode and normalize all segments to common canvas
        if not valid:
            # Unknown probes - keep segments, tell user
            self.log_msg.emit("could not probe segments; keeping files: " +
                              ", ".join(os.path.basename(s) for s in segs))
            return
        W = even(max(i["w"] for i in infos))
        H = even(max(i["h"] for i in infos))
        FPS = max(1.0, infos[0]["fps"]) if infos else 30.0
        inputs = []
        for s in segs:
            inputs += ["-i", s]
        fparts = []
        for idx, (s, info) in enumerate(zip(segs, infos)):
            fparts.append(
                f"[{idx}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,"
                f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black,"
                f"setsar=1,fps={FPS:.3f},format=yuv420p[v{idx}]"
            )
            if info["has_audio"]:
                fparts.append(
                    f"[{idx}:a]aresample=async=1:first_pts=0,"
                    f"aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[a{idx}]"
                )
            else:
                dur = max(0.1, info.get("dur", 1.0))
                fparts.append(
                    f"anullsrc=channel_layout=stereo:sample_rate=48000,"
                    f"atrim=0:{dur:.3f}[a{idx}]"
                )
        concat_in = "".join(f"[v{i}][a{i}]" for i in range(len(segs)))
        fparts.append(f"{concat_in}concat=n={len(segs)}:v=1:a=1[vout][aout]")
        cmd = (["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs +
               ["-filter_complex", ";".join(fparts),
                "-map", "[vout]", "-map", "[aout]",
                "-c:v", "libx264", "-preset", "ultrafast", "-crf", "22",
                "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart", mp4])
        try:
            r = subprocess.run(cmd, capture_output=True, timeout=3600)
            if r.returncode == 0 and os.path.exists(mp4) and os.path.getsize(mp4) > 1024:
                for s in segs:
                    try:
                        os.remove(s)
                    except Exception:
                        pass
                self.log_msg.emit(
                    f"merged {len(segs)} segments (re-encoded to {W}x{H}) -> {mp4}")
                return
            else:
                err = (r.stderr or b"").decode(errors="ignore")[-300:]
                self.log_msg.emit("merge failed: " + err.strip().replace("\n", " "))
        except Exception as e:
            self.log_msg.emit("merge error: " + str(e))
        self.log_msg.emit("segments kept: " + ", ".join(os.path.basename(s) for s in segs))

    def on_tick(self):
        try:
            self.elapsed += 1
            h, m, s = self.elapsed // 3600, (self.elapsed // 60) % 60, self.elapsed % 60
            self.clock.setText(f"{h:02d}:{m:02d}:{s:02d}")
            if self.proc:
                total = 0
                for sp in self.segments:
                    try:
                        if os.path.exists(sp):
                            total += os.path.getsize(sp)
                    except Exception:
                        pass
                mb = total / 1048576
                x, y, rw, rh = self.region()
                self.stat.setText(
                    f"{mb:.1f} MB  |  {self.cfg['fps']} fps  |  {rw}×{rh} @ ({x},{y})")
        except Exception:
            pass

    def screenshot(self):
        try:
            d = self.outdir()
            n = datetime.datetime.now().strftime("shot_%Y%m%d_%H%M%S.png")
            p = os.path.join(d, n)
            QtWidgets.QApplication.primaryScreen().grabWindow(0).save(p, "PNG")
            self.say("screenshot " + p)
        except Exception as e:
            self.say("screenshot failed: " + str(e))

    def snapshot(self):
        dev = self.cfg["webcam_dev"]
        if dev in ("auto", "", None):
            dev = find_v4l2_capture_device()
        if not dev or not os.path.exists(dev):
            self.say("no webcam at " + str(dev))
            return
        try:
            d = self.outdir()
            n = datetime.datetime.now().strftime("snap_%Y%m%d_%H%M%S.jpg")
            p = os.path.join(d, n)
            r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                                "-f", "v4l2", "-i", dev, "-frames:v", "1", p],
                               capture_output=True, timeout=10)
            self.say(("snapshot " + p) if r.returncode == 0 else "snapshot failed")
        except Exception as e:
            self.say("snapshot failed: " + str(e))

    def settings(self):
        if self._settings_dlg and self._settings_dlg.isVisible():
            self._settings_dlg.raise_()
            self._settings_dlg.activateWindow()
            return
        d = Settings(self.cfg, self)
        self._settings_dlg = d
        d.accepted.connect(lambda: self._apply_settings(d))
        d.finished.connect(lambda _: self._on_settings_finished())
        d.show()
        d.raise_()
        d.activateWindow()

    def _on_settings_finished(self):
        self._settings_dlg = None

    @staticmethod
    def _capture_sig(c):
        if c.get("region") == "custom":
            reg = ("custom",) + tuple(int(v) for v in c.get("custom_region", [0, 0, 1280, 720]))
        else:
            reg = ("full",)
        return (
            reg,
            int(c.get("fps", 30)),
            int(c.get("crf", 20)),
            bool(c.get("webcam")),
            c.get("webcam_dev"),
            tuple(int(v) for v in c.get("webcam_size", [320, 180])),
            c.get("webcam_pos"),
            bool(c.get("audio_system")),
            bool(c.get("audio_mic")),
            c.get("system_src"),
            c.get("mic_src"),
        )

    def _apply_settings(self, d):
        old_hk = dict(self.cfg.get("hotkeys", {}))
        old_mic = (self.cfg.get("mic_src"), self.cfg.get("audio_mic"))
        old_sig = self._capture_sig(self.cfg)

        new_cfg = d.get_cfg()
        if not new_cfg:
            return
        new_sig = self._capture_sig(new_cfg)

        self.cfg.clear()
        self.cfg.update(new_cfg)
        cfg_save(self.cfg)

        # Live FX toggle (clicks on/off while recording)
        if self.proc:
            if self.cfg.get("clicks"):
                if self.overlay is None:
                    self.overlay = ClickOverlay(self.cfg["click_color"], self.cfg["click_size"])
                    self.overlay.setGeometry(
                        QtWidgets.QApplication.primaryScreen().virtualGeometry())
                    self.watcher = ClickWatcher()
                    self.watcher.clicked.connect(self.on_click_signal)
                    self.watcher.start()
                else:
                    try:
                        self.overlay.set_color(self.cfg["click_color"])
                        self.overlay.set_size(self.cfg["click_size"])
                    except Exception:
                        pass
            else:
                if self.watcher:
                    try:
                        self.watcher.halt()
                        if not self.watcher.wait(1500):
                            self.watcher.terminate()
                            self.watcher.wait(300)
                    except Exception:
                        pass
                    self.watcher = None
                if self.overlay:
                    try:
                        self.overlay.close()
                    except Exception:
                        pass
                    self.overlay = None

        if self.cfg.get("hotkeys", {}) != old_hk:
            self.start_hotkeys()
        if (self.cfg.get("mic_src"), self.cfg.get("audio_mic")) != old_mic:
            self.start_mic_monitor()

        # Capture-affecting change while recording? Hot-swap the segment live.
        swapped = False
        if self.proc and new_sig != old_sig:
            self._swap_segment()
            swapped = True

        if not swapped:
            x, y, rw, rh = self.region()
            self.say(f"settings saved — region {rw}×{rh} @ ({x},{y})")

    def open_dir(self):
        try:
            subprocess.Popen(["xdg-open", self.outdir()])
        except Exception:
            pass

    def closeEvent(self, e):
        if self.proc:
            self._stopping = False
            self.stop_rec()
        if self.mic_mon:
            try:
                self.mic_mon.halt()
                if not self.mic_mon.wait(2000):
                    self.mic_mon.terminate()
                    self.mic_mon.wait(500)
            except Exception:
                pass
            self.mic_mon = None
        if self.hotkeys:
            try:
                self.hotkeys.stop()
                if not self.hotkeys.wait(2000):
                    self.hotkeys.terminate()
                    self.hotkeys.wait(500)
            except Exception:
                pass
            self.hotkeys = None
        if self.watcher:
            try:
                self.watcher.halt()
                if not self.watcher.wait(2000):
                    self.watcher.terminate()
                    self.watcher.wait(500)
            except Exception:
                pass
            self.watcher = None
        cfg_save(self.cfg)
        e.accept()


def main():
    QtWidgets.QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QtWidgets.QApplication(sys.argv)
    app.setApplicationName(APP)
    w = Main()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()