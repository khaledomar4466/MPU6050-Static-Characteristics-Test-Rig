/*
  MPU6050 tilt rig for 28BYJ-48 stepper  (parametric, OpenSCAD)

  PART = "assembly" -> preview of everything (motor shown as ghost)
  PART = "stand"    -> backplate + base + dial scale   (print upright, brim)
  PART = "bar"      -> rotor: D-socket hub + bar + MPU6050 pocket + pointer
                       (print flat as exported: bar bottom on the bed,
                        no supports needed, D-socket flats are top/bottom)

  Axes: shaft axis = Y (points out of the plate toward you), bar runs along X,
        Z is up. At 0 deg the bar is horizontal.

  !! Measure your motor with calipers and edit the MOTOR section. !!
*/

PART          = "assembly";   // "assembly" | "stand" | "bar"
PREVIEW_ANGLE = 20;           // only for the assembly preview
$fn = 72;

// ---------------- MOTOR 28BYJ-48 (measure yours) ----------------
SHAFT_D      = 5.0;    // shaft diameter
SHAFT_FLAT   = 3.0;    // distance between the two flats
FIT          = 0.15;   // extra clearance for the D-socket (0.1-0.25 typical)
BOSS_D       = 9.0;    // round boss around the shaft
BOSS_H       = 1.5;    // boss height
SHAFT_LEN    = 8.0;    // shaft length measured from the top of the boss
EAR_SPACING  = 35.0;   // centre-to-centre of the two mounting ears
SHAFT_OFFSET = 8.0;    // shaft axis is this far from the ear line
BODY_D       = 28.0;
BODY_L       = 19.0;

// ---------------- STAND ----------------
PLATE_T   = 4.0;       // backplate thickness
EAR_HOLE  = 3.4;       // M3 clearance
CB_D      = 6.6;       // screw head counterbore (front face)
CB_DEPTH  = 2.4;
AXIS_H    = 55;        // shaft axis height above the base top
DIAL_R    = 64;        // radius of the round dial plate
DIAL_MAX  = 60;        // dial engraved from -DIAL_MAX to +DIAL_MAX deg
BASE_T    = 5;
BASE_HALF_W = 55;
BASE_BACK = 50;
BASE_FRONT= 25;
TICK_D    = 0.4;       // engraving depth
TICK_W    = 0.7;       // engraving width

// ---------------- ROTOR (bar) ----------------
GAP      = 0.8;        // clearance between plate and rotor
BAR_L    = 90;         // total bar length
BAR_W    = 20;         // bar width (along shaft axis)
BAR_T    = 6;          // bar thickness
HUB_R    = 8.5;        // hub radius
NEEDLE_T = 1.6;
SCREW_D  = 2.7;        // M3 self-tapping hole for the set screw

// MPU6050 (GY-521) board
PCB_L = 21.0;  PCB_W = 16.2;  PCB_FIT = 0.4;
RIM_W = 1.2;   RIM_H = 2.5;   PCB_X0  = 12;
// "side" = right-angle header soldered on top, pins exit sideways (rim is opened)
// "slot" = straight header soldered underneath, pins go down through a slot
HEADER_MODE = "side";
// the 2 mounting holes of the GY-521 are on the edge OPPOSITE the pin row
HOLE_SPACING = 15.2;   // centre-to-centre (measure yours!)
HOLE_INSET   = 2.8;    // hole centre distance from that board edge
HOLE_D       = 2.7;    // M3 self-tapping hole in the bar
HOLE_DEPTH   = 5;      // use M3x6 screws (or nylon), low-profile heads

// ---------------- derived ----------------
HR        = HUB_R;
SHAFT_OUT = BOSS_H + SHAFT_LEN - PLATE_T;   // shaft sticking out of plate front
BORE_L    = SHAFT_OUT - GAP + 1.5;
POCK_L    = PCB_L + PCB_FIT;
POCK_W    = PCB_W + PCB_FIT;
PY        = GAP + (BAR_W - POCK_W)/2;
BAR_TOP   = -HR + BAR_T;

// =============== ROTOR ===============
module d_bore() {
  translate([0, GAP - 0.01, 0]) rotate([-90, 0, 0])
    linear_extrude(BORE_L + 0.01)
      intersection() {
        circle(d = SHAFT_D + FIT);
        square([SHAFT_D + 2, SHAFT_FLAT + FIT], center = true);  // flats top/bottom
      }
}

module rim() {
  translate([PCB_X0 - RIM_W, PY - RIM_W, BAR_TOP - 0.01])
    difference() {
      cube([POCK_L + 2*RIM_W, POCK_W + 2*RIM_W, RIM_H + 0.01]);
      translate([RIM_W, RIM_W, -0.1]) cube([POCK_L, POCK_W, RIM_H + 1]);
    }
}

module needle() {   // tip sits exactly on the shaft axis plane (Z=0)
  translate([0, GAP + NEEDLE_T, 0]) rotate([90, 0, 0])
    linear_extrude(NEEDLE_T)
      polygon([[BAR_L/2 - 8, -HR], [BAR_L/2, -HR], [BAR_L/2 + 4, 0], [BAR_L/2 - 8, 0]]);
}

module rotor() {
  difference() {
    union() {
      intersection() {                       // hub: flat bottom, flat top
        hull() {
          translate([0, GAP, 0]) rotate([-90, 0, 0]) cylinder(r = HR, h = BAR_W);
          translate([-HR, GAP, -HR]) cube([2*HR, BAR_W, BAR_T]);
        }
        translate([-50, 0, -50]) cube([100, 100, 50 + HR - 1]);
      }
      translate([-BAR_L/2, GAP, -HR]) cube([BAR_L, BAR_W, BAR_T]);
      rim();
      needle();
    }
    d_bore();
    // set-screw hole from the top onto the shaft flat
    translate([0, GAP + 2.4, 0]) cylinder(d = SCREW_D, h = HR + 1);
    if (HEADER_MODE == "slot")   // slot for straight header pins / solder joints
      translate([PCB_X0 + 0.5, PY + POCK_W - 4.0, -HR - 1])
        cube([PCB_L - 1, 3.4, BAR_T + 3]);
    else                         // open the rim wall where the right-angle pins exit
      translate([PCB_X0, PY + POCK_W - 0.01, BAR_TOP - 0.01])
        cube([POCK_L, RIM_W + 0.1, RIM_H + 1]);
    // mounting-screw holes through the board's two holes
    for (sx = [-1, 1])
      translate([PCB_X0 + POCK_L/2 + sx*HOLE_SPACING/2, PY + PCB_FIT/2 + HOLE_INSET, BAR_TOP - HOLE_DEPTH])
        cylinder(d = HOLE_D, h = HOLE_DEPTH + 1);
  }
}

// =============== STAND ===============
module plate2d() {
  intersection() {
    hull() {
      circle(r = DIAL_R);
      translate([-50, -AXIS_H - BASE_T]) square([100, BASE_T]);
    }
    translate([-100, -AXIS_H - BASE_T]) square([200, 200]);   // cut flat at base bottom
  }
}

module ticks() {   // engraved scale on the front face (right side)
  for (a = [-DIAL_MAX : 5 : DIAL_MAX]) {
    major = (a % 10 == 0);
    r1 = 51;
    r2 = major ? 56 : 53.5;
    rotate([0, -a, 0])
      translate([r1, -TICK_D, -TICK_W/2]) cube([r2 - r1, TICK_D + 0.1, TICK_W]);
    if (major)
      translate([58.5*cos(a), 0.1, 58.5*sin(a)]) rotate([90, 0, 0])
        mirror([1, 0, 0])          // so the numbers read correctly from the front
          linear_extrude(TICK_D + 0.1)
            text(str(a), size = 3, halign = "center", valign = "center");
  }
}

module stand() {
  difference() {
    union() {
      translate([-BASE_HALF_W, -BASE_BACK, -AXIS_H - BASE_T])
        cube([2*BASE_HALF_W, BASE_BACK + BASE_FRONT, BASE_T]);
      rotate([90, 0, 0]) linear_extrude(PLATE_T) plate2d();
      for (sx = [-1, 1])                       // gussets
        translate([sx*37 - 2, 0, 0]) rotate([90, 0, 90]) linear_extrude(4)
          polygon([[-PLATE_T + 0.5, -AXIS_H - 0.5],
                   [-PLATE_T + 0.5, -AXIS_H + 45],
                   [-PLATE_T - 40,  -AXIS_H - 0.5]]);
    }
    // shaft + boss hole
    translate([0, 1, 0]) rotate([90, 0, 0]) cylinder(d = BOSS_D + 0.6, h = PLATE_T + 2);
    // ear screws (M3 from the front, nut behind the ear) with counterbore
    for (sx = [-1, 1])
      translate([sx*EAR_SPACING/2, 1, -SHAFT_OFFSET]) rotate([90, 0, 0]) {
        cylinder(d = EAR_HOLE, h = PLATE_T + 2);
        cylinder(d = CB_D, h = 1 + CB_DEPTH);
      }
    ticks();
  }
}

module motor_ghost() {
  translate([0, -PLATE_T, -SHAFT_OFFSET]) rotate([90, 0, 0]) cylinder(d = BODY_D, h = BODY_L);
}

// =============== OUTPUT ===============
if (PART == "stand")      stand();
else if (PART == "bar")   translate([0, -GAP, HR]) rotor();
else {
  stand();
  rotate([0, -PREVIEW_ANGLE, 0]) color("orange") rotor();
  %motor_ghost();
}
