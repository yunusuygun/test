"""
RELAVANT Gamer — wrist-rest MOUSEPAD v5 (usability fix).

Hero layout (user at front / -Y):
  [ ROUND WRIST + RELAVANT ]     ← clean forearm path — NO pens
  [ LARGE SMOOTH MOUSE DECK ]    ← primary use, majority of footprint
  [ CTRL CRADLE | CABLE | STANDS + PENS ]  ← rear/right utility only

Critical v5 fixes:
  - Pen wells OFF left wrist/arm path → rear-right utility zone
  - Much larger glass-smooth mouse deck
  - DualSense/Xbox BODY cradle (grips + trough + edge clearance)
  - Tapered phone/tablet slots (two depths)
  - Proper cable trench + exit
  - Hollow underside, sparse ribs (low filament / less warp)
  - Stronger armor on borders/wings only

Tray 270×270 · outer ≤ ~265 · PLA · flat print.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import build123d as bd

FONT = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"


@dataclass(frozen=True)
class P:
    width: float = 260.0
    depth: float = 260.0
    chamfer: float = 16.0
    corner_r: float = 7.0

    # Thin solid deck roof over hollow core
    deck_z: float = 3.2
    wall: float = 1.7
    rim_h: float = 1.15
    rim_w: float = 3.0
    roof: float = 2.0

    # ROUND ergonomic wrist — compact so deck grows
    wrist_depth: float = 50.0
    wrist_front: float = 13.5
    wrist_peak: float = 21.5
    wrist_peak_yf: float = 24.0
    wrist_blend: float = 18.0

    # Brand on wrist crest — OFF mouse path
    brand: str = "RELAVANT"
    brand_size: float = 11.5
    brand_depth: float = 0.7
    brand_panel_w: float = 112.0
    brand_panel_d: float = 15.0

    # Compact rear utility strip → large mouse deck (~140 mm+)
    rear_strip: float = 44.0

    # DualSense / Xbox BODY cradle (left rear)
    # DualSense ≈ 160×106 mm footprint; grip C-C ≈ 105 mm
    cradle_w: float = 168.0
    cradle_d: float = 72.0
    cradle_podium: float = 11.5
    cradle_drop: float = 7.5
    grip_rx: float = 30.0
    grip_ry: float = 32.0
    grip_span: float = 108.0
    body_trough_w: float = 78.0
    body_trough_d: float = 48.0
    edge_clear: float = 4.0  # wall clearance so edges don't collide
    cradle_lip: float = 5.0

    # Phone + tablet — tapered / two-depth slots (right rear)
    stand_w: float = 86.0
    stand_d: float = 48.0
    stand_h: float = 18.5
    phone_bot: float = 9.0
    phone_top: float = 12.0
    tablet_bot: float = 12.5
    tablet_top: float = 16.0
    slot_cut_h: float = 16.5
    phone_ang: float = 62.0
    tablet_ang: float = 52.0

    # Pen wells — rear-RIGHT utility (away from wrist / forearm)
    pen_n: int = 3
    pen_d: float = 13.0
    pen_depth: float = 42.0
    pen_spacing: float = 17.0

    # Cable CHANNEL — trench usable with mouse cable
    cable_w: float = 12.0
    cable_depth: float = 5.5
    cable_tunnel_h: float = 7.5

    # Underside — sparse ribs, light hex outside deck (anti-warp)
    hex_pitch: float = 24.0
    hex_r: float = 8.0
    rib: float = 2.6
    foot_d: float = 17.0
    foot_inset: float = 18.0

    def assert_fit(self) -> None:
        assert self.width <= 265.01 and self.depth <= 265.01


def wrist_h(p: P, yf: float) -> float:
    """Round mound: soft entry, rounded crest, smooth blend to deck."""
    peak, end = p.wrist_peak_yf, p.wrist_depth + p.wrist_blend
    if yf <= 0:
        return p.wrist_front
    if yf >= end:
        return p.deck_z
    if yf <= peak:
        t = yf / peak
        w = 0.5 - 0.5 * math.cos(math.pi * t)
        w = w**0.75
        return p.wrist_front + (p.wrist_peak - p.wrist_front) * w
    t = (yf - peak) / (end - peak)
    w = t * t * (3 - 2 * t)
    return p.wrist_peak + (p.deck_z - p.wrist_peak) * w


def build(p: P | None = None) -> bd.Part:
    p = p or P()
    p.assert_fit()
    hw, hd = p.width / 2, p.depth / 2
    front = -hd
    end = p.wrist_depth + p.wrist_blend
    c = p.chamfer

    deck_y0 = front + end + 2
    deck_y1 = hd - p.rear_strip
    arena_d = deck_y1 - deck_y0
    assert arena_d >= 135.0, f"mouse deck too small: {arena_d:.1f}"

    with bd.BuildPart() as part:
        # ---- Outline blank ----
        pts = [
            (hw - c, -hd),
            (hw, -hd + c),
            (hw, hd - c),
            (hw - c, hd),
            (-hw + c, hd),
            (-hw, hd - c),
            (-hw, -hd + c),
            (-hw + c, -hd),
        ]
        with bd.BuildSketch():
            bd.Polygon(*pts)
        bd.extrude(amount=p.wrist_peak)
        try:
            bd.fillet(part.edges().filter_by(bd.Axis.Z), p.corner_r)
        except Exception:
            pass

        # ---- Round wrist cutter ----
        n = 48
        yz = [(front - 1, p.wrist_peak + 12), (front - 1, p.wrist_front)]
        for i in range(n + 1):
            y = front + (end / n) * i
            yz.append((y, wrist_h(p, y - front)))
        yz += [(hd + 1, p.deck_z), (hd + 2, p.deck_z), (hd + 2, p.wrist_peak + 12)]
        with bd.BuildSketch(bd.Plane.YZ):
            with bd.BuildLine():
                bd.Polyline(*yz, close=True)
            bd.make_face()
        bd.extrude(amount=p.width + 40, both=True, mode=bd.Mode.SUBTRACT)

        # Mild wrist side soften (stay inside footprint)
        for s in (-1, 1):
            with bd.BuildSketch(bd.Plane.XY.offset(p.deck_z + 0.4)):
                bd.Polygon(
                    (s * hw + s * 0.5, front + 0.5),
                    (s * (hw - 12), front + p.wrist_depth * 0.55),
                    (s * hw + s * 0.5, front + p.wrist_depth + 8),
                )
            bd.extrude(amount=p.wrist_peak, mode=bd.Mode.SUBTRACT)

        # ---- LARGE smooth mouse deck + thin rim only ----
        arena_w = p.width - 12
        arena_y = (deck_y0 + deck_y1) / 2
        with bd.Locations((0, arena_y, p.deck_z)):
            with bd.BuildSketch():
                bd.RectangleRounded(arena_w, arena_d, 7)
                bd.RectangleRounded(
                    arena_w - 2 * p.rim_w, arena_d - 2 * p.rim_w, 5, mode=bd.Mode.SUBTRACT
                )
            bd.extrude(amount=p.rim_h)

        # Stronger armor lines — LEFT/RIGHT borders + wrist wings ONLY
        inset = 5.5
        y0, y1 = deck_y0 + 2, deck_y1 - 2
        for s in (-1, 1):
            # Double armor channel on sides
            with bd.Locations((s * (hw - inset), (y0 + y1) / 2, p.deck_z - 0.4)):
                bd.Box(2.2, y1 - y0 - 2, 1.15, mode=bd.Mode.SUBTRACT)
            with bd.Locations((s * (hw - inset - 4.5), (y0 + y1) / 2, p.deck_z - 0.35)):
                bd.Box(1.4, y1 - y0 - 10, 0.9, mode=bd.Mode.SUBTRACT)
            # Chevron ticks along side armor
            for yy in (y0 + 18, (y0 + y1) / 2, y1 - 18):
                with bd.Locations((s * (hw - 2.0), yy, p.deck_z + 0.3)):
                    bd.Box(3.2, 8, 1.4, rotation=(0, 0, s * -18), mode=bd.Mode.SUBTRACT)

        # Wrist wing armor (sides only — clear forearm top)
        for s in (-1, 1):
            for yy, rot in (
                (front + 28, s * -14),
                (front + 40, s * -10),
                (front + 52, s * -8),
            ):
                with bd.Locations((s * (hw - 2.0), yy, 9.5)):
                    bd.Box(3.0, 10, 1.8, rotation=(0, 0, rot), mode=bd.Mode.SUBTRACT)

        # ---- RELAVANT on wrist TOP (off mouse path) ----
        by = front + 12
        bz = wrist_h(p, by - front) - 0.1
        with bd.Locations((0, by, bz)):
            bd.Box(
                p.brand_panel_w,
                p.brand_panel_d,
                0.55,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )
        with bd.Locations((0, by, 0)):
            with bd.BuildSketch(bd.Plane.XY.offset(bz - 0.5)):
                bd.Text(
                    p.brand,
                    font_size=p.brand_size,
                    font="JetBrains Mono",
                    font_path=FONT,
                    font_style=bd.FontStyle.BOLD,
                )
            bd.extrude(amount=-(p.brand_depth + 0.15), mode=bd.Mode.SUBTRACT)
        for s in (-1, 1):
            with bd.Locations((s * (p.brand_panel_w / 2 + 7), by, bz)):
                with bd.BuildSketch(bd.Plane.XY.offset(-0.05)):
                    bd.Polygon(
                        (s * -2, -5),
                        (s * 5, 0),
                        (s * -2, 5),
                        (s * 0.3, 2.2),
                        (s * 2.4, 0),
                        (s * 0.3, -2.2),
                    )
                bd.extrude(amount=-(p.brand_depth + 0.1), mode=bd.Mode.SUBTRACT)

        # ---- CONTROLLER CRADLE (left rear) — DualSense/Xbox BODY ----
        cx = -hw + p.cradle_w / 2 + 6
        cy = hd - p.cradle_d / 2 - 3
        pod_z = p.deck_z + p.cradle_podium
        with bd.Locations((cx, cy, p.deck_z)):
            bd.Box(
                p.cradle_w,
                p.cradle_d,
                p.cradle_podium,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        # Beveled armor rim on cradle
        with bd.Locations((cx, cy, pod_z)):
            with bd.BuildSketch():
                bd.RectangleRounded(p.cradle_w - 3, p.cradle_d - 3, 3)
                bd.RectangleRounded(p.cradle_w - 11, p.cradle_d - 11, 2, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=-1.6, mode=bd.Mode.SUBTRACT)

        # Outer body pocket with edge clearance (full controller footprint)
        with bd.Locations((cx, cy + 1, pod_z)):
            with bd.BuildSketch():
                bd.RectangleRounded(
                    p.grip_span + 2 * p.grip_rx + p.edge_clear * 2,
                    p.body_trough_d + 14,
                    10,
                )
            bd.extrude(amount=-(p.cradle_drop - 1.5), mode=bd.Mode.SUBTRACT)

        # Dual oval grip cups — sized for DualSense/Xbox handles
        for gx in (-p.grip_span / 2, p.grip_span / 2):
            with bd.Locations((cx + gx, cy - 2, pod_z)):
                with bd.BuildSketch():
                    bd.Ellipse(x_radius=p.grip_rx, y_radius=p.grip_ry)
                bd.extrude(amount=-(p.cradle_drop + 0.5), mode=bd.Mode.SUBTRACT)
            # Grip outline ring (reads as cradle from above)
            with bd.Locations((cx + gx, cy - 2, pod_z)):
                with bd.BuildSketch():
                    bd.Ellipse(x_radius=p.grip_rx + 2.8, y_radius=p.grip_ry + 2.8)
                    bd.Ellipse(
                        x_radius=p.grip_rx + 0.6, y_radius=p.grip_ry + 0.6, mode=bd.Mode.SUBTRACT
                    )
                bd.extrude(amount=-1.3, mode=bd.Mode.SUBTRACT)

        # Center BODY trough (joins grips — not thumbstick-only holes)
        with bd.Locations((cx, cy + 2, pod_z)):
            bd.Box(
                p.body_trough_w,
                p.body_trough_d,
                p.cradle_drop - 0.5,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )
        # Soften trough→grip transition with mid pockets
        for gx in (-p.grip_span * 0.28, p.grip_span * 0.28):
            with bd.Locations((cx + gx, cy + 2, pod_z)):
                bd.Box(
                    22,
                    p.body_trough_d - 6,
                    p.cradle_drop - 1.5,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                    mode=bd.Mode.SUBTRACT,
                )

        # Front & rear retaining lips (hold pad; leave edge clearance)
        for dy in (-1, 1):
            with bd.Locations((cx, cy + dy * (p.cradle_d / 2 - 2.2), p.deck_z + 3.5)):
                bd.Box(
                    p.cradle_w - 28,
                    p.cradle_lip,
                    p.cradle_podium - 2.5,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # ---- PHONE + TABLET STAND (right rear) — tapered two-depth ----
        # Leave far-right strip for pens (off forearm)
        sx = hw - p.stand_w / 2 - 30
        sy = hd - p.stand_d / 2 - 4
        with bd.Locations((sx, sy, p.deck_z)):
            bd.Box(
                p.stand_w,
                p.stand_d,
                p.stand_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations((sx, sy, p.deck_z + p.stand_h)):
            with bd.BuildSketch():
                bd.RectangleRounded(p.stand_w - 3, p.stand_d - 3, 2.5)
                bd.RectangleRounded(p.stand_w - 9, p.stand_d - 9, 2, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=-1.3, mode=bd.Mode.SUBTRACT)

        for bot, top, ang, y_off in (
            (p.phone_bot, p.phone_top, p.phone_ang, -10.0),
            (p.tablet_bot, p.tablet_top, p.tablet_ang, 10.0),
        ):
            # Tapered slot: narrower floor, wider mouth — holds phone OR thicker tablet
            slot_len = p.stand_w - 16
            with bd.Locations((sx, sy + y_off, p.deck_z + 1.2)):
                # Floor pocket (narrow)
                bd.Box(
                    slot_len,
                    bot,
                    p.slot_cut_h + 6,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT,
                )
            # Flare walls to top width (wedge each side of slot)
            flare = (top - bot) / 2
            for side in (-1, 1):
                wy0 = sy + y_off + side * (bot / 2)
                with bd.BuildSketch(bd.Plane.YZ.offset(sx)):
                    bd.Polygon(
                        (wy0, p.deck_z + 1.2),
                        (wy0 + side * flare, p.deck_z + p.stand_h + 0.5),
                        (wy0 + side * (flare + 0.2), p.deck_z + p.stand_h + 0.5),
                        (wy0 + side * 0.2, p.deck_z + 1.2),
                    )
                bd.extrude(amount=slot_len / 2, both=True, mode=bd.Mode.SUBTRACT)
            # Angled backrest so device doesn't tip
            wy = sy + y_off + top / 2 + 0.4
            h = p.stand_h + 0.5
            back = math.tan(math.radians(90 - ang)) * h
            with bd.BuildSketch(bd.Plane.YZ.offset(sx)):
                bd.Polygon(
                    (wy, p.deck_z + 1.2),
                    (wy + back + 3, p.deck_z + 1.2),
                    (wy + back + 3, p.deck_z + h),
                    (wy, p.deck_z + h * 0.32),
                )
            bd.extrude(amount=slot_len / 2, both=True, mode=bd.Mode.SUBTRACT)

        # ---- PEN WELLS — far rear-RIGHT (opposite wrist / off forearm swing) ----
        # Row along the RIGHT of the phone/tablet stand — never on wrist wings
        pen_x = hw - 15
        pen_y0 = sy + p.stand_d / 2 - 8
        for i in range(p.pen_n):
            py = pen_y0 - i * p.pen_spacing
            with bd.Locations((pen_x, py, p.deck_z + 8)):
                bd.Cylinder(
                    radius=p.pen_d / 2 + 2.2,
                    height=8,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
            with bd.Locations((pen_x, py, p.deck_z + 16)):
                bd.Cylinder(
                    radius=p.pen_d / 2,
                    height=p.pen_depth,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                    mode=bd.Mode.SUBTRACT,
                )
            with bd.Locations((pen_x, py, p.deck_z + 16)):
                bd.Cylinder(
                    radius=p.pen_d / 2 + 1.3,
                    height=1.4,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                    mode=bd.Mode.SUBTRACT,
                )
        pen_x0, pen_y = pen_x, (pen_y0 + (pen_y0 - (p.pen_n - 1) * p.pen_spacing)) / 2

        # ---- CABLE PASS-THROUGH CHANNEL (trench + exits for mouse cable) ----
        # Raised tunnel between cradle and stand (pens sit far-right of stand)
        left_edge = cx + p.cradle_w / 2
        right_edge = sx - p.stand_w / 2 - 4
        chan_x = (left_edge + right_edge) / 2
        chan_y = hd - 16
        chan_len = max(28.0, right_edge - left_edge - 6)
        with bd.Locations((chan_x, chan_y, p.deck_z)):
            bd.Box(
                chan_len,
                p.cable_w + 9,
                p.cable_tunnel_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations((chan_x, chan_y, p.deck_z + 1.0)):
            bd.Box(
                chan_len + 4,
                p.cable_w,
                p.cable_tunnel_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT,
            )
        # Full rear trench
        with bd.Locations((0, hd - 3.5, p.deck_z)):
            bd.Box(
                p.width - 30,
                p.cable_w,
                p.cable_depth,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )
        # Desk mouth at rear center (stays inside outer footprint)
        with bd.Locations((0, hd - 3, p.deck_z / 2 + 1)):
            bd.Box(p.cable_w + 5, 10, p.deck_z + p.cable_depth + 3, mode=bd.Mode.SUBTRACT)
        # Side exit near utility (mouse cable path)
        with bd.Locations((hw - 3, hd - 18, p.deck_z)):
            bd.Box(
                10,
                p.cable_w,
                p.cable_depth,
                align=(bd.Align.MAX, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )
        # Deck-edge feed from mouse arena into rear trench (usable with mouse cable)
        with bd.Locations((hw - 28, deck_y1 + 2, p.deck_z)):
            bd.Box(
                p.cable_w,
                12,
                p.cable_depth,
                align=(bd.Align.CENTER, bd.Align.MIN, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )

        # ========== LOW FILAMENT UNDERSIDE (anti-warp sparse structure) ==========
        inset = p.wall + 1.0
        cav_w, cav_d = p.width - 2 * inset, p.depth - 2 * inset
        cav_h = max(1.1, p.deck_z - p.roof)
        with bd.Locations((0, 0, 0)):
            bd.Box(
                cav_w,
                cav_d,
                cav_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT,
            )
        # Closed front skirt under wrist (solid leading edge)
        with bd.Locations((0, front + 9, 0)):
            bd.Box(cav_w, 20, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Sparse ribs under mouse arena (NO hex under tracking surface)
        with bd.Locations((0, arena_y, 0)):
            bd.Box(p.rib, arena_d - 8, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            bd.Box(arena_w - 8, p.rib, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        for ox in (-arena_w * 0.30, arena_w * 0.30):
            with bd.Locations((ox, arena_y, 0)):
                bd.Box(
                    p.rib, arena_d - 12, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
                )
        for oy in (-arena_d * 0.28, arena_d * 0.28):
            with bd.Locations((0, arena_y + oy, 0)):
                bd.Box(
                    arena_w - 16, p.rib, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
                )

        # Very sparse hex ONLY under wrist wings + rear rim (not under deck)
        pitch, R = p.hex_pitch, p.hex_r
        rows = int(cav_d / (pitch * 0.866)) + 1
        cols = int(cav_w / pitch) + 1
        deck_y_lo, deck_y_hi = deck_y0 + 3, deck_y1 - 3
        for row in range(-rows, rows + 1):
            for col in range(-cols, cols + 1):
                hx = col * pitch + (row % 2) * (pitch / 2)
                hy = row * pitch * 0.866
                if abs(hx) > cav_w / 2 - R - 2 or abs(hy) > cav_d / 2 - R - 2:
                    continue
                if deck_y_lo <= hy <= deck_y_hi and abs(hx) < arena_w / 2 - 6:
                    continue
                # Extra-sparse: skip every other cell
                if (row + col) % 2:
                    continue
                with bd.Locations((hx, hy, 0)):
                    with bd.BuildSketch():
                        bd.RegularPolygon(radius=R, side_count=6)
                    bd.extrude(amount=cav_h)

        with bd.Locations((0, 0, 0)):
            bd.Box(p.rib, cav_d, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            bd.Box(cav_w, p.rib, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Solid pads under features
        with bd.Locations((cx, cy, 0)):
            bd.Box(
                p.cradle_w + 6,
                p.cradle_d + 6,
                cav_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations((sx, sy, 0)):
            bd.Box(
                p.stand_w + 6,
                p.stand_d + 6,
                cav_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations((pen_x, pen_y, 0)):
            bd.Box(
                28,
                p.pen_n * p.pen_spacing + 16,
                cav_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations((chan_x, chan_y, 0)):
            bd.Box(
                chan_len + 8,
                p.cable_w + 12,
                cav_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Ringed PLA grip feet (underside only)
        for sx_, sy_ in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, 1)):
            fx = sx_ * (hw - p.foot_inset) if sx_ else 0.0
            fy = sy_ * (hd - p.foot_inset)
            with bd.Locations((fx, fy, 0)):
                bd.Cylinder(
                    radius=p.foot_d / 2,
                    height=cav_h,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
            for rr in (p.foot_d / 2 - 2, p.foot_d / 2 - 4.5, p.foot_d / 2 - 7):
                if rr < 2:
                    continue
                with bd.Locations((fx, fy, 0)):
                    with bd.BuildSketch():
                        bd.Circle(radius=rr + 0.5)
                        bd.Circle(radius=max(0.8, rr - 0.5), mode=bd.Mode.SUBTRACT)
                    bd.extrude(amount=0.85, mode=bd.Mode.SUBTRACT)

    # Clip any boolean overflow back to the tray footprint
    with bd.BuildPart() as clip:
        with bd.BuildSketch():
            bd.Polygon(*pts)
        bd.extrude(amount=p.wrist_peak + 2)
        bd.insert(part.part, mode=bd.Mode.INTERSECT)
    solid = clip.part
    solid.label = "relavant_gamer_mousepad_v5"
    bb = solid.bounding_box()
    assert bb.size.X <= 265.01 and bb.size.Y <= 265.01, (bb.size.X, bb.size.Y)
    return solid


def export_all(out_dir: Path, p: P | None = None) -> dict:
    p = p or P()
    out_dir.mkdir(parents=True, exist_ok=True)
    solid = build(p)
    bb = solid.bounding_box()
    stl, step = out_dir / "mousepad_wrist_rest.stl", out_dir / "mousepad_wrist_rest.step"
    bd.export_stl(solid, str(stl), tolerance=0.06, angular_tolerance=0.15)
    bd.export_step(solid, str(step))
    deck_d = p.depth - p.rear_strip - (p.wrist_depth + p.wrist_blend) - 2
    meta = {
        "edition": "relavant-gamer-mousepad-v5",
        "brand": p.brand,
        "width_mm": round(bb.size.X, 3),
        "depth_mm": round(bb.size.Y, 3),
        "height_mm": round(bb.size.Z, 3),
        "volume_cm3": round(solid.volume / 1000.0, 2),
        "mouse_deck_depth_mm_approx": round(deck_d, 1),
        "pen_location": "far rear-right edge, right of phone/tablet stand — OFF wrist/forearm path",
        "tray_mm": 270,
        "material": "PLA only",
        "features": [
            "round_ergonomic_wrist_rest",
            "large_smooth_glasslike_mouse_deck",
            "relavant_brand_deboss",
            "dualsense_xbox_body_cradle",
            "phone_tapered_stand",
            "tablet_tapered_stand",
            "pen_wells_rear_right",
            "cable_passthrough_channel",
            "armor_border_lines",
            "low_filament_sparse_ribs",
            "pla_ringed_grip_feet",
        ],
        "stl": str(stl),
        "step": str(step),
    }
    (out_dir / "bounds.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


if __name__ == "__main__":
    info = export_all(Path(__file__).resolve().parents[1] / "exports")
    print("Built RELAVANT Gamer mousepad v5")
    for k, v in info.items():
        print(f"  {k}: {v}")
