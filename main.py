import math
import random
import sys
from PyQt6.QtCore import QPoint, QRectF, Qt, QTimer
from PyQt6.QtGui import (
    QAction,
    QBrush,
    QColor,
    QFont,
    QIcon,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PyQt6.QtWidgets import (
    QApplication,
    QMenu,
    QSystemTrayIcon,
    QWidget,
)

EEVEE_LINEUP = {
    "Evoli": {
        "body": QColor(196, 142, 82),
        "dark": QColor(122, 78, 38),
        "ruff": QColor(246, 232, 198),
        "accent": QColor(196, 142, 82),
        "ear_style": "eevee",
        "tail_style": "bushy",
        "cheek": None,
        "head_gem": None,
    },
    "Aquana": {
        "body": QColor(78, 186, 226),
        "dark": QColor(36, 122, 178),
        "ruff": QColor(238, 248, 255),
        "accent": QColor(145, 224, 248),
        "ear_style": "fin",
        "tail_style": "fin",
        "cheek": None,
        "head_gem": None,
    },
    "Blitza": {
        "body": QColor(245, 214, 52),
        "dark": QColor(196, 162, 24),
        "ruff": QColor(255, 248, 175),
        "accent": QColor(245, 214, 52),
        "ear_style": "spiky",
        "tail_style": "spiky",
        "cheek": None,
        "head_gem": None,
    },
    "Flamara": {
        "body": QColor(244, 118, 42),
        "dark": QColor(186, 68, 24),
        "ruff": QColor(255, 218, 92),
        "accent": QColor(255, 196, 48),
        "ear_style": "eevee",
        "tail_style": "flame",
        "cheek": None,
        "head_gem": QColor(255, 218, 92),
    },
    "Psiana": {
        "body": QColor(196, 152, 224),
        "dark": QColor(142, 98, 178),
        "ruff": QColor(196, 152, 224),
        "accent": QColor(232, 78, 128),
        "ear_style": "cat_tuft",
        "tail_style": "fork",
        "cheek": None,
        "head_gem": QColor(232, 78, 128),
    },
    "Nachtara": {
        "body": QColor(52, 56, 68),
        "dark": QColor(28, 30, 38),
        "ruff": QColor(52, 56, 68),
        "accent": QColor(248, 214, 68),
        "ear_style": "eevee",
        "tail_style": "ring",
        "cheek": None,
        "head_gem": QColor(248, 214, 68),
    },
    "Folipurba": {
        "body": QColor(178, 214, 92),
        "dark": QColor(92, 154, 56),
        "ruff": QColor(178, 214, 92),
        "accent": QColor(92, 154, 56),
        "ear_style": "leaf",
        "tail_style": "leaf",
        "cheek": None,
        "head_gem": None,
    },
    "Glaziola": {
        "body": QColor(138, 214, 236),
        "dark": QColor(58, 138, 186),
        "ruff": QColor(232, 248, 255),
        "accent": QColor(68, 148, 204),
        "ear_style": "long_wing",
        "tail_style": "blade",
        "cheek": None,
        "head_gem": None,
    },
    "Feelinara": {
        "body": QColor(248, 216, 224),
        "dark": QColor(214, 138, 162),
        "ruff": QColor(248, 216, 224),
        "accent": QColor(238, 92, 146),
        "ear_style": "eevee",
        "tail_style": "ribbon",
        "cheek": QColor(245, 145, 175),
        "head_gem": None,
    },
}


class EeveelutionPet(QWidget):
    def __init__(self):
        super().__init__()
        self.current_name = "Evoli"
        self.state = "walk"  # "walk", "sleep", "happy", "drag"
        self.direction = 1   # 1 = rechts, -1 = links
        self.anim_frame = 0
        self.walk_ticks = 0
        self.happy_ticks = 0
        self.particles = []
        self.drag_offset = QPoint()
        self.press_pos = QPoint()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(190, 175)

        screen = QApplication.primaryScreen().availableGeometry()
        start_x = screen.left() + max(40, screen.width() // 2 - self.width() // 2)
        start_y = screen.bottom() - self.height() + 6
        self.move(start_x, start_y)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_loop)
        self.timer.start(45)

        self.setup_tray()

    def setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(235, 65, 65))
        painter.drawPie(2, 2, 28, 28, 0, 180 * 16)
        painter.setBrush(QColor(255, 255, 255))
        painter.drawPie(2, 2, 28, 28, 180 * 16, 180 * 16)
        painter.setPen(QPen(QColor(35, 35, 35), 2))
        painter.drawLine(2, 16, 30, 16)
        painter.setBrush(QColor(255, 255, 255))
        painter.drawEllipse(11, 11, 10, 10)
        painter.end()

        self.tray_icon.setIcon(QIcon(pixmap))
        self.tray_icon.setToolTip("Evoli & Entwicklungen Desktop-Pet")
        self.tray_icon.setContextMenu(self.create_menu())
        self.tray_icon.show()

    def create_menu(self):
        menu = QMenu()

        evo_menu = menu.addMenu("Pokémon wählen (Evoli & Evolutions)")
        for name in EEVEE_LINEUP.keys():
            act = QAction(name, self)
            act.setCheckable(True)
            act.setChecked(name == self.current_name)
            act.triggered.connect(lambda checked, n=name: self.set_pokemon(n))
            evo_menu.addAction(act)

        menu.addSeparator()

        act_happy = QAction("Klicken / Streicheln (Glücklich)", self)
        act_happy.triggered.connect(self.make_happy)
        menu.addAction(act_happy)

        act_sleep = QAction("Schlafen / Aufwecken", self)
        act_sleep.triggered.connect(self.toggle_sleep)
        menu.addAction(act_sleep)

        menu.addSeparator()

        act_quit = QAction("Beenden", self)
        act_quit.triggered.connect(QApplication.instance().quit)
        menu.addAction(act_quit)

        return menu

    def set_pokemon(self, name):
        self.current_name = name
        self.make_happy()
        self.tray_icon.setContextMenu(self.create_menu())

    def make_happy(self):
        self.state = "happy"
        self.happy_ticks = 45
        self.walk_ticks = 0
        for _ in range(5):
            self.particles.append({
                "kind": "heart",
                "x": random.randint(60, 130),
                "y": random.randint(45, 80),
                "life": 32,
            })

    def toggle_sleep(self):
        if self.state == "sleep":
            self.state = "walk"
            self.walk_ticks = 0
        else:
            self.state = "sleep"

    def update_loop(self):
        self.anim_frame += 1

        for p in self.particles[:]:
            p["y"] -= 1.4
            p["x"] += math.sin(self.anim_frame * 0.35 + p["life"]) * 0.8
            p["life"] -= 1
            if p["life"] <= 0:
                self.particles.remove(p)

        if self.state == "happy":
            self.happy_ticks -= 1
            if self.happy_ticks <= 0:
                self.state = "walk"

        elif self.state == "walk":
            self.walk_ticks += 1
            if self.walk_ticks > 360 and random.random() < 0.015:
                self.state = "sleep"
                self.walk_ticks = 0
                self.update()
                return

            if random.random() < 0.012:
                self.direction *= -1

            virtual_geo = QApplication.primaryScreen().virtualGeometry()
            screen = QApplication.primaryScreen().availableGeometry()

            step_x = 3 if self.current_name != "Blitza" else 4
            new_x = self.x() + (step_x * self.direction)

            if new_x <= virtual_geo.left():
                new_x = virtual_geo.left()
                self.direction = 1
            elif new_x + self.width() >= virtual_geo.right():
                new_x = virtual_geo.right() - self.width()
                self.direction = -1

            ground_y = screen.bottom() - self.height() + 6
            new_y = self.y()
            if new_y < ground_y:
                new_y = min(ground_y, new_y + 10)
            elif new_y > ground_y:
                new_y = ground_y

            self.move(new_x, new_y)

        elif self.state == "sleep":
            if self.anim_frame % 26 == 0:
                self.particles.append({
                    "kind": "zzz",
                    "x": 118,
                    "y": 65,
                    "life": 38,
                })
            if random.random() < 0.003:
                self.state = "walk"
                self.walk_ticks = 0

        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.press_pos = event.globalPosition().toPoint()
            self.drag_offset = self.press_pos - self.frameGeometry().topLeft()
            self.state = "drag"
        elif event.button() == Qt.MouseButton.RightButton:
            self.create_menu().exec(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        if (event.buttons() & Qt.MouseButton.LeftButton) and self.state == "drag":
            self.move(event.globalPosition().toPoint() - self.drag_offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            moved = (event.globalPosition().toPoint() - self.press_pos).manhattanLength()
            if moved < 6:
                self.make_happy()
            else:
                self.state = "walk"

    def draw_leg(self, painter, x, y, swing, col, outline):
        painter.save()
        painter.translate(x, y)
        painter.rotate(swing)
        painter.setPen(outline)
        painter.setBrush(col)
        painter.drawRoundedRect(-5, 0, 10, 18, 5, 5)
        painter.restore()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        spec = EEVEE_LINEUP[self.current_name]
        body_col = spec["body"]
        dark_col = spec["dark"]
        ruff_col = spec["ruff"]
        acc_col = spec["accent"]

        hop_y = 0
        sleep_drop = 0
        if self.state == "walk":
            hop_y = -abs(math.sin(self.anim_frame * 0.45)) * 5.0
        elif self.state == "happy":
            hop_y = -abs(math.sin(self.anim_frame * 0.65)) * 16.0
        elif self.state == "sleep":
            sleep_drop = 10 + int(math.sin(self.anim_frame * 0.12) * 2)

        # Namens-Badge oben links
        badge_rect = QRectF(10, 8, 128, 22)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(24, 24, 30, 195))
        painter.drawRoundedRect(badge_rect, 10, 10)
        painter.setPen(QColor(255, 255, 255))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        painter.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, self.current_name)

        # Schatten auf dem Boden
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 55))
        painter.drawEllipse(QRectF(56, 148, 86, 14))

        # Figur zentriert zeichnen
        cx, cy = 98, 118 + int(hop_y) + sleep_drop
        painter.save()
        painter.translate(cx, cy)
        if self.direction == -1:
            painter.scale(-1, 1)

        outline = QPen(QColor(32, 32, 36), 2.6)
        painter.setPen(outline)

        # 4 Beine mit Geh-Phasenversatz
        phase = self.anim_frame * 0.45 if self.state == "walk" else 0.0
        if self.state == "sleep":
            fl_swing, fr_swing, bl_swing, br_swing = 65, 65, -65, -65
        elif self.state == "happy":
            fl_swing = math.sin(self.anim_frame * 0.7) * 28
            fr_swing = -fl_swing
            bl_swing = -fl_swing
            br_swing = fl_swing
        else:
            fl_swing = math.sin(phase) * 26
            fr_swing = math.sin(phase + math.pi) * 26
            bl_swing = math.sin(phase + math.pi) * 24
            br_swing = math.sin(phase) * 24

        # Hinterbeine
        self.draw_leg(painter, -18, 6, bl_swing, dark_col, outline)
        self.draw_leg(painter, -12, 7, br_swing, body_col, outline)

        # Schweif je nach Evolution
        t_style = spec["tail_style"]
        painter.setPen(outline)
        if t_style == "bushy":
            painter.setBrush(body_col)
            painter.drawEllipse(-46, -24, 30, 22)
            painter.setBrush(ruff_col)
            painter.drawEllipse(-49, -27, 14, 13)
        elif t_style == "fin":
            painter.setBrush(acc_col)
            poly = [QPoint(-22, -4), QPoint(-52, -20), QPoint(-46, 2), QPoint(-54, 14), QPoint(-22, 4)]
            painter.drawPolygon(poly)
        elif t_style == "spiky":
            painter.setBrush(body_col)
            poly = [QPoint(-22, -2), QPoint(-48, -16), QPoint(-40, -4), QPoint(-52, 4), QPoint(-22, 5)]
            painter.drawPolygon(poly)
        elif t_style == "flame":
            painter.setBrush(body_col)
            painter.drawEllipse(-42, -16, 24, 16)
            painter.setBrush(acc_col)
            painter.drawEllipse(-52, -22, 16, 18)
            painter.setBrush(QColor(255, 110, 30))
            painter.drawEllipse(-49, -18, 9, 10)
        elif t_style == "fork":
            painter.setBrush(body_col)
            painter.drawLine(QPen(QColor(32, 32, 36), 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap), QPoint(-20, -2), QPoint(-44, -14))
            painter.drawLine(QPen(QColor(32, 32, 36), 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap), QPoint(-20, 2), QPoint(-44, 12))
            painter.drawLine(QPen(body_col, 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap), QPoint(-20, -2), QPoint(-44, -14))
            painter.drawLine(QPen(body_col, 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap), QPoint(-20, 2), QPoint(-44, 12))
        elif t_style == "ring":
            painter.setBrush(body_col)
            painter.drawEllipse(-44, -18, 26, 18)
            painter.setPen(QPen(acc_col, 3))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(-37, -14, 12, 10)
        elif t_style == "leaf":
            painter.setBrush(acc_col)
            painter.drawEllipse(-48, -18, 28, 16)
        elif t_style == "blade":
            painter.setBrush(acc_col)
            poly = [QPoint(-22, -2), QPoint(-50, -14), QPoint(-44, 0), QPoint(-50, 12), QPoint(-22, 4)]
            painter.drawPolygon(poly)
        elif t_style == "ribbon":
            painter.setPen(QPen(acc_col, 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(QPoint(-20, -2), QPoint(-44, -12))
            painter.drawLine(QPoint(-20, 4), QPoint(-42, 14))
            painter.setBrush(acc_col)
            painter.setPen(outline)
            painter.drawEllipse(-48, -16, 8, 8)
            painter.drawEllipse(-46, 10, 8, 8)

        # Rumpf
        painter.setPen(outline)
        painter.setBrush(body_col)
        painter.drawRoundedRect(-26, -12, 46, 24, 12, 12)

        # Vorderbeine
        self.draw_leg(painter, 8, 6, fl_swing, dark_col, outline)
        self.draw_leg(painter, 14, 7, fr_swing, body_col, outline)

        # Halskragen / Fellkrause
        painter.setBrush(ruff_col)
        painter.drawEllipse(2, -16, 22, 22)

        # Kopf
        painter.setBrush(body_col)
        painter.drawEllipse(4, -36, 32, 28)

        # Stirn-Juwel (Psiana / Flamara / Nachtara)
        if spec["head_gem"] is not None:
            painter.setBrush(spec["head_gem"])
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(22, -33, 6, 6)
            painter.setPen(outline)

        # Ohren je nach Evolution
        e_style = spec["ear_style"]
        painter.setPen(outline)
        if e_style == "eevee":
            painter.setBrush(body_col)
            painter.drawPolygon([QPoint(12, -32), QPoint(6, -56), QPoint(22, -35)])
            painter.drawPolygon([QPoint(24, -32), QPoint(28, -56), QPoint(34, -34)])
            painter.setBrush(dark_col)
            painter.drawPolygon([QPoint(10, -42), QPoint(6, -56), QPoint(15, -45)])
            painter.drawPolygon([QPoint(26, -42), QPoint(28, -56), QPoint(32, -44)])
        elif e_style == "fin":
            painter.setBrush(acc_col)
            painter.drawPolygon([QPoint(12, -32), QPoint(2, -52), QPoint(22, -35)])
            painter.drawPolygon([QPoint(24, -32), QPoint(34, -52), QPoint(34, -34)])
        elif e_style == "spiky":
            painter.setBrush(body_col)
            painter.drawPolygon([QPoint(12, -32), QPoint(4, -58), QPoint(22, -35)])
            painter.drawPolygon([QPoint(24, -32), QPoint(36, -58), QPoint(34, -34)])
        elif e_style == "cat_tuft":
            painter.setBrush(body_col)
            painter.drawPolygon([QPoint(12, -32), QPoint(4, -54), QPoint(22, -35)])
            painter.drawPolygon([QPoint(24, -32), QPoint(36, -54), QPoint(34, -34)])
        elif e_style == "leaf":
            painter.setBrush(acc_col)
            painter.drawPolygon([QPoint(12, -32), QPoint(0, -50), QPoint(22, -35)])
            painter.drawPolygon([QPoint(24, -32), QPoint(40, -48), QPoint(34, -34)])
        elif e_style == "long_wing":
            painter.setBrush(acc_col)
            painter.drawPolygon([QPoint(12, -32), QPoint(-4, -58), QPoint(22, -35)])
            painter.drawPolygon([QPoint(24, -32), QPoint(42, -58), QPoint(34, -34)])

        # Gesicht (Schlafen / Glücklich / Normal)
        if self.state == "sleep":
            painter.setPen(QPen(QColor(30, 30, 35), 2.2))
            painter.drawArc(22, -24, 10, 6, 180 * 16, 180 * 16)
        elif self.state == "happy":
            painter.setPen(QPen(QColor(30, 30, 35), 2.4))
            painter.drawArc(21, -26, 11, 8, 0, 180 * 16)
            painter.setBrush(QColor(235, 85, 105))
            painter.drawChord(23, -17, 8, 7, 180 * 16, 180 * 16)
        else:
            eye_col = QColor(155, 65, 125) if self.current_name == "Psiana" else QColor(210, 55, 65) if self.current_name == "Nachtara" else QColor(28, 28, 34)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(eye_col)
            painter.drawEllipse(24, -26, 6, 8)
            painter.setBrush(QColor(255, 255, 255))
            painter.drawEllipse(26, -25, 2.5, 2.5)

        if spec["cheek"] is not None:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(spec["cheek"])
            painter.drawEllipse(16, -18, 6, 5)

        painter.restore()

        # Partikel (Herzen & Zzz)
        for p in self.particles:
            alpha = max(0, min(255, p["life"] * 8))
            if p["kind"] == "heart":
                painter.setPen(QColor(235, 45, 90, alpha))
                painter.setFont(QFont("Segoe UI Emoji", 13))
                painter.drawText(int(p["x"]), int(p["y"]), "❤️")
            elif p["kind"] == "zzz":
                painter.setPen(QColor(75, 125, 235, alpha))
                painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
                painter.drawText(int(p["x"]), int(p["y"]), "Zzz")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    pet = EeveelutionPet()
    pet.show()
    sys.exit(app.exec())
