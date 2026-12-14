import sys
import random
from PyQt6.QtWidgets import (
    QApplication, QWidget, QMenu, QSystemTrayIcon
)
from PyQt6.QtCore import Qt, QTimer, QPoint, QRectF
from PyQt6.QtGui import QPainter, QColor, QPen, QBrush, QAction, QPixmap, QIcon, QFont

# Farbpaletten und Eigenschaften der Pokémon
POKEMON_DATA = {
    "Pikachu": {
        "main": QColor(255, 215, 0),      # Gelb
        "accent": QColor(235, 50, 50),    # Rote Backen
        "ear_tip": QColor(30, 30, 30),    # Schwarze Ohrenspitzen
        "type": "pikachu"
    },
    "Glumanda": {
        "main": QColor(255, 115, 40),     # Orange
        "accent": QColor(255, 220, 120),  # Heller Bauch
        "ear_tip": QColor(255, 60, 0),    # Schwanzflamme
        "type": "charmander"
    },
    "Schiggy": {
        "main": QColor(90, 190, 235),     # Hellblau
        "accent": QColor(160, 100, 50),   # Brauner Panzer
        "ear_tip": QColor(240, 210, 140), # Panzer-Rand
        "type": "squirtle"
    },
    "Bisasam": {
        "main": QColor(110, 210, 160),    # Türkisgrün
        "accent": QColor(60, 150, 70),    # Grüne Knospe
        "ear_tip": QColor(40, 110, 50),   # Dunkelgrüne Flecken
        "type": "bulbasaur"
    },
    "Evoli": {
        "main": QColor(195, 145, 85),     # Braun
        "accent": QColor(245, 230, 195),  # Cremefarbener Kragen
        "ear_tip": QColor(110, 70, 35),   # Dunkelbraune Ohren
        "type": "eevee"
    }
}


class DesktopPokemon(QWidget):
    def __init__(self):
        super().__init__()
        self.current_pokemon = "Pikachu"
        self.state = "walk"  # "walk", "sleep", "happy", "drag"
        self.direction = 1   # 1 = rechts, -1 = links
        self.anim_frame = 0
        self.idle_ticks = 0
        self.happy_ticks = 0
        self.particles = []  # Für Herzen und "Zzz"
        self.drag_offset = QPoint()

        # Fensterrahmenlos, transparent & immer im Vordergrund
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(130, 130)

        # Startposition unten rechts über der Taskleiste
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.width() - 200, screen.height() - 130)

        # Haupt-Timer für Bewegung & Animation (20 FPS)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_loop)
        self.timer.start(50)

        # System-Tray Icon einrichten
        self.setup_tray()

    def setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setBrush(QColor(255, 60, 60))
        painter.drawPie(2, 2, 28, 28, 0, 180 * 16)
        painter.setBrush(QColor(255, 255, 255))
        painter.drawPie(2, 2, 28, 28, 180 * 16, 180 * 16)
        painter.setBrush(QColor(40, 40, 40))
        painter.drawEllipse(12, 12, 8, 8)
        painter.end()

        self.tray_icon.setIcon(QIcon(pixmap))
        self.tray_icon.setToolTip("Pokémon Desktop-Begleiter")
        self.tray_icon.setContextMenu(self.create_context_menu())
        self.tray_icon.show()

    def create_context_menu(self):
        menu = QMenu()

        # Pokémon Auswahl-Untermenü
        select_menu = menu.addMenu("Pokémon wechseln")
        for name in POKEMON_DATA.keys():
            action = QAction(name, self)
            action.setCheckable(True)
            action.setChecked(name == self.current_pokemon)
            action.triggered.connect(lambda checked, n=name: self.change_pokemon(n))
            select_menu.addAction(action)

        menu.addSeparator()

        # Aktionen erzwingen
        act_happy = QAction("Streicheln (Glücklich machen)", self)
        act_happy.triggered.connect(self.trigger_happy)
        menu.addAction(act_happy)

        act_sleep = QAction("Schlafen legen / Aufwecken", self)
        act_sleep.triggered.connect(self.toggle_sleep)
        menu.addAction(act_sleep)

        menu.addSeparator()

        act_quit = QAction("Beenden", self)
        act_quit.triggered.connect(QApplication.instance().quit)
        menu.addAction(act_quit)

        return menu

    def change_pokemon(self, name):
        self.current_pokemon = name
        self.trigger_happy()
        self.tray_icon.setContextMenu(self.create_context_menu())

    def trigger_happy(self):
        self.state = "happy"
        self.happy_ticks = 40  # 2 Sekunden glücklich hüpfen
        self.idle_ticks = 0
        for _ in range(4):
            self.particles.append({
                "type": "heart",
                "x": random.randint(35, 85),
                "y": random.randint(25, 50),
                "life": 30
            })

    def toggle_sleep(self):
        if self.state == "sleep":
            self.state = "walk"
            self.idle_ticks = 0
        else:
            self.state = "sleep"

    def update_loop(self):
        self.anim_frame += 1
        screen = QApplication.primaryScreen().availableGeometry()

        # Partikel (Herzen & Zzz) aktualisieren
        for p in self.particles[:]:
            p["y"] -= 1.2
            p["x"] += 0.4 if self.anim_frame % 4 < 2 else -0.4
            p["life"] -= 1
            if p["life"] <= 0:
                self.particles.remove(p)

        # Zustandslogik
        if self.state == "happy":
            self.happy_ticks -= 1
            if self.happy_ticks <= 0:
                self.state = "walk"

        elif self.state == "walk":
            self.idle_ticks += 1
            # Nach ca. 15 Sekunden Herumlaufen müde werden und einschlafen
            if self.idle_ticks > 300 and random.random() < 0.02:
                self.state = "sleep"
                self.idle_ticks = 0
                return

            # Zufälliger Richtungswechsel
            if random.random() < 0.015:
                self.direction *= -1

            # Bewegung auf dem Bildschirm (über mehrere Monitore hinweg möglich)
            virtual_geo = QApplication.primaryScreen().virtualGeometry()
            new_x = self.x() + (3 * self.direction)

            if new_x <= virtual_geo.left():
                new_x = virtual_geo.left()
                self.direction = 1
            elif new_x + self.width() >= virtual_geo.right():
                new_x = virtual_geo.right() - self.width()
                self.direction = -1

            # Sanft auf den Boden absinken, falls in der Luft losgelassen
            target_y = screen.bottom() - self.height() + 10
            new_y = self.y()
            if new_y < target_y:
                new_y = min(target_y, new_y + 8)
            elif new_y > target_y:
                new_y = target_y

            self.move(new_x, new_y)

        elif self.state == "sleep":
            # "Zzz" Partikel erzeugen
            if self.anim_frame % 25 == 0:
                self.particles.append({
                    "type": "zzz",
                    "x": 75,
                    "y": 45,
                    "life": 35
                })
            # Nach einiger Zeit von selbst aufwachen
            if random.random() < 0.004:
                self.state = "walk"
                self.idle_ticks = 0

        self.update()

    # Maus-Interaktionen: Anklicken macht glücklich, Ziehen bewegt das Pokémon
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.press_pos = event.globalPosition().toPoint()
            self.state = "drag"
        elif event.button() == Qt.MouseButton.RightButton:
            menu = self.create_context_menu()
            menu.exec(event.globalPosition().toPoint())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton and self.state == "drag":
            self.move(event.globalPosition().toPoint() - self.drag_offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            # Wenn kaum bewegt -> Klick zum Streicheln!
            dist = (event.globalPosition().toPoint() - self.press_pos).manhattanLength()
            if dist < 6:
                self.trigger_happy()
            else:
                self.state = "walk"

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        data = POKEMON_DATA[self.current_pokemon]
        main_col = data["main"]
        accent_col = data["accent"]
        tip_col = data["ear_tip"]
        p_type = data["type"]

        # Animations-Offset berechnen (Hüpfen beim Laufen/Freuen, Atmen beim Schlafen)
        bounce_y = 0
        squish = 0
        if self.state == "walk":
            bounce_y = -abs((self.anim_frame % 8) - 4) * 1.5
        elif self.state == "happy":
            bounce_y = -abs((self.anim_frame % 6) - 3) * 4.5
        elif self.state == "sleep":
            squish = 4 if (self.anim_frame % 30) < 15 else 2

        cx, cy = 65, 85 + int(bounce_y) + squish

        # Schatten auf dem Boden
        painter.setBrush(QColor(0, 0, 0, 50))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QRectF(38, 108, 54, 12))

        # Spiegelung je nach Laufrichtung
        painter.save()
        painter.translate(cx, cy)
        if self.direction == -1:
            painter.scale(-1, 1)

        outline = QPen(QColor(35, 35, 35), 2.5)
        painter.setPen(outline)

        # Spezifische Merkmale je Pokémon (Panzer, Knospe, Flamme, Schweif)
        if p_type == "squirtle":
            painter.setBrush(accent_col)
            painter.drawEllipse(-24, -22, 34, 38)
            painter.setPen(QPen(tip_col, 3))
            painter.drawArc(-24, -22, 34, 38, 90 * 16, 180 * 16)
            painter.setPen(outline)
        elif p_type == "bulbasaur":
            painter.setBrush(accent_col)
            painter.drawEllipse(-22, -32, 32, 26)
        elif p_type == "charmander":
            # Schwanz + Flamme
            painter.setBrush(main_col)
            painter.drawPolygon([QPoint(-14, 10), QPoint(-32, 2), QPoint(-26, 16)])
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(tip_col)
            flame_size = 12 + (self.anim_frame % 4)
            painter.drawEllipse(-38, -8, flame_size, flame_size + 4)
            painter.setBrush(QColor(255, 230, 50))
            painter.drawEllipse(-35, -4, 6, 8)
            painter.setPen(outline)
        elif p_type == "pikachu":
            # Blitze-Schweif
            painter.setBrush(main_col)
            painter.drawPolygon([
                QPoint(-12, 12), QPoint(-28, 4), QPoint(-22, -4),
                QPoint(-38, -14), QPoint(-26, -22), QPoint(-10, 4)
            ])
        elif p_type == "eevee":
            # Buschiger Schweif
            painter.setBrush(main_col)
            painter.drawEllipse(-36, -8, 28, 22)
            painter.setBrush(accent_col)
            painter.drawEllipse(-38, -10, 14, 14)

        # Füße (animiert beim Laufen)
        foot_offset = 4 if (self.state == "walk" and (self.anim_frame % 8) < 4) else -2
        painter.setBrush(main_col)
        painter.drawEllipse(-14 + foot_offset, 16 - squish, 14, 10)
        painter.drawEllipse(4 - foot_offset, 16 - squish, 14, 10)

        # Körper
        painter.setBrush(main_col)
        painter.drawEllipse(-18, -14 + squish, 38, 34 - squish)

        # Bauch / Kragen
        if p_type in ("charmander", "squirtle"):
            painter.setBrush(accent_col)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(-4, -8 + squish, 22, 24 - squish)
            painter.setPen(outline)
        elif p_type == "eevee":
            painter.setBrush(accent_col)
            painter.drawEllipse(-14, -12 + squish, 32, 16)

        # Kopf
        painter.setBrush(main_col)
        painter.drawEllipse(-14, -34 + squish, 34, 30)

        # Ohren
        if p_type == "pikachu":
            painter.drawEllipse(-10, -54 + squish, 9, 24)
            painter.drawEllipse(8, -52 + squish, 9, 24)
            painter.setBrush(tip_col)
            painter.drawEllipse(-10, -54 + squish, 9, 8)
            painter.drawEllipse(8, -52 + squish, 9, 8)
        elif p_type == "eevee":
            painter.drawEllipse(-12, -54 + squish, 11, 24)
            painter.drawEllipse(8, -52 + squish, 11, 24)
        elif p_type == "bulbasaur":
            painter.drawPolygon([QPoint(-10, -30), QPoint(-14, -40), QPoint(-2, -32)])
            painter.drawPolygon([QPoint(6, -30), QPoint(12, -40), QPoint(14, -32)])

        # Gesicht & Mimik je nach Zustand
        if self.state == "sleep":
            # Geschlossene Augen (schlafend)
            painter.setPen(QPen(QColor(30, 30, 30), 2))
            painter.drawArc(4, -22 + squish, 10, 6, 180 * 16, 180 * 16)
        elif self.state == "happy":
            # Fröhliche "^ ^" Augen & Lächeln
            painter.setPen(QPen(QColor(30, 30, 30), 2.2))
            painter.drawArc(4, -24 + squish, 10, 8, 0, 180 * 16)
            painter.setBrush(QColor(230, 80, 90))
            painter.drawChord(6, -15 + squish, 8, 7, 180 * 16, 180 * 16)
        else:
            # Wache Augen mit Lichtpunkt
            painter.setBrush(QColor(25, 25, 25))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(6, -24 + squish, 6, 7)
            painter.setBrush(QColor(255, 255, 255))
            painter.drawEllipse(8, -23 + squish, 2.5, 2.5)

        # Pikachu Bäckchen
        if p_type == "pikachu":
            painter.setBrush(accent_col)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(12, -16 + squish, 7, 6)

        painter.restore()

        # Partikel zeichnen (Herzen & Zzz)
        for p in self.particles:
            alpha = min(255, p["life"] * 10)
            if p["type"] == "heart":
                painter.setPen(QPen(QColor(240, 40, 80, alpha), 1))
                painter.setFont(QFont("Segoe UI Emoji", 12))
                painter.drawText(int(p["x"]), int(p["y"]), "❤️")
            elif p["type"] == "zzz":
                painter.setPen(QPen(QColor(70, 110, 220, alpha), 1))
                painter.setFont(QFont("Arial", 10, QFont.Weight.Bold))
                painter.drawText(int(p["x"]), int(p["y"]), "Zzz")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    pet = DesktopPokemon()
    pet.show()
    sys.exit(app.exec())
