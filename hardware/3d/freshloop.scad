// FreshLoop: crate-scale load cell plates and vented sensor cap
// CAD drafted and rendered to STL. Not sliced or printed. Licence: CERN-OHL-P-2.0.
// Plates for a 20 kg bar load cell (nominal 80 x 12.7 x 12.7). Print with many walls; check for creep with a reference weight.
// Revision 3 (2026-12-18): plates are a 2.4 mm skin with a 6 mm ribbed grid (rim, ribs from the load-cell pad to the
// corners and edges); cap softened. Pad, bolt holes, counterbores and outer sizes are unchanged.
include <oasis_lib.scad>
part = "all";  // "all" or one of: plate-bottom, plate-top, sensor-cap
skin = 2.4;   // plate skin; the crate face (top plate) and floor face (bottom plate) print on the bed
module plate(top=false) {
  px = top ? 90 : 40;               // load-cell pad corner
  hx = top ? 97 : 47;               // first bolt hole
  pc = [px + 15, 60];               // pad centre
  difference() {
    union() {
      rbox_soft(160, 120, skin, 8, top=0);
      intersection() {
        rbox(160, 120, 6, 8);
        union() {
          difference() { rbox(160, 120, 6, 8); translate([3, 3, -1]) rbox(154, 114, 8, 5); }     // 3 mm rim
          // ribs: from the pad to the four corners and the four edge midpoints, plus a cross grid
          for (t = [[6, 6], [154, 6], [6, 114], [154, 114], [80, 3], [80, 117], [3, 60], [157, 60]])
            hull() { translate([pc[0], pc[1], 0]) cylinder(d=3, h=6); translate([t[0], t[1], 0]) cylinder(d=3, h=6); }
          for (x = [40, 80, 120]) translate([x - 1.2, 0, 0]) cube([2.4, 120, 6]);
          for (y = [40, 80]) translate([0, y - 1.2, 0]) cube([160, 2.4, 6]);
          translate([px - 4, 46, 0]) rbox(38, 28, 6, 5);                                           // solid block under the pad
        }
      }
      translate([px, 50, 5.9]) cube([30, 20, 2]);
    }
    for (x=[0, 15]) translate([hx + x, 60, 0]) { hole(5.4, 40); cylinder(d=10, h=6, center=true); }
  }
}
module sensor_cap() {
  difference() {
    rbox_soft(30, 26, 14, 3, top=0);
    translate([2, 2, 2]) rbox(26, 22, 20, 1);
    for (x=[6:5:24]) translate([x, -1, 4]) cube([2, 30, 8]);
  }
}

mat_scale() if (part == "plate-bottom") plate(false);
mat_scale() if (part == "plate-top") plate(true);
mat_scale() if (part == "sensor-cap") sensor_cap();
mat_scale() if (part == "all") {
  translate([0, 0, 0]) plate(false);
  translate([0, 135, 0]) plate(true);
  translate([180, 0, 0]) sensor_cap();
}
