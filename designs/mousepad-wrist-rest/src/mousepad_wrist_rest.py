"""
RELAVANT Gamer — wrist-rest MOUSEPAD (primary identity), PLA, low filament.

Hero layout (user at front / -Y):
  [ ROUND WRIST + RELAVANT ]  ← primary silhouette
  [ LARGE SMOOTH MOUSE DECK ] ← majority of footprint, ZERO texture
  [ CTRL CRADLE | CABLE | PHONE/TABLET STANDS ] ← rear accessory strip

Tray 270×270 · outer ≤ ~265 · flat print · minimal supports.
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
    width: float = 258.0
    depth: float = 258.0
    chamfer: float = 18.0
    corner_r: float = 8.0

    # Thick solid deck roof — honeycomb never ghosts through tracking face
    deck_z: float = 3.6
    wall: float = 1.8
    rim_h: float = 1.2
    rim_w: float = 3.2
    roof: float = 2.2  # solid thickness above underside cavity

    # ROUND ergonomic wrist (dominant front silhouette)
    wrist_depth: float = 62.0
    wrist_front: float = 14.0
    wrist_peak: float = 22.0
    wrist_peak_yf: float = 28.0
    wrist_blend: float = 24.0

    # Brand on wrist top (ahead of palm crest) — OFF mouse path
    brand: str = "RELAVANT"
    brand_size: float = 12.0
    brand_depth: float = 0.75
    brand_panel_w: float = 118.0
    brand_panel_d: float = 16.0

    # Rear accessory strip (mouse deck stays ≥110 mm deep)
    rear_strip: float = 52.0

    # DualSense-class controller cradle — dual grips + center trough
    cradle_w: float = 148.0
    cradle_d: float = 58.0
    cradle_podium: float = 12.0
    cradle_drop: float = 8.0  # floor stays well above deck roof
    grip_rx: float = 26.0
    grip_ry: float = 28.0
    grip_span: float = 102.0
    cradle_lip: float = 6.0

    # Phone + tablet stands — deep angled slots, clearly visible
    stand_w: float = 78.0
    stand_d: float = 54.0
    stand_h: float = 19.0
    phone_slot: float = 11.0
    tablet_slot: float = 14.0
    slot_cut_h: float = 17.0
    phone_ang: float = 64.0
    tablet_ang: float = 54.0

    # Pen wells — deep enough for upright pens
    pen_n: int = 3
    pen_d: float = 12.5
    pen_depth: float = 50.0

    # Cable CHANNEL — rear tunnel, not pinholes
    cable_w: float = 14.0
    cable_depth: float = 6.5
    cable_tunnel_h: float = 8.0

    # Underside low-filament (hex ONLY outside mouse deck)
    hex_pitch: float = 22.0
    hex_r: float = 7.8
    rib: float = 2.8
    foot_d: float = 18.0
    foot_inset: float = 20.0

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
        w = w**0.75  # fuller round crest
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

    # Mouse deck Y range (large)
    deck_y0 = front + end + 2
    deck_y1 = hd - p.rear_strip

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
        n = 52
        yz = [(front - 6, p.wrist_peak + 12), (front - 6, p.wrist_front)]
        for i in range(n + 1):
            y = front + (end / n) * i
            yz.append((y, wrist_h(p, y - front)))
        yz += [(hd + 4, p.deck_z), (hd + 6, p.deck_z), (hd + 6, p.wrist_peak + 12)]
        with bd.BuildSketch(bd.Plane.YZ):
            with bd.BuildLine():
                bd.Polyline(*yz, close=True)
            bd.make_face()
        bd.extrude(amount=p.width + 40, both=True, mode=bd.Mode.SUBTRACT)

        # Mild wrist side soften (keep round look)
        for s in (-1, 1):
            with bd.BuildSketch(bd.Plane.XY.offset(p.deck_z + 0.4)):
                bd.Polygon(
                    (s * hw + s * 2, front - 2),
                    (s * (hw - 10), front + p.wrist_depth * 0.5),
                    (s * hw + s * 2, front + p.wrist_depth + 10),
                )
            bd.extrude(amount=p.wrist_peak, mode=bd.Mode.SUBTRACT)

        # ---- LARGE smooth mouse deck + thin rim only (NO deck texture) ----
        arena_w = p.width - 14
        arena_d = deck_y1 - deck_y0
        arena_y = (deck_y0 + deck_y1) / 2
        assert arena_d > 110, f"mouse deck too small: {arena_d}"
        with bd.Locations((0, arena_y, p.deck_z)):
            with bd.BuildSketch():
                bd.RectangleRounded(arena_w, arena_d, 8)
                bd.RectangleRounded(
                    arena_w - 2 * p.rim_w, arena_d - 2 * p.rim_w, 6, mode=bd.Mode.SUBTRACT
                )
            bd.extrude(amount=p.rim_h)

        # Armor / RGB line ONLY on left/right borders — NEVER across mouse deck
        inset = 6.0
        y0, y1 = deck_y0 + 3, deck_y1 - 3
        for s in (-1, 1):
            with bd.Locations((s * (hw - inset), (y0 + y1) / 2, p.deck_z - 0.45)):
                bd.Box(1.8, y1 - y0 - 2, 1.0, mode=bd.Mode.SUBTRACT)

        # Wrist wing armor slits (sides only — off mouse path)
        for s in (-1, 1):
            for yy in (front + 44, front + 56, front + 68):
                with bd.Locations((s * (hw - 2.2), yy, 10)):
                    bd.Box(2.6, 11, 1.6, rotation=(0, 0, s * -10), mode=bd.Mode.SUBTRACT)

        # ---- RELAVANT on wrist TOP (off mouse path) ----
        by = front + 14
        bz = wrist_h(p, by - front) - 0.1
        with bd.Locations((0, by, bz)):
            bd.Box(
                p.brand_panel_w,
                p.brand_panel_d,
                0.6,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )
        with bd.Locations((0, by, 0)):
            with bd.BuildSketch(bd.Plane.XY.offset(bz - 0.55)):
                bd.Text(
                    p.brand,
                    font_size=p.brand_size,
                    font="JetBrains Mono",
                    font_path=FONT,
                    font_style=bd.FontStyle.BOLD,
                )
            bd.extrude(amount=-(p.brand_depth + 0.2), mode=bd.Mode.SUBTRACT)
        for s in (-1, 1):
            with bd.Locations((s * (p.brand_panel_w / 2 + 8), by, bz)):
                with bd.BuildSketch(bd.Plane.XY.offset(-0.05)):
                    bd.Polygon(
                        (s * -2, -5),
                        (s * 5, 0),
                        (s * -2, 5),
                        (s * 0.3, 2.2),
                        (s * 2.4, 0),
                        (s * 0.3, -2.2),
                    )
                bd.extrude(amount=-(p.brand_depth + 0.15), mode=bd.Mode.SUBTRACT)

        # ---- Deep pen wells (left wrist wing) — upright, obvious ----
        px = -hw + 18
        py0 = front + 42
        for i in range(p.pen_n):
            with bd.Locations((px, py0 + i * 15, p.wrist_peak + 0.2)):
                bd.Cylinder(
                    radius=p.pen_d / 2,
                    height=p.pen_depth,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                    mode=bd.Mode.SUBTRACT,
                )
            # Countersink ring so wells read clearly from above
            with bd.Locations((px, py0 + i * 15, wrist_h(p, (py0 + i * 15) - front))):
                bd.Cylinder(
                    radius=p.pen_d / 2 + 1.2,
                    height=1.2,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                    mode=bd.Mode.SUBTRACT,
                )

        # ---- CONTROLLER CRADLE (left rear) — DualSense dual-grip form ----
        cx = -hw + p.cradle_w / 2 + 8
        cy = hd - p.cradle_d / 2 - 5
        pod_z = p.deck_z + p.cradle_podium
        # Raised cradle podium with beveled armor rim
        with bd.Locations((cx, cy, p.deck_z)):
            bd.Box(
                p.cradle_w,
                p.cradle_d,
                p.cradle_podium,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations((cx, cy, pod_z)):
            with bd.BuildSketch():
                bd.RectangleRounded(p.cradle_w - 4, p.cradle_d - 4, 3)
                bd.RectangleRounded(p.cradle_w - 10, p.cradle_d - 10, 2, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=-1.5, mode=bd.Mode.SUBTRACT)
        # Dual oval grip cups — deep & unmistakable
        for gx in (-p.grip_span / 2, p.grip_span / 2):
            with bd.Locations((cx + gx, cy - 1, pod_z)):
                with bd.BuildSketch():
                    bd.Ellipse(x_radius=p.grip_rx, y_radius=p.grip_ry)
                bd.extrude(amount=-(p.cradle_drop + 1), mode=bd.Mode.SUBTRACT)
            # Outer grip ring (reads as cradle outline from above)
            with bd.Locations((cx + gx, cy - 1, pod_z)):
                with bd.BuildSketch():
                    bd.Ellipse(x_radius=p.grip_rx + 2.5, y_radius=p.grip_ry + 2.5)
                    bd.Ellipse(x_radius=p.grip_rx + 0.8, y_radius=p.grip_ry + 0.8, mode=bd.Mode.SUBTRACT)
                bd.extrude(amount=-1.2, mode=bd.Mode.SUBTRACT)
        # Center body trough
        with bd.Locations((cx, cy, pod_z)):
            bd.Box(
                p.grip_span - p.grip_rx * 0.9,
                p.cradle_d - 18,
                p.cradle_drop - 1,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )
        # Front & rear retaining lips (hold pad in place)
        for dy in (-1, 1):
            with bd.Locations((cx, cy + dy * (p.cradle_d / 2 - 2.5), p.deck_z + 4)):
                bd.Box(
                    p.cradle_w - 18,
                    p.cradle_lip,
                    p.cradle_podium - 2,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
        # Thumbstick bowls
        for gx in (-p.grip_span / 2, p.grip_span / 2):
            with bd.Locations((cx + gx, cy + 8, pod_z - p.cradle_drop)):
                bd.Cylinder(
                    radius=12,
                    height=3.0,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT,
                )

        # ---- PHONE + TABLET STAND (right rear) — deep visible slots ----
        sx = hw - p.stand_w / 2 - 10
        sy = hd - p.stand_d / 2 - 6
        with bd.Locations((sx, sy, p.deck_z)):
            bd.Box(
                p.stand_w,
                p.stand_d,
                p.stand_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        # Top armor frame on stand
        with bd.Locations((sx, sy, p.deck_z + p.stand_h)):
            with bd.BuildSketch():
                bd.RectangleRounded(p.stand_w - 3, p.stand_d - 3, 2.5)
                bd.RectangleRounded(p.stand_w - 9, p.stand_d - 9, 2, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=-1.4, mode=bd.Mode.SUBTRACT)

        for slot_w, ang, y_off in (
            (p.phone_slot, p.phone_ang, -9.0),
            (p.tablet_slot, p.tablet_ang, 9.0),
        ):
            # Deep open groove
            with bd.Locations((sx, sy + y_off, p.deck_z + 1.5)):
                bd.Box(
                    p.stand_w - 14,
                    slot_w,
                    p.slot_cut_h + 8,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT,
                )
            # Angled backrest wedge (leans device)
            wy = sy + y_off + slot_w / 2 + 0.6
            h = p.stand_h + 1
            back = math.tan(math.radians(90 - ang)) * h
            with bd.BuildSketch(bd.Plane.YZ.offset(sx)):
                bd.Polygon(
                    (wy, p.deck_z + 1.5),
                    (wy + back + 4, p.deck_z + 1.5),
                    (wy + back + 4, p.deck_z + h),
                    (wy, p.deck_z + h * 0.35),
                )
            bd.extrude(amount=(p.stand_w - 16) / 2, both=True, mode=bd.Mode.SUBTRACT)

        # ---- CABLE PASS-THROUGH CHANNEL (raised tunnel + rear mouth) ----
        # Raised channel block between cradle and stand so it reads as a tunnel
        chan_x = (cx + p.cradle_w / 2 + sx - p.stand_w / 2) / 2
        chan_y = hd - 18
        chan_len = max(36.0, (sx - p.stand_w / 2) - (cx + p.cradle_w / 2) - 4)
        with bd.Locations((chan_x, chan_y, p.deck_z)):
            bd.Box(
                chan_len,
                p.cable_w + 10,
                p.cable_tunnel_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        # Hollow the tunnel (open front + rear)
        with bd.Locations((chan_x, chan_y, p.deck_z + 1.2)):
            bd.Box(
                chan_len + 4,
                p.cable_w,
                p.cable_tunnel_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT,
            )
        # Rear trench across pad + desk mouth
        with bd.Locations((0, hd - 4, p.deck_z)):
            bd.Box(
                p.width - 36,
                p.cable_w,
                p.cable_depth,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )
        with bd.Locations((0, hd, p.deck_z / 2 + 1)):
            bd.Box(p.cable_w + 6, 16, p.deck_z + p.cable_depth + 4, mode=bd.Mode.SUBTRACT)
        # Side exit near stand
        with bd.Locations((hw, hd - 20, p.deck_z)):
            bd.Box(
                14,
                p.cable_w,
                p.cable_depth,
                align=(bd.Align.MAX, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )

        # ========== LOW FILAMENT UNDERSIDE ==========
        # Thick solid roof under mouse deck — hex NEVER under tracking surface
        inset = p.wall + 1.0
        cav_w, cav_d = p.width - 2 * inset, p.depth - 2 * inset
        cav_h = max(1.2, p.deck_z - p.roof)
        with bd.Locations((0, 0, 0)):
            bd.Box(
                cav_w,
                cav_d,
                cav_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT,
            )
        # Closed front skirt — wrist edge stays solid so hex guts don't read in hero
        with bd.Locations((0, front + 10, 0)):
            bd.Box(
                cav_w,
                22,
                cav_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Sparse ribs under mouse arena only (NO hex — keeps glass-smooth top)
        with bd.Locations((0, arena_y, 0)):
            bd.Box(p.rib, arena_d - 10, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            bd.Box(arena_w - 10, p.rib, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        for ox in (-arena_w * 0.28, arena_w * 0.28):
            with bd.Locations((ox, arena_y, 0)):
                bd.Box(p.rib, arena_d - 14, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Honeycomb ONLY under wrist + rear rim zones (outside mouse deck)
        pitch, R = p.hex_pitch, p.hex_r
        rows = int(cav_d / (pitch * 0.866)) + 1
        cols = int(cav_w / pitch) + 1
        deck_y_lo, deck_y_hi = deck_y0 + 4, deck_y1 - 4
        for row in range(-rows, rows + 1):
            for col in range(-cols, cols + 1):
                hx = col * pitch + (row % 2) * (pitch / 2)
                hy = row * pitch * 0.866
                if abs(hx) > cav_w / 2 - R - 2 or abs(hy) > cav_d / 2 - R - 2:
                    continue
                # Skip mouse-deck footprint entirely
                if deck_y_lo <= hy <= deck_y_hi and abs(hx) < arena_w / 2 - 8:
                    continue
                # Sparse under wrist
                if hy < front + p.wrist_depth * 0.5 and (row + col) % 2:
                    continue
                with bd.Locations((hx, hy, 0)):
                    with bd.BuildSketch():
                        bd.RegularPolygon(radius=R, side_count=6)
                    bd.extrude(amount=cav_h)

        with bd.Locations((0, 0, 0)):
            bd.Box(p.rib, cav_d, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            bd.Box(cav_w, p.rib, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # SOLID pads under cradle / stand / pens / cable tunnel
        with bd.Locations((cx, cy, 0)):
            bd.Box(
                p.cradle_w + 8,
                p.cradle_d + 8,
                cav_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations((sx, sy, 0)):
            bd.Box(
                p.stand_w + 8,
                p.stand_d + 8,
                cav_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        with bd.Locations((-hw + 22, front + 55, 0)):
            bd.Box(44, 58, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((chan_x, chan_y, 0)):
            bd.Box(chan_len + 8, p.cable_w + 14, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # Ringed PLA grip feet (underside only — never on tracking surface)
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
                    bd.extrude(amount=0.9, mode=bd.Mode.SUBTRACT)

    solid = part.part
    solid.label = "relavant_gamer_mousepad_v4"
    bb = solid.bounding_box()
    assert bb.size.X <= 265.01 and bb.size.Y <= 265.01
    return solid


def export_all(out_dir: Path, p: P | None = None) -> dict:
    p = p or P()
    out_dir.mkdir(parents=True, exist_ok=True)
    solid = build(p)
    bb = solid.bounding_box()
    stl, step = out_dir / "mousepad_wrist_rest.stl", out_dir / "mousepad_wrist_rest.step"
    bd.export_stl(solid, str(stl), tolerance=0.06, angular_tolerance=0.15)
    bd.export_step(solid, str(step))
    # Deck size estimate for docs
    deck_d = p.depth - p.rear_strip - (p.wrist_depth + p.wrist_blend) - 2
    meta = {
        "edition": "relavant-gamer-mousepad-v4",
        "brand": p.brand,
        "width_mm": round(bb.size.X, 3),
        "depth_mm": round(bb.size.Y, 3),
        "height_mm": round(bb.size.Z, 3),
        "volume_cm3": round(solid.volume / 1000.0, 2),
        "mouse_deck_depth_mm_approx": round(deck_d, 1),
        "tray_mm": 270,
        "material": "PLA only",
        "features": [
            "round_ergonomic_wrist_rest",
            "large_smooth_glasslike_mouse_deck",
            "relavant_brand_deboss",
            "dualsense_controller_cradle",
            "phone_angled_stand",
            "tablet_angled_stand",
            "deep_pen_wells",
            "cable_passthrough_channel",
            "armor_rim_lines",
            "low_filament_honeycomb",
            "pla_ringed_grip_feet",
        ],
        "stl": str(stl),
        "step": str(step),
    }
    (out_dir / "bounds.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


if __name__ == "__main__":
    info = export_all(Path(__file__).resolve().parents[1] / "exports")
    print("Built RELAVANT Gamer mousepad v4")
    for k, v in info.items():
        print(f"  {k}: {v}")
