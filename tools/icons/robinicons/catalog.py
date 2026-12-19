# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Icon catalog. Every shape is original and drawn in a local 0..100 box."""
from dataclasses import dataclass
import math
from typing import Callable

from . import shapes as s

APP_BOX = "translate(26 26) scale(0.76)"
ICON_BOX = "translate(14 14)"

KINDS = ("apps", "actions", "status", "places", "mimetypes")
CONTEXTS = {
    "apps": "Applications",
    "actions": "Actions",
    "status": "Status",
    "places": "Places",
    "mimetypes": "MimeTypes",
}


@dataclass(frozen=True)
class Icon:
    name: str
    kind: str
    symbolic: bool
    draw: Callable


def _app(motif) -> Callable:
    def draw(c):
        c.tile()
        c.in_group(APP_BOX, motif)
    return draw


def _icon(motif) -> Callable:
    def draw(c):
        c.in_group(ICON_BOX, motif)
    return draw


# ---------------------------------------------------------------- motifs


def m_loop(g):
    g.fill(s.pill(18, 10, 17, 74), "accent")
    g.fill(s.ring(52, 61, 31, 19), "ink", rule="evenodd")
    g.fill(s.circle(78, 22, 11), "secondary")


def m_pinwheel(g):
    blades = (("accent", -90 + 14), ("ink", 14), ("accent", 104), ("ink", 194))
    for role, angle in blades:
        g.in_group(f"translate(50 50) rotate({angle})",
                   lambda part, role=role: part.fill(s.leaf(42, 25), role))


def m_sprout(g):
    g.fill(s.pill(46, 40, 9, 52), "ink")
    g.in_group("translate(50 54) rotate(-152)", lambda part: part.fill(s.leaf(40, 24), "accent"))
    g.in_group("translate(50 54) rotate(-28)", lambda part: part.fill(s.leaf(40, 24), "secondary"))


def m_folder(g, motif):
    g.fill(s.folder(8, 12, 84, 74, motif), "ink")
    if motif == "curve":
        g.stroke("M 24 68 Q 44 54 62 62", "accent", 7)
    elif motif == "pill":
        g.fill(s.pill(30, 62, 34, 10), "accent")
    else:
        g.fill(s.rounded_rect(26, 58, 36, 9, 4.5), "accent")


def m_gear(g):
    g.fill(s.gear(50, 50, 47, 35, 8), "ink")
    g.fill(s.circle(50, 50, 15), "accent")


def m_terminal(g):
    g.fill(s.rounded_rect(4, 14, 92, 72, 12), "ink")
    g.stroke("M 24 34 L 40 48 L 24 62", "cut", 9)
    g.stroke("M 50 64 H 70", "cut", 9)


def m_globe(g):
    g.fill(s.circle(50, 50, 40), "accent")
    g.stroke(s.ellipse(50, 50, 16, 40), "cut", 7)
    g.stroke("M 11 50 H 89", "cut", 7)
    g.stroke("M 15 34 H 85", "cut", 7)
    g.stroke("M 15 66 H 85", "cut", 7)


def m_image(g):
    g.stroke(s.rounded_rect(8, 16, 84, 68, 12), "ink", 9)
    g.fill(s.circle(33, 38, 9), "accent")
    g.fill(s.polygon((16, 76), (40, 46), (56, 66), (66, 55), (86, 76)), "accent")


def m_page(g, lines=3):
    g.fill(s.polygon((20, 8), (60, 8), (82, 30), (82, 92), (20, 92)), "ink")
    g.fill(s.polygon((60, 8), (82, 30), (60, 30)), "accent")
    for index in range(lines):
        width = 40 if index < lines - 1 else 26
        g.fill(s.rounded_rect(30, 44 + index * 13, width, 7, 3.5), "cut")


def m_editor(g):
    m_page(g, 2)
    g.in_group("translate(58 58) rotate(-45)",
               lambda part: (part.fill(s.rounded_rect(0, -6, 44, 12, 6), "accent"),
                             part.fill(s.polygon((0, -6), (-14, 0), (0, 6)), "secondary")))


def m_camera(g):
    g.fill(s.rounded_rect(8, 26, 84, 58, 12), "ink")
    g.fill(s.rounded_rect(34, 16, 26, 14, 6), "ink")
    g.fill(s.ring(50, 56, 21, 13), "cut", rule="evenodd")
    g.fill(s.circle(50, 56, 7), "accent")


def m_note(g):
    g.fill(s.ellipse(30, 74, 15, 11), "ink")
    g.fill(s.ellipse(70, 66, 15, 11), "ink")
    g.fill(s.rounded_rect(38, 22, 8, 52, 4), "ink")
    g.fill(s.rounded_rect(78, 14, 8, 52, 4), "ink")
    g.fill(s.polygon((38, 22), (86, 14), (86, 30), (38, 38)), "accent")


def m_sparkle(g, cx, cy, r, role):
    k = r * 0.27
    g.fill(s.polygon((cx, cy - r), (cx + k, cy - k), (cx + r, cy), (cx + k, cy + k),
                     (cx, cy + r), (cx - k, cy + k), (cx - r, cy), (cx - k, cy - k)), role)


def m_ai(g):
    m_sparkle(g, 42, 56, 38, "ink")
    m_sparkle(g, 78, 24, 16, "accent")


def m_layers(g):
    g.fill(s.polygon((50, 12), (88, 34), (50, 56), (12, 34)), "accent")
    g.stroke(s.polyline((12, 51), (50, 72), (88, 51)), "ink", 9)
    g.stroke(s.polyline((12, 68), (50, 89), (88, 68)), "ink", 9)


def m_install(g):
    g.stroke(s.rounded_rect(12, 28, 76, 60, 12), "ink", 9)
    g.stroke("M 50 10 V 52", "ink", 10)
    g.stroke("M 35 39 L 50 55 L 65 39", "accent", 10)


def m_x(g):
    g.stroke("M 22 22 L 78 78", "ink", 12)
    g.stroke("M 78 22 L 22 78", "ink", 12)


def m_minimize(g):
    g.stroke("M 20 50 H 80", "ink", 11)


def m_maximize(g):
    g.stroke(s.rounded_rect(20, 20, 60, 60, 10), "ink", 10)


def m_restore(g):
    g.stroke(s.rounded_rect(12, 28, 48, 48, 8), "ink", 9)
    g.stroke(s.rounded_rect(38, 12, 50, 50, 8), "ink", 9)


def m_menu(g):
    for y in (26, 50, 74):
        g.stroke(f"M 18 {y} H 82", "ink", 10)


def m_add(g):
    g.stroke("M 50 20 V 80", "ink", 12)
    g.stroke("M 20 50 H 80", "ink", 12)


def m_remove(g):
    g.stroke("M 20 50 H 80", "ink", 12)


def m_edit(g):
    g.stroke("M 34 64 L 68 30", "ink", 15)
    g.fill(s.polygon((34, 56), (44, 66), (16, 84)), "secondary")
    g.stroke("M 16 92 H 84", "accent", 8)


def m_copy(g):
    g.stroke(s.rounded_rect(12, 28, 48, 48, 8), "ink", 9)
    g.fill(s.rounded_rect(38, 12, 50, 50, 8), "ink")
    g.fill(s.rounded_rect(48, 22, 30, 8, 4), "cut")
    g.fill(s.rounded_rect(48, 38, 30, 8, 4), "cut")


def m_move(g):
    g.stroke("M 50 18 V 82", "ink", 9)
    g.stroke("M 18 50 H 82", "ink", 9)
    g.stroke("M 38 32 L 50 18 L 62 32", "ink", 9)
    g.stroke("M 38 68 L 50 82 L 62 68", "ink", 9)
    g.stroke("M 32 38 L 18 50 L 32 62", "ink", 9)
    g.stroke("M 68 38 L 82 50 L 68 62", "ink", 9)


def m_delete(g):
    g.stroke("M 18 28 H 82", "ink", 9)
    g.stroke("M 38 28 V 18 H 62 V 28", "ink", 9)
    g.stroke("M 26 28 L 30 86 H 70 L 74 28", "ink", 9)
    g.stroke("M 43 42 V 72", "ink", 8)
    g.stroke("M 57 42 V 72", "ink", 8)


def m_back(g):
    g.stroke("M 24 50 H 78", "ink", 11)
    g.stroke("M 46 26 L 22 50 L 46 74", "ink", 11)


def m_forward(g):
    g.stroke("M 22 50 H 76", "ink", 11)
    g.stroke("M 54 26 L 78 50 L 54 74", "ink", 11)


def m_up(g):
    g.stroke("M 50 80 V 22", "ink", 11)
    g.stroke("M 26 44 L 50 20 L 74 44", "ink", 11)


def m_down(g):
    g.stroke("M 50 20 V 78", "ink", 11)
    g.stroke("M 26 56 L 50 80 L 74 56", "ink", 11)


def _arrow_arc(g, cx, cy, r, start, end, role="ink", width=10, head=14):
    g.stroke(s.arc(cx, cy, r, start, end), role, width)
    angle = math.radians(end)
    cos, sin = math.cos(angle), math.sin(angle)
    x, y = cx + r * cos, cy + r * sin
    tip = (x + cos * head * 0.9, y + sin * head * 0.9)
    base_x, base_y = x - cos * head * 0.15, y - sin * head * 0.15
    tangent_x, tangent_y = -sin, cos
    side = head * 0.85
    g.fill(s.polygon(tip,
                     (base_x + tangent_x * side, base_y + tangent_y * side),
                     (base_x - tangent_x * side, base_y - tangent_y * side)), role)


def m_refresh(g):
    _arrow_arc(g, 50, 50, 32, 200, 348)
    _arrow_arc(g, 50, 50, 32, 20, 168)


def m_restart(g):
    _arrow_arc(g, 50, 50, 34, 300, 238)


def m_power(g):
    g.stroke(s.arc(50, 52, 28, -60, 240), "ink", 10)
    g.stroke("M 50 10 V 50", "ink", 10)


def m_logout(g):
    g.stroke(s.polyline((58, 14), (22, 14), (22, 86), (58, 86)), "ink", 9)
    g.stroke("M 44 50 H 84", "ink", 10)
    g.stroke("M 66 32 L 84 50 L 66 68", "ink", 10)


def m_lock(g):
    body = s.rounded_rect(22, 42, 56, 44, 10)
    keyhole = s.circle(50, 62, 7) + " " + s.rounded_rect(46, 64, 8, 14, 4)
    g.fill(body + " " + keyhole, "ink", rule="evenodd")
    g.stroke("M 34 42 V 32 a 16 16 0 0 1 32 0 V 42", "ink", 10)


def m_speaker(g):
    g.fill(s.polygon((8, 36), (26, 36), (50, 14), (50, 86), (26, 64), (8, 64)), "ink")


def m_volume_up(g):
    m_speaker(g)
    g.stroke(s.arc(50, 50, 18, -48, 48), "ink", 9)
    g.stroke(s.arc(50, 50, 34, -48, 48), "ink", 9)


def m_volume_down(g):
    m_speaker(g)
    g.stroke(s.arc(50, 50, 20, -48, 48), "ink", 9)


def m_volume_mute(g):
    m_speaker(g)
    g.stroke("M 64 36 L 90 64", "secondary", 9)
    g.stroke("M 90 36 L 64 64", "secondary", 9)


def m_play(g):
    d = s.polygon((28, 16), (84, 50), (28, 84))
    g.fill(d, "ink")
    g.stroke(d, "ink", 6)


def m_pause(g):
    g.fill(s.pill(30, 20, 14, 60), "ink")
    g.fill(s.pill(56, 20, 14, 60), "ink")


def m_skip_next(g):
    d = s.polygon((22, 18), (64, 50), (22, 82))
    g.fill(d, "ink")
    g.stroke(d, "ink", 6)
    g.fill(s.pill(72, 20, 10, 60), "ink")


def m_skip_previous(g):
    d = s.polygon((78, 18), (36, 50), (78, 82))
    g.fill(d, "ink")
    g.stroke(d, "ink", 6)
    g.fill(s.pill(18, 20, 10, 60), "ink")


def m_download(g):
    g.stroke("M 50 14 V 62", "ink", 11)
    g.stroke("M 26 42 L 50 66 L 74 42", "ink", 11)
    g.stroke("M 18 84 H 82", "ink", 10)


def m_upload(g):
    g.stroke("M 50 64 V 16", "ink", 11)
    g.stroke("M 26 38 L 50 14 L 74 38", "ink", 11)
    g.stroke("M 18 84 H 82", "ink", 10)


def m_save(g):
    g.stroke(s.rounded_rect(14, 14, 72, 72, 12), "ink", 9)
    g.fill(s.rounded_rect(33, 14, 32, 22, 5), "accent")
    g.fill(s.rounded_rect(30, 54, 40, 32, 6), "ink")


def m_open(g):
    folder = s.folder(8, 12, 84, 74, "curve")
    play = s.polygon((44, 36), (68, 48), (44, 60))
    if g.symbolic:
        g.fill(folder + " " + play, "ink", rule="evenodd")
    else:
        g.fill(folder, "ink")
        g.fill(play, "cut")


def m_zoom_in(g):
    g.fill(s.ring(38, 38, 29, 19), "ink", rule="evenodd")
    g.stroke("M 59 59 L 86 86", "ink", 11)
    g.stroke("M 38 29 V 47", "accent", 8)
    g.stroke("M 29 38 H 47", "accent", 8)


def m_zoom_out(g):
    g.fill(s.ring(38, 38, 29, 19), "ink", rule="evenodd")
    g.stroke("M 59 59 L 86 86", "ink", 11)
    g.stroke("M 29 38 H 47", "accent", 8)


def m_grid(g):
    g.fill(s.rounded_rect(12, 12, 34, 34, 9), "ink")
    g.fill(s.rounded_rect(54, 12, 34, 34, 9), "ink")
    g.fill(s.rounded_rect(12, 54, 34, 34, 9), "ink")
    g.fill(s.rounded_rect(54, 54, 34, 34, 9), "accent")


def m_list(g):
    for y in (24, 50, 76):
        g.fill(s.circle(18, y, 8), "accent")
        g.fill(s.pill(36, y - 6, 50, 12), "ink")


def m_pin(g):
    g.fill(s.circle(50, 32, 24), "ink")
    g.fill(s.polygon((32, 46), (50, 94), (68, 46)), "ink")
    g.fill(s.circle(50, 32, 10), "cut")


def m_chevron_down(g):
    g.stroke("M 22 34 L 50 64 L 78 34", "ink", 11)


def m_chevron_right(g):
    g.stroke("M 36 22 L 64 50 L 36 78", "ink", 11)


def m_expand(g):
    for points in (((16, 38), (16, 16), (38, 16)), ((62, 16), (84, 16), (84, 38)),
                   ((84, 62), (84, 84), (62, 84)), ((38, 84), (16, 84), (16, 62))):
        g.stroke(s.polyline(*points), "ink", 9)


def m_collapse(g):
    for points in (((38, 14), (38, 38), (14, 38)), ((62, 14), (62, 38), (86, 38)),
                   ((86, 62), (62, 62), (62, 86)), ((14, 62), (38, 62), (38, 86))):
        g.stroke(s.polyline(*points), "ink", 9)


def m_bell(g):
    g.fill("M 22 70 V 52 a 28 28 0 0 1 56 0 V 70 L 84 80 H 16 Z", "ink")
    g.fill(s.rounded_rect(14, 80, 72, 8, 4), "ink")
    g.fill(s.circle(50, 90, 7), "accent")


def m_wifi(g):
    for radius in (20, 36, 52):
        g.stroke(s.arc(50, 82, radius, -135, -45), "ink", 9)
    g.fill(s.circle(50, 82, 8), "ink")


def m_network_offline(g):
    for radius in (22, 42):
        g.stroke(s.arc(50, 82, radius, -135, -45), "ink", 9)
    g.fill(s.circle(50, 82, 8), "ink")
    g.stroke("M 16 16 L 84 84", "secondary", 10)


def m_wired(g):
    g.stroke(s.rounded_rect(10, 16, 80, 52, 8), "ink", 9)
    g.stroke("M 50 68 V 82", "ink", 9)
    g.stroke("M 28 86 H 72", "ink", 9)
    g.fill(s.circle(50, 42, 8), "accent")


def m_pair(g):
    g.fill(s.ring(50, 32, 19, 10), "ink", rule="evenodd")
    g.fill(s.ring(50, 68, 19, 10), "ink", rule="evenodd")
    g.fill(s.pill(46, 44, 8, 12), "accent")


def _battery(g, level: float, role: str = "accent", bolt: bool = False):
    g.stroke(s.rounded_rect(8, 32, 72, 36, 10), "ink", 8)
    g.fill(s.pill(84, 42, 10, 16), "ink")
    if level > 0:
        g.fill(s.rounded_rect(16, 40, 56 * level, 20, 4), role)
    if bolt:
        g.fill(s.polygon((54, 14), (34, 52), (50, 52), (44, 86), (68, 44), (52, 44)), "ink")


def m_battery_full(g):
    _battery(g, 1.0)


def m_battery_good(g):
    _battery(g, 0.66)


def m_battery_low(g):
    _battery(g, 0.26, "secondary")


def m_battery_charging(g):
    _battery(g, 0.5, "accent", bolt=True)


def m_brightness(g):
    g.stroke(s.circle(50, 50, 16), "ink", 9)
    g.stroke(s.spokes(50, 50, 26, 38, 8), "ink", 9)


def m_dark_mode(g):
    g.fill(s.circle(50, 50, 36) + " " + s.circle(66, 38, 30), "ink", rule="evenodd")


def m_light_mode(g):
    g.fill(s.circle(50, 50, 20), "ink")
    g.stroke(s.spokes(50, 50, 28, 38, 8), "ink", 9)


def m_airplane(g):
    g.fill(s.polygon((10, 48), (90, 12), (58, 88), (46, 58)), "ink")
    g.stroke("M 46 58 L 90 12", "accent", 7)


def m_microphone(g):
    g.fill(s.pill(38, 8, 24, 46), "ink")
    g.stroke("M 24 46 V 50 a 26 26 0 0 0 52 0 V 46", "ink", 9)
    g.stroke("M 50 76 V 88", "ink", 9)
    g.stroke("M 34 88 H 66", "ink", 9)


def m_updates(g):
    _arrow_arc(g, 50, 50, 36, 300, 238)
    g.stroke("M 50 34 V 58", "ink", 9)
    g.stroke("M 38 48 L 50 60 L 62 48", "accent", 9)


def m_home(g):
    g.stroke("M 12 52 L 50 16 L 88 52", "ink", 10)
    g.stroke("M 24 46 V 84 H 76 V 46", "ink", 10)
    g.fill(s.rounded_rect(42, 62, 16, 22, 4), "accent")


def m_place_folder(g, badge=None):
    shapes = {
        None: [s.pill(28, 58, 36, 9)],
        "documents": [s.rounded_rect(52, 38, 28, 34, 5)],
        "download": [s.polygon((66, 38), (80, 52), (71, 52), (71, 68), (61, 68), (61, 52), (52, 52))],
        "music": [s.circle(60, 64, 8), s.pill(64, 40, 6, 26), s.polygon((64, 38), (82, 34), (82, 44), (64, 48))],
        "pictures": [s.rounded_rect(50, 38, 30, 28, 6)],
        "videos": [s.rounded_rect(50, 38, 30, 28, 6), s.polygon((60, 45), (73, 52), (60, 59))],
        "recent": [s.circle(66, 54, 16)],
    }
    details = {
        None: [],
        "documents": [s.rounded_rect(58, 46, 16, 5, 2.5), s.rounded_rect(58, 56, 16, 5, 2.5)],
        "download": [],
        "music": [],
        "pictures": [s.circle(59, 47, 4), s.polygon((55, 64), (66, 50), (80, 64))],
        "videos": [],
        "recent": ["M 66 44 V 54 L 73 59"],
    }
    folder = s.folder(8, 14, 84, 72, "tab")
    if g.symbolic:
        g.fill(folder + " " + " ".join(shapes[badge]), "ink", rule="evenodd")
        return
    g.fill(folder, "ink")
    for shape in shapes[badge]:
        g.fill(shape, "accent")
    for detail in details[badge]:
        if isinstance(detail, str):
            g.stroke(detail, "cut", 5)
        else:
            g.fill(detail, "cut")


def m_recent(g):
    if g.symbolic:
        g.stroke(s.circle(50, 50, 36), "ink", 8)
        g.stroke("M 50 28 V 50 L 68 60", "ink", 8)
        return
    g.fill(s.circle(50, 50, 38), "ink")
    g.stroke("M 50 26 V 50 L 68 60", "cut", 9)
    g.fill(s.circle(50, 50, 6), "cut")


def m_computer(g):
    g.stroke(s.rounded_rect(8, 14, 84, 54, 8), "ink", 9)
    g.fill(s.pill(38, 74, 24, 8), "ink")
    g.fill(s.pill(24, 86, 52, 8), "ink")


def m_network(g):
    if g.symbolic:
        g.stroke(s.circle(50, 50, 38), "ink", 8)
        g.stroke(s.ellipse(50, 50, 15, 38), "ink", 7)
        g.stroke("M 12 50 H 88", "ink", 7)
        g.stroke("M 16 34 H 84", "ink", 7)
        g.stroke("M 16 66 H 84", "ink", 7)
        return
    g.fill(s.circle(50, 50, 40), "ink")
    g.stroke(s.ellipse(50, 50, 16, 40), "cut", 7)
    g.stroke("M 11 50 H 89", "cut", 7)
    g.stroke("M 15 34 H 85", "cut", 7)
    g.stroke("M 15 66 H 85", "cut", 7)


def m_trash_place(g):
    m_delete(g)


def m_text(g):
    m_page(g, 4)


def m_pdf(g):
    m_page(g, 2)
    g.fill(s.rounded_rect(28, 62, 44, 20, 6), "accent")
    g.fill(s.rounded_rect(36, 68, 20, 8, 4), "cut")


def m_audio(g):
    m_note(g)


def m_video(g):
    g.stroke(s.rounded_rect(8, 18, 84, 64, 12), "ink", 9)
    g.fill(s.polygon((40, 34), (66, 50), (40, 66)), "accent")


def m_archive(g):
    g.fill(s.rounded_rect(10, 30, 80, 58, 10), "ink")
    g.fill(s.rounded_rect(6, 12, 88, 20, 7), "accent")
    g.fill(s.pill(44, 46, 12, 34), "cut")
    g.fill(s.circle(50, 56, 4), "accent")


def m_executable(g):
    m_terminal(g)


def m_generic(g):
    g.fill(s.polygon((20, 8), (60, 8), (82, 30), (82, 92), (20, 92)), "ink")
    g.fill(s.polygon((60, 8), (82, 30), (60, 30)), "accent")
    g.fill(s.circle(50, 60, 9), "cut")


def _start_motif(g):
    motif = g.style.start_motif
    if motif == "pinwheel":
        m_pinwheel(g)
    elif motif == "sprout":
        m_sprout(g)
    else:
        m_loop(g)


def _m_search(g):
    g.fill(s.ring(42, 42, 30, 20), "ink", rule="evenodd")
    g.stroke("M 61 61 L 86 86", "ink", 12)


# ---------------------------------------------------------------- catalog


def _entries() -> list[Icon]:
    items: list[Icon] = []

    def app(name, motif):
        items.append(Icon(name, "apps", False, _app(motif)))

    def symbolic(name, kind, motif):
        items.append(Icon(name, kind, True, _icon(motif)))

    app("robin-start", _start_motif)
    app("robin-files", lambda g: m_folder(g, g.style.folder_motif))
    app("robin-settings", m_gear)
    app("robin-terminal", m_terminal)
    app("robin-browser", m_globe)
    app("robin-viewer", m_image)
    app("robin-document", lambda g: m_page(g, 3))
    app("robin-editor", m_editor)
    app("robin-camera", m_camera)
    app("robin-music", m_note)
    app("robin-ai", m_ai)
    app("robin-snapshots", m_layers)
    app("robin-installer", m_install)

    for name, motif in (
        ("search", _m_search),
        ("close", m_x),
        ("minimize", m_minimize),
        ("maximize", m_maximize),
        ("restore", m_restore),
        ("menu", m_menu),
        ("add", m_add),
        ("remove", m_remove),
        ("edit", m_edit),
        ("copy", m_copy),
        ("move", m_move),
        ("delete", m_delete),
        ("back", m_back),
        ("forward", m_forward),
        ("up", m_up),
        ("down", m_down),
        ("refresh", m_refresh),
        ("restart", m_restart),
        ("power", m_power),
        ("logout", m_logout),
        ("lock", m_lock),
        ("volume-up", m_volume_up),
        ("volume-down", m_volume_down),
        ("volume-mute", m_volume_mute),
        ("play", m_play),
        ("pause", m_pause),
        ("skip-next", m_skip_next),
        ("skip-previous", m_skip_previous),
        ("download", m_download),
        ("upload", m_upload),
        ("save", m_save),
        ("open", m_open),
        ("zoom-in", m_zoom_in),
        ("zoom-out", m_zoom_out),
        ("grid", m_grid),
        ("list", m_list),
        ("pin", m_pin),
        ("overflow", m_chevron_down),
        ("chevron-right", m_chevron_right),
        ("expand", m_expand),
        ("collapse", m_collapse),
    ):
        symbolic(name, "actions", motif)

    for name, motif in (
        ("network-wifi", m_wifi),
        ("network-offline", m_network_offline),
        ("network-wired", m_wired),
        ("bluetooth", m_pair),
        ("battery-full", m_battery_full),
        ("battery-good", m_battery_good),
        ("battery-low", m_battery_low),
        ("battery-charging", m_battery_charging),
        ("volume-high", m_volume_up),
        ("volume-low", m_volume_down),
        ("volume-muted", m_volume_mute),
        ("brightness", m_brightness),
        ("dark-mode", m_dark_mode),
        ("light-mode", m_light_mode),
        ("airplane-mode", m_airplane),
        ("microphone", m_microphone),
        ("notifications", m_bell),
        ("updates", m_updates),
    ):
        symbolic(name, "status", motif)

    for name, motif in (
        ("home", m_home),
        ("folder", lambda g: m_place_folder(g)),
        ("folder-documents", lambda g: m_place_folder(g, "documents")),
        ("folder-download", lambda g: m_place_folder(g, "download")),
        ("folder-music", lambda g: m_place_folder(g, "music")),
        ("folder-pictures", lambda g: m_place_folder(g, "pictures")),
        ("folder-videos", lambda g: m_place_folder(g, "videos")),
        ("recent", m_recent),
        ("trash", m_trash_place),
        ("computer", m_computer),
        ("network", m_network),
    ):
        symbolic(name, "places", motif)

    for name, motif in (
        ("text", m_text),
        ("pdf", m_pdf),
        ("image", m_image),
        ("audio", m_audio),
        ("video", m_video),
        ("archive", m_archive),
        ("executable", m_executable),
        ("generic", m_generic),
    ):
        items.append(Icon(name, "mimetypes", False, _icon(motif)))

    return items


ICONS: tuple[Icon, ...] = tuple(_entries())
