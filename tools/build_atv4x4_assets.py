#!/usr/bin/env python3
"""
Procedural 3D mesh and texture generator for 4x4 Utility ATV (Build 42).

Generates:
  - 42/media/models_X/vehicles/Vehicles_ATV4x4.fbx
  - 42/media/models_X/vehicles/Vehicles_ATV4x4_Wheel.fbx
  - 42/media/models_X/vehicles/Vehicles_ATV4x4_Cargo1.fbx
  - 42/media/models_X/vehicles/Vehicles_ATV4x4_Cargo2.fbx
  - 42/media/models_X/vehicles/Vehicles_ATV4x4_Cargo3.fbx
  - 42/media/textures/vehicles/vehicle_atv4x4_shell_olive.png
  - 42/media/textures/vehicles/vehicle_atv4x4_shell_red.png
  - 42/media/textures/vehicles/vehicle_atv4x4_shell_tan.png
  - 42/media/textures/vehicles/vehicle_atv4x4_shell_blue.png
  - 42/media/textures/vehicles/vehicle_atv4x4_shell_black.png
  - 42/media/textures/vehicles/vehicle_atv4x4_mask.png
  - 42/media/textures/vehicles/vehicle_atv4x4_lights.png
  - 42/media/textures/vehicles/vehicle_atv4x4_wheel.png
  - 42/media/textures/vehicles/vehicle_atv4x4_cargo.png
  - 42/poster.png
  - 42/icon.png

Uses Python 3 standard library only.
"""

import argparse
import math
import os
import struct
import zlib


def write_png(path, width, height, pixels_rgba):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        start = y * stride
        raw.extend(pixels_rgba[start:start + stride])

    def chunk(tag, data):
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    compressed = zlib.compress(bytes(raw), level=6)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", compressed)
        + chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(png)


class Canvas:
    def __init__(self, width, height, bg=(0, 0, 0, 255)):
        self.w = width
        self.h = height
        self.buf = bytearray(bg * (width * height))

    def set_px(self, x, y, rgba):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 4
            self.buf[i] = max(0, min(255, int(rgba[0])))
            self.buf[i + 1] = max(0, min(255, int(rgba[1])))
            self.buf[i + 2] = max(0, min(255, int(rgba[2])))
            self.buf[i + 3] = max(0, min(255, int(rgba[3])))

    def fill_rect_uv(self, u0, v0, u1, v1, rgba):
        x0 = max(0, int(round(u0 * self.w)))
        y0 = max(0, int(round(v0 * self.h)))
        x1 = min(self.w, int(round(u1 * self.w)))
        y1 = min(self.h, int(round(v1 * self.h)))
        r, g, b, a = [max(0, min(255, int(c))) for c in rgba]
        row = bytes([r, g, b, a]) * max(0, x1 - x0)
        for y in range(y0, y1):
            idx = (y * self.w + x0) * 4
            self.buf[idx:idx + len(row)] = row

    def fill_grad_uv(self, u0, v0, u1, v1, top_rgba, bot_rgba):
        x0 = max(0, int(round(u0 * self.w)))
        y0 = max(0, int(round(v0 * self.h)))
        x1 = min(self.w, int(round(u1 * self.w)))
        y1 = min(self.h, int(round(v1 * self.h)))
        h = max(1, y1 - y0 - 1)
        for y in range(y0, y1):
            t = (y - y0) / h
            c = [int(top_rgba[k] * (1.0 - t) + bot_rgba[k] * t) for k in range(4)]
            row = bytes(c) * max(0, x1 - x0)
            idx = (y * self.w + x0) * 4
            self.buf[idx:idx + len(row)] = row

    def stroke_rect_uv(self, u0, v0, u1, v1, thickness_px, rgba):
        x0 = max(0, int(round(u0 * self.w)))
        y0 = max(0, int(round(v0 * self.h)))
        x1 = min(self.w, int(round(u1 * self.w)))
        y1 = min(self.h, int(round(v1 * self.h)))
        for y in range(y0, y1):
            for x in range(x0, x1):
                if (x - x0) < thickness_px or (x1 - 1 - x) < thickness_px or (y - y0) < thickness_px or (y1 - 1 - y) < thickness_px:
                    self.set_px(x, y, rgba)

    def fill_circle_px(self, cx, cy, radius, rgba, radial_falloff=None):
        x0 = max(0, int(cx - radius - 1))
        x1 = min(self.w - 1, int(cx + radius + 1))
        y0 = max(0, int(cy - radius - 1))
        y1 = min(self.h - 1, int(cy + radius + 1))
        r2 = radius * radius
        for y in range(y0, y1 + 1):
            dy = y - cy
            for x in range(x0, x1 + 1):
                dx = x - cx
                d2 = dx * dx + dy * dy
                if d2 <= r2:
                    if radial_falloff:
                        t = math.sqrt(d2) / max(1e-6, radius)
                        c = [int(rgba[k] * (1.0 - t) + radial_falloff[k] * t) for k in range(4)]
                        self.set_px(x, y, c)
                    else:
                        self.set_px(x, y, rgba)

    def save(self, path):
        write_png(path, self.w, self.h, self.buf)


def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_scale(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_norm(a):
    l = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    if l < 1e-9:
        return (0.0, 1.0, 0.0)
    return (a[0] / l, a[1] / l, a[2] / l)


class Mesh:
    """Mesh in local PZ coordinates (+X left, +Y up, +Z front, CCW winding)."""

    def __init__(self, name):
        self.name = name
        self.verts = []
        self.norms = []
        self.uvs = []
        self.faces = []

    def add_vert(self, p, n, uv):
        idx = len(self.verts)
        self.verts.append(p)
        self.norms.append(n)
        self.uvs.append(uv)
        return idx

    def add_tri(self, p0, p1, p2, uv0, uv1, uv2, n0=None, n1=None, n2=None):
        e1 = v_sub(p1, p0)
        e2 = v_sub(p2, p0)
        g = v_cross(e1, e2)
        fn = v_norm(g)
        if n0 is None:
            n0 = n1 = n2 = fn
        else:
            na = v_add(v_add(n0, n1), n2)
            if v_dot(g, na) < 0:
                p1, p2 = p2, p1
                uv1, uv2 = uv2, uv1
                n1, n2 = n2, n1
        i0 = self.add_vert(p0, n0, uv0)
        i1 = self.add_vert(p1, n1, uv1)
        i2 = self.add_vert(p2, n2, uv2)
        self.faces.append((i0, i1, i2))

    def add_quad(self, p0, p1, p2, p3, uv_rect, flip_u=False, flip_v=False, double_sided=False):
        u0, v0, u1, v1 = uv_rect
        if flip_u:
            u0, u1 = u1, u0
        if flip_v:
            v0, v1 = v1, v0
        t0, t1, t2, t3 = (u0, v1), (u1, v1), (u1, v0), (u0, v0)
        self.add_tri(p0, p1, p2, t0, t1, t2)
        self.add_tri(p0, p2, p3, t0, t2, t3)
        if double_sided:
            self.add_tri(p0, p2, p1, t0, t2, t1)
            self.add_tri(p0, p3, p2, t0, t3, t2)

    def add_box(self, x0, y0, z0, x1, y1, z1, uv_all,
                uv_top=None, uv_bot=None, uv_front=None, uv_back=None, uv_left=None, uv_right=None,
                skip=()):
        if "front" not in skip:
            self.add_quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), uv_front or uv_all)
        if "back" not in skip:
            self.add_quad((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), uv_back or uv_all)
        if "left" not in skip:
            self.add_quad((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), uv_left or uv_all)
        if "right" not in skip:
            self.add_quad((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), uv_right or uv_all)
        if "top" not in skip:
            self.add_quad((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), uv_top or uv_all)
        if "bottom" not in skip:
            self.add_quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), uv_bot or uv_all)

    def add_oriented_box(self, p_center, axis_x, axis_y, axis_z, hx, hy, hz, uv_rect):
        ax = v_scale(v_norm(axis_x), hx)
        ay = v_scale(v_norm(axis_y), hy)
        az = v_scale(v_norm(axis_z), hz)

        def corner(sx, sy, sz):
            return v_add(v_add(p_center, v_scale(ax, sx)), v_add(v_scale(ay, sy), v_scale(az, sz)))

        # Build corners and verify outward orientation using dot(cross, expected_normal)
        faces = [
            ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1), az),
            ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1), v_scale(az, -1)),
            ((1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1), ax),
            ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1), v_scale(ax, -1)),
            ((-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1), ay),
            ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1), v_scale(ay, -1)),
        ]
        u0, v0, u1, v1 = uv_rect
        for c0, c1, c2, c3, exp_n in faces:
            p0, p1, p2, p3 = corner(*c0), corner(*c1), corner(*c2), corner(*c3)
            nn = v_norm(exp_n)
            self.add_tri(p0, p1, p2, (u0, v1), (u1, v1), (u1, v0), nn, nn, nn)
            self.add_tri(p0, p2, p3, (u0, v1), (u1, v0), (u0, v0), nn, nn, nn)

    def add_prism_x(self, x0, x1, profile_zy, uv_side, uv_caps=None, uv_top=None, uv_front=None, uv_back=None):
        n = len(profile_zy)
        area2 = 0.0
        for i in range(n):
            z_a, y_a = profile_zy[i]
            z_b, y_b = profile_zy[(i + 1) % n]
            area2 += (z_a * y_b - z_b * y_a)
        pts = list(profile_zy)
        if area2 < 0:
            pts.reverse()

        zs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zmin, zmax = min(zs), max(zs)
        ymin, ymax = min(ys), max(ys)
        dz_span = max(1e-6, zmax - zmin)
        dy_span = max(1e-6, ymax - ymin)

        def map_zy_uv(z, y, rect):
            u0, v0, u1, v1 = rect
            u = u0 + ((z - zmin) / dz_span) * (u1 - u0)
            v = v1 - ((y - ymin) / dy_span) * (v1 - v0)
            return (u, v)

        cap_uv = uv_caps or uv_side
        cz = sum(zs) / n
        cy = sum(ys) / n
        c_left = (x1, cy, cz)
        c_uv = map_zy_uv(cz, cy, cap_uv)
        for i in range(n):
            z_a, y_a = pts[i]
            z_b, y_b = pts[(i + 1) % n]
            self.add_tri(
                c_left, (x1, y_b, z_b), (x1, y_a, z_a),
                c_uv, map_zy_uv(z_b, y_b, cap_uv), map_zy_uv(z_a, y_a, cap_uv),
                (1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (1.0, 0.0, 0.0),
            )

        c_right = (x0, cy, cz)
        for i in range(n):
            z_a, y_a = pts[i]
            z_b, y_b = pts[(i + 1) % n]
            self.add_tri(
                c_right, (x0, y_a, z_a), (x0, y_b, z_b),
                c_uv, map_zy_uv(z_a, y_a, cap_uv), map_zy_uv(z_b, y_b, cap_uv),
                (-1.0, 0.0, 0.0), (-1.0, 0.0, 0.0), (-1.0, 0.0, 0.0),
            )

        for i in range(n):
            z_a, y_a = pts[i]
            z_b, y_b = pts[(i + 1) % n]
            dy = y_b - y_a
            dz = z_b - z_a
            out_n = v_norm((0.0, -dz, dy))

            rect = uv_side
            if out_n[1] > 0.55 and uv_top is not None:
                rect = uv_top
            elif out_n[2] > 0.55 and uv_front is not None:
                rect = uv_front
            elif out_n[2] < -0.55 and uv_back is not None:
                rect = uv_back

            p0 = (x0, y_a, z_a)
            p1 = (x1, y_a, z_a)
            p2 = (x1, y_b, z_b)
            p3 = (x0, y_b, z_b)
            u0, v0, u1, v1 = rect
            self.add_tri(p0, p1, p2, (u0, v1), (u1, v1), (u1, v0), out_n, out_n, out_n)
            self.add_tri(p0, p2, p3, (u0, v1), (u1, v0), (u0, v0), out_n, out_n, out_n)

    def add_tube(self, p_start, p_end, radius, uv_rect, sides=8, cap_start=False, cap_end=False):
        axis = v_sub(p_end, p_start)
        length = math.sqrt(v_dot(axis, axis))
        if length < 1e-6:
            return
        d = v_scale(axis, 1.0 / length)
        ref = (1.0, 0.0, 0.0) if abs(d[0]) < 0.8 else (0.0, 1.0, 0.0)
        u_vec = v_norm(v_cross(d, ref))
        v_vec = v_norm(v_cross(d, u_vec))

        u0, v0, u1, v1 = uv_rect
        ring0 = []
        ring1 = []
        rnorms = []
        for s in range(sides):
            ang = 2.0 * math.pi * s / sides
            ca, sa = math.cos(ang), math.sin(ang)
            n = v_add(v_scale(u_vec, ca), v_scale(v_vec, sa))
            off = v_scale(n, radius)
            ring0.append(v_add(p_start, off))
            ring1.append(v_add(p_end, off))
            rnorms.append(n)

        for s in range(sides):
            sn = (s + 1) % sides
            tu0 = u0 + (s / sides) * (u1 - u0)
            tu1 = u0 + ((s + 1) / sides) * (u1 - u0)
            self.add_tri(ring0[s], ring0[sn], ring1[sn], (tu0, v1), (tu1, v1), (tu1, v0), rnorms[s], rnorms[sn], rnorms[sn])
            self.add_tri(ring0[s], ring1[sn], ring1[s], (tu0, v1), (tu1, v0), (tu0, v0), rnorms[s], rnorms[sn], rnorms[s])

        if cap_start:
            ns = v_scale(d, -1.0)
            cm = ((u0 + u1) * 0.5, (v0 + v1) * 0.5)
            for s in range(sides):
                sn = (s + 1) % sides
                self.add_tri(p_start, ring0[sn], ring0[s], cm, cm, cm, ns, ns, ns)
        if cap_end:
            ne = d
            cm = ((u0 + u1) * 0.5, (v0 + v1) * 0.5)
            for s in range(sides):
                sn = (s + 1) % sides
                self.add_tri(p_end, ring1[s], ring1[sn], cm, cm, cm, ne, ne, ne)

    def write_fbx_ascii(self, path, dual_uv=True):
        os.makedirs(os.path.dirname(path), exist_ok=True)

        # PZ local (+X left, +Y up, +Z front) -> FBX (-X, +Z, +Y) with PreRotation=(-90, 0, 0)
        v_nums = [f"{-x:.6f},{z:.6f},{y:.6f}" for x, y, z in self.verts]
        pvi_nums = []
        n_nums = []
        uv_nums = []
        uv_idx = []
        for i0, i1, i2 in self.faces:
            pvi_nums.append(f"{i0},{i1},{-(i2 + 1)}")
            for vi in (i0, i1, i2):
                nx, ny, nz = self.norms[vi]
                n_nums.append(f"{-nx:.6f},{nz:.6f},{ny:.6f}")
                u, v = self.uvs[vi]
                uv_nums.append(f"{u:.6f},{1.0 - v:.6f}")
                uv_idx.append(str(len(uv_idx)))

        def wrap_csv(items, per_line=18):
            return ",\n\t\t\t\t".join(",".join(items[i:i + per_line]) for i in range(0, len(items), per_line))

        n_verts_floats = len(self.verts) * 3
        n_pvi = len(self.faces) * 3
        n_norm_floats = n_pvi * 3
        n_uv_floats = n_pvi * 2

        uv2_element = ""
        uv2_layer = ""
        if dual_uv:
            uv2_element = f"""
\t\tLayerElementUV: 1 {{
\t\t\tVersion: 101
\t\t\tName: "UVChannel_2"
\t\t\tMappingInformationType: "ByPolygonVertex"
\t\t\tReferenceInformationType: "IndexToDirect"
\t\t\tUV: *{n_uv_floats} {{
\t\t\t\ta: {wrap_csv(uv_nums, 10)}
\t\t\t}}
\t\t\tUVIndex: *{n_pvi} {{
\t\t\t\ta: {wrap_csv(uv_idx, 24)}
\t\t\t}}
\t\t}}"""
            uv2_layer = """
\t\tLayer: 1 {
\t\t\tVersion: 100
\t\t\tLayerElement:  {
\t\t\t\tType: "LayerElementUV"
\t\t\t\tTypedIndex: 1
\t\t\t}
\t\t}"""

        geom_id = 1000001
        model_id = 1000002
        mat_id = 1000003

        fbx = f"""; FBX 7.4.0 project file
; ----------------------------------------------------

FBXHeaderExtension:  {{
\tFBXHeaderVersion: 1003
\tFBXVersion: 7400
\tCreator: "ATVB42 Asset Builder"
}}
GlobalSettings:  {{
\tVersion: 1000
\tProperties70:  {{
\t\tP: "UpAxis", "int", "Integer", "",1
\t\tP: "UpAxisSign", "int", "Integer", "",1
\t\tP: "FrontAxis", "int", "Integer", "",2
\t\tP: "FrontAxisSign", "int", "Integer", "",1
\t\tP: "CoordAxis", "int", "Integer", "",0
\t\tP: "CoordAxisSign", "int", "Integer", "",1
\t\tP: "OriginalUpAxis", "int", "Integer", "",2
\t\tP: "OriginalUpAxisSign", "int", "Integer", "",1
\t\tP: "UnitScaleFactor", "double", "Number", "",1.0
\t\tP: "OriginalUnitScaleFactor", "double", "Number", "",1.0
\t}}
}}

Documents:  {{
\tCount: 1
\tDocument: 1000000, "", "Scene" {{
\t\tRootNode: 0
\t}}
}}

References:  {{
}}

Definitions:  {{
\tVersion: 100
\tCount: 4
\tObjectType: "GlobalSettings" {{
\t\tCount: 1
\t}}
\tObjectType: "Model" {{
\t\tCount: 1
\t}}
\tObjectType: "Geometry" {{
\t\tCount: 1
\t}}
\tObjectType: "Material" {{
\t\tCount: 1
\t}}
}}

Objects:  {{
\tGeometry: {geom_id}, "Geometry::{self.name}", "Mesh" {{
\t\tVertices: *{n_verts_floats} {{
\t\t\ta: {wrap_csv(v_nums, 8)}
\t\t}}
\t\tPolygonVertexIndex: *{n_pvi} {{
\t\t\ta: {wrap_csv(pvi_nums, 12)}
\t\t}}
\t\tGeometryVersion: 124
\t\tLayerElementNormal: 0 {{
\t\t\tVersion: 102
\t\t\tName: ""
\t\t\tMappingInformationType: "ByPolygonVertex"
\t\t\tReferenceInformationType: "Direct"
\t\t\tNormals: *{n_norm_floats} {{
\t\t\t\ta: {wrap_csv(n_nums, 8)}
\t\t\t}}
\t\t}}
\t\tLayerElementUV: 0 {{
\t\t\tVersion: 101
\t\t\tName: "UVChannel_1"
\t\t\tMappingInformationType: "ByPolygonVertex"
\t\t\tReferenceInformationType: "IndexToDirect"
\t\t\tUV: *{n_uv_floats} {{
\t\t\t\ta: {wrap_csv(uv_nums, 10)}
\t\t\t}}
\t\t\tUVIndex: *{n_pvi} {{
\t\t\t\ta: {wrap_csv(uv_idx, 24)}
\t\t\t}}
\t\t}}{uv2_element}
\t\tLayerElementMaterial: 0 {{
\t\t\tVersion: 101
\t\t\tName: ""
\t\t\tMappingInformationType: "AllSame"
\t\t\tReferenceInformationType: "IndexToDirect"
\t\t\tMaterials: *1 {{
\t\t\t\ta: 0
\t\t\t}}
\t\t}}
\t\tLayer: 0 {{
\t\t\tVersion: 100
\t\t\tLayerElement:  {{
\t\t\t\tType: "LayerElementNormal"
\t\t\t\tTypedIndex: 0
\t\t\t}}
\t\t\tLayerElement:  {{
\t\t\t\tType: "LayerElementMaterial"
\t\t\t\tTypedIndex: 0
\t\t\t}}
\t\t\tLayerElement:  {{
\t\t\t\tType: "LayerElementUV"
\t\t\t\tTypedIndex: 0
\t\t\t}}
\t\t}}{uv2_layer}
\t}}
\tModel: {model_id}, "Model::{self.name}", "Mesh" {{
\t\tVersion: 232
\t\tProperties70:  {{
\t\t\tP: "PreRotation", "Vector3D", "Vector", "",-90,0,0
\t\t\tP: "RotationActive", "bool", "", "",1
\t\t\tP: "InheritType", "enum", "", "",1
\t\t\tP: "Lcl Translation", "Lcl Translation", "", "A",0,0,0
\t\t\tP: "Lcl Rotation", "Lcl Rotation", "", "A",0,0,0
\t\t\tP: "Lcl Scaling", "Lcl Scaling", "", "A",1,1,1
\t\t}}
\t\tShading: T
\t\tCulling: "CullingOff"
\t}}
\tMaterial: {mat_id}, "Material::ATV4x4Mat", "" {{
\t\tVersion: 102
\t\tShadingModel: "phong"
\t\tMultiLayer: 0
\t\tProperties70:  {{
\t\t\tP: "DiffuseColor", "Color", "", "A",0.8,0.8,0.8
\t\t}}
\t}}
}}

Connections:  {{
\tC: "OO",{model_id},0
\tC: "OO",{geom_id},{model_id}
\tC: "OO",{mat_id},{model_id}
}}
"""
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(fbx)

    def write_pz_txt(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        out = [
            "# Project Zomboid Mesh",
            "# File Version:",
            "1.00000000",
            "# Model Name:",
            self.name,
            "# Vertex Stride Element Count:",
            "3",
            "# Vertex Stride Size (in bytes):",
            "76",
            "# Vertex Stride Data:",
            "# (Int)    Offset",
            "# (String) Type",
            "0",
            "VertexArray",
            "12",
            "NormalArray",
            "24",
            "TextureCoordArray",
            "# Vertex Count:",
            str(len(self.verts)),
            "# Vertex Buffer:",
        ]
        for (x, y, z), (nx, ny, nz), (u, v) in zip(self.verts, self.norms, self.uvs):
            out.append(f"{x:.6f}, {y:.6f}, {z:.6f}")
            out.append(f"{nx:.6f}, {ny:.6f}, {nz:.6f}")
            out.append(f"{u:.6f}, {v:.6f}")
        out.append("# Number of Faces:")
        out.append(str(len(self.faces)))
        out.append("# Face Data:")
        for i0, i1, i2 in self.faces:
            out.append(f"{i0}, {i1}, {i2}")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(out) + "\n")


# ---------------------------------------------------------------------------
# 512x512 Body Atlas UV Layout
# ---------------------------------------------------------------------------
UV_BODY_HEAD_TOP = (0.02, 0.02, 0.24, 0.16)   # Front fender/hood top (Mask: Head 255,0,0)
UV_BODY_HEAD     = (0.02, 0.17, 0.24, 0.34)   # Front cowl/fender sides (Mask: Head 255,0,0)
UV_BODY_TANK     = (0.26, 0.02, 0.48, 0.16)   # Contoured fuel tank (Neutral)
UV_BODY_MID      = (0.26, 0.17, 0.48, 0.34)   # Side cowls & handguards (Neutral)
UV_BODY_TAIL_TOP = (0.50, 0.02, 0.74, 0.16)   # Rear fender top (Mask: Tail 0,255,0)
UV_BODY_TAIL     = (0.50, 0.17, 0.74, 0.34)   # Rear fender sides (Mask: Tail 0,255,0)
UV_FENDER_TRIM   = (0.76, 0.02, 0.98, 0.16)   # Matte black over-fender flare lips
UV_ENGINE_BLOCK  = (0.76, 0.17, 0.98, 0.34)   # Cast aluminum engine + cooling fins

UV_SEAT          = (0.02, 0.38, 0.44, 0.62)   # Ribbed black vinyl straddle seat
UV_GRILLE        = (0.46, 0.38, 0.72, 0.62)   # Louvered radiator grille
UV_DASH          = (0.74, 0.38, 0.98, 0.62)   # Handlebar digital cluster gauge

UV_FLOOR         = (0.02, 0.66, 0.24, 0.82)   # Textured rubber footrests/floorboards
UV_STEEL_DARK    = (0.25, 0.66, 0.48, 0.82)   # Powder-coated black steel racks/bumpers/bars
UV_STEEL_FRAME   = (0.02, 0.83, 0.24, 0.98)   # Dark gunmetal chassis & A-arms
UV_ALUM_EXHAUST  = (0.25, 0.83, 0.38, 0.98)   # Brushed aluminum skid plate & exhaust shield
UV_SHOCK_SPRING  = (0.39, 0.83, 0.48, 0.98)   # Coilover shock spring accent

UV_HEADLIGHT_L   = (0.53, 0.67, 0.73, 0.80)   # Mask: (192, 0, 0)
UV_HEADLIGHT_R   = (0.77, 0.67, 0.97, 0.80)   # Mask: (64, 0, 0)
UV_TAILLIGHT_L   = (0.53, 0.84, 0.73, 0.96)   # Mask: (0, 64, 0)
UV_TAILLIGHT_R   = (0.77, 0.84, 0.97, 0.96)   # Mask: (0, 192, 0)


# ---------------------------------------------------------------------------
# 3D Model Builders
# ---------------------------------------------------------------------------

def build_atv_body():
    m = Mesh("Vehicles_ATV4x4")

    # 1. Steel lower chassis frame rails & crossmembers
    m.add_box(-0.115, -0.225, -0.45, 0.115, -0.155, 0.46, UV_STEEL_FRAME)
    # Brushed aluminum front/bottom skid plate angled up under bumper
    m.add_prism_x(-0.11, 0.11, [
        (0.24, -0.235), (0.43, -0.235), (0.555, -0.115),
        (0.555, -0.095), (0.425, -0.215), (0.24, -0.215),
    ], UV_ALUM_EXHAUST, uv_top=UV_ALUM_EXHAUST, uv_front=UV_ALUM_EXHAUST)

    # 2. Exposed axle shafts, double-wishbone A-arms & coilover shock struts
    # Rear axle diff housing & half-shafts
    m.add_box(-0.075, -0.295, -0.415, 0.075, -0.215, -0.315, UV_STEEL_FRAME)
    m.add_tube((-0.24, -0.260, -0.365), (0.24, -0.260, -0.365), 0.022, UV_STEEL_FRAME, sides=6)
    # Front diff housing
    m.add_box(-0.068, -0.285, 0.325, 0.068, -0.215, 0.425, UV_STEEL_FRAME)
    for sign in (-1.0, 1.0):
        # Front upper & lower A-arms
        m.add_tube((sign * 0.09, -0.22, 0.43), (sign * 0.245, -0.265, 0.375), 0.012, UV_STEEL_FRAME, sides=6)
        m.add_tube((sign * 0.09, -0.22, 0.31), (sign * 0.245, -0.265, 0.375), 0.012, UV_STEEL_FRAME, sides=6)
        m.add_tube((sign * 0.09, -0.15, 0.40), (sign * 0.225, -0.205, 0.375), 0.010, UV_STEEL_FRAME, sides=6)
        # Front coilover shock absorber (upper mount -> lower arm)
        m.add_tube((sign * 0.115, -0.04, 0.375), (sign * 0.205, -0.215, 0.375), 0.013, UV_SHOCK_SPRING, sides=8)
        m.add_tube((sign * 0.110, -0.02, 0.375), (sign * 0.145, -0.095, 0.375), 0.008, UV_ALUM_EXHAUST, sides=6)
        # Rear independent trailing arms & rear coilovers
        m.add_tube((sign * 0.09, -0.20, -0.31), (sign * 0.245, -0.26, -0.365), 0.013, UV_STEEL_FRAME, sides=6)
        m.add_tube((sign * 0.115, -0.05, -0.365), (sign * 0.210, -0.215, -0.365), 0.014, UV_SHOCK_SPRING, sides=8)

    # 3. Low narrow exposed 4-stroke engine spine with cooling-fin side cowling + tucked dark exhaust
    m.add_box(-0.082, -0.172, -0.175, 0.082, -0.072, 0.175, UV_ENGINE_BLOCK)
    # Right-side (-X) tucked gunmetal exhaust header routed cleanly under right rear fender
    m.add_tube((-0.085, -0.145, 0.08), (-0.115, -0.135, -0.12), 0.011, UV_STEEL_FRAME, sides=8)
    m.add_tube((-0.115, -0.135, -0.12), (-0.135, -0.085, -0.32), 0.012, UV_STEEL_FRAME, sides=8)
    m.add_tube((-0.135, -0.085, -0.31), (-0.145, -0.055, -0.50), 0.024, UV_STEEL_DARK, sides=10, cap_start=True, cap_end=True)
    # Subtle short exhaust tip
    m.add_tube((-0.145, -0.055, -0.49), (-0.148, -0.053, -0.535), 0.012, UV_ALUM_EXHAUST, sides=8, cap_end=True)

    # 4. Wide open ribbed floorboards / footrests (deep rider leg clearance)
    for sign in (-1.0, 1.0):
        xa, xb = (0.092, 0.268) if sign > 0 else (-0.268, -0.092)
        m.add_box(xa, -0.185, -0.215, xb, -0.160, 0.215, UV_FLOOR)
        # Outer raised lip / footpeg rail
        ex0 = 0.250 if sign > 0 else -0.272
        ex1 = 0.272 if sign > 0 else -0.250
        m.add_box(ex0, -0.162, -0.20, ex1, -0.142, 0.20, UV_FENDER_TRIM)
        # Low rear heel guard
        m.add_prism_x(xa, xb, [
            (-0.215, -0.160), (-0.165, -0.160), (-0.208, -0.085), (-0.228, -0.092),
        ], UV_FENDER_TRIM)
        # Low front lower splash guard
        m.add_prism_x(xa, xb, [
            (0.165, -0.160), (0.215, -0.160), (0.226, -0.068), (0.200, -0.068),
        ], UV_FENDER_TRIM)

    # Foot brake pedal (right) & foot gear shifter (left)
    m.add_tube((-0.12, -0.152, 0.07), (-0.19, -0.142, 0.12), 0.007, UV_STEEL_DARK, sides=6)
    m.add_tube((0.12, -0.152, 0.08), (0.19, -0.142, 0.12), 0.007, UV_STEEL_DARK, sides=6)

    # 5. Front Heavy Tubular Steel Bumper / Brush Guard + Winch Plate
    # Main front winch bumper plate
    m.add_box(-0.14, -0.145, 0.545, 0.14, -0.070, 0.585, UV_STEEL_DARK)
    m.add_box(-0.07, -0.130, 0.580, 0.07, -0.088, 0.596, UV_ALUM_EXHAUST)  # fairlead roller
    # Lower and upper wrap-around bull bars
    for by in (-0.115, 0.015, 0.078):
        bz = 0.588 if by < 0.0 else (0.578 if by < 0.05 else 0.558)
        bw = 0.285 if by < 0.05 else 0.245
        m.add_tube((-bw, by, bz), (bw, by, bz), 0.014, UV_STEEL_DARK, sides=8, cap_start=True, cap_end=True)
        # Angled side wrap wings
        for sign in (-1.0, 1.0):
            m.add_tube((sign * bw, by, bz), (sign * (bw + 0.018), by, bz - 0.095), 0.013, UV_STEEL_DARK, sides=6)
    # 4 vertical bumper uprights
    for ux in (-0.22, -0.11, 0.11, 0.22):
        m.add_tube((ux, -0.13, 0.582), (ux, 0.078, 0.558), 0.013, UV_STEEL_DARK, sides=6)

    # 6. Rear Steel Bumper Bar & Trailer Hitch Tab
    m.add_tube((-0.275, -0.085, -0.578), (0.275, -0.085, -0.578), 0.015, UV_STEEL_DARK, sides=8, cap_start=True, cap_end=True)
    m.add_tube((-0.24, -0.025, -0.568), (0.24, -0.025, -0.568), 0.013, UV_STEEL_DARK, sides=6, cap_start=True, cap_end=True)
    for ux in (-0.18, 0.18):
        m.add_tube((ux, -0.125, -0.52), (ux, -0.085, -0.578), 0.013, UV_STEEL_DARK, sides=6)
        m.add_tube((ux, -0.085, -0.578), (ux, -0.025, -0.568), 0.012, UV_STEEL_DARK, sides=6)
    # Trailer hitch receiver bar & ball mount
    m.add_box(-0.032, -0.255, -0.598, 0.032, -0.205, -0.42, UV_STEEL_DARK)
    m.add_tube((0.0, -0.205, -0.575), (0.0, -0.175, -0.575), 0.014, UV_ALUM_EXHAUST, sides=8, cap_end=True)

    # 7. Front Body Cowling, Angled Utility Fenders & Radiator Grille
    # Central front nose / radiator shroud
    m.add_prism_x(-0.145, 0.145, [
        (0.18, -0.10),
        (0.515, -0.08),
        (0.545, 0.025),
        (0.50, 0.092),
        (0.24, 0.105),
        (0.16, 0.06),
    ], UV_BODY_HEAD, uv_caps=UV_BODY_HEAD, uv_top=UV_BODY_HEAD_TOP, uv_front=UV_BODY_HEAD)
    # Recessed black louvered radiator grille on nose
    m.add_box(-0.105, -0.055, 0.518, 0.105, 0.055, 0.548, UV_GRILLE)

    # Left (+X) and Right (-X) streamlined angled front fenders arching above tires
    for sign in (-1.0, 1.0):
        xa, xb = (0.125, 0.282) if sign > 0 else (-0.282, -0.125)
        m.add_prism_x(xa, xb, [
            (0.205, 0.015),
            (0.298, 0.072),
            (0.490, 0.076),
            (0.532, 0.018),
            (0.512, 0.002),
            (0.474, 0.050),
            (0.302, 0.050),
            (0.226, -0.008),
        ], UV_BODY_HEAD, uv_caps=UV_BODY_HEAD, uv_top=UV_BODY_HEAD_TOP, uv_front=UV_BODY_HEAD)
        fx0 = 0.270 if sign > 0 else -0.295
        fx1 = 0.295 if sign > 0 else -0.270
        m.add_prism_x(fx0, fx1, [
            (0.220, 0.002),
            (0.302, 0.058),
            (0.484, 0.062),
            (0.526, 0.006),
            (0.512, -0.008),
            (0.472, 0.042),
            (0.304, 0.040),
            (0.232, -0.012),
        ], UV_FENDER_TRIM, uv_top=UV_FENDER_TRIM, uv_caps=UV_FENDER_TRIM)

    # 8. Rear Body Cowling & Streamlined Utility Fenders
    m.add_prism_x(-0.135, 0.135, [
        (-0.545, 0.018),
        (-0.498, 0.078),
        (-0.255, 0.078),
        (-0.195, -0.036),
        (-0.512, -0.036),
    ], UV_BODY_TAIL, uv_caps=UV_BODY_TAIL, uv_top=UV_BODY_TAIL_TOP, uv_back=UV_BODY_TAIL)

    for sign in (-1.0, 1.0):
        xa, xb = (0.132, 0.285) if sign > 0 else (-0.285, -0.132)
        m.add_prism_x(xa, xb, [
            (-0.545, 0.014),
            (-0.498, 0.080),
            (-0.292, 0.080),
            (-0.185, -0.032),
            (-0.212, -0.050),
            (-0.300, 0.052),
            (-0.482, 0.052),
            (-0.528, -0.004),
        ], UV_BODY_TAIL, uv_caps=UV_BODY_TAIL, uv_top=UV_BODY_TAIL_TOP, uv_back=UV_BODY_TAIL)
        fx0 = 0.273 if sign > 0 else -0.296
        fx1 = 0.296 if sign > 0 else -0.273
        m.add_prism_x(fx0, fx1, [
            (-0.540, 0.000),
            (-0.492, 0.066),
            (-0.298, 0.066),
            (-0.195, -0.038),
            (-0.212, -0.050),
            (-0.302, 0.044),
            (-0.478, 0.044),
            (-0.522, -0.010),
        ], UV_FENDER_TRIM, uv_top=UV_FENDER_TRIM, uv_caps=UV_FENDER_TRIM)

    # Slim side tank shrouds trimmed forward so rider knees stay in open leg bay
    for sign in (-1.0, 1.0):
        xa, xb = (0.076, 0.102) if sign > 0 else (-0.102, -0.076)
        m.add_prism_x(xa, xb, [
            (0.13, -0.025),
            (0.26, -0.025),
            (0.268, 0.042),
            (0.15, 0.050),
        ], UV_BODY_MID, uv_top=UV_BODY_TANK, uv_caps=UV_BODY_MID)

    # 9. Low Forward-Shifted Fuel Tank & Top Gas Cap
    m.add_prism_x(-0.072, 0.072, [
        (0.145, 0.008),
        (0.275, 0.020),
        (0.275, 0.068),
        (0.215, 0.082),
        (0.155, 0.076),
        (0.135, 0.048),
    ], UV_BODY_TANK, uv_top=UV_BODY_TANK, uv_caps=UV_BODY_TANK)
    m.add_tube((0.0, 0.078, 0.210), (0.0, 0.094, 0.210), 0.020, UV_STEEL_DARK, sides=8, cap_end=True)

    # 10. Narrow Ribbed Straddle Seat (flatter profile for clean posture & passenger clearance)
    m.add_prism_x(-0.086, 0.086, [
        (-0.335, 0.048),
        (0.045, 0.048),
        (0.055, 0.082),
        (0.020, 0.094),
        (-0.145, 0.084),
        (-0.210, 0.100),
        (-0.325, 0.105),
        (-0.345, 0.078),
    ], UV_SEAT, uv_top=UV_SEAT, uv_caps=UV_SEAT, uv_front=UV_SEAT, uv_back=UV_SEAT)

    # 11. Steering Stem, Raised Swept-Back Handlebars, Grips, Handguards & Headlight Pod
    m.add_tube((0.0, 0.065, 0.205), (0.0, 0.332, 0.112), 0.020, UV_STEEL_DARK, sides=8, cap_end=True)
    m.add_box(-0.045, 0.318, 0.092, 0.045, 0.346, 0.132, UV_STEEL_DARK)
    for sign in (-1.0, 1.0):
        p_mid = (sign * 0.105, 0.352, 0.094)
        p_out = (sign * 0.205, 0.358, 0.050)
        p_tip = (sign * 0.262, 0.356, 0.024)
        m.add_tube((0.0, 0.336, 0.112), p_mid, 0.013, UV_STEEL_DARK, sides=6)
        m.add_tube(p_mid, p_out, 0.013, UV_STEEL_DARK, sides=6)
        m.add_tube(p_out, p_tip, 0.017, UV_FENDER_TRIM, sides=8, cap_end=True)
        m.add_tube((sign * 0.162, 0.352, 0.082), (sign * 0.240, 0.350, 0.060), 0.006, UV_ALUM_EXHAUST, sides=5)
        m.add_oriented_box(
            (sign * 0.224, 0.362, 0.086),
            (sign * 0.92, 0.0, -0.39),
            (0.0, 1.0, 0.0),
            (sign * 0.39, 0.0, 0.92),
            0.052, 0.026, 0.010, UV_BODY_MID,
        )
    m.add_tube((-0.095, 0.364, 0.094), (0.095, 0.364, 0.094), 0.014, UV_FENDER_TRIM, sides=6, cap_start=True, cap_end=True)

    # Single handlebar-mounted dual-beam headlight pod + rider digital dash cluster
    m.add_box(-0.098, 0.252, 0.135, 0.098, 0.336, 0.225, UV_FENDER_TRIM, uv_back=UV_DASH)
    m.add_box(0.010, 0.266, 0.218, 0.086, 0.322, 0.236, UV_STEEL_DARK, uv_front=UV_HEADLIGHT_L)
    m.add_box(-0.086, 0.266, 0.218, -0.010, 0.322, 0.236, UV_STEEL_DARK, uv_front=UV_HEADLIGHT_R)

    # 12. Centered Rear Brake/Tail Light Pod
    m.add_box(-0.072, 0.032, -0.576, 0.072, 0.074, -0.546, UV_STEEL_DARK)
    m.add_box(0.002, 0.038, -0.580, 0.066, 0.068, -0.568, UV_STEEL_DARK, uv_back=UV_TAILLIGHT_L)
    m.add_box(-0.066, 0.038, -0.580, -0.002, 0.068, -0.568, UV_STEEL_DARK, uv_back=UV_TAILLIGHT_R)

    # 13. Front Tubular Steel Utility Rack (y = 0.106, z = 0.29..0.515, x = +-0.270)
    fr_y = 0.106
    for rx in (-0.268, -0.134, 0.134, 0.268):
        m.add_tube((rx, fr_y, 0.295), (rx, fr_y, 0.515), 0.0085, UV_STEEL_DARK, sides=6, cap_start=True, cap_end=True)
    for rz in (0.295, 0.368, 0.442, 0.515):
        m.add_tube((-0.268, fr_y, rz), (0.268, fr_y, rz), 0.0085, UV_STEEL_DARK, sides=6, cap_start=True, cap_end=True)
    for rx in (-0.235, 0.235):
        m.add_tube((rx, 0.072, 0.315), (rx, fr_y, 0.315), 0.0085, UV_STEEL_DARK, sides=6)
        m.add_tube((rx, 0.058, 0.488), (rx, fr_y, 0.488), 0.0085, UV_STEEL_DARK, sides=6)
    m.add_tube((-0.268, fr_y + 0.032, 0.515), (0.268, fr_y + 0.032, 0.515), 0.0075, UV_STEEL_DARK, sides=6)
    m.add_tube((-0.268, fr_y, 0.515), (-0.268, fr_y + 0.032, 0.515), 0.0075, UV_STEEL_DARK, sides=6)
    m.add_tube((0.268, fr_y, 0.515), (0.268, fr_y + 0.032, 0.515), 0.0075, UV_STEEL_DARK, sides=6)

    # 14. Rear Flat Tubular Steel Utility Rack (y = 0.106, z = -0.545..-0.295, x = +-0.278)
    rr_y = 0.106
    for rx in (-0.278, -0.139, 0.0, 0.139, 0.278):
        m.add_tube((rx, rr_y, -0.545), (rx, rr_y, -0.295), 0.009, UV_STEEL_DARK, sides=6, cap_start=True, cap_end=True)
    for rz in (-0.545, -0.482, -0.420, -0.358, -0.295):
        m.add_tube((-0.278, rr_y, rz), (0.278, rr_y, rz), 0.009, UV_STEEL_DARK, sides=6, cap_start=True, cap_end=True)
    for rx in (-0.238, 0.238):
        m.add_tube((rx, 0.074, -0.315), (rx, rr_y, -0.315), 0.009, UV_STEEL_DARK, sides=6)
        m.add_tube((rx, 0.062, -0.512), (rx, rr_y, -0.512), 0.009, UV_STEEL_DARK, sides=6)
    rail_top = rr_y + 0.034
    for sx in (-0.278, 0.278):
        m.add_tube((sx, rail_top, -0.545), (sx, rail_top, -0.305), 0.0075, UV_STEEL_DARK, sides=6)
        m.add_tube((sx, rr_y, -0.545), (sx, rail_top, -0.545), 0.0075, UV_STEEL_DARK, sides=6)
        m.add_tube((sx, rr_y, -0.305), (sx, rail_top, -0.305), 0.0075, UV_STEEL_DARK, sides=6)
    m.add_tube((-0.278, rail_top, -0.545), (0.278, rail_top, -0.545), 0.0075, UV_STEEL_DARK, sides=6)

    return m


def build_atv_wheel():
    """Clean 20-sided wide ATV off-road wheel matching vanilla PZ native wheel mesh conventions."""
    m = Mesh("Vehicles_ATV4x4_Wheel")
    r_carcass = 0.148
    r_shoulder = 0.135
    r_rim = 0.074
    hw = 0.084
    hw_tread = 0.068
    sides = 20

    for i in range(sides):
        a0 = 2.0 * math.pi * i / sides
        a1 = 2.0 * math.pi * (i + 1) / sides
        y0, z0 = r_carcass * math.cos(a0), r_carcass * math.sin(a0)
        y1, z1 = r_carcass * math.cos(a1), r_carcass * math.sin(a1)
        n0 = (0.0, math.cos(a0), math.sin(a0))
        n1 = (0.0, math.cos(a1), math.sin(a1))
        tv0 = i / sides
        tv1 = (i + 1) / sides

        # Wide smooth tire tread band mapped to left half of wheel texture (u: 0.04..0.42)
        m.add_tri((-hw_tread, y0, z0), (hw_tread, y0, z0), (hw_tread, y1, z1),
                  (0.04, tv0), (0.42, tv0), (0.42, tv1), n0, n0, n1)
        m.add_tri((-hw_tread, y0, z0), (hw_tread, y1, z1), (-hw_tread, y1, z1),
                  (0.04, tv0), (0.42, tv1), (0.04, tv1), n0, n1, n1)

        # Rounded ATV tire shoulders
        sy0, sz0 = r_shoulder * math.cos(a0), r_shoulder * math.sin(a0)
        sy1, sz1 = r_shoulder * math.cos(a1), r_shoulder * math.sin(a1)
        ns0 = v_norm((0.55, math.cos(a0), math.sin(a0)))
        ns1 = v_norm((0.55, math.cos(a1), math.sin(a1)))
        m.add_tri((hw_tread, y0, z0), (hw, sy0, sz0), (hw, sy1, sz1),
                  (0.42, tv0), (0.46, tv0), (0.46, tv1), ns0, ns0, ns1)
        m.add_tri((hw_tread, y0, z0), (hw, sy1, sz1), (hw_tread, y1, z1),
                  (0.42, tv0), (0.46, tv1), (0.42, tv1), ns0, ns1, ns1)

        ns0n = v_norm((-0.55, math.cos(a0), math.sin(a0)))
        ns1n = v_norm((-0.55, math.cos(a1), math.sin(a1)))
        m.add_tri((-hw, sy0, sz0), (-hw_tread, y0, z0), (-hw_tread, y1, z1),
                  (0.02, tv0), (0.04, tv0), (0.04, tv1), ns0n, ns0n, ns1n)
        m.add_tri((-hw, sy0, sz0), (-hw_tread, y1, z1), (-hw, sy1, sz1),
                  (0.02, tv0), (0.04, tv1), (0.02, tv1), ns0n, ns1n, ns1n)

    # Clean circular rubber sidewalls + subtly recessed steel dish rims on BOTH faces
    uc, vc, ur = 0.75, 0.50, 0.23
    for sign in (1.0, -1.0):
        x_face = sign * hw
        x_hub = sign * (hw - 0.014)
        n_face = (sign, 0.0, 0.0)
        for i in range(sides):
            a0 = 2.0 * math.pi * i / sides
            a1 = 2.0 * math.pi * (i + 1) / sides
            c0, s0 = math.cos(a0), math.sin(a0)
            c1, s1 = math.cos(a1), math.sin(a1)
            po0 = (x_face, r_shoulder * c0, r_shoulder * s0)
            po1 = (x_face, r_shoulder * c1, r_shoulder * s1)
            pr0 = (x_face, r_rim * c0, r_rim * s0)
            pr1 = (x_face, r_rim * c1, r_rim * s1)
            uo0 = (uc + ur * s0, vc - ur * c0)
            uo1 = (uc + ur * s1, vc - ur * c1)
            rr_uv = ur * (r_rim / r_shoulder)
            ur0 = (uc + rr_uv * s0, vc - rr_uv * c0)
            ur1 = (uc + rr_uv * s1, vc - rr_uv * c1)
            m.add_tri(po0, po1, pr1, uo0, uo1, ur1, n_face, n_face, n_face)
            m.add_tri(po0, pr1, pr0, uo0, ur1, ur0, n_face, n_face, n_face)
            ph = (x_hub, 0.0, 0.0)
            m.add_tri(ph, pr0, pr1, (uc, vc), ur0, ur1, n_face, n_face, n_face)

    return m


# ---------------------------------------------------------------------------
# Cargo Atlas UV Layout & Progressive Rear Rack Cargo Meshes (Stages 1-3)
# ---------------------------------------------------------------------------
UV_CARGO_DRYBAG  = (0.02, 0.02, 0.32, 0.48)  # Olive-grey waterproof dry bag
UV_CARGO_CRATE   = (0.34, 0.02, 0.65, 0.48)  # Slatted wooden/utility supply crate
UV_CARGO_JERRY   = (0.67, 0.02, 0.98, 0.48)  # Red 5-gal steel jerry can
UV_CARGO_POUCH   = (0.02, 0.52, 0.32, 0.98)  # Tan canvas tool/gear pouch
UV_CARGO_STRAP   = (0.34, 0.52, 0.65, 0.98)  # Black tie-down webbing straps
UV_CARGO_TARP    = (0.67, 0.52, 0.98, 0.98)  # Rolled dark camo-teal tarp


def build_atv_cargo(stage):
    m = Mesh(f"Vehicles_ATV4x4_Cargo{stage}")
    ry = 0.114  # top surface of streamlined rear steel rack bars

    if stage == 1:
        m.add_box(-0.16, ry, -0.49, 0.10, ry + 0.080, -0.34, UV_CARGO_DRYBAG)
        m.add_box(0.115, ry, -0.48, 0.248, ry + 0.064, -0.36, UV_CARGO_POUCH)
        for sx in (-0.10, 0.04):
            m.add_box(sx - 0.009, ry - 0.004, -0.515, sx + 0.009, ry + 0.085, -0.320, UV_CARGO_STRAP)

    elif stage == 2:
        m.add_box(-0.248, ry, -0.538, 0.045, ry + 0.132, -0.330, UV_CARGO_CRATE)
        m.add_box(0.068, ry, -0.530, 0.248, ry + 0.054, -0.340, UV_CARGO_POUCH)
        m.add_tube((0.158, ry + 0.098, -0.530), (0.158, ry + 0.098, -0.340), 0.044, UV_CARGO_TARP, sides=10, cap_start=True, cap_end=True)
        for sz in (-0.485, -0.385):
            m.add_box(-0.256, ry + 0.130, sz - 0.009, 0.055, ry + 0.138, sz + 0.009, UV_CARGO_STRAP)
            m.add_box(0.106, ry + 0.138, sz - 0.008, 0.212, ry + 0.146, sz + 0.008, UV_CARGO_STRAP)

    elif stage == 3:
        m.add_box(-0.252, ry, -0.540, 0.055, ry + 0.146, -0.328, UV_CARGO_CRATE)
        m.add_box(0.078, ry, -0.532, 0.242, ry + 0.184, -0.408, UV_CARGO_JERRY)
        m.add_box(0.126, ry + 0.184, -0.490, 0.194, ry + 0.208, -0.442, UV_CARGO_STRAP)
        m.add_box(0.076, ry, -0.402, 0.248, ry + 0.106, -0.325, UV_CARGO_DRYBAG)
        m.add_box(-0.228, ry + 0.146, -0.520, -0.020, ry + 0.218, -0.365, UV_CARGO_POUCH)
        m.add_tube((-0.220, ry + 0.258, -0.440), (0.198, ry + 0.258, -0.440), 0.040, UV_CARGO_TARP, sides=10, cap_start=True, cap_end=True)
        for sx in (-0.155, 0.015, 0.158):
            m.add_box(sx - 0.009, ry + 0.216, -0.488, sx + 0.009, ry + 0.302, -0.392, UV_CARGO_STRAP)
        for sz in (-0.495, -0.375):
            m.add_box(-0.260, ry + 0.142, sz - 0.008, 0.062, ry + 0.150, sz + 0.008, UV_CARGO_STRAP)

    return m


# ---------------------------------------------------------------------------
# Texture Generators
# ---------------------------------------------------------------------------

SKINS = {
    "olive": {
        "body_top": (84, 96, 62, 255),
        "body_bot": (58, 68, 42, 255),
        "accent":   (42, 48, 32, 255),
    },
    "red": {
        "body_top": (152, 44, 38, 255),
        "body_bot": (106, 28, 24, 255),
        "accent":   (56, 24, 22, 255),
    },
    "tan": {
        "body_top": (146, 132, 98, 255),
        "body_bot": (108, 96, 68, 255),
        "accent":   (72, 64, 46, 255),
    },
    "blue": {
        "body_top": (56, 78, 102, 255),
        "body_bot": (38, 54, 72, 255),
        "accent":   (28, 38, 52, 255),
    },
    "black": {
        "body_top": (58, 60, 64, 255),
        "body_bot": (36, 38, 42, 255),
        "accent":   (24, 25, 28, 255),
    },
}


def generate_shell_texture(cfg, out_path):
    c = Canvas(512, 512, bg=(38, 40, 42, 255))
    seam = tuple(max(0, int(cfg["body_bot"][k] * 0.72)) for k in range(3)) + (255,)

    # Painted matte utility plastic body panels
    for rect in (UV_BODY_HEAD_TOP, UV_BODY_TANK, UV_BODY_TAIL_TOP):
        u0, v0, u1, v1 = rect
        c.fill_grad_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, cfg["body_top"], cfg["body_bot"])
        c.stroke_rect_uv(u0, v0, u1, v1, 2, seam)

    for rect in (UV_BODY_HEAD, UV_BODY_MID, UV_BODY_TAIL):
        u0, v0, u1, v1 = rect
        c.fill_grad_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, cfg["body_top"], cfg["body_bot"])
        # Subtle utility accent trim band near lower fender edge
        c.fill_rect_uv(u0 - 0.005, v1 - 0.036, u1 + 0.005, v1 - 0.012, cfg["accent"])
        c.stroke_rect_uv(u0, v0, u1, v1, 2, seam)

    # Matte black rubberized over-fender flare lips
    u0, v0, u1, v1 = UV_FENDER_TRIM
    c.fill_grad_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, (44, 46, 48, 255), (28, 30, 32, 255))
    for i in range(6):
        ru = u0 + 0.02 + i * 0.032
        c.fill_rect_uv(ru, v0, ru + 0.005, v1, (36, 38, 40, 255))

    # Cast aluminum engine block with cooling fins
    u0, v0, u1, v1 = UV_ENGINE_BLOCK
    c.fill_grad_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, (108, 112, 118, 255), (66, 70, 74, 255))
    for i in range(7):
        fy = v0 + 0.016 + i * 0.022
        c.fill_rect_uv(u0 + 0.012, fy, u1 - 0.012, fy + 0.008, (36, 38, 42, 255))
        c.fill_rect_uv(u0 + 0.012, fy + 0.008, u1 - 0.012, fy + 0.013, (132, 136, 142, 255))

    # Ribbed matte black vinyl straddle seat
    u0, v0, u1, v1 = UV_SEAT
    c.fill_grad_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, (54, 54, 56, 255), (34, 34, 36, 255))
    for i in range(1, 10):
        sv = v0 + i * ((v1 - v0) / 10.0)
        c.fill_rect_uv(u0 + 0.02, sv - 0.003, u1 - 0.02, sv + 0.003, (22, 22, 24, 255))
    c.stroke_rect_uv(u0, v0, u1, v1, 3, (26, 26, 28, 255))

    # Front louvered radiator grille
    u0, v0, u1, v1 = UV_GRILLE
    c.fill_rect_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, (26, 28, 30, 255))
    for i in range(8):
        gy = v0 + 0.018 + i * 0.026
        c.fill_rect_uv(u0 + 0.016, gy, u1 - 0.016, gy + 0.010, (14, 16, 18, 255))
        c.fill_rect_uv(u0 + 0.016, gy + 0.010, u1 - 0.016, gy + 0.016, (58, 62, 66, 255))
    c.stroke_rect_uv(u0, v0, u1, v1, 3, (46, 48, 52, 255))

    # Handlebar digital dash cluster
    u0, v0, u1, v1 = UV_DASH
    c.fill_rect_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, (30, 32, 34, 255))
    c.fill_rect_uv(u0 + 0.03, v0 + 0.05, u1 - 0.03, v0 + 0.14, (58, 86, 68, 255))  # LCD backlight
    c.fill_rect_uv(u0 + 0.05, v0 + 0.075, u0 + 0.11, v0 + 0.115, (28, 42, 32, 255))
    # Indicator LEDs (neutral, 4WD, oil/fuel)
    c.fill_circle_px(int((u0 + 0.06) * 512), int((v0 + 0.185) * 512), 6, (72, 196, 86, 255))
    c.fill_circle_px(int((u0 + 0.12) * 512), int((v0 + 0.185) * 512), 6, (224, 182, 46, 255))
    c.fill_circle_px(int((u0 + 0.18) * 512), int((v0 + 0.185) * 512), 6, (206, 56, 44, 255))

    # Textured rubber floorboards / footrests
    u0, v0, u1, v1 = UV_FLOOR
    c.fill_rect_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, (38, 40, 42, 255))
    for i in range(10):
        fu = u0 + i * ((u1 - u0) / 10.0)
        c.fill_rect_uv(fu, v0, fu + 0.006, v1, (22, 24, 26, 255))

    # Powder-coated matte black steel racks, bumpers, handlebars
    u0, v0, u1, v1 = UV_STEEL_DARK
    c.fill_grad_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, (54, 58, 62, 255), (28, 30, 34, 255))

    # Dark gunmetal chassis & A-arms
    u0, v0, u1, v1 = UV_STEEL_FRAME
    c.fill_grad_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, (72, 76, 82, 255), (42, 44, 48, 255))

    # Brushed aluminum skid plate & exhaust pipe
    u0, v0, u1, v1 = UV_ALUM_EXHAUST
    c.fill_grad_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, (194, 198, 204, 255), (126, 132, 138, 255))

    # Coilover shock springs (matte crimson coils over dark core)
    u0, v0, u1, v1 = UV_SHOCK_SPRING
    c.fill_rect_uv(u0 - 0.005, v0 - 0.005, u1 + 0.005, v1 + 0.005, (42, 44, 48, 255))
    for i in range(6):
        sy = v0 + 0.010 + i * 0.023
        c.fill_rect_uv(u0, sy, u1, sy + 0.012, (168, 42, 34, 255))

    # Dual-beam headlight lenses (unlit)
    for rect in (UV_HEADLIGHT_L, UV_HEADLIGHT_R):
        u0, v0, u1, v1 = rect
        c.fill_rect_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, (44, 46, 50, 255))
        c.fill_grad_uv(u0 + 0.012, v0 + 0.012, u1 - 0.012, v1 - 0.012, (230, 236, 240, 255), (170, 180, 190, 255))
        c.stroke_rect_uv(u0, v0, u1, v1, 3, (148, 154, 160, 255))

    # Rear brake light lenses (unlit ruby)
    for rect in (UV_TAILLIGHT_L, UV_TAILLIGHT_R):
        u0, v0, u1, v1 = rect
        c.fill_rect_uv(u0 - 0.01, v0 - 0.01, u1 + 0.01, v1 + 0.01, (38, 38, 42, 255))
        c.fill_grad_uv(u0 + 0.012, v0 + 0.012, u1 - 0.012, v1 - 0.012, (186, 36, 30, 255), (118, 18, 18, 255))
        c.stroke_rect_uv(u0, v0, u1, v1, 3, (28, 28, 32, 255))

    c.save(out_path)


def generate_mask_texture(out_path):
    c = Canvas(512, 512, bg=(255, 255, 255, 255))
    # Head zone (255, 0, 0)
    c.fill_rect_uv(UV_BODY_HEAD_TOP[0] - 0.01, UV_BODY_HEAD_TOP[1] - 0.01, UV_BODY_HEAD[2] + 0.01, UV_BODY_HEAD[3] + 0.01, (255, 0, 0, 255))
    # Tail zone (0, 255, 0)
    c.fill_rect_uv(UV_BODY_TAIL_TOP[0] - 0.01, UV_BODY_TAIL_TOP[1] - 0.01, UV_BODY_TAIL[2] + 0.01, UV_BODY_TAIL[3] + 0.01, (0, 255, 0, 255))
    # Headlights L/R
    c.fill_rect_uv(UV_HEADLIGHT_L[0] - 0.01, UV_HEADLIGHT_L[1] - 0.01, UV_HEADLIGHT_L[2] + 0.01, UV_HEADLIGHT_L[3] + 0.01, (192, 0, 0, 255))
    c.fill_rect_uv(UV_HEADLIGHT_R[0] - 0.01, UV_HEADLIGHT_R[1] - 0.01, UV_HEADLIGHT_R[2] + 0.01, UV_HEADLIGHT_R[3] + 0.01, (64, 0, 0, 255))
    # Taillights L/R
    c.fill_rect_uv(UV_TAILLIGHT_L[0] - 0.01, UV_TAILLIGHT_L[1] - 0.01, UV_TAILLIGHT_L[2] + 0.01, UV_TAILLIGHT_L[3] + 0.01, (0, 64, 0, 255))
    c.fill_rect_uv(UV_TAILLIGHT_R[0] - 0.01, UV_TAILLIGHT_R[1] - 0.01, UV_TAILLIGHT_R[2] + 0.01, UV_TAILLIGHT_R[3] + 0.01, (0, 192, 0, 255))
    c.save(out_path)


def generate_lights_texture(out_path):
    c = Canvas(512, 512, bg=(0, 0, 0, 0))
    for rect in (UV_HEADLIGHT_L, UV_HEADLIGHT_R):
        u0, v0, u1, v1 = rect
        c.fill_rect_uv(u0 + 0.008, v0 + 0.008, u1 - 0.008, v1 - 0.008, (255, 246, 208, 255))
        c.fill_rect_uv(u0 + 0.030, v0 + 0.025, u1 - 0.030, v1 - 0.025, (255, 255, 244, 255))
    for rect in (UV_TAILLIGHT_L, UV_TAILLIGHT_R):
        u0, v0, u1, v1 = rect
        c.fill_rect_uv(u0 + 0.008, v0 + 0.008, u1 - 0.008, v1 - 0.008, (255, 38, 28, 255))
        c.fill_rect_uv(u0 + 0.030, v0 + 0.025, u1 - 0.030, v1 - 0.025, (255, 112, 68, 255))
    c.save(out_path)


def generate_wheel_texture(out_path):
    c = Canvas(256, 256, bg=(30, 32, 34, 255))
    # Left half: bold staggered dark-charcoal knobby off-road chevron/block tread
    for row in range(16):
        y0 = row * 16
        shift = 10 if (row % 2) else 0
        for col in range(4):
            x0 = 4 + col * 29 + shift
            c.fill_rect_uv(x0 / 256.0, (y0 + 1) / 256.0, (x0 + 19) / 256.0, (y0 + 11) / 256.0, (60, 62, 66, 255))
            c.fill_rect_uv((x0 + 2) / 256.0, (y0 + 2) / 256.0, (x0 + 17) / 256.0, (y0 + 6) / 256.0, (74, 76, 80, 255))
    # Right half: crisp matte black rubber sidewall + bold steel-grey ATV dish rim
    cx, cy = 192, 128
    c.fill_circle_px(cx, cy, 62, (48, 50, 54, 255), radial_falloff=(26, 28, 30, 255))
    c.fill_circle_px(cx, cy, 38, (18, 20, 22, 255))
    c.fill_circle_px(cx, cy, 35, (158, 164, 172, 255))
    c.fill_circle_px(cx, cy, 31, (112, 118, 126, 255), radial_falloff=(64, 68, 74, 255))
    for i in range(8):
        ang = math.radians(i * 45)
        bx = int(cx + 29 * math.cos(ang))
        by = int(cy + 29 * math.sin(ang))
        c.fill_circle_px(bx, by, 2, (214, 218, 224, 255))
    c.fill_circle_px(cx, cy, 13, (56, 60, 66, 255), radial_falloff=(32, 36, 40, 255))
    c.fill_circle_px(cx, cy, 7, (148, 154, 162, 255))
    for i in range(4):
        ang = math.radians(45 + i * 90)
        lx = int(cx + 20 * math.cos(ang))
        ly = int(cy + 20 * math.sin(ang))
        c.fill_circle_px(lx, ly, 3, (228, 232, 238, 255))
    c.save(out_path)


def _draw_line_px(canvas, x0, y0, x1, y1, rgba, width=1):
    dx = x1 - x0
    dy = y1 - y0
    steps = max(1, int(max(abs(dx), abs(dy))))
    for s in range(steps + 1):
        t = s / steps
        px = int(round(x0 + dx * t))
        py = int(round(y0 + dy * t))
        for oy in range(-width // 2 + 1, width // 2 + 1):
            for ox in range(-width // 2 + 1, width // 2 + 1):
                canvas.set_px(px + ox, py + oy, rgba)


def _draw_rect_outline_px(canvas, x0, y0, x1, y1, rgba, thickness=2):
    for t in range(thickness):
        for x in range(x0 + t, x1 - t + 1):
            canvas.set_px(x, y0 + t, rgba)
            canvas.set_px(x, y1 - t, rgba)
        for y in range(y0 + t, y1 - t + 1):
            canvas.set_px(x0 + t, y, rgba)
            canvas.set_px(x1 - t, y, rgba)


def _fill_rect_px(canvas, x0, y0, x1, y1, rgba):
    r, g, b, a = rgba
    cx0, cx1 = max(0, x0), min(canvas.w, x1 + 1)
    cy0, cy1 = max(0, y0), min(canvas.h, y1 + 1)
    row = bytes([r, g, b, a]) * max(0, cx1 - cx0)
    for y in range(cy0, cy1):
        idx = (y * canvas.w + cx0) * 4
        canvas.buf[idx:idx + len(row)] = row


def _draw_part_overlay(out_dir, filename, draw_fn):
    c = Canvas(263, 600, bg=(0, 0, 0, 0))
    draw_fn(c)
    c.save(os.path.join(out_dir, filename))


def generate_mechanics_overlays(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    W = (240, 240, 240, 255)
    D = (155, 155, 155, 255)
    DIM = (95, 95, 95, 255)

    # 1. Base wireframe diagram (263x600 matching vanilla Mechanics layout coordinates)
    base = Canvas(263, 600, bg=(0, 0, 0, 0))
    cx = 142

    # Central ATV silhouette: front bumper, fenders, waist/floorboards, rear fenders
    _draw_rect_outline_px(base, 102, 168, 182, 178, W, 2)  # front bumper
    _draw_rect_outline_px(base, 96, 178, 188, 250, W, 2)   # front fender body
    _draw_rect_outline_px(base, 108, 250, 176, 352, W, 2)  # narrowed waist / floorboards
    _draw_rect_outline_px(base, 94, 352, 190, 424, W, 2)   # rear fender body
    _draw_rect_outline_px(base, 104, 424, 180, 434, W, 2)  # rear bumper

    # Front rack slats
    for rx in (116, 142, 168):
        _draw_line_px(base, rx, 182, rx, 212, DIM, 1)
    _draw_rect_outline_px(base, 102, 180, 182, 214, D, 2)

    # Handlebars & grips + headlight pod
    _draw_line_px(base, 96, 232, 188, 232, W, 2)
    _fill_rect_px(base, 86, 229, 102, 235, D)
    _fill_rect_px(base, 182, 229, 198, 235, D)
    _draw_rect_outline_px(base, 126, 216, 158, 232, W, 2)

    # Fuel tank & narrow straddle seat + pillion pad
    _draw_rect_outline_px(base, 128, 244, 156, 282, D, 2)
    _draw_rect_outline_px(base, 126, 282, 158, 360, W, 2)
    _draw_line_px(base, 126, 326, 158, 326, D, 1)  # pillion step line

    # Rear rack slats
    for rx in (114, 142, 170):
        _draw_line_px(base, rx, 370, rx, 412, DIM, 1)
    _draw_rect_outline_px(base, 100, 368, 184, 414, D, 2)

    # Wheel arch outlines
    for wx0, wy0, wx1, wy1 in (
        (76, 185, 98, 248),
        (186, 185, 208, 248),
        (76, 355, 98, 418),
        (186, 355, 208, 418),
    ):
        _draw_rect_outline_px(base, wx0, wy0, wx1, wy1, D, 1)

    # Callout boxes + leader lines matching vanilla PartList coordinates
    _draw_rect_outline_px(base, 48, 64, 92, 99, W, 2)     # Battery
    _draw_line_px(base, 70, 99, 128, 176, D, 1)
    _draw_rect_outline_px(base, 138, 48, 237, 106, W, 2)  # Engine
    _draw_line_px(base, 182, 106, 156, 176, D, 1)
    _draw_rect_outline_px(base, 52, 499, 136, 552, W, 2)  # GasTank
    _draw_line_px(base, 94, 499, 128, 424, D, 1)
    _draw_rect_outline_px(base, 180, 489, 213, 557, W, 2) # Muffler
    _draw_line_px(base, 196, 489, 166, 424, D, 1)

    # Suspension & brake callout boxes (L/R front & rear)
    for bx0, by0, bx1, by1, tx, ty in (
        (21, 181, 59, 212, 76, 196),
        (228, 181, 260, 212, 208, 196),
        (21, 368, 59, 399, 76, 384),
        (228, 368, 260, 399, 208, 384),
        (22, 216, 53, 244, 76, 230),
        (232, 216, 260, 244, 208, 230),
        (22, 405, 53, 433, 76, 412),
        (232, 405, 260, 433, 208, 412),
    ):
        _draw_rect_outline_px(base, bx0, by0, bx1, by1, D, 1)
        _draw_line_px(base, bx1 if tx > bx1 else bx0, (by0 + by1) // 2, tx, ty, DIM, 1)

    base.save(os.path.join(out_dir, "atv4x4_base.png"))

    # 2. Condition-tinted white-on-transparent part overlay icons
    white = (255, 255, 255, 255)
    _draw_part_overlay(out_dir, "atv4x4_engine.png", lambda c: _fill_rect_px(c, 144, 54, 231, 100, white))
    _draw_part_overlay(out_dir, "atv4x4_battery.png", lambda c: _fill_rect_px(c, 53, 70, 87, 94, white))
    _draw_part_overlay(out_dir, "atv4x4_gastank.png", lambda c: _fill_rect_px(c, 58, 505, 130, 546, white))
    _draw_part_overlay(out_dir, "atv4x4_muffler.png", lambda c: _fill_rect_px(c, 185, 495, 208, 551, white))

    _draw_part_overlay(out_dir, "atv4x4_suspension_front_left.png", lambda c: _fill_rect_px(c, 26, 186, 54, 207, white))
    _draw_part_overlay(out_dir, "atv4x4_suspension_front_right.png", lambda c: _fill_rect_px(c, 232, 186, 256, 207, white))
    _draw_part_overlay(out_dir, "atv4x4_suspension_rear_left.png", lambda c: _fill_rect_px(c, 26, 373, 54, 394, white))
    _draw_part_overlay(out_dir, "atv4x4_suspension_rear_right.png", lambda c: _fill_rect_px(c, 232, 373, 256, 394, white))

    _draw_part_overlay(out_dir, "atv4x4_brake_front_left.png", lambda c: _fill_rect_px(c, 26, 220, 49, 240, white))
    _draw_part_overlay(out_dir, "atv4x4_brake_front_right.png", lambda c: _fill_rect_px(c, 236, 220, 256, 240, white))
    _draw_part_overlay(out_dir, "atv4x4_brake_rear_left.png", lambda c: _fill_rect_px(c, 26, 409, 49, 429, white))
    _draw_part_overlay(out_dir, "atv4x4_brake_rear_right.png", lambda c: _fill_rect_px(c, 236, 409, 256, 429, white))

    _draw_part_overlay(out_dir, "atv4x4_wheel_front_left.png", lambda c: _fill_rect_px(c, 78, 187, 96, 246, white))
    _draw_part_overlay(out_dir, "atv4x4_wheel_front_right.png", lambda c: _fill_rect_px(c, 188, 187, 206, 246, white))
    _draw_part_overlay(out_dir, "atv4x4_wheel_rear_left.png", lambda c: _fill_rect_px(c, 78, 357, 96, 416, white))
    _draw_part_overlay(out_dir, "atv4x4_wheel_rear_right.png", lambda c: _fill_rect_px(c, 188, 357, 206, 416, white))

    _draw_part_overlay(out_dir, "atv4x4_headlight_left.png", lambda c: _fill_rect_px(c, 128, 218, 140, 229, white))
    _draw_part_overlay(out_dir, "atv4x4_headlight_right.png", lambda c: _fill_rect_px(c, 144, 218, 156, 229, white))

    _draw_part_overlay(out_dir, "atv4x4_front_rack.png", lambda c: _fill_rect_px(c, 104, 182, 180, 212, white))
    _draw_part_overlay(out_dir, "atv4x4_rear_rack.png", lambda c: _fill_rect_px(c, 102, 370, 182, 412, white))


def generate_cargo_texture(out_path):
    c = Canvas(512, 512, bg=(40, 40, 42, 255))

    # Dry bag (olive-grey waterproof fabric)
    u0, v0, u1, v1 = UV_CARGO_DRYBAG
    c.fill_grad_uv(u0, v0, u1, v1, (92, 104, 78, 255), (62, 72, 52, 255))
    c.fill_rect_uv(u0 + 0.04, v0, u0 + 0.07, v1, (36, 38, 34, 255))
    c.fill_rect_uv(u1 - 0.07, v0, u1 - 0.04, v1, (36, 38, 34, 255))
    c.stroke_rect_uv(u0, v0, u1, v1, 3, (42, 48, 34, 255))

    # Slatted utility supply crate
    u0, v0, u1, v1 = UV_CARGO_CRATE
    c.fill_grad_uv(u0, v0, u1, v1, (166, 128, 82, 255), (122, 88, 52, 255))
    for i in range(1, 5):
        sv = v0 + i * ((v1 - v0) / 5.0)
        c.fill_rect_uv(u0 + 0.02, sv - 0.005, u1 - 0.02, sv + 0.005, (78, 56, 32, 255))
    c.stroke_rect_uv(u0, v0, u1, v1, 8, (96, 68, 38, 255))
    c.stroke_rect_uv(u0 + 0.016, v0 + 0.016, u1 - 0.016, v1 - 0.016, 2, (66, 46, 24, 255))

    # Red 5-gallon steel jerry can
    u0, v0, u1, v1 = UV_CARGO_JERRY
    c.fill_grad_uv(u0, v0, u1, v1, (182, 42, 34, 255), (124, 24, 20, 255))
    # Stamped X rib detail
    cx, cy = (u0 + u1) * 0.5, (v0 + v1) * 0.5
    c.stroke_rect_uv(u0 + 0.04, v0 + 0.08, u1 - 0.04, v1 - 0.06, 4, (92, 18, 16, 255))
    c.fill_rect_uv(cx - 0.012, v0 + 0.14, cx + 0.012, v1 - 0.12, (150, 32, 26, 255))
    c.fill_rect_uv(u0 + 0.08, cy - 0.012, u1 - 0.08, cy + 0.012, (150, 32, 26, 255))
    c.stroke_rect_uv(u0, v0, u1, v1, 3, (74, 16, 14, 255))

    # Tan canvas gear pouch
    u0, v0, u1, v1 = UV_CARGO_POUCH
    c.fill_grad_uv(u0, v0, u1, v1, (172, 152, 114, 255), (128, 112, 82, 255))
    c.fill_rect_uv(u0 + 0.03, v0 + 0.14, u1 - 0.03, v0 + 0.175, (76, 64, 44, 255))
    c.stroke_rect_uv(u0, v0, u1, v1, 3, (92, 80, 56, 255))

    # Black tie-down webbing straps
    u0, v0, u1, v1 = UV_CARGO_STRAP
    c.fill_grad_uv(u0, v0, u1, v1, (48, 48, 52, 255), (26, 26, 30, 255))
    for i in range(8):
        sv = v0 + 0.03 + i * 0.052
        c.fill_rect_uv(u0 + 0.01, sv, u1 - 0.01, sv + 0.010, (62, 62, 66, 255))

    # Rolled dark teal/forest tarp
    u0, v0, u1, v1 = UV_CARGO_TARP
    c.fill_grad_uv(u0, v0, u1, v1, (68, 98, 86, 255), (42, 64, 56, 255))
    for i in range(10):
        rv = v0 + 0.02 + i * 0.042
        c.fill_rect_uv(u0 + 0.01, rv, u1 - 0.01, rv + 0.008, (50, 74, 66, 255))
    c.fill_rect_uv(u0 + 0.05, v0, u0 + 0.08, v1, (32, 32, 34, 255))
    c.fill_rect_uv(u1 - 0.08, v0, u1 - 0.05, v1, (32, 32, 34, 255))
    c.stroke_rect_uv(u0, v0, u1, v1, 3, (30, 44, 38, 255))

    c.save(out_path)


# ---------------------------------------------------------------------------
# Pure-Python 3D Software Rasterizer for Previews, Poster & Icon
# ---------------------------------------------------------------------------

def load_png_rgba(path):
    data = open(path, "rb").read()
    pos = 8
    idat = bytearray()
    w = h = 0
    while pos < len(data):
        ln = struct.unpack_from(">I", data, pos)[0]
        tag = data[pos + 4:pos + 8]
        chunk_d = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if tag == b"IHDR":
            w, h = struct.unpack_from(">II", chunk_d, 0)
        elif tag == b"IDAT":
            idat.extend(chunk_d)
    raw = zlib.decompress(bytes(idat))
    out = bytearray(w * h * 4)
    stride = w * 4
    for y in range(h):
        src = y * (stride + 1) + 1
        out[y * stride:(y + 1) * stride] = raw[src:src + stride]
    return w, h, out


def rasterize_panel(canvas, ox, oy, pw, ph, instances, yaw_deg, pitch_deg, scale, center_y_frac, light_dir, bg_top, bg_bot):
    for y in range(ph):
        t = y / max(1, ph - 1)
        c = (
            int(bg_top[0] * (1.0 - t) + bg_bot[0] * t),
            int(bg_top[1] * (1.0 - t) + bg_bot[1] * t),
            int(bg_top[2] * (1.0 - t) + bg_bot[2] * t),
            255,
        )
        for x in range(pw):
            canvas.set_px(ox + x, oy + y, c)

    zbuf = [-1e9] * (pw * ph)
    ya = math.radians(yaw_deg)
    pi = math.radians(pitch_deg)
    cy, sy = math.cos(ya), math.sin(ya)
    cp, sp = math.cos(pi), math.sin(pi)

    def proj(pt):
        x, y, z = pt
        x1 = x * cy - z * sy
        z1 = x * sy + z * cy
        y2 = y * cp - z1 * sp
        z2 = y * sp + z1 * cp
        return pw * 0.5 + x1 * scale, ph * center_y_frac - y2 * scale, z2

    for mesh, m_off, tw, th, tbuf in instances:
        for i0, i1, i2 in mesh.faces:
            p0 = v_add(mesh.verts[i0], m_off)
            p1 = v_add(mesh.verts[i1], m_off)
            p2 = v_add(mesh.verts[i2], m_off)
            s0, s1, s2 = proj(p0), proj(p1), proj(p2)
            area = (s1[0] - s0[0]) * (s2[1] - s0[1]) - (s1[1] - s0[1]) * (s2[0] - s0[0])
            if area >= 0:
                continue
            fn = v_norm(v_cross(v_sub(p1, p0), v_sub(p2, p0)))
            ndotl = math.floor(max(0.0, v_dot(fn, light_dir)) * 4.0) / 4.0
            shade = 0.40 + 0.60 * ndotl
            uv0, uv1, uv2 = mesh.uvs[i0], mesh.uvs[i1], mesh.uvs[i2]
            minx = max(0, int(math.floor(min(s0[0], s1[0], s2[0]))))
            maxx = min(pw - 1, int(math.ceil(max(s0[0], s1[0], s2[0]))))
            miny = max(0, int(math.floor(min(s0[1], s1[1], s2[1]))))
            maxy = min(ph - 1, int(math.ceil(max(s0[1], s1[1], s2[1]))))
            inv_a = 1.0 / area
            for py in range(miny, maxy + 1):
                fy = py + 0.5
                for px in range(minx, maxx + 1):
                    fx = px + 0.5
                    w0 = ((s1[0] - fx) * (s2[1] - fy) - (s1[1] - fy) * (s2[0] - fx)) * inv_a
                    w1 = ((s2[0] - fx) * (s0[1] - fy) - (s2[1] - fy) * (s0[0] - fx)) * inv_a
                    w2 = 1.0 - w0 - w1
                    if w0 >= -1e-4 and w1 >= -1e-4 and w2 >= -1e-4:
                        zz = w0 * s0[2] + w1 * s1[2] + w2 * s2[2]
                        zi = py * pw + px
                        if zz > zbuf[zi]:
                            zbuf[zi] = zz
                            u = w0 * uv0[0] + w1 * uv1[0] + w2 * uv2[0]
                            v = w0 * uv0[1] + w1 * uv1[1] + w2 * uv2[1]
                            tx = max(0, min(tw - 1, int(u * tw)))
                            ty = max(0, min(th - 1, int(v * th)))
                            ti = (ty * tw + tx) * 4
                            canvas.set_px(ox + px, oy + py, (
                                int(tbuf[ti] * shade),
                                int(tbuf[ti + 1] * shade),
                                int(tbuf[ti + 2] * shade),
                                255,
                            ))


WHEEL_OFFSETS = [
    (0.245, -0.255, 0.365),
    (-0.245, -0.255, 0.365),
    (0.250, -0.255, -0.355),
    (-0.250, -0.255, -0.355),
]


def render_poster_and_icon(body, wheel, cargo2, body_tex_path, wheel_tex_path, cargo_tex_path, poster_path, icon_path):
    bw, bh, btex = load_png_rgba(body_tex_path)
    ww, wh, wtex = load_png_rgba(wheel_tex_path)
    cw, ch, ctex = load_png_rgba(cargo_tex_path)
    instances = [(body, (0.0, 0.0, 0.0), bw, bh, btex)]
    for wo in WHEEL_OFFSETS:
        instances.append((wheel, wo, ww, wh, wtex))
    instances.append((cargo2, (0.0, 0.0, 0.0), cw, ch, ctex))

    light_dir = v_norm((0.50, 0.80, 0.42))
    poster = Canvas(512, 256, bg=(34, 42, 34, 255))
    rasterize_panel(
        poster, 0, 0, 512, 256, instances,
        yaw_deg=38, pitch_deg=18, scale=188.0, center_y_frac=0.54,
        light_dir=light_dir, bg_top=(34, 46, 38), bg_bot=(66, 72, 54),
    )
    poster.save(poster_path)

    icon = Canvas(64, 64, bg=(34, 42, 34, 255))
    rasterize_panel(
        icon, 0, 0, 64, 64, instances,
        yaw_deg=38, pitch_deg=20, scale=44.0, center_y_frac=0.55,
        light_dir=light_dir, bg_top=(36, 48, 38), bg_bot=(68, 74, 56),
    )
    icon.save(icon_path)


def render_preview(body, wheel, body_tex_path, wheel_tex_path, out_path):
    bw, bh, btex = load_png_rgba(body_tex_path)
    ww, wh, wtex = load_png_rgba(wheel_tex_path)
    instances = [(body, (0.0, 0.0, 0.0), bw, bh, btex)]
    for wo in WHEEL_OFFSETS:
        instances.append((wheel, wo, ww, wh, wtex))

    pw, ph = 420, 360
    sheet = Canvas(pw * 2, ph * 2, bg=(38, 44, 52, 255))
    light_dir = v_norm((0.45, 0.80, 0.40))
    views = [
        (40, 22, 0, 0),
        (220, 22, pw, 0),
        (90, 8, 0, ph),
        (35, 50, pw, ph),
    ]
    for yaw_deg, pitch_deg, ox, oy in views:
        rasterize_panel(
            sheet, ox, oy, pw, ph, instances,
            yaw_deg=yaw_deg, pitch_deg=pitch_deg, scale=265.0, center_y_frac=0.55,
            light_dir=light_dir, bg_top=(46, 58, 52), bg_bot=(82, 92, 74),
        )
    sheet.save(out_path)


def render_cargo_preview(body, wheel, cargo_meshes, body_tex_path, wheel_tex_path, cargo_tex_path, out_path):
    bw, bh, btex = load_png_rgba(body_tex_path)
    ww, wh, wtex = load_png_rgba(wheel_tex_path)
    cw, ch, ctex = load_png_rgba(cargo_tex_path)
    pw, ph = 420, 360
    sheet = Canvas(pw * 2, ph * 2, bg=(38, 44, 52, 255))
    light_dir = v_norm((0.35, 0.82, -0.42))
    panels = [
        (None, 0, 0),
        (cargo_meshes[0], pw, 0),
        (cargo_meshes[1], 0, ph),
        (cargo_meshes[2], pw, ph),
    ]
    for cmesh, ox, oy in panels:
        instances = [(body, (0.0, 0.0, 0.0), bw, bh, btex)]
        for wo in WHEEL_OFFSETS:
            instances.append((wheel, wo, ww, wh, wtex))
        if cmesh is not None:
            instances.append((cmesh, (0.0, 0.0, 0.0), cw, ch, ctex))
        rasterize_panel(
            sheet, ox, oy, pw, ph, instances,
            yaw_deg=218, pitch_deg=24, scale=275.0, center_y_frac=0.58,
            light_dir=light_dir, bg_top=(46, 58, 52), bg_bot=(82, 92, 74),
        )
    sheet.save(out_path)


def main():
    parser = argparse.ArgumentParser(description="Generate ATVB42 3D meshes, textures, poster, and icon.")
    parser.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parser.add_argument("--preview", default=None)
    parser.add_argument("--cargo-preview", default=None)
    args = parser.parse_args()

    models_x_dir = os.path.join(args.repo, "42", "media", "models_X", "vehicles")
    tex_dir = os.path.join(args.repo, "42", "media", "textures", "vehicles")

    body = build_atv_body()
    body_fbx = os.path.join(models_x_dir, "Vehicles_ATV4x4.fbx")
    body.write_fbx_ascii(body_fbx, dual_uv=True)
    xs = [v[0] for v in body.verts]
    ys = [v[1] for v in body.verts]
    zs = [v[2] for v in body.verts]
    print(f"Wrote {body_fbx}: {len(body.verts)} verts, {len(body.faces)} tris | X=[{min(xs):.3f},{max(xs):.3f}] Y=[{min(ys):.3f},{max(ys):.3f}] Z=[{min(zs):.3f},{max(zs):.3f}]")

    models_dir = os.path.join(args.repo, "42", "media", "models")
    wheel = build_atv_wheel()
    wheel_txt = os.path.join(models_dir, "Vehicles_ATV4x4_Wheel.txt")
    wheel.write_pz_txt(wheel_txt)
    wxs = [v[0] for v in wheel.verts]
    wys = [v[1] for v in wheel.verts]
    wzs = [v[2] for v in wheel.verts]
    print(f"Wrote {wheel_txt}: {len(wheel.verts)} verts, {len(wheel.faces)} tris | X=[{min(wxs):.3f},{max(wxs):.3f}] Y=[{min(wys):.3f},{max(wys):.3f}] Z=[{min(wzs):.3f},{max(wzs):.3f}]")

    cargo_meshes = []
    for stage in (1, 2, 3):
        cm = build_atv_cargo(stage)
        cpath = os.path.join(models_x_dir, f"Vehicles_ATV4x4_Cargo{stage}.fbx")
        cm.write_fbx_ascii(cpath, dual_uv=False)
        cargo_meshes.append(cm)
        cxs = [v[0] for v in cm.verts]
        cys = [v[1] for v in cm.verts]
        czs = [v[2] for v in cm.verts]
        print(f"Wrote {cpath}: {len(cm.verts)} verts, {len(cm.faces)} tris | X=[{min(cxs):.3f},{max(cxs):.3f}] Y=[{min(cys):.3f},{max(cys):.3f}] Z=[{min(czs):.3f},{max(czs):.3f}]")

    for name, cfg in SKINS.items():
        p = os.path.join(tex_dir, f"vehicle_atv4x4_shell_{name}.png")
        generate_shell_texture(cfg, p)
        print(f"Wrote {p}")

    mask_path = os.path.join(tex_dir, "vehicle_atv4x4_mask.png")
    generate_mask_texture(mask_path)
    lights_path = os.path.join(tex_dir, "vehicle_atv4x4_lights.png")
    generate_lights_texture(lights_path)
    wheel_tex = os.path.join(tex_dir, "vehicle_atv4x4_wheel.png")
    generate_wheel_texture(wheel_tex)
    cargo_tex = os.path.join(tex_dir, "vehicle_atv4x4_cargo.png")
    generate_cargo_texture(cargo_tex)

    olive_tex = os.path.join(tex_dir, "vehicle_atv4x4_shell_olive.png")
    poster_path = os.path.join(args.repo, "42", "atv4x4_poster.png")
    icon_path = os.path.join(args.repo, "42", "atv4x4_icon.png")
    render_poster_and_icon(body, wheel, cargo_meshes[1], olive_tex, wheel_tex, cargo_tex, poster_path, icon_path)
    print(f"Wrote {poster_path} and {icon_path}")

    overlay_dir = os.path.join(args.repo, "42", "media", "ui", "vehicles", "mechanic overlay")
    generate_mechanics_overlays(overlay_dir)
    print(f"Wrote mechanics overlays to {overlay_dir}")

    if args.preview:
        render_preview(body, wheel, olive_tex, wheel_tex, args.preview)
        print(f"Rendered preview to {args.preview}")

    if args.cargo_preview:
        render_cargo_preview(body, wheel, cargo_meshes, olive_tex, wheel_tex, cargo_tex, args.cargo_preview)
        print(f"Rendered cargo preview to {args.cargo_preview}")


if __name__ == "__main__":
    main()
