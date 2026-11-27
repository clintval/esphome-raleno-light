"""Draw the wiring guide for the harness.

Run with: python scripts/make_wiring.py docs/wiring.svg
"""

import sys
from pathlib import Path

WIDTH, HEIGHT = 1180, 860
POWER, READ, DRIVE, GROUND = "#d62828", "#1f9e89", "#e07b00", "#264b8c"
BANDS = {
    "1k": ["#7b4a12", "#000000", "#d62828"],
    "20k": ["#d62828", "#000000", "#ee7a00"],
    "100k": ["#7b4a12", "#000000", "#f2c500"],
}

parts = []


def text(x, y, value, size=13, anchor="middle", weight="normal", fill="#222222"):
    parts.append(
        f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" '
        f'fill="{fill}">{value}</text>'
    )


def wire(points, color, width=3.0):
    path = " ".join(f"{x},{y}" for x, y in points)
    parts.append(
        f'<polyline points="{path}" fill="none" stroke-linecap="round" stroke-linejoin="round" stroke="{color}" '
        f'stroke-width="{width}"/>'
    )


def joint(x, y):
    parts.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#cfcfcf" stroke="#444444" stroke-width="1.5"/>')


def rect(x, y, width, height, fill, stroke, radius=10, dash=None, stroke_width=2, opacity=1.0):
    dashes = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}" stroke="{stroke}" '
        f'stroke-width="{stroke_width}" opacity="{opacity}"{dashes}/>'
    )


def resistor(start, end, value):
    (x1, y1), (x2, y2) = start, end
    parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#8a8a8a" stroke-width="2.5"/>')
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    vertical = x1 == x2
    width, height = (16, 40) if vertical else (44, 16)
    rect(mx - width / 2, my - height / 2, width, height, "#d8c08f", "#7a6640", radius=7, stroke_width=1.5)
    for i, color in enumerate(BANDS[value]):
        if vertical:
            box = (mx - width / 2 + 1, my - height / 2 + 7 + 9 * i, width - 2, 5)
        else:
            box = (mx - width / 2 + 8 + 10 * i, my - height / 2 + 1, 5, height - 2)
        parts.append(f'<rect x="{box[0]}" y="{box[1]}" width="{box[2]}" height="{box[3]}" fill="{color}"/>')
    if vertical:
        text(mx + 14, my + 4, value, 12, anchor="start", weight="bold")
    else:
        text(mx, my - 13, value, 12, weight="bold")


def capacitor(start, end):
    (x1, y), (x2, _) = start, end
    wire([(x1, y), (x2, y)], "#8a8a8a", 2.5)
    mx = (x1 + x2) / 2
    rect(mx - 13, y - 12, 26, 24, "#f2c500", "#9c7a00", radius=8, stroke_width=1.5)
    text(mx, y + 30, "1 µF", 12, weight="bold")


def diode(x, y):
    """A diode on a horizontal wire, conducting right to left, with its band at the left."""
    parts.append(f'<path d="M {x + 14} {y - 11} L {x + 14} {y + 11} L {x - 8} {y} Z" fill="#2b2b2b"/>')
    parts.append(f'<rect x="{x - 12}" y="{y - 11}" width="4" height="22" fill="#2b2b2b"/>')
    text(x, y - 17, "1N5819", 12, weight="bold")


def controller():
    text(300, 98, "1 · At the ESP32-C3 (wrap it all in Kapton)", 16, weight="bold")
    rect(28, 108, 284, 382, "none", "#e0a800", radius=14, dash="8 5", stroke_width=3)
    rect(40, 120, 260, 358, "#eef6ff", "#4a78b5")
    text(170, 146, "ESP32-C3 SuperMini", 14, weight="bold")
    pins = (
        (175, "5V", POWER),
        (225, "GPIO0", READ),
        (290, "GND", GROUND),
        (355, "GPIO1", READ),
        (410, "GPIO5", DRIVE),
        (455, "GPIO6", DRIVE),
    )
    for y, label, color in pins:
        text(290, y + 4, label, 12.5, anchor="end", weight="bold", fill=color)
        joint(300, y)
    rect(54, 230, 26, 90, "#cfe0f5", "#4a78b5", radius=4)
    for y, line in ((336, "antenna"), (350, "(away from"), (363, "metal plate)")):
        text(67, y, line, 10, fill="#4a78b5")

    wire([(300, 175), (620, 175)], POWER)
    diode(475, 175)
    text(626, 171, "← rocker's black lug", 13, anchor="start", weight="bold")
    text(626, 187, "switched battery, about 4 V; the diode keeps", 11, anchor="start", fill="#666666")
    text(626, 201, "the ESP's USB from feeding the battery", 11, anchor="start", fill="#666666")
    wire([(300, 290), (620, 290)], GROUND)
    text(626, 295, "← GND (yellow wire's pad)", 13, anchor="start", weight="bold")

    for y in (225, 355):
        wire([(300, y), (440, y)], READ, 2.5)
        joint(360, y)
        resistor((360, y), (360, 290), "100k")
        resistor((440, y), (510, y), "20k")
        wire([(510, y), (620, y)], READ, 2.5)
    joint(360, 290)
    text(626, 230, "← brightness knob's clipped middle pin", 13, anchor="start", weight="bold")
    text(626, 360, "← color knob's clipped middle pin", 13, anchor="start", weight="bold")

    for y, label in ((410, "→ brightness knob's empty middle hole"), (455, "→ color knob's empty middle hole")):
        wire([(300, y), (440, y)], DRIVE, 2.5)
        resistor((440, y), (510, y), "1k")
        wire([(510, y), (620, y)], DRIVE, 2.5)
        text(626, y + 5, label, 13, anchor="start", weight="bold")
    text(626, 476, "30 AWG for all four knob wires", 11, anchor="start", fill="#666666")


def warning():
    rect(900, 108, 260, 150, "#fdecea", "#d62828", radius=12)
    text(1030, 134, "Never use the +V pad", 15, weight="bold", fill="#b71c1c")
    for i, line in enumerate(
        (
            "+V is boosted to 6.4–6.7 V,",
            "above the ESP's regulator limit.",
            "Power the ESP from the rocker's",
            "black lug instead.",
        )
    ):
        text(1030, 160 + 19 * i, line, 12.5, fill="#7f1d1d")


def knob():
    text(300, 548, "2 · At each knob (build two), side view", 16, weight="bold")
    rect(240, 590, 220, 56, "#b9bcc2", "#666666", radius=6)
    text(350, 623, "potentiometer", 13, weight="bold", fill="#222222")
    rect(340, 566, 20, 24, "#d9d9d9", "#777777", radius=2)
    for x, bottom in ((270, 742), (430, 742)):
        wire([(x, 646), (x, bottom)], "#9a9a9a", 5)
    wire([(350, 646), (350, 664)], "#9a9a9a", 5)
    rect(341, 656, 18, 14, "#e0a830", "#a87a00", radius=2, stroke_width=1, opacity=0.75)

    rect(180, 712, 340, 16, "#1d1d1d", "#000000", radius=2)
    for x in (270, 350, 430):
        rect(x - 11, 708, 22, 5, "#c98a4b", "#9c6430", radius=1, stroke_width=1)
        rect(x - 11, 727, 22, 5, "#c98a4b", "#9c6430", radius=1, stroke_width=1)
        rect(x - 4, 712, 8, 16, "#ffffff", "#9c6430", radius=0, stroke_width=1)
    for x in (270, 430):
        wire([(x, 646), (x, 742)], "#9a9a9a", 5)
        parts.append(f'<path d="M {x - 11} 732 L {x + 11} 732 L {x} 746 Z" fill="#d7d7d7" stroke="#888888"/>')

    wire([(350, 732), (350, 800)], "#8a8a8a", 2.5)
    joint(350, 800)
    resistor((175, 800), (350, 800), "100k")
    capacitor((350, 800), (430, 800))
    wire([(430, 800), (430, 746)], "#8a8a8a", 2.5)
    wire([(350, 800), (350, 830), (110, 830)], DRIVE, 2.5)
    text(104, 827, "drive wire", 13, anchor="end", weight="bold")
    text(104, 842, "from the 1k", 11, anchor="end", fill="#666666")
    wire([(350, 664), (150, 664), (150, 800), (110, 800)], READ, 2.5)
    joint(350, 664)
    joint(150, 800)
    wire([(150, 800), (175, 800)], "#8a8a8a", 2.5)
    text(104, 797, "read wire", 13, anchor="end", weight="bold")
    text(104, 812, "to the 20k", 11, anchor="end", fill="#666666")
    text(160, 650, "around the board's edge", 11, anchor="start", fill="#666666")
    text(520, 704, "pot side", 11, anchor="end", fill="#666666")
    text(520, 746, "back", 11, anchor="end", fill="#666666")
    text(262, 762, "REF", 12, anchor="end", weight="bold")
    text(440, 760, "GND", 12, anchor="start", weight="bold")


def notes():
    lines = (
        ("Desolder the pot and clip its middle pin short.", False),
        ("Solder the read wire to the stub, cover the joint", False),
        ("in Kapton, and run it around the board's edge.", True),
        ("Refit the pot a few millimeters high and solder", False),
        ("only the outer pins and the two mounting tabs.", True),
        ("On the back, solder the drive wire, a 100k and a", False),
        ("1 µF into the empty middle hole. Splice the 100k", True),
        ("to the read wire; the 1 µF goes to the GND pin.", True),
        ("If the ESP is booting or stopped, the knob still", False),
        ("reaches the controller through the 100k.", True),
        ("To undo it, jumper the stub back into its hole.", False),
    )
    y = 600
    for line, continued in lines:
        text(640 if continued else 628, y, line if continued else "• " + line, 12.5, anchor="start", fill="#333333")
        y += 21 if continued else 25


parts.append(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" '
    'font-family="Helvetica, Arial, sans-serif">'
)
parts.append(f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#ffffff"/>')
text(WIDTH / 2, 34, "Raleno PLV-S116 harness", 22, weight="bold")
text(WIDTH / 2, 58, "The ESP sits between each knob and the panel's controller. Not to scale.", 13, fill="#555555")
controller()
warning()
knob()
notes()
parts.append("</svg>")
Path(sys.argv[1]).write_text("\n".join(parts) + "\n")
print(f"wrote {sys.argv[1]}")
