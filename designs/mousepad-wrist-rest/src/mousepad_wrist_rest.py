"""
RELAVANT Gamer — premium integrated wrist-rest mousepad (PLA only).

text-to-cad style build123d → STEP/STL for a 270×270 mm FDM tray.
Outer footprint ≤ ~265×265 mm. Print flat on the bed. Units: mm. +Z up.

Design goals:
- Gamer / esports silhouette with sharp armor detailing
- Large uninterrupted smooth mouse deck (glide-friendly PLA tops)
- PLA non-slip underside (diamond grip + honeycomb + ringed feet)
- RELAVANT brand debossed on wrist top (off the tracking path)
- Extra sales features: RGB trench, cable notch, bungee boss, USB slots, phone ledge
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
    # 270×270 tray → leave margin; need not fill the whole bed
    width: float = 260.0
    depth: float = 245.0
    corner_chamfer: float = 22.0
    corner_fillet: float = 4.5

    # Smooth tracking deck (no texture on top)
    pad_thickness: float = 4.0
    rim_height: float = 1.2
    rim_width: float = 3.0

    # Wrist bolster
    wrist_depth: float = 78.0
    wrist_front_height: float = 15.5
    wrist_peak_height: float = 21.0
    wrist_peak_y_from_front: float = 30.0
    wrist_blend: float = 38.0
    wrist_side_taper: float = 14.0

    # RGB accent trench (optional LED / contrast PLA)
    rgb_w: float = 2.0
    rgb_d: float = 1.1
    rgb_inset: float = 6.5

    # Crest hex grip (wrist only — not on mouse deck)
    grip_pitch: float = 8.5
    grip_radius: float = 2.3
    grip_depth: float = 0.7

    # Brand
    brand: str = "RELAVANT"
    brand_size: float = 11.0
    brand_depth: float = 0.7
    brand_panel_w: float = 118.0
    brand_panel_d: float = 18.0
    brand_panel_recess: float = 0.45

    # Cable + bungee
    cable_w: float = 26.0
    cable_d: float = 10.0
    cable_r: float = 5.0
    bungee_hole: float = 6.2  # PLA peg Ø6
    bungee_boss_od: float = 14.0

    # USB / microSD utility slots (left wing)
    usb_slots: int = 3
    usb_w: float = 12.2
    usb_h: float = 4.6
    usb_depth: float = 18.0

    # Phone ledge (right wrist wing)
    phone_ledge_w: float = 72.0
    phone_ledge_d: float = 10.0
    phone_ledge_drop: float = 3.5

    # PLA non-slip underside
    foot_diameter: float = 16.0
    foot_depth: float = 1.0
    foot_ring_w: float = 1.0
    foot_inset: float = 22.0
    underside_inset: float = 8.0
    underside_depth: float = 1.6
    hex_pitch: float = 15.0
    hex_inradius: float = 5.2
    diamond_pitch: float = 6.0
    diamond_depth: float = 0.55
    diamond_size: float = 2.2

    def assert_fit(self, bed: float = 270.0, max_outer: float = 265.0) -> None:
        assert self.width <= max_outer + 1e-6
        assert self.depth <= max_outer + 1e-6
        assert self.width <= bed - 4.0
        assert self.depth <= bed - 4.0


def _wrist_h(p: MousepadParams, y_from_front: float) -> float:
    peak = p.wrist_peak_y_from_front
    end = p.wrist_depth + p.wrist_blend
    if y_from_front <= 0:
        return p.wrist_front_height
    if y_from_front >= end:
        return p.pad_thickness
    if y_from_front <= peak:
        t = y_from_front / peak
        w = 0.5 - 0.5 * math.cos(math.pi * t)
        return p.wrist_front_height + (p.wrist_peak_height - p.wrist_front_height) * w
    t = (y_from_front - peak) / (end - peak)
    w = t * t * (3 - 2 * t)
    return p.wrist_peak_height + (p.pad_thickness - p.wrist_peak_height) * w


def build_mousepad(p: MousepadParams | None = None) -> bd.Part:
    p = p or MousepadParams()
    p.assert_fit()

    half_w, half_d = p.width / 2, p.depth / 2
    front = -half_d
    end = p.wrist_depth + p.wrist_blend
    c = p.corner_chamfer

    with bd.BuildPart() as part:
        # --- Armor blank ---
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
        bd.extrude(amount=p.wrist_peak_height)
        try:
            bd.fillet(part.edges().filter_by(bd.Axis.Z), p.corner_fillet)
        except Exception:
            pass

        # --- Wrist height field ---
        samples = 42
        yz = [(front - 4, p.wrist_peak_height + 8), (front - 4, p.wrist_front_height)]
        for i in range(samples + 1):
            y = front + (end / samples) * i
            yz.append((y, _wrist_h(p, y - front)))
        yz += [
            (half_d, p.pad_thickness),
            (half_d + 4, p.pad_thickness),
            (half_d + 4, p.wrist_peak_height + 8),
        ]
        with bd.BuildSketch(bd.Plane.YZ):
            with bd.BuildLine():
                bd.Polyline(*yz, close=True)
            bd.make_face()
        bd.extrude(amount=p.width + 40, both=True, mode=bd.Mode.SUBTRACT)

        # --- Wing tapers ---
        for sign in (-1, 1):
            cut_pts = [
                (sign * half_w + sign * 2, front - 2),
                (sign * (half_w - p.wrist_side_taper), front + p.wrist_depth * 0.52),
                (sign * half_w + sign * 2, front + p.wrist_depth + 10),
            ]
            with bd.BuildSketch(bd.Plane.XY.offset(p.pad_thickness + 0.2)):
                bd.Polygon(*cut_pts)
            bd.extrude(amount=p.wrist_peak_height, mode=bd.Mode.SUBTRACT)

        # --- Front hard-line bevel ---
        with bd.BuildSketch(bd.Plane.XZ.offset(front)):
            bd.Polygon(
                (-half_w + 10, p.wrist_front_height + 0.3),
                (-half_w + 10, p.wrist_peak_height + 3),
                (half_w - 10, p.wrist_peak_height + 3),
                (half_w - 10, p.wrist_front_height + 0.3),
                (half_w - 26, p.wrist_front_height - 3.0),
                (-half_w + 26, p.wrist_front_height - 3.0),
            )
        bd.extrude(amount=7, mode=bd.Mode.SUBTRACT)

        # --- Smooth mouse arena + rim (rim only — deck top stays flat) ---
        arena_y0 = front + end + 6
        arena_y1 = half_d - 8
        arena_d = arena_y1 - arena_y0
        arena_y = (arena_y0 + arena_y1) / 2
        arena_w = p.width - 2 * p.rgb_inset - 2
        if arena_d > 55:
            with bd.Locations((0, arena_y, p.pad_thickness)):
                with bd.BuildSketch():
                    bd.RectangleRounded(arena_w, arena_d, 6)
                    bd.RectangleRounded(
                        arena_w - 2 * p.rim_width,
                        arena_d - 2 * p.rim_width,
                        4,
                        mode=bd.Mode.SUBTRACT,
                    )
                bd.extrude(amount=p.rim_height)

            # RGB trench inside rim (not on tracking surface interior)
            gd, gw = p.rgb_d, p.rgb_w
            inset = p.rgb_inset
            y0, y1 = arena_y0 + 3, arena_y1 - 3
            for sx in (-1, 1):
                with bd.Locations(
                    (sx * (half_w - inset), (y0 + y1) / 2, p.pad_thickness - gd / 2 + 0.05)
                ):
                    bd.Box(gw, y1 - y0 - 2, gd + 0.15, mode=bd.Mode.SUBTRACT)
            with bd.Locations((0, y1, p.pad_thickness - gd / 2 + 0.05)):
                bd.Box(p.width - 2 * inset - 12, gw, gd + 0.15, mode=bd.Mode.SUBTRACT)
            with bd.Locations((0, y0, p.pad_thickness - gd / 2 + 0.05)):
                bd.Box(p.width - 2 * inset - 12, gw, gd + 0.15, mode=bd.Mode.SUBTRACT)

        # --- RELAVANT brand panel on wrist TOP (ahead of palm crest) ---
        brand_y = front + 16
        brand_z = _wrist_h(p, brand_y - front) - 0.15
        with bd.Locations((0, brand_y, brand_z)):
            bd.Box(
                p.brand_panel_w,
                p.brand_panel_d,
                p.brand_panel_recess + 0.35,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )
        # Debossed gamer-style text
        text_plane = bd.Plane.XY.offset(brand_z - p.brand_panel_recess)
        with bd.Locations((0, brand_y, 0)):
            with bd.BuildSketch(text_plane):
                bd.Text(
                    p.brand,
                    font_size=p.brand_size,
                    font="JetBrains Mono",
                    font_path=FONT_PATH,
                    font_style=bd.FontStyle.BOLD,
                )
            bd.extrude(amount=-(p.brand_depth + 0.25), mode=bd.Mode.SUBTRACT)

        # Chevron accents flanking brand
        for sx in (-1, 1):
            with bd.Locations((sx * (p.brand_panel_w / 2 + 8), brand_y, brand_z)):
                with bd.BuildSketch(bd.Plane.XY.offset(-0.1)):
                    bd.Polygon(
                        (sx * -2, -5),
                        (sx * 5, 0),
                        (sx * -2, 5),
                        (sx * 0.5, 2.5),
                        (sx * 2.5, 0),
                        (sx * 0.5, -2.5),
                    )
                bd.extrude(amount=-(p.brand_depth + 0.2), mode=bd.Mode.SUBTRACT)

        # --- Hex grip on crest only (behind brand, before blend) ---
        crest_y = front + p.wrist_peak_y_from_front
        x0, x1 = -half_w + 28, half_w - 28
        cols = int((x1 - x0) / p.grip_pitch)
        for row in range(2):
            for col in range(cols + 1):
                ox = x0 + col * p.grip_pitch + (row % 2) * (p.grip_pitch * 0.5)
                oy = crest_y - 4 + row * (p.grip_pitch * 0.72)
                if abs(ox) > half_w - 22:
                    continue
                # keep center clear under palm slightly? still ok with hex
                hloc = _wrist_h(p, oy - front)
                with bd.Locations((ox, oy, hloc + 0.05)):
                    with bd.BuildSketch():
                        bd.RegularPolygon(radius=p.grip_radius, side_count=6)
                    bd.extrude(amount=-(p.grip_depth + 0.35), mode=bd.Mode.SUBTRACT)

        # --- Side tech panel lines (wrist flanks) ---
        for sx in (-1, 1):
            for yy in (front + 46, front + 56, front + 66, front + 76):
                with bd.Locations((sx * (half_w - 2.2), yy, 10)):
                    bd.Box(3.2, 14, 2.0, rotation=(0, 0, sx * -10), mode=bd.Mode.SUBTRACT)

        # --- USB / stick slots (left wing) ---
        slot_x = -half_w + 9
        slot_y0 = front + 42
        for i in range(p.usb_slots):
            with bd.Locations((slot_x, slot_y0 + i * 11, 11)):
                bd.Box(
                    p.usb_depth,
                    p.usb_w,
                    p.usb_h,
                    align=(bd.Align.MIN, bd.Align.CENTER, bd.Align.CENTER),
                    mode=bd.Mode.SUBTRACT,
                )

        # --- Phone ledge (right wrist) ---
        with bd.Locations(
            (half_w - 8, front + 40, p.wrist_front_height - p.phone_ledge_drop)
        ):
            bd.Box(
                p.phone_ledge_d + 4,
                p.phone_ledge_w,
                p.phone_ledge_drop + 1.5,
                align=(bd.Align.MAX, bd.Align.MIN, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )

        # --- Rear cable notch ---
        with bd.Locations((0, half_d, (p.pad_thickness + p.rim_height) / 2)):
            bd.Box(
                p.cable_w,
                p.cable_d * 2,
                p.pad_thickness + p.rim_height + 4,
                mode=bd.Mode.SUBTRACT,
            )
            bd.Cylinder(
                radius=p.cable_r,
                height=p.pad_thickness + p.rim_height + 4,
                mode=bd.Mode.SUBTRACT,
            )

        # --- Mouse-bungee boss hole (rear-left of deck) ---
        bx, by = -half_w + 28, half_d - 22
        with bd.Locations((bx, by, 0)):
            bd.Cylinder(
                radius=p.bungee_hole / 2,
                height=p.pad_thickness + p.rim_height + 1,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT,
            )
        # shallow counterbore ring for seating
        with bd.Locations((bx, by, p.pad_thickness)):
            bd.Cylinder(
                radius=p.bungee_boss_od / 2,
                height=0.6,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX),
                mode=bd.Mode.SUBTRACT,
            )

        # ========== PLA NON-SLIP UNDERSIDE ==========
        pocket_w = p.width - 2 * p.underside_inset
        pocket_d = p.depth - 2 * p.underside_inset

        # Pocket
        with bd.Locations((0, 0, 0)):
            bd.Box(
                pocket_w,
                pocket_d,
                p.underside_depth,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                mode=bd.Mode.SUBTRACT,
            )

        # Diamond grip lattice on underside (in pocket floor = Z=underside_depth plane facing down)
        # Cut diamonds upward from Z=0 into the remaining shell by placing them on Z=0 before pocket?
        # Approach: add diamond recesses into the outer rim underside AND into restored hex walls.
        # Simpler: stamp diamonds into Z=0 face before/with feet — on the solid bottom rim area
        # and also into a thin skin by cutting from Z=0 with shallow cones across full footprint
        # except foot pads.
        d_pitch = p.diamond_pitch
        x_n = int(p.width / d_pitch) + 1
        y_n = int(p.depth / d_pitch) + 1
        for iy in range(-y_n, y_n + 1):
            for ix in range(-x_n, x_n + 1):
                dx = ix * d_pitch + (iy % 2) * (d_pitch / 2)
                dy = iy * d_pitch * 0.85
                if abs(dx) > half_w - 6 or abs(dy) > half_d - 6:
                    continue
                # skip foot centers
                skip = False
                for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1), (0, 1)):
                    fx = sx * (half_w - p.foot_inset) if sx != 0 else 0.0
                    fy = sy * (half_d - p.foot_inset)
                    if (dx - fx) ** 2 + (dy - fy) ** 2 < (p.foot_diameter / 2 + 2) ** 2:
                        skip = True
                        break
                if skip:
                    continue
                with bd.Locations((dx, dy, 0)):
                    bd.Cone(
                        bottom_radius=p.diamond_size / 2,
                        top_radius=0.2,
                        height=p.diamond_depth + 0.25,
                        align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                        mode=bd.Mode.SUBTRACT,
                    )

        # Honeycomb cells (leave walls for stiffness + grip)
        pitch = p.hex_pitch
        R = p.hex_inradius
        y_rows = int(pocket_d / (pitch * 0.866)) + 1
        x_cols = int(pocket_w / pitch) + 1
        for row in range(-y_rows, y_rows + 1):
            for col in range(-x_cols, x_cols + 1):
                cx = col * pitch + (row % 2) * (pitch / 2)
                cy = row * pitch * 0.866
                if abs(cx) > pocket_w / 2 - R - 2:
                    continue
                if abs(cy) > pocket_d / 2 - R - 2:
                    continue
                if cy < front + p.wrist_depth * 0.35:
                    continue
                with bd.Locations((cx, cy, 0)):
                    with bd.BuildSketch():
                        bd.RegularPolygon(radius=R, side_count=6)
                    bd.extrude(amount=p.underside_depth)

        # Structural cross
        with bd.Locations((0, 0, 0)):
            bd.Box(
                4.0,
                pocket_d,
                p.underside_depth,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )
            bd.Box(
                pocket_w,
                4.0,
                p.underside_depth,
                align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
            )

        # Ringed PLA foot pads (concentric grip rings) — 6 pads
        foot_positions = [
            (-1, -1),
            (1, -1),
            (-1, 1),
            (1, 1),
            (0, -1),
            (0, 1),
        ]
        for sx, sy in foot_positions:
            fx = sx * (half_w - p.foot_inset) if sx != 0 else 0.0
            fy = sy * (half_d - p.foot_inset)
            # Ensure pad material exists (fill local cylinder)
            with bd.Locations((fx, fy, 0)):
                bd.Cylinder(
                    radius=p.foot_diameter / 2,
                    height=p.underside_depth,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                )
            # Concentric ring grooves for PLA grip + optional adhesive pad seat
            for ring_r in (p.foot_diameter / 2 - 1.5, p.foot_diameter / 2 - 3.5, p.foot_diameter / 2 - 5.5):
                if ring_r < 2:
                    continue
                with bd.Locations((fx, fy, 0)):
                    with bd.BuildSketch():
                        bd.Circle(radius=ring_r + p.foot_ring_w / 2)
                        bd.Circle(radius=ring_r - p.foot_ring_w / 2, mode=bd.Mode.SUBTRACT)
                    bd.extrude(amount=p.foot_depth, mode=bd.Mode.SUBTRACT)
            # Center dimple
            with bd.Locations((fx, fy, 0)):
                bd.Cylinder(
                    radius=1.6,
                    height=p.foot_depth,
                    align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN),
                    mode=bd.Mode.SUBTRACT,
                )

    solid = part.part
    solid.label = "relavant_gamer_mousepad"
    bb = solid.bounding_box()
    assert bb.size.X <= 265.01, f"width {bb.size.X}"
    assert bb.size.Y <= 265.01, f"depth {bb.size.Y}"
    assert bb.min.Z >= -0.05
    return solid


def export_all(out_dir: Path, p: MousepadParams | None = None) -> dict:
    p = p or MousepadParams()
    out_dir.mkdir(parents=True, exist_ok=True)
    solid = build_mousepad(p)
    bb = solid.bounding_box()
    stl_path = out_dir / "mousepad_wrist_rest.stl"
    step_path = out_dir / "mousepad_wrist_rest.step"
    bd.export_stl(solid, str(stl_path), tolerance=0.05, angular_tolerance=0.12)
    bd.export_step(solid, str(step_path))
    meta = {
        "edition": "relavant-gamer-pla",
        "brand": p.brand,
        "width_mm": round(bb.size.X, 3),
        "depth_mm": round(bb.size.Y, 3),
        "height_mm": round(bb.size.Z, 3),
        "volume_cm3": round(solid.volume / 1000.0, 2),
        "tray_mm": 270,
        "material": "PLA only",
        "features": [
            "armor_corners",
            "smooth_mouse_deck",
            "deck_rim",
            "rgb_trench",
            "relavant_brand_deboss",
            "hex_wrist_grip",
            "usb_accessory_slots",
            "phone_ledge",
            "cable_notch",
            "mouse_bungee_boss",
            "diamond_nonskip_underside",
            "honeycomb_underside",
            "ringed_pla_feet",
        ],
        "stl": str(stl_path),
        "step": str(step_path),
    }
    (out_dir / "bounds.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    info = export_all(root / "exports")
    print("Built RELAVANT gamer mousepad (PLA)")
    for k, v in info.items():
        print(f"  {k}: {v}")
