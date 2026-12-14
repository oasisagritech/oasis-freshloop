// FreshLoop: crate-scale load cell plates and vented sensor cap
// CAD drafted and rendered to STL. Not sliced or printed. Licence: CERN-OHL-P-2.0.
// Plates for a 20 kg bar load cell (nominal 80 x 12.7 x 12.7). Print with many walls; check for creep with a reference weight.
include <oasis_lib.scad>
part = "all";  // "all" or one of: plate-bottom, plate-top, sensor-cap
module plate(top=false) {
  difference() {
    union() { rbox(160, 120, 6, 8); translate([top ? 90 : 40, 50, 5.9]) cube([30, 20, 2]); }
    for (x=[0, 15]) translate([(top ? 97 : 47) + x, 60, 0]) { hole(5.4, 40); cylinder(d=10, h=6, center=true); }
  }
}
module sensor_cap() {
  difference() {
    rbox(30, 26, 14, 3);
    translate([2, 2, 2]) cube([26, 22, 20]);
    for (x=[6:5:24]) translate([x, -1, 4]) cube([2, 30, 8]);
  }
}

if (part == "plate-bottom") plate(false);
if (part == "plate-top") plate(true);
if (part == "sensor-cap") sensor_cap();
if (part == "all") {
  translate([0, 0, 0]) plate(false);
  translate([0, 135, 0]) plate(true);
  translate([180, 0, 0]) sensor_cap();
}
