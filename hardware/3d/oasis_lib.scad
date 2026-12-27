// Oasis Agritech shared OpenSCAD modules, revision 3 (soft edges). Licence: CERN-OHL-P-2.0.
// All sizes in mm. Board and sensor sizes are nominal: measure your parts before printing.
$fn = 48;
eps = 0.05;

// ---------- material profile: https://oasisagritech.org/designs/print-guide/ ----------
// Starting values, not print-tested. Export mating parts with the same profile.
material_profile = "PLA_BENCH";  // "PLA_BENCH" (geometry as drawn) | "PETG_FIELD" | "ASA_FIELD"
shrink_comp = -1;                // added size in percent; -1 = profile value (ASA 0.3, others 0)
fit_clearance = -1;              // added radial clearance in mm on sliding and snap fits; -1 = profile value
mat_shrink = shrink_comp >= 0 ? shrink_comp : material_profile == "ASA_FIELD" ? 0.3 : 0;
mat_fit = fit_clearance >= 0 ? fit_clearance : material_profile == "ASA_FIELD" ? 0.2 : material_profile == "PETG_FIELD" ? 0.1 : 0;
assert(material_profile == "PLA_BENCH" || material_profile == "PETG_FIELD" || material_profile == "ASA_FIELD", "unknown material_profile");
module mat_scale() { scale((1 + mat_shrink / 100) * [1, 1, 1]) children(); }

module rbox(x, y, z, r=3) {          // box with rounded vertical edges, corner at origin
  hull() for (i=[r, x-r], j=[r, y-r]) translate([i, j, 0]) cylinder(r=r, h=z);
}
module hole(d, h=50) { cylinder(d=d, h=h, center=true); }
// Outer shells only (never as a cutter): rounded vertical edges, 0.6 mm chamfer on the bed edge
// (stops elephant's foot) and a softened top edge. Same footprint and height as rbox.
module rbox_soft(x, y, z, r=3, ch=0.6, top=1.2) {
  t = min(top, z/3, r - 0.4);
  hull() {
    for (i=[r, x-r], j=[r, y-r]) {
      translate([i, j, 0]) cylinder(r=r-ch, h=ch + eps);
      translate([i, j, ch]) cylinder(r=r, h=z - ch - t);
      translate([i, j, z - t]) cylinder(r1=r, r2=r - t, h=t);
    }
  }
}
// Ear that carries a lid screw post outside the wall: post blended into the wall face.
module post_ear(p, ox, oy, h, d=9) {
  hull() {
    translate([p[0], p[1], 0]) cylinder(d=d, h=h);
    translate([min(max(p[0], d/2 + 1), ox - d/2 - 1), min(max(p[1], d/2 + 1), oy - d/2 - 1), 0]) cylinder(d=d + 4, h=h);
  }
}

// Electronics enclosure: inner size ix*iy*iz, screw lid, cable glands on one short side.
module enc_base(ix, iy, iz, wall=2.4, glands=2, gland_d=12.6) {
  ox = ix + 2*wall; oy = iy + 2*wall;
  difference() {
    union() {
      rbox_soft(ox, oy, iz + wall, 4, top=0);
      for (p = lid_posts(ox, oy)) post_ear(p, ox, oy, iz + wall);
    }
    translate([wall, wall, wall]) rbox(ix, iy, iz + 1, 2);
    for (p = lid_posts(ox, oy)) translate([p[0], p[1], iz + wall - 12]) cylinder(d=2.6, h=13);
    for (g = [0 : glands-1])
      translate([0, oy*(g+1)/(glands+1), wall + iz/2]) rotate([0, 90, 0]) hole(gland_d + 2*mat_fit, 3*wall);
  }
}
function lid_posts(ox, oy) = [[ox/2, -2.5], [ox/2, oy + 2.5], [ox + 2.5, oy/2]];
module enc_lid(ix, iy, wall=2.4) {
  ox = ix + 2*wall; oy = iy + 2*wall;
  difference() {
    union() {
      rbox_soft(ox, oy, wall, 4, top=0.8);
      for (p = lid_posts(ox, oy)) hull() {
        translate([p[0], p[1], 0]) cylinder(d=9, h=wall);
        translate([min(max(p[0], 4), ox-4), min(max(p[1], 4), oy-4), 0]) cylinder(d=6, h=wall);
      }
      translate([wall + 0.3 + mat_fit, wall + 0.3 + mat_fit, wall - eps]) difference() {   // locating lip
        rbox(ix - 0.6 - 2*mat_fit, iy - 0.6 - 2*mat_fit, 3, 2);
        translate([1.6, 1.6, -eps]) rbox(ix - 3.8 - 2*mat_fit, iy - 3.8 - 2*mat_fit, 4, 1);
      }
    }
    for (p = lid_posts(ox, oy)) translate([p[0], p[1], 0]) hole(3.4, 30);
  }
}
// Rails that grip a board by its long edges (for boards without mounting holes).
module board_rails(len, wid, h=5) {
  for (s = [0, 1]) translate([0, s*(wid + 0.4 + 2*mat_fit) - (s ? 0 : 2), 0]) difference() {
    cube([len, 2, h]);
    translate([-1, s ? -eps : 0.8, h - 2.2]) cube([len + 2, 1.2 + eps, 1.6]);
  }
}
// Screw bosses for a board with mounting holes at the given points.
module board_posts(pts, h=5, d=6, pilot=2.1) {
  for (p = pts) translate([p[0], p[1], 0]) difference() {
    cylinder(d=d, h=h); translate([0, 0, 1]) cylinder(d=pilot, h=h);
  }
}
// Split clamp ring for a rod or post of diameter d, with a flat mounting tab.
module rod_clamp(d, w=14, t=4) {
  difference() {
    union() {
      cylinder(d=d + 2*t, h=w);
      hull() {                                  // tab blended into the ring, rounded tip
        translate([0, -(d/2 + t), 0]) cube([eps, d + 2*t, w]);
        for (s = [-1, 1]) translate([d/2 + t + 8 - 3, s * (d/2 + t - 3), 0]) cylinder(r=3, h=w);
      }
    }
    translate([0, 0, -1]) cylinder(d=d + 0.3 + 2*mat_fit, h=w + 2);
    translate([0, -1.2, -1]) cube([d/2 + t + 8 + eps, 2.4, w + 2]);
    translate([d/2 + t + 3, 0, w/2]) rotate([90, 0, 0]) hole(4.3, d + 4*t);
  }
}
