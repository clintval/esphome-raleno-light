"""Draw the wiring guide for the harness.

Run with: python scripts/make_wiring.py docs/wiring.svg
"""

import sys
from pathlib import Path

WIDTH, HEIGHT = 1180, 780
POWER, RAIL, SIGNAL, GROUND = "#d62828", "#8e44ad", "#1f9e89", "#264b8c"
TEN_K = ["#7b4a12", "#000000", "#ee7a00"]
HUNDRED = ["#7b4a12", "#000000", "#7b4a12"]

parts = []


def text(x, y, value, size=13, anchor="middle", weight="normal", fill="#222222"):
    parts.append(
        f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" font-weight="{weight}" '
        f'fill="{fill}">{value}</text>'
    )


def wire(points, color, width=3.0, outline=False):
    path = " ".join(f"{x},{y}" for x, y in points)
    style = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    if outline:
        parts.append(f'<polyline points="{path}" {style} stroke="#555555" stroke-width="{width + 3}"/>')
    parts.append(f'<polyline points="{path}" {style} stroke="{color}" stroke-width="{width}"/>')


def joint(x, y):
    parts.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#cfcfcf" stroke="#444444" stroke-width="1.5"/>')


def rect(x, y, width, height, fill, stroke, radius=10, dash=None, stroke_width=2):
    dashes = f' stroke-dasharray="{dash}"' if dash else ""
    parts.append(
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}" stroke="{stroke}" '
        f'stroke-width="{stroke_width}"{dashes}/>'
    )


def resistor(start, end, bands):
    (x1, y1), (x2, y2) = start, end
    parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#8a8a8a" stroke-width="2.5"/>')
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    vertical = x1 == x2
    width, height = (16, 44) if vertical else (44, 16)
    rect(mx - width / 2, my - height / 2, width, height, "#d8c08f", "#7a6640", radius=7, stroke_width=1.5)
    for i, color in enumerate(bands):
        if vertical:
            box = (mx - width / 2 + 1, my - height / 2 + 8 + 10 * i, width - 2, 5)
        else:
            box = (mx - width / 2 + 8 + 10 * i, my - height / 2 + 1, 5, height - 2)
        parts.append(f'<rect x="{box[0]}" y="{box[1]}" width="{box[2]}" height="{box[3]}" fill="{color}"/>')


def controller():
    text(300, 100, "1 · At the ESP32-C3 (wrap it all in Kapton)", 16, weight="bold")
    rect(28, 106, 274, 286, "none", "#e0a800", radius=14, dash="8 5", stroke_width=3)
    rect(40, 118, 250, 262, "#eef6ff", "#4a78b5")
    text(165, 146, "ESP32-C3 SuperMini", 14, weight="bold")
    for y, label, color in ((175, "5V", POWER), (205, "GND", GROUND), (240, "3V3", RAIL)):
        text(280, y + 4, label, 12.5, anchor="end", weight="bold", fill=color)
        joint(290, y)
    for y, label in ((300, "GPIO5"), (350, "GPIO6")):
        text(280, y + 4, label, 12.5, anchor="end", weight="bold", fill=SIGNAL)
        joint(290, y)
    rect(52, 200, 26, 90, "#cfe0f5", "#4a78b5", radius=4)
    for y, line in ((306, "antenna"), (320, "(away from"), (333, "metal plate)")):
        text(65, y, line, 10, fill="#4a78b5")

    wire([(290, 175), (560, 175)], POWER)
    text(566, 171, "← rocker's black lug", 13, anchor="start", weight="bold")
    text(566, 187, "switched battery, about 4 V", 11, anchor="start", fill="#666666")
    wire([(290, 205), (560, 205)], GROUND)
    text(566, 210, "← GND (yellow wire's pad)", 13, anchor="start", weight="bold")

    wire([(290, 240), (390, 240)], RAIL, 2.5)
    joint(330, 240)
    resistor((330, 240), (330, 300), TEN_K)
    resistor((390, 240), (390, 350), TEN_K)
    text(320, 274, "10k", 12, anchor="end", weight="bold")
    text(400, 300, "10k", 12, anchor="start", weight="bold")
    joint(330, 300)
    joint(390, 350)
    for y, label in ((300, "→ gate A (warm)"), (350, "→ gate B (cool)")):
        wire([(290, y), (440, y)], SIGNAL, 2.5)
        resistor((440, y), (510, y), HUNDRED)
        text(475, y - 13, "100Ω", 12.5, weight="bold")
        wire([(510, y), (560, y)], SIGNAL, 2.5)
        text(566, y + 5, label, 13, anchor="start", weight="bold")
    text(566, 371, "30 AWG is fine", 11, anchor="start", fill="#666666")


def warning():
    rect(760, 120, 380, 120, "#fdecea", "#d62828", radius=12)
    text(950, 148, "Never power the ESP from the +V pad", 15, weight="bold", fill="#b71c1c")
    text(950, 172, "+V is boosted to 6.4–6.7 V, above the regulator's", 12.5, fill="#7f1d1d")
    text(950, 190, "limit on the ESP32-C3 SuperMini. The rocker's black", 12.5, fill="#7f1d1d")
    text(950, 208, "lug carries the battery after the switch instead.", 12.5, fill="#7f1d1d")
    text(950, 226, "Nothing in this harness connects to +V.", 12.5, weight="bold", fill="#7f1d1d")


def transistor():
    parts.append('<g transform="translate(110,0)">')
    text(290, 432, "2 · In each LED wire (build two)", 16, weight="bold")
    rect(200, 470, 200, 200, "#fff8e1", "#e0a800", radius=16, dash="7 5")
    rect(255, 535, 90, 70, "#2b2b2b", "#000000", radius=6, stroke_width=1.5)
    text(300, 566, "AO3400A", 12, weight="bold", fill="#ffffff")
    text(300, 583, "marking up", 10, fill="#cccccc")
    for x, top, height, label, lx, ly in (
        (300, 505, 30, "D (3)", 316, 515),
        (272, 605, 30, "G (1)", 250, 628),
        (328, 605, 30, "S (2)", 350, 628),
    ):
        rect(x - 6, top, 12, height, "#c9c9c9", "#666666", radius=0, stroke_width=1)
        text(lx, ly, label, 12, weight="bold", fill="#444444")
    wire([(300, 505), (300, 485), (90, 485)], "#f4f4f4", 7, outline=True)
    text(84, 490, "LED wire", 13, anchor="end", weight="bold")
    text(84, 506, "white (A) or black (B)", 11, anchor="end", fill="#666666")
    wire([(328, 635), (328, 700), (560, 700)], "#9a9a9a", 7, outline=True)
    text(566, 705, "→ −A pad (A) or −B pad (B)", 13, anchor="start", weight="bold")
    wire([(272, 635), (272, 655), (90, 655)], SIGNAL, 2.5)
    text(84, 652, "gate wire", 13, anchor="end", weight="bold")
    text(84, 668, "from the ESP", 11, anchor="end", fill="#666666")
    text(
        66,
        745,
        "Dashed outline: heat shrink over the transistor; tape the wires down beside it.",
        12.5,
        anchor="start",
        fill="#7a5a00",
    )
    parts.append("</g>")


def notes():
    for i, note in enumerate(
        (
            "Drain and source carry up to about 1.5 A: use 26 AWG or thicker.",
            "On a SOT-23 adapter: pad 1 is G, pad 2 is S, pad 3 is D.",
            "ESP booting or crashed: the 10k pull-ups hold both gates high,",
            "   so the LEDs stay on and the panel works as stock.",
            "−A is the warm channel and −B the cool one.",
        )
    ):
        continued = note.startswith(" ")
        x = 712 if continued else 700
        text(x, 470 + 24 * i, note.strip() if continued else "• " + note, 12.5, anchor="start", fill="#333333")


parts.append(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" '
    'font-family="Helvetica, Arial, sans-serif">'
)
parts.append(f'<rect width="{WIDTH}" height="{HEIGHT}" fill="#ffffff"/>')
text(WIDTH / 2, 34, "Raleno PLV-S116 harness", 22, weight="bold")
text(
    WIDTH / 2, 58, "The resistors sit at the ESP; each LED wire gets one transistor. Not to scale.", 13, fill="#555555"
)
controller()
warning()
transistor()
notes()
parts.append("</svg>")
Path(sys.argv[1]).write_text("\n".join(parts) + "\n")
print(f"wrote {sys.argv[1]}")
