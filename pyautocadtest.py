"""
draw_heatsink.py

Requirements:
  pip install pyautocad pywin32

Run:
  1) Start AutoCAD (any recent version) on Windows.
  2) Open a new drawing (or the drawing you want to add to).
  3) In the same machine, run: python draw_heatsink.py
  4) The script will connect to AutoCAD via COM and draw the three-view.

Notes:
 - Coordinates and dimensions are in millimeters (logical units).
 - If your AutoCAD drawing template uses inches, set UNITS to mm before running.
"""

from pyautocad import Autocad, APoint
import math
import time

acad = Autocad(create_if_not_exists=False)  # connect to running AutoCAD
print("Connected to AutoCAD:", acad.doc.Name)

# --- PARAMETERS (change here if you want different offsets) ---
plate_w = 60.0   # mm (X)
plate_h = 50.0   # mm (Y)
plate_t = 0.5    # mm (thickness)
pillar_outer = 4.0
pillar_inner = 3.0
pillar_h = 3.0
corner_offset = 5.0  # mm (distance from edges to pillar center)
arrow_size = 1.6     # mm (visual arrow triangle "radius")
ext_gap = 6.0        # mm gap from object to extension line
text_height = 2.8    # text height in drawing units (mm)

# Helper: convert tuple/list to AutoCAD point (x,y,0)
def pt(x, y):
    return APoint(x, y, 0)

# Simple function: add a triangle solid arrow (pointing direction angle_rad)
def add_arrow_solid(base_x, base_y, angle_rad, size=arrow_size):
    # tip at (base_x, base_y)
    tip = APoint(base_x, base_y, 0)
    back = APoint(base_x - math.cos(angle_rad) * size * 0.8,
                  base_y - math.sin(angle_rad) * size * 0.8, 0)
    perp_x = -math.sin(angle_rad) * (size * 0.45)
    perp_y =  math.cos(angle_rad) * (size * 0.45)
    p1 = APoint(back.x + perp_x, back.y + perp_y, 0)
    p2 = APoint(back.x - perp_x, back.y - perp_y, 0)

    # AutoCAD ModelSpace.AddSolid expects 3 or 4 points (we pass 3 and repeat last for compatibility)
    try:
        acad.model.AddSolid(tip, p1, p2)  # some AutoCAD accept 3-point solid
    except Exception:
        # fallback to 4-point (repeat last)
        acad.model.AddSolid(tip, p1, p2, p2)

# Add text helper (place at point with given height)
def add_text(x, y, text, height=text_height):
    # AutoCAD AddText signature: AddText(textString, insertionPoint, height)
    acad.model.AddText(str(text), pt(x, y), height)

# Draw a dashed centerline (we draw multiple small segments to simulate dashed)
def add_centerline(x1, y1, x2, y2, dash_len=2.0, gap=1.5):
    dx = x2 - x1
    dy = y2 - y1
    dist = math.hypot(dx, dy)
    nx = dx / dist
    ny = dy / dist
    cur = 0.0
    while cur < dist:
        seg_len = min(dash_len, dist - cur)
        sx = x1 + nx * cur
        sy = y1 + ny * cur
        ex = x1 + nx * (cur + seg_len)
        ey = y1 + ny * (cur + seg_len)
        acad.model.AddLine(pt(sx, sy), pt(ex, ey))
        cur += seg_len + gap

# ----- START DRAWING -----
# Set some origin offsets so views don't overlap
origin_x = 0.0
origin_y = 0.0

# Top view lower-left corner at (origin_x, origin_y)
tv_x = origin_x
tv_y = origin_y

# Front view: to the right of top view with margin
fv_x = tv_x + plate_w + 40.0
fv_y = tv_y

# Left view: above top view with margin
lv_x = tv_x
lv_y = tv_y + plate_h + 40.0

# ---------- TOP VIEW ----------
# Plate rectangle
p1 = pt(tv_x, tv_y)
p2 = pt(tv_x + plate_w, tv_y)
p3 = pt(tv_x + plate_w, tv_y + plate_h)
p4 = pt(tv_x, tv_y + plate_h)
acad.model.AddLine(p1, p2); acad.model.AddLine(p2, p3)
acad.model.AddLine(p3, p4); acad.model.AddLine(p4, p1)

# centerlines (two dashed lines)
add_centerline(tv_x + plate_w/2.0, tv_y, tv_x + plate_w/2.0, tv_y + plate_h)
add_centerline(tv_x, tv_y + plate_h/2.0, tv_x + plate_w, tv_y + plate_h/2.0)

# Pillar centers relative to plate lower-left
pillars = [
    (corner_offset, corner_offset),
    (plate_w - corner_offset, corner_offset),
    (corner_offset, plate_h - corner_offset),
    (plate_w - corner_offset, plate_h - corner_offset),
    (plate_w/2.0, plate_h/2.0)
]

# Draw outer & inner circles for each pillar (top view)
for (cx_rel, cy_rel) in pillars:
    cx = tv_x + cx_rel
    cy = tv_y + cy_rel
    acad.model.AddCircle(pt(cx, cy), pillar_outer/2.0)
    # inner circle as dashed (we emulate dashed by many small arcs)
    # simpler: draw circle but user can change linetype to dashed in AutoCAD if desired
    acad.model.AddCircle(pt(cx, cy), pillar_inner/2.0)

# ---- Top view dimensions: horizontal 60 mm (below) with outward arrows ----
dim_line_y = tv_y - ext_gap - 3.0
# extension lines from plate bottom to dim line
acad.model.AddLine(pt(tv_x, tv_y), pt(tv_x, dim_line_y + 3.0))
acad.model.AddLine(pt(tv_x + plate_w, tv_y), pt(tv_x + plate_w, dim_line_y + 3.0))
# dimension line
acad.model.AddLine(pt(tv_x, dim_line_y), pt(tv_x + plate_w, dim_line_y))
# add outward arrows: left arrow pointing left (180deg), right arrow pointing right (0deg)
add_arrow_solid(tv_x, dim_line_y, math.radians(180))
add_arrow_solid(tv_x + plate_w, dim_line_y, math.radians(0))
# dimension text centered below
add_text(tv_x + plate_w/2.0 - 6.0, dim_line_y - 4.0, "60 mm")

# ---- Top view vertical dim 50 mm at left side with outward arrows ----
vdim_x = tv_x - ext_gap - 3.0
acad.model.AddLine(pt(tv_x - 3.0, tv_y), pt(vdim_x + 3.0, tv_y))
acad.model.AddLine(pt(tv_x - 3.0, tv_y + plate_h), pt(vdim_x + 3.0, tv_y + plate_h))
# dimension vertical line
acad.model.AddLine(pt(vdim_x, tv_y), pt(vdim_x, tv_y + plate_h))
# bottom arrow pointing down (270deg)
add_arrow_solid(vdim_x, tv_y, math.radians(270))
# top arrow pointing up (90deg)
add_arrow_solid(vdim_x, tv_y + plate_h, math.radians(90))
add_text(vdim_x - 10.0, tv_y + plate_h/2.0 - 1.0, "50 mm")

# Leaders for diameters: pick top-left pillar
plx = tv_x + pillars[0][0]
ply = tv_y + pillars[0][1]
# leader to outer
acad.model.AddLine(pt(plx + pillar_outer/2.0, ply), pt(plx - 8.0, ply + 6.0))
add_text(plx - 8.0 - 5.0, ply + 6.0, "Φ4 (outer)")
# leader to inner (vertical)
acad.model.AddLine(pt(plx, ply + pillar_inner/2.0), pt(plx, ply + 12.0))
add_text(plx - 5.0, ply + 12.0, "Φ3 (inner)")

# ---------- FRONT VIEW ----------
# plate (thin rectangle showing thickness)
acad.model.AddLine(pt(fv_x, fv_y), pt(fv_x + plate_w, fv_y))
acad.model.AddLine(pt(fv_x + plate_w, fv_y), pt(fv_x + plate_w, fv_y + plate_t))
acad.model.AddLine(pt(fv_x + plate_w, fv_y + plate_t), pt(fv_x, fv_y + plate_t))
acad.model.AddLine(pt(fv_x, fv_y + plate_t), pt(fv_x, fv_y))

# pillars as rectangles (outer profile) above plate for each pillar x
for (cx_rel, cy_rel) in pillars:
    px = fv_x + cx_rel - pillar_outer/2.0
    py = fv_y + plate_t
    # outer rectangle
    acad.model.AddLine(pt(px, py), pt(px + pillar_outer, py))
    acad.model.AddLine(pt(px + pillar_outer, py), pt(px + pillar_outer, py + pillar_h))
    acad.model.AddLine(pt(px + pillar_outer, py + pillar_h), pt(px, py + pillar_h))
    acad.model.AddLine(pt(px, py + pillar_h), pt(px, py))
    # inner hollow rectangle (dashed logic omitted; draw rectangle)
    in_px = px + (pillar_outer - pillar_inner)/2.0
    acad.model.AddLine(pt(in_px, py), pt(in_px + pillar_inner, py))
    acad.model.AddLine(pt(in_px + pillar_inner, py), pt(in_px + pillar_inner, py + pillar_h))
    acad.model.AddLine(pt(in_px + pillar_inner, py + pillar_h), pt(in_px, py + pillar_h))
    acad.model.AddLine(pt(in_px, py + pillar_h), pt(in_px, py))

# vertical dimension for pillar height (3 mm) to the right with outward arrows
ph_dim_x = fv_x + plate_w + 10.0
acad.model.AddLine(pt(ph_dim_x, fv_y + plate_t), pt(ph_dim_x, fv_y + plate_t + pillar_h))
# bottom arrow pointing down
add_arrow_solid(ph_dim_x, fv_y + plate_t, math.radians(270))
# top arrow pointing up
add_arrow_solid(ph_dim_x, fv_y + plate_t + pillar_h, math.radians(90))
add_text(ph_dim_x + 4.0, fv_y + plate_t + pillar_h/2.0 - 1.2, "3 mm")

# plate thickness dim 0.5 mm
pt_dim_x = fv_x + plate_w + 4.0
acad.model.AddLine(pt(pt_dim_x, fv_y), pt(pt_dim_x, fv_y + plate_t))
add_arrow_solid(pt_dim_x, fv_y, math.radians(270))
add_arrow_solid(pt_dim_x, fv_y + plate_t, math.radians(90))
add_text(pt_dim_x + 3.0, fv_y + plate_t/2.0 - 0.8, "0.5 mm")

# Mark center pillar in front view as centered (we used cx_rel = plate_w/2 above so it's centered)

# ---------- LEFT VIEW ----------
# left view plate (we present plate_h as width)
acad.model.AddLine(pt(lv_x, lv_y), pt(lv_x + plate_h, lv_y))
acad.model.AddLine(pt(lv_x + plate_h, lv_y), pt(lv_x + plate_h, lv_y + plate_t))
acad.model.AddLine(pt(lv_x + plate_h, lv_y + plate_t), pt(lv_x, lv_y + plate_t))
acad.model.AddLine(pt(lv_x, lv_y + plate_t), pt(lv_x, lv_y))

# three symmetric pillars visible: left, right, center
left_centers = [corner_offset, plate_h - corner_offset, plate_h/2.0]
for lc in left_centers:
    px = lv_x + lc - pillar_outer/2.0
    py = lv_y + plate_t
    acad.model.AddLine(pt(px, py), pt(px + pillar_outer, py))
    acad.model.AddLine(pt(px + pillar_outer, py), pt(px + pillar_outer, py + pillar_h))
    acad.model.AddLine(pt(px + pillar_outer, py + pillar_h), pt(px, py + pillar_h))
    acad.model.AddLine(pt(px, py + pillar_h), pt(px, py))

# left view pillar height dimension outward
lv_dim_x = lv_x + plate_h + 8.0
acad.model.AddLine(pt(lv_dim_x, lv_y + plate_t), pt(lv_dim_x, lv_y + plate_t + pillar_h))
add_arrow_solid(lv_dim_x, lv_y + plate_t, math.radians(270))
add_arrow_solid(lv_dim_x, lv_y + plate_t + pillar_h, math.radians(90))
add_text(lv_dim_x + 4.0, lv_y + plate_t + pillar_h/2.0 - 1.2, "3 mm")

# Final note text
add_text(tv_x, tv_y - 20.0, "Top view centerlines: dashed. Arrows drawn outward (left->left, right->right, top->top, bottom->bottom).", height=2.2)

print("Drawing done. Check AutoCAD. You may need to adjust text sizes / layers for your template.")
