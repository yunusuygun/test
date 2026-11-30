"""
RELAVANT Gamer desk station — wrist-rest mousepad (PLA, low filament).

Features: smooth glass-like mouse deck, round ergonomic wrist, RELAVANT brand,
phone+tablet stand ledges, controller dock, pen wells, cable channel,
armor silhouette, hollow underside with sparse ribs/honeycomb + grip feet.

Tray: 270×270 mm · outer ≤ ~265×265 · print flat · minimal supports.
Units: mm. +Z up.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import build123d as bd

FONT_PATH = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf"


@dataclass(frozen=True)
class MousepadParams:
    # 270 tray margin — need not fill bed
    width: float = 262.0
    depth: float = 248.0
    corner_chamfer: float = 20.0
    corner_fillet: float = 7.0  # rounder armor

    # Thin but stiff top skins (low filament)
    deck_skin: float = 2.2
    wall: float = 1.8
    rim_h: float = 1.0
    rim_w: float = 2.8

    # Rounder ergonomic wrist
    wrist_depth: float = 82.0
    wrist_front_h: float = 14.0
    wrist_peak_h: float = 20.5
    wrist_peak_from_front: float = 34.0
    wrist_blend: float = 40.0

    # Brand on wrist (off mouse path)
    brand: str = "RELAVANT"
    brand_size: float = 10.5
    brand_depth: float = 0.65
    brand_panel_w: float = 112.0
    brand_panel_d: float = 16.0

    # RGB trench in rim only (not on deck)
    rgb_w: float = 1.8
    rgb_d: float = 0.9
    rgb_inset: float = 5.5

    # Phone + tablet stand (right rear) — open-top grooves, printable
    stand_block_w: float = 78.0
    stand_block_d: float = 52.0
    phone_slot_w: float = 10.0   # phone thickness clearance
    phone_angle_deg: float = 62.0
    tablet_slot_w: float = 12.5
    tablet_angle_deg: float = 52.0
    slot_depth: float = 28.0

    # Controller dock (left rear bay)
    ctrl_bay_w: float = 118.0
    ctrl_bay_d: float = 44.0
    ctrl_bay_drop: float = 8.0
    ctrl_lip: float = 3.5

    # Pen wells (left wrist wing)
    pen_holes: int = 2
    pen_d: float = 11.5
    pen_depth: float = 38.0

    # Cable pass-through channel (rear → right)
    cable_chan_w: float = 8.0
    cable_chan_d: float = 4.5

    # Underside lightening + PLA grip (underside ONLY)
    cavity_depth: float = 0.0  # computed: peak - deck_skin for deck region
    hex_pitch: float = 20.0
    hex_r: float = 7.0
    rib: float = 2.4
    foot_d: float = 18.0
    foot_ring: float = 1.0
    foot_inset: float = 20.0

    def assert_fit(self) -> None:
        assert self.width <= 265.01 and self.depth <= 265.01
        assert self.width <= 270 - 4 and self.depth <= 270 - 4


def _wrist_h(p: MousepadParams, yf: float) -> float:
    """Softer rounded wrist profile (cosine in, smooth out)."""
    peak, end = p.wrist_peak_from_front, p.wrist_depth + p.wrist_blend
    if yf <= 0:
        return p.wrist_front_h
    if yf >= end:
        return p.deck_skin
    if yf <= peak:
        t = yf / peak
        # smoother ease — rounder crest
        w = 0.5 - 0.5 * math.cos(math.pi * t)
        # bias toward a fuller round mound
        w = w ** 0.85
        return p.wrist_front_h + (p.wrist_peak_h - p.wrist_front_h) * w
    t = (yf - peak) / (end - peak)
    w = t * t * (3 - 2 * t)
    return p.wrist_peak_h + (p.deck_skin - p.wrist_peak_h) * w


def build_mousepad(p: MousepadParams | None = None) -> bd.Part:
    p = p or MousepadParams()
    p.assert_fit()

    half_w, half_d = p.width / 2, p.depth / 2
    front = -half_d
    end = p.wrist_depth + p.wrist_blend
    c = p.corner_chamfer

    with bd.BuildPart() as part:
        # ---- Armor blank (thin height = peak) ----
        pts = [
            (half_w - c, -half_d),
            (half_w, -half_d + c),
            (half_w, half_d - c),
            (half_w - c, half_d),
            (-half_w + c, half_d),
            (-half_w, half_d - c),
            (-half_w, -half_d + c),
            (-half_w + c, -half_d),
        ]
        with bd.BuildSketch():
            bd.Polygon(*pts)
        bd.extrude(amount=p.wrist_peak_h)
        try:
            bd.fillet(part.edges().filter_by(bd.Axis.Z), p.corner_fillet)
        except Exception:
            pass

        # ---- Rounded wrist height cutter ----
        samples = 48
        yz = [(front - 5, p.wrist_peak_h + 10), (front - 5, p.wrist_front_h)]
        for i in range(samples + 1):
            y = front + (end / samples) * i
            yz.append((y, _wrist_h(p, y - front)))
        yz += [
            (half_d + 2, p.deck_skin),
            (half_d + 5, p.deck_skin),
            (half_d + 5, p.wrist_peak_h + 10),
        ]
        with bd.BuildSketch(bd.Plane.YZ):
            with bd.BuildLine():
                bd.Polyline(*yz, close=True)
            bd.make_face()
        bd.extrude(amount=p.width + 40, both=True, mode=bd.Mode.SUBTRACT)

        # Soft side wing ease (mild, keeps round wrist)
        for sign in (-1, 1):
            with bd.BuildSketch(bd.Plane.XY.offset(p.deck_skin + 0.3)):
                bd.Polygon(
                    (sign * half_w + sign * 2, front - 2),
                    (sign * (half_w - 11), front + p.wrist_depth * 0.55),
                    (sign * half_w + sign * 2, front + p.wrist_depth + 12),
                )
            bd.extrude(amount=p.wrist_peak_h, mode=bd.Mode.SUBTRACT)

        # ---- Smooth mouse arena + thin rim (NO deck texture) ----
        arena_y0 = front + end + 4
        arena_y1 = half_d - 10
        # leave space for controller bay / stand on sides of rear
        arena_w = p.width - 2 * p.rgb_inset - 4
        arena_d = arena_y1 - arena_y0
        arena_y = (arena_y0 + arena_y1) / 2
        if arena_d > 50:
            with bd.Locations((0, arena_y, p.deck_skin)):
                with bd.BuildSketch():
                    bd.RectangleRounded(arena_w, arena_d, 7)
                    bd.RectangleRounded(
                        arena_w - 2 * p.rim_w,
                        arena_d - 2 * p.rim_w,
                        5,
                        mode=bd.Mode.SUBTRACT,
                    )
                bd.extrude(amount=p.rim_h)

            # RGB trench inside rim only
            y0, y1 = arena_y0 + 2.5, arena_y1 - 2.5
            for sx in (-1, 1):
                with bd.Locations(
                    (sx * (half_w - p.rgb_inset), (y0 + y1) / 2, p.deck_skin - p.rgb_d / 2 + 0.05)
                ):
                    bd.Box(p.rgb_w, y1 - y0 - 2, p.rgb_d + 0.1, mode=bd.Mode.SUBTRACT)
            with bd.Locations((0, y0, p.deck_skin - p.rgb_d / 2 + 0.05)):
                bd.Box(p.width - 2 * p.rgb_inset - 14, p.rgb_w, p.rgb_d + 0.1, mode=bd.Mode.SUBTRACT)
            with bd.Locations((0, y1, p.deck_skin - p.rgb_d / 2 + 0.05)):
                bd.Box(p.width - 2 * p.rgb_inset - 14, p.rgb_w, p.rgb_d + 0.1, mode=bd.Mode.SUBTRACT)

        # ---- RELAVANT brand on wrist TOP (front of crest, off mouse path) ----
        brand_y = front + 15
        brand_z = _wrist_h(p, brand_y - front) - 0.1
        with bd.Locations((0, brand_y, brand_z)):
            bd.Box(
                p.brand_panel_w,
                p.brand_panel_d,
                0.55,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )
        text_plane = bd.Plane.XY.offset(brand_z - 0.5)
        with bd.Locations((0, brand_y, 0)):
            with bd.BuildSketch(text_plane):
                bd.Text(
                    p.brand,
                    font_size=p.brand_size,
                    font="JetBrains Mono",
                    font_path=FONT_PATH,
                    font_style=bd.FontStyle.BOLD,
                )
            bd.extrude(amount=-(p.brand_depth + 0.2), mode=bd.Mode.SUBTRACT)

        # Chevron accents (armor)
        for sx in (-1, 1):
            with bd.Locations((sx * (p.brand_panel_w / 2 + 7), brand_y, brand_z)):
                with bd.BuildSketch(bd.Plane.XY.offset(-0.05)):
                    bd.Polygon(
                        (sx * -2, -4.5),
                        (sx * 4.5, 0),
                        (sx * -2, 4.5),
                        (sx * 0.2, 2),
                        (sx * 2.2, 0),
                        (sx * 0.2, -2),
                    )
                bd.extrude(amount=-(p.brand_depth + 0.15), mode=bd.Mode.SUBTRACT)

        # ---- Pen holders (left front wing) ----
        pen_x = -half_w + 16
        pen_y0 = front + 48
        for i in range(p.pen_holes):
            with bd.Locations((pen_x, pen_y0 + i * 16, p.wrist_peak_h)):
                bd.Cylinder(
                    radius=p.pen_d / 2,
                    height=p.pen_depth,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                    mode=bd.Mode.SUBTRACT,
                )

        # ---- Phone + tablet stand ledges (right rear) ----
        # Raised stand island then cut angled open-top slots
        sx0 = half_w - p.stand_block_w / 2 - 8
        sy0 = half_d - p.stand_block_d / 2 - 8
        # ensure stand block height local top is deck_skin + raise for slots
        stand_h = 16.0
        with bd.Locations((sx0, sy0, p.deck_skin)):
            bd.Box(
                p.stand_block_w,
                p.stand_block_d,
                stand_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
        # Armor chamfer look on stand top edges via shallow perimeter trench
        with bd.Locations((sx0, sy0, p.deck_skin + stand_h)):
            with bd.BuildSketch():
                bd.RectangleRounded(p.stand_block_w - 4, p.stand_block_d - 4, 3)
                bd.RectangleRounded(p.stand_block_w - 10, p.stand_block_d - 10, 2, mode=bd.Mode.SUBTRACT)
            bd.extrude(amount=-1.2, mode=bd.Mode.SUBTRACT)

        # Phone slot (front of stand block) — open groove leaning back
        # Cut a rotated box so opening faces up
        for slot_w, ang, y_off in (
            (p.phone_slot_w, p.phone_angle_deg, -10.0),
            (p.tablet_slot_w, p.tablet_angle_deg, 10.0),
        ):
            # Open-top groove (printable, no supports)
            with bd.Locations((sx0, sy0 + y_off, p.deck_skin + 1)):
                bd.Box(
                    p.stand_block_w - 16,
                    slot_w,
                    stand_h + 6,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT,
                )
            # Angled backrest wedge behind the groove
            wedge_y = sy0 + y_off + (slot_w / 2 + 0.8)
            h = stand_h + 2
            back = math.tan(math.radians(90 - ang)) * h
            with bd.BuildSketch(bd.Plane.YZ.offset(sx0)):
                bd.Polygon(
                    (wedge_y, p.deck_skin + 1),
                    (wedge_y + back + 3, p.deck_skin + 1),
                    (wedge_y + back + 3, p.deck_skin + h),
                    (wedge_y, p.deck_skin + h * 0.4),
                )
            bd.extrude(amount=(p.stand_block_w - 18) / 2, both=True, mode=bd.Mode.SUBTRACT)

        # ---- Controller dock (left rear) ----
        cx = -half_w + p.ctrl_bay_w / 2 + 14
        cy = half_d - p.ctrl_bay_d / 2 - 12
        with bd.Locations((cx, cy, p.deck_skin)):
            bd.Box(
                p.ctrl_bay_w,
                p.ctrl_bay_d,
                p.ctrl_bay_drop + 1,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )
        # Soft lip / cradle rails along long edges
        for dy in (-1, 1):
            with bd.Locations((cx, cy + dy * (p.ctrl_bay_d / 2 - 1.2), p.deck_skin - 1)):
                bd.Box(
                    p.ctrl_bay_w - 10,
                    p.ctrl_lip,
                    2.2,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
        # Thumbstick clearance dimples
        for dx in (-28, 28):
            with bd.Locations((cx + dx, cy, p.deck_skin - p.ctrl_bay_drop)):
                bd.Cylinder(
                    radius=12,
                    height=3,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT,
                )

        # ---- Cable pass-through channel (rear center → exits right behind stand) ----
        # Open U-channel on top of rear rim zone — no tunnel supports
        with bd.Locations((20, half_d - 5, p.deck_skin)):
            bd.Box(
                p.width * 0.55,
                p.cable_chan_w,
                p.cable_chan_d + 0.5,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )
        # Side exit notch
        with bd.Locations((half_w - 2, half_d - 22, p.deck_skin)):
            bd.Box(
                10,
                p.cable_chan_w,
                p.cable_chan_d + 0.5,
                align=(bd.Align.MAX, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )
        # Rear center cable mouth
        with bd.Locations((0, half_d, p.deck_skin / 2)):
            bd.Box(22, 12, p.deck_skin + 4, mode=bd.Mode.SUBTRACT)
            bd.Cylinder(radius=4.5, height=p.deck_skin + 4, mode=bd.Mode.SUBTRACT)

        # Side armor vents (cosmetic, shallow)
        for sx in (-1, 1):
            for yy in (front + 50, front + 62, front + 74):
                with bd.Locations((sx * (half_w - 2.0), yy, 9)):
                    bd.Box(2.8, 12, 1.8, rotation=(0, 0, sx * -8), mode=bd.Mode.SUBTRACT)

        # ========== LOW-FILAMENT UNDERSIDE ==========
        # Deep cavity under deck + wrist (leave wall + top skin)
        inset = p.wall + 1.0
        cav_w = p.width - 2 * inset
        cav_d = p.depth - 2 * inset
        # Under deck: leave deck_skin; cavity from Z=0 up to deck_skin - tiny? 
        # Better: cavity height = deck_skin - 0.2 would leave almost nothing.
        # Structure: outer wall solid to deck_skin; interior hollow from Z=0 to (deck_skin - 0) 
        # with ribs — top skin is the deck. So cavity goes from 0 to almost deck_skin,
        # then we ADD sparse ribs and hex walls back up.
        cav_h = max(1.2, p.deck_skin - 0.15)
        with bd.Locations((0, 0, 0)):
            bd.Box(
                cav_w,
                cav_d,
                cav_h,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT,
            )

        # Sparse honeycomb walls (restore material as lattice)
        pitch, R = p.hex_pitch, p.hex_r
        y_rows = int(cav_d / (pitch * 0.866)) + 1
        x_cols = int(cav_w / pitch) + 1
        for row in range(-y_rows, y_rows + 1):
            for col in range(-x_cols, x_cols + 1):
                hx = col * pitch + (row % 2) * (pitch / 2)
                hy = row * pitch * 0.866
                if abs(hx) > cav_w / 2 - R - 2 or abs(hy) > cav_d / 2 - R - 2:
                    continue
                # keep denser under wrist for stiffness
                if hy < front + p.wrist_depth * 0.5 and (abs(hx) > 40 or abs(hy + half_d) > 30):
                    # still add some under wrist but sparser — skip every other
                    if (row + col) % 2:
                        continue
                with bd.Locations((hx, hy, 0)):
                    with bd.BuildSketch():
                        bd.RegularPolygon(radius=R, side_count=6)
                    bd.extrude(amount=cav_h)

        # Sparse structural ribs
        with bd.Locations((0, 0, 0)):
            bd.Box(p.rib, cav_d, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
            bd.Box(cav_w, p.rib, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        for ox in (-cav_w * 0.28, cav_w * 0.28):
            with bd.Locations((ox, half_d * 0.1, 0)):
                bd.Box(
                    p.rib,
                    cav_d * 0.65,
                    cav_h,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )

        # Reinforce under stand + controller
        with bd.Locations((sx0, sy0, 0)):
            bd.Box(p.stand_block_w * 0.7, p.stand_block_d * 0.7, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        with bd.Locations((cx, cy, 0)):
            bd.Box(p.ctrl_bay_w * 0.6, p.ctrl_bay_d * 0.6, cav_h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))

        # PLA non-slip: ringed feet ONLY (no diamond on deck)
        feet = [(-1, -1), (1, -1), (-1, 1), (1, 1), (0, 1), (-1, 0)]
        for sx, sy in feet:
            fx = sx * (half_w - p.foot_inset) if sx else -half_w * 0.35
            fy = sy * (half_d - p.foot_inset) if sy else 0.0
            if sx == -1 and sy == 0:
                fy = front + 55  # under pens
            with bd.Locations((fx, fy, 0)):
                bd.Cylinder(
                    radius=p.foot_d / 2,
                    height=cav_h,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
            for ring_r in (p.foot_d / 2 - 2, p.foot_d / 2 - 4.5, p.foot_d / 2 - 7):
                if ring_r < 2.2:
                    continue
                with bd.Locations((fx, fy, 0)):
                    with bd.BuildSketch():
                        bd.Circle(radius=ring_r + p.foot_ring / 2)
                        bd.Circle(radius=max(0.8, ring_r - p.foot_ring / 2), mode=bd.Mode.SUBTRACT)
                    bd.extrude(amount=0.9, mode=bd.Mode.SUBTRACT)
            with bd.Locations((fx, fy, 0)):
                bd.Cylinder(
                    radius=1.8,
                    height=0.9,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT,
                )

    solid = part.part
    solid.label = "relavant_gamer_desk_station"
    bb = solid.bounding_box()
    assert bb.size.X <= 265.01 and bb.size.Y <= 265.01, bb.size
    assert bb.min.Z >= -0.05
    return solid


def export_all(out_dir: Path, p: MousepadParams | None = None) -> dict:
    p = p or MousepadParams()
    out_dir.mkdir(parents=True, exist_ok=True)
    solid = build_mousepad(p)
    bb = solid.bounding_box()
    stl = out_dir / "mousepad_wrist_rest.stl"
    step = out_dir / "mousepad_wrist_rest.step"
    bd.export_stl(solid, str(stl), tolerance=0.06, angular_tolerance=0.15)
    bd.export_step(solid, str(step))
    meta = {
        "edition": "relavant-gamer-desk-station-v2",
        "brand": p.brand,
        "width_mm": round(bb.size.X, 3),
        "depth_mm": round(bb.size.Y, 3),
        "height_mm": round(bb.size.Z, 3),
        "volume_cm3": round(solid.volume / 1000.0, 2),
        "tray_mm": 270,
        "material": "PLA only",
        "filament_strategy": [
            "thin_deck_skin_2.2mm",
            "perimeter_wall_1.8mm",
            "deep_underside_cavity",
            "sparse_honeycomb_pitch_20",
            "sparse_ribs",
            "no_top_diamond_texture",
            "grip_feet_only_underside",
        ],
        "features": [
            "smooth_glasslike_mouse_deck",
            "round_ergonomic_wrist",
            "relavant_brand_deboss",
            "phone_stand_ledge",
            "tablet_stand_ledge",
            "controller_dock",
            "pen_holders",
            "cable_passthrough_channel",
            "armor_corners",
            "rgb_rim_trench",
            "low_filament_honeycomb",
            "pla_ringed_grip_feet",
        ],
        "stl": str(stl),
        "step": str(step),
    }
    (out_dir / "bounds.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    info = export_all(root / "exports")
    print("Built RELAVANT Gamer desk station v2")
    for k, v in info.items():
        print(f"  {k}: {v}")
