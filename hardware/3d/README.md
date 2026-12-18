# FreshLoop: 3D-printable parts

Crate-scale load cell plates and vented sensor cap. Plates for a 20 kg bar load cell (nominal 80 x 12.7 x 12.7). Print with many walls; check for creep with a reference weight.

**Status:** CAD available: drafted in OpenSCAD and rendered to STL. Not sliced, printed or fit-checked.

Source: `freshloop.scad` (OpenSCAD 2021.01 or later). Board and sensor sizes are nominal: measure yours and edit the source before printing.

| File | Size X × Y × Z (mm) | Solid volume, before (cm³) | Revision 3 (cm³) | Saved |
|---|---|---|---|---|
| `stl/plate-bottom.stl` | 160 × 120 × 7.9 | 115.3 | 66.1 | 43% |
| `stl/plate-top.stl` | 160 × 120 × 7.9 | 115.3 | 66.1 | 43% |
| `stl/sensor-cap.stl` | 30 × 26 × 14 | 3.7 | 3.7 | 0% |
| **All** | | 234.3 | 135.9 | 42% |

**Revision 3 (2026-12-18):** Both load-cell plates are a 2.4 mm skin with a 6 mm ribbed grid: a rim, ribs from the load-cell pad to the corners and edges, and a solid block under the pad. Print with the flat skin on the bed. The vented cap has soft edges. Hole sizes and positions, seats, fits and overall sizes are unchanged; checked with `parts_check.json` (OasisAgritech parts checker). Solid volume is the plastic in a fully solid part; real prints use less with infill.

3D view: https://oasisagritech.org/designs/freshloop/

Licence: CERN-OHL-P-2.0 (hardware).
