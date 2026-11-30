// RELAVANT Gamer mousepad — simplified OpenSCAD twin.
// Full detail (brand text, diamond grip, USB, etc.): mousepad_wrist_rest.py
// 260×245 mm for 270×270 trays. PLA. Units: mm.

width = 260;
depth = 245;
corner_chamfer = 22;
pad_t = 4;
wrist_peak = 21;
wrist_front = 15.5;
wrist_end = 116;
$fn = 48;

module armor_2d() {
  offset(r = 4.5)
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
  yf >= wrist_end ? pad_t :
  yf <= 30
    ? let(t=yf/30, w=0.5-0.5*cos(180*t)) wrist_front+(wrist_peak-wrist_front)*w
    : let(t=(yf-30)/(wrist_end-30), w=t*t*(3-2*t)) wrist_peak+(pad_t-wrist_peak)*w;

module pad() {
  front = -depth/2;
  difference() {
    linear_extrude(wrist_peak) armor_2d();
    rotate([90,0,90]) linear_extrude(width+20, center=true)
      polygon(concat(
        [[front-3, wrist_peak+5],[front-3, wrist_front]],
        [for(i=[0:40]) let(y=front+wrist_end*i/40) [y, h(y-front)]],
        [[depth/2, pad_t],[depth/2+3, pad_t],[depth/2+3, wrist_peak+5]]
      ));
    translate([0, depth/2, pad_t/2]) cube([26, 20, pad_t+4], center=true);
  }
}
pad();
