// RELAVANT Gamer desk station — simplified OpenSCAD twin.
// Full features (stands, dock, brand text, honeycomb): mousepad_wrist_rest.py
// 262×248 mm for 270×270 trays. PLA. Units: mm.

width = 262;
depth = 248;
corner_chamfer = 20;
deck = 2.2;
wrist_peak = 20.5;
wrist_front = 14;
wrist_end = 122;
$fn = 48;

module armor_2d() {
  offset(r = 7)
    polygon([
      [width/2 - corner_chamfer, -depth/2],
      [width/2, -depth/2 + corner_chamfer],
      [width/2, depth/2 - corner_chamfer],
      [width/2 - corner_chamfer, depth/2],
      [-width/2 + corner_chamfer, depth/2],
      [-width/2, depth/2 - corner_chamfer],
      [-width/2, -depth/2 + corner_chamfer],
      [-width/2 + corner_chamfer, -depth/2]
    ]);
}

function h(yf) =
  yf <= 0 ? wrist_front :
  yf >= wrist_end ? deck :
  yf <= 34
    ? let(t=yf/34, w=0.5-0.5*cos(180*t)) wrist_front+(wrist_peak-wrist_front)*pow(w,0.85)
    : let(t=(yf-34)/(wrist_end-34), w=t*t*(3-2*t)) wrist_peak+(deck-wrist_peak)*w;

module pad() {
  front = -depth/2;
  difference() {
    linear_extrude(wrist_peak) armor_2d();
    rotate([90,0,90]) linear_extrude(width+20, center=true)
      polygon(concat(
        [[front-3, wrist_peak+5],[front-3, wrist_front]],
        [for(i=[0:40]) let(y=front+wrist_end*i/40) [y, h(y-front)]],
        [[depth/2, deck],[depth/2+3, deck],[depth/2+3, wrist_peak+5]]
      ));
    translate([0, depth/2, deck/2]) cube([22, 14, deck+4], center=true);
  }
}
pad();
