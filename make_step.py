#!/usr/bin/env python3
"""
Builds the MPU6050 tilt rig as real solids and exports STEP files for SolidWorks.
Same dimensions as mpu_tilt_rig.scad.

    pip install cadquery
    python make_step.py

Output: stand.step, bar.step, assembly.step   (units: mm)
"""
import math
import cadquery as cq

# ---------------- parameters (same as the .scad) ----------------
SHAFT_D, SHAFT_FLAT, FIT = 5.0, 3.0, 0.15
BOSS_D = 9.0
EAR_SPACING, SHAFT_OFFSET = 35.0, 8.0

PLATE_T, EAR_HOLE, CB_D, CB_DEPTH = 4.0, 3.4, 6.6, 2.4
AXIS_H, DIAL_R, DIAL_MAX = 55.0, 64.0, 60
BASE_T, BASE_HALF_W, BASE_BACK, BASE_FRONT = 5.0, 55.0, 50.0, 25.0
TICK_D, TICK_W = 0.4, 0.7

GAP, BAR_L, BAR_W, BAR_T, HUB_R, NEEDLE_T = 0.8, 90.0, 20.0, 6.0, 8.5, 1.6
SCREW_D = 2.7
PCB_L, PCB_W, PCB_FIT = 21.0, 16.2, 0.4
RIM_W, RIM_H, PCB_X0 = 1.2, 2.5, 12.0
HEADER_MODE = "side"            # "side" (right-angle header) or "slot"
HOLE_SPACING, HOLE_INSET, HOLE_D, HOLE_DEPTH = 15.2, 2.8, 2.7, 5.0

HR = HUB_R
BOSS_H, SHAFT_LEN = 1.5, 8.0
SHAFT_OUT = BOSS_H + SHAFT_LEN - PLATE_T
BORE_L = SHAFT_OUT - GAP + 1.5
POCK_L, POCK_W = PCB_L + PCB_FIT, PCB_W + PCB_FIT
PY = (BAR_W - POCK_W) / 2              # pocket start in rotor-local Y (before GAP shift)
BAR_TOP = -HR + BAR_T


def box(x0, x1, y0, y1, z0, z1):
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False)
            .translate((x0, y0, z0)))


def cyl_y(r, y0, y1, x=0.0, z=0.0):
    """cylinder with its axis along Y"""
    return (cq.Workplane("XZ").center(x, z).circle(r).extrude(-(y1 - y0))
            .translate((0, y0, 0)))


def cyl_z(r, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").center(x, y).circle(r).extrude(z1 - z0).translate((0, 0, z0))


# =============================== ROTOR (bar) ===============================
def make_rotor():
    hub = cyl_y(HR, 0, BAR_W).union(box(-HR, HR, 0, BAR_W, -HR, 0))
    hub = hub.intersect(box(-50, 50, -1, BAR_W + 1, -50, HR - 1))      # flat top
    bar = box(-BAR_L / 2, BAR_L / 2, 0, BAR_W, -HR, BAR_TOP)
    body = hub.union(bar)

    # pocket rim
    rim = box(PCB_X0 - RIM_W, PCB_X0 + POCK_L + RIM_W,
              PY - RIM_W, PY + POCK_W + RIM_W, BAR_TOP, BAR_TOP + RIM_H)
    rim = rim.cut(box(PCB_X0, PCB_X0 + POCK_L, PY, PY + POCK_W, BAR_TOP - 1, BAR_TOP + RIM_H + 1))
    body = body.union(rim)

    # pointer needle (tip exactly on the shaft-axis plane Z = 0)
    pts = [(BAR_L / 2 - 8, -HR), (BAR_L / 2, -HR), (BAR_L / 2 + 4, 0), (BAR_L / 2 - 8, 0)]
    needle = cq.Workplane("XZ").polyline(pts).close().extrude(-NEEDLE_T)
    body = body.union(needle)

    # D-shaped shaft socket (flats top & bottom)
    d_bore = (cyl_y((SHAFT_D + FIT) / 2, -0.01, BORE_L)
              .intersect(box(-SHAFT_D, SHAFT_D, -1, BORE_L + 1, -(SHAFT_FLAT + FIT) / 2, (SHAFT_FLAT + FIT) / 2)))
    body = body.cut(d_bore)
    # set-screw hole from the top onto the shaft flat
    body = body.cut(cyl_z(SCREW_D / 2, 0, HR + 1, 0, 2.4))

    if HEADER_MODE == "slot":
        body = body.cut(box(PCB_X0 + 0.5, PCB_X0 + PCB_L - 0.5, PY + POCK_W - 4.0, PY + POCK_W - 0.6,
                            -HR - 1, BAR_TOP + RIM_H + 1))
    else:   # open the rim where the right-angle pins leave
        body = body.cut(box(PCB_X0, PCB_X0 + POCK_L, PY + POCK_W - 0.01, PY + POCK_W + RIM_W + 0.1,
                            BAR_TOP - 0.01, BAR_TOP + RIM_H + 1))
    # board mounting holes
    for sx in (-1, 1):
        body = body.cut(cyl_z(HOLE_D / 2, BAR_TOP - HOLE_DEPTH, BAR_TOP + 1,
                              PCB_X0 + POCK_L / 2 + sx * HOLE_SPACING / 2, PY + PCB_FIT / 2 + HOLE_INSET))
    return body.translate((0, GAP, 0))


# =============================== STAND ===============================
def make_stand():
    zb = -AXIS_H - BASE_T
    base = box(-BASE_HALF_W, BASE_HALF_W, -BASE_BACK, BASE_FRONT, zb, -AXIS_H)

    # round dial plate (tangent lines from the circle to the base corners)
    px, pz = 50.0, zb
    dist = math.hypot(px, pz)
    phi = math.atan2(pz, px) + math.acos(DIAL_R / dist)      # tangent point on the right
    phi = math.atan2(pz, px) + math.acos(DIAL_R / dist)
    tr = (DIAL_R * math.cos(phi), DIAL_R * math.sin(phi))
    tl = (-tr[0], tr[1])
    # pick the tangent point that lies on the upper-right of the corner
    if tr[1] < pz:
        phi = math.atan2(pz, px) - math.acos(DIAL_R / dist)
        tr = (DIAL_R * math.cos(phi), DIAL_R * math.sin(phi)); tl = (-tr[0], tr[1])
    plate = (cq.Workplane("XZ").moveTo(px, zb).lineTo(*tr)
             .threePointArc((0, DIAL_R), tl).lineTo(-px, zb).close().extrude(PLATE_T))
    body = base.union(plate)

    # gussets
    for sx in (-1, 1):
        g = (cq.Workplane("YZ")
             .polyline([(-PLATE_T + 0.5, -AXIS_H - 0.5), (-PLATE_T + 0.5, -AXIS_H + 45),
                        (-PLATE_T - 40, -AXIS_H - 0.5)]).close().extrude(4)
             .translate((sx * 37 - 2, 0, 0)))
        body = body.union(g)

    # shaft/boss hole
    body = body.cut(cyl_y((BOSS_D + 0.6) / 2, -PLATE_T - 1, 1))
    # ear screws: through hole + counterbore on the front face
    for sx in (-1, 1):
        x = sx * EAR_SPACING / 2
        body = body.cut(cyl_y(EAR_HOLE / 2, -PLATE_T - 1, 1, x, -SHAFT_OFFSET))
        body = body.cut(cyl_y(CB_D / 2, -CB_DEPTH, 1, x, -SHAFT_OFFSET))

    # engraved scale
    for a in range(-DIAL_MAX, DIAL_MAX + 1, 5):
        major = (a % 10 == 0)
        r1, r2 = 51.0, (56.0 if major else 53.5)
        tick = box(r1, r2, -TICK_D, 0.1, -TICK_W / 2, TICK_W / 2)
        tick = tick.rotate((0, 0, 0), (0, 1, 0), -a)
        body = body.cut(tick)
        if major:
            try:      # label, readable from the front (+Y side)
                pl = cq.Plane(origin=(58.5 * math.cos(math.radians(a)), 0.1, 58.5 * math.sin(math.radians(a))),
                              xDir=(-1, 0, 0), normal=(0, 1, 0))
                txt = cq.Workplane(pl).text(str(a), 3.0, -(TICK_D + 0.1), halign="center", valign="center")
                body = body.cut(txt)
            except Exception as ex:
                print("label skipped:", a, ex)
    return body


if __name__ == "__main__":
    stand, rotor = make_stand(), make_rotor()
    for name, part in (("stand", stand), ("bar", rotor)):
        bb = part.val().BoundingBox()
        print(f"{name}: volume {part.val().Volume() / 1000:.1f} cm3, "
              f"valid={part.val().isValid()}, "
              f"X[{bb.xmin:.1f},{bb.xmax:.1f}] Y[{bb.ymin:.1f},{bb.ymax:.1f}] Z[{bb.zmin:.1f},{bb.zmax:.1f}]")
        cq.exporters.export(part, f"{name}.step")

    asm = (cq.Assembly(name="mpu_tilt_rig")
           .add(stand, name="stand", color=cq.Color(0.8, 0.8, 0.8))
           .add(rotor, name="bar", color=cq.Color(1.0, 0.6, 0.1)))
    asm.save("assembly.step")
    print("saved stand.step, bar.step, assembly.step")
