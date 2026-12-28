#!/usr/bin/env python3
"""
Procedural DirectX .x straddle animation generator for 4x4 Utility ATV (Build 42).

Reads vanilla Bob_IdleDriving.x and Bob_SatChair.x skeletons and writes:
  - 42/media/anims_X/Bob/Bob_ATV4x4_Driver.x
  - 42/media/anims_X/Bob/Bob_ATV4x4_Passenger.x

Uses Python 3 standard library only.
"""

import argparse
import math
import os
import re


# ---------------------------------------------------------------------------
# Vector, Matrix (row-vector DirectX .x convention), and Quaternion Math
# ---------------------------------------------------------------------------

def v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_len(a):
    return math.sqrt(v_dot(a, a))


def v_norm(a):
    l = v_len(a)
    if l < 1e-12:
        return (0.0, 0.0, 0.0)
    return (a[0] / l, a[1] / l, a[2] / l)


def mat3_mul(A, B):
    return [
        [sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)]
        for i in range(3)
    ]


def mat3_T(A):
    return [[A[j][i] for j in range(3)] for i in range(3)]


def vec_mul_mat3(v, M):
    return (
        v[0] * M[0][0] + v[1] * M[1][0] + v[2] * M[2][0],
        v[0] * M[0][1] + v[1] * M[1][1] + v[2] * M[2][1],
        v[0] * M[0][2] + v[1] * M[1][2] + v[2] * M[2][2],
    )


def mat4_mul(A, B):
    return [
        [sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)]
        for i in range(4)
    ]


def mat4_rot3(M):
    return [row[:3] for row in M[:3]]


def q_norm(q):
    l = math.sqrt(sum(c * c for c in q))
    if l < 1e-12:
        return (1.0, 0.0, 0.0, 0.0)
    return tuple(c / l for c in q)


def q_to_mat_dx(q):
    """DirectX .x AnimationKey R (w, x, y, z) -> 3x3 row-vector rotation matrix."""
    w, x, y, z = q_norm(q)
    x, y, z = -x, -y, -z
    return [
        [1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y + w * z),       2.0 * (x * z - w * y)],
        [2.0 * (x * y - w * z),       1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z + w * x)],
        [2.0 * (x * z + w * y),       2.0 * (y * z - w * x),       1.0 - 2.0 * (x * x + y * y)],
    ]


def mat3_to_quat_dx(R, ref_q=None):
    """3x3 row-vector rotation matrix -> DirectX .x AnimationKey R (w, x, y, z)."""
    m = R
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0.0:
        s = math.sqrt(tr + 1.0) * 2.0
        w = 0.25 * s
        x = (m[2][1] - m[1][2]) / s
        y = (m[0][2] - m[2][0]) / s
        z = (m[1][0] - m[0][1]) / s
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2.0
        w = (m[2][1] - m[1][2]) / s
        x = 0.25 * s
        y = (m[0][1] + m[1][0]) / s
        z = (m[0][2] + m[2][0]) / s
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2.0
        w = (m[0][2] - m[2][0]) / s
        x = (m[0][1] + m[1][0]) / s
        y = 0.25 * s
        z = (m[1][2] + m[2][1]) / s
    else:
        s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2.0
        w = (m[1][0] - m[0][1]) / s
        x = (m[0][2] + m[2][0]) / s
        y = (m[1][2] + m[2][1]) / s
        z = 0.25 * s

    q = q_norm((w, x, y, z))
    if ref_q is not None:
        dot = sum(a * b for a, b in zip(q, ref_q))
        if dot < 0.0:
            q = tuple(-c for c in q)

    check = q_to_mat_dx(q)
    err = max(abs(check[i][j] - R[i][j]) for i in range(3) for j in range(3))
    if err > 1e-4:
        raise AssertionError(f"mat3_to_quat_dx round-trip error {err:.6f}")
    return q


def rot_from_to(u, v):
    """Row-vector 3x3 rotation matrix mapping unit vector u -> unit vector v (u * R = v)."""
    u = v_norm(u)
    v = v_norm(v)
    dot = max(-1.0, min(1.0, v_dot(u, v)))
    if dot > 0.999999:
        return [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    if dot < -0.999999:
        ref = (1.0, 0.0, 0.0) if abs(u[0]) < 0.8 else (0.0, 1.0, 0.0)
        k = v_norm(v_cross(u, ref))
        theta = math.pi
    else:
        k = v_norm(v_cross(u, v))
        theta = math.acos(dot)
    c = math.cos(theta)
    s = math.sin(theta)
    kx, ky, kz = k
    # Column-vector Rodrigues matrix K, then transpose for row-vector u * R = v
    K = [
        [0.0, -kz, ky],
        [kz, 0.0, -kx],
        [-ky, kx, 0.0],
    ]
    K2 = mat3_mul(K, K)
    R_col = [
        [(1.0 if i == j else 0.0) + s * K[i][j] + (1.0 - c) * K2[i][j] for j in range(3)]
        for i in range(3)
    ]
    R = mat3_T(R_col)
    res = vec_mul_mat3(u, R)
    err = v_len(v_sub(res, v))
    assert err < 1e-5, f"rot_from_to error {err:.6f}"
    return R


def rot_y(deg):
    """Row-vector 3x3 rotation matrix around +Y by deg degrees."""
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return [
        [c, 0.0, -s],
        [0.0, 1.0, 0.0],
        [s, 0.0, c],
    ]


# ---------------------------------------------------------------------------
# DirectX .x Parsing & Rewriting Helpers
# ---------------------------------------------------------------------------

def parse_frames(txt):
    """Parse Frame hierarchy, local FrameTransformMatrix, and parent names."""
    m_as = re.search(r"\nAnimationSet\s+\w+\s*\{", txt)
    body = txt[:m_as.start()] if m_as else txt
    pos = body.find("Frame Dummy01")
    if pos < 0:
        raise ValueError("Could not find Frame Dummy01")

    frames = {}  # name -> {"parent": str|None, "mat": 4x4, "mat_span": (s, e)}
    stack = []
    brace_depth = 0
    frame_depths = {}
    i = pos
    n = len(body)
    while i < n:
        if body.startswith("Frame ", i):
            m = re.match(r"Frame\s+(\w+)\s*\{", body[i:])
            if m:
                fname = m.group(1)
                brace_depth += 1
                frame_depths[brace_depth] = fname
                parent = stack[-1] if stack else None
                stack.append(fname)
                frames[fname] = {"parent": parent, "mat": None, "mat_span": None}
                i += m.end()
                continue
        if body.startswith("FrameTransformMatrix", i):
            m = re.match(r"FrameTransformMatrix\s*\{\s*([^}]+)\}", body[i:])
            if m and stack:
                nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", m.group(1))]
                M = [nums[0:4], nums[4:8], nums[8:12], nums[12:16]]
                fname = stack[-1]
                if frames[fname]["mat"] is None:
                    frames[fname]["mat"] = M
                    frames[fname]["mat_span"] = (i + m.start(1), i + m.end(1))
                i += m.end()
                continue
        c = body[i]
        if c == "{":
            brace_depth += 1
        elif c == "}":
            if brace_depth in frame_depths:
                del frame_depths[brace_depth]
                stack.pop()
            brace_depth -= 1
            if brace_depth <= 0:
                break
        i += 1
    return frames


def compute_world(frames):
    ident = [
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
    world = {}

    def solve(name):
        if name in world:
            return world[name]
        f = frames[name]
        M = f["mat"] if f["mat"] is not None else ident
        if f["parent"] is None:
            W = M
        else:
            W = mat4_mul(M, solve(f["parent"]))
        world[name] = W
        return W

    for name in frames:
        solve(name)
    return world


def bone_pos(world, name):
    W = world[name]
    return (W[3][0], W[3][1], W[3][2])


def parse_anim_r_keys(txt, bone):
    """Return (span_start, span_end, [(time_str, [w,x,y,z]), ...]) for bone's AnimationKey R."""
    pat = re.compile(
        rf"Animation\s*\{{\s*\{{\s*{re.escape(bone)}\s*\}}.*?AnimationKey\s+R\s*\{{\s*0;\s*(\d+);\s*(.*?)\s*\}}",
        re.S,
    )
    m = pat.search(txt)
    if not m:
        raise ValueError(f"Missing AnimationKey R for bone {bone}")
    count = int(m.group(1))
    raw = m.group(2)
    entries = []
    for em in re.finditer(r"(\d+)\s*;\s*4\s*;\s*([-+0-9.eE,\s]+?)\s*;;", raw):
        tstr = em.group(1)
        vals = [float(x) for x in em.group(2).split(",") if x.strip()]
        entries.append((tstr, vals))
    if len(entries) != count:
        raise ValueError(f"Bone {bone}: expected {count} R keys, parsed {len(entries)}")
    return m.start(2), m.end(2), entries


def format_r_keys(entries):
    parts = []
    for idx, (tstr, q) in enumerate(entries):
        suffix = ";;;" if idx == len(entries) - 1 else ";;,"
        vals = ",".join(f"{v:.6f}" for v in q)
        parts.append(f"{tstr};4;{vals}{suffix}")
    return "\n   ".join(parts)


def format_mat4(M):
    flat = [M[r][c] for r in range(4) for c in range(4)]
    return ",".join(f"{v:.6f}" for v in flat) + ";;"


def apply_world_delta(txt_ref, frames, bone, R_delta):
    """Apply world-space delta rotation R_delta (W_new = W_old * R_delta) to bone across all keyframes."""
    world = compute_world(frames)
    parent = frames[bone]["parent"]
    W_p_rot = mat4_rot3(world[parent])
    M_delta_local = mat3_mul(mat3_mul(W_p_rot, R_delta), mat3_T(W_p_rot))

    # Update all AnimationKey R keyframes
    txt = txt_ref[0]
    rs, re_end, entries = parse_anim_r_keys(txt, bone)
    new_entries = []
    q0_new = None
    prev_q = None
    for idx, (tstr, q_old) in enumerate(entries):
        R_old = q_to_mat_dx(q_old)
        R_new = mat3_mul(R_old, M_delta_local)
        q_new = mat3_to_quat_dx(R_new, ref_q=prev_q if prev_q is not None else q_old)
        if idx == 0:
            q0_new = q_new
        prev_q = q_new
        new_entries.append((tstr, q_new))

    new_r_str = format_r_keys(new_entries)
    txt = txt[:rs] + new_r_str + txt[re_end:]

    # Re-parse mat_span shift carefully by updating FrameTransformMatrix in-place via fresh span search
    R0 = q_to_mat_dx(q0_new)
    M = frames[bone]["mat"]
    M_new = [
        [R0[0][0], R0[0][1], R0[0][2], 0.0],
        [R0[1][0], R0[1][1], R0[1][2], 0.0],
        [R0[2][0], R0[2][1], R0[2][2], 0.0],
        [M[3][0],  M[3][1],  M[3][2],  1.0],
    ]
    frames[bone]["mat"] = M_new
    txt_ref[0] = txt


def finalize_frame_matrices(txt, frames, modified_bones):
    """Replace FrameTransformMatrix text for every modified bone."""
    replacements = []
    fresh = parse_frames(txt)
    for b in modified_bones:
        s, e = fresh[b]["mat_span"]
        replacements.append((s, e, format_mat4(frames[b]["mat"])))
    replacements.sort(key=lambda x: x[0], reverse=True)
    for s, e, rep in replacements:
        txt = txt[:s] + rep + txt[e:]
    return txt


def to_atv_mesh(p_x, pelvis_atv):
    """Map .x bone-space (+X left, +Y up, -Z forward) to ATV mesh coords (+X left, +Y up, +Z front)."""
    scale = 1.35
    return (
        pelvis_atv[0] + p_x[0] * scale,
        pelvis_atv[1] + p_x[1] * scale,
        pelvis_atv[2] - p_x[2] * scale,
    )


def verify_anim_file(path, expected_anim_name, modified_bones):
    txt = open(path, "r", encoding="utf-8").read()
    assert txt.startswith("xof 0303txt 0032"), f"Invalid .x header in {path}"
    assert f"AnimationSet {expected_anim_name}" in txt, f"Missing AnimationSet {expected_anim_name} in {path}"
    frames = parse_frames(txt)
    for b in modified_bones:
        _, _, entries = parse_anim_r_keys(txt, b)
        R_key0 = q_to_mat_dx(entries[0][1])
        R_mat = mat4_rot3(frames[b]["mat"])
        err = max(abs(R_key0[i][j] - R_mat[i][j]) for i in range(3) for j in range(3))
        assert err < 1e-4, f"{expected_anim_name}/{b}: FrameTransformMatrix vs key 0 err={err:.6f}"
    return compute_world(frames)


def aim_bone(txt_ref, frames, bone, child_bone, target_dir):
    world = compute_world(frames)
    cur_dir = v_norm(v_sub(bone_pos(world, child_bone), bone_pos(world, bone)))
    R_delta = rot_from_to(cur_dir, target_dir)
    apply_world_delta(txt_ref, frames, bone, R_delta)


def spread_arm_y(txt_ref, frames, upper_arm, hand_bone, sign_x, deg_abs):
    """Rotate upper arm around world +Y so hand moves outward along sign_x * +X."""
    world0 = compute_world(frames)
    p_sh = bone_pos(world0, upper_arm)
    p_hand = bone_pos(world0, hand_bone)
    rel = v_sub(p_hand, p_sh)
    cand_pos = vec_mul_mat3(rel, rot_y(deg_abs))
    cand_neg = vec_mul_mat3(rel, rot_y(-deg_abs))
    deg = deg_abs if (sign_x * cand_pos[0] > sign_x * cand_neg[0]) else -deg_abs
    apply_world_delta(txt_ref, frames, upper_arm, rot_y(deg))


def build_driver(src_path, out_path):
    txt = open(src_path, "r", encoding="utf-8").read()
    txt = txt.replace("AnimationSet Bob_IdleDriving", "AnimationSet Bob_ATV4x4_Driver", 1)
    frames = parse_frames(txt)
    txt_ref = [txt]
    modified = [
        "Bip01_L_Thigh", "Bip01_L_Calf", "Bip01_L_Foot",
        "Bip01_R_Thigh", "Bip01_R_Calf", "Bip01_R_Foot",
        "Bip01_L_UpperArm", "Bip01_R_UpperArm",
    ]

    for side, sign in (("L", 1.0), ("R", -1.0)):
        thigh = f"Bip01_{side}_Thigh"
        calf = f"Bip01_{side}_Calf"
        foot = f"Bip01_{side}_Foot"
        toe = f"Bip01_{side}_Toe0"
        aim_bone(txt_ref, frames, thigh, calf, (sign * 0.115, 0.005, -0.206))
        aim_bone(txt_ref, frames, calf, foot, (-sign * 0.018, -0.178, 0.102))
        if toe in frames:
            aim_bone(txt_ref, frames, foot, toe, (sign * 0.015, -0.015, -0.100))
        else:
            modified.remove(foot)

    spread_arm_y(txt_ref, frames, "Bip01_L_UpperArm", "Bip01_L_Hand", 1.0, 12.0)
    spread_arm_y(txt_ref, frames, "Bip01_R_UpperArm", "Bip01_R_Hand", -1.0, 12.0)

    final_txt = finalize_frame_matrices(txt_ref[0], frames, modified)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(final_txt)

    world = verify_anim_file(out_path, "Bob_ATV4x4_Driver", modified)
    pelvis_atv = (0.0, 0.115, -0.205)
    print(f"\n=== Bob_ATV4x4_Driver ({out_path}) ===")
    for b in ["Bip01_Pelvis", "Bip01_L_Thigh", "Bip01_L_Calf", "Bip01_L_Foot", "Bip01_R_Thigh", "Bip01_R_Calf", "Bip01_R_Foot", "Bip01_L_Hand", "Bip01_R_Hand"]:
        px = bone_pos(world, b)
        pm = to_atv_mesh(px, pelvis_atv)
        print(f"  {b:14s}: .x=({px[0]:+.3f},{px[1]:+.3f},{px[2]:+.3f})  mesh=({pm[0]:+.3f},{pm[1]:+.3f},{pm[2]:+.3f})")

    # Assert driver knees, feet, and hands hit target ATV geometry zones
    for side in ("L", "R"):
        knee_m = to_atv_mesh(bone_pos(world, f"Bip01_{side}_Calf"), pelvis_atv)
        foot_m = to_atv_mesh(bone_pos(world, f"Bip01_{side}_Foot"), pelvis_atv)
        hand_m = to_atv_mesh(bone_pos(world, f"Bip01_{side}_Hand"), pelvis_atv)
        assert 0.19 <= abs(knee_m[0]) <= 0.27 and knee_m[2] <= 0.14, f"Driver {side} knee out of range: {knee_m}"
        assert 0.16 <= abs(foot_m[0]) <= 0.25 and -0.145 <= foot_m[1] <= -0.095 and -0.15 <= foot_m[2] <= 0.05, f"Driver {side} foot out of range: {foot_m}"
        assert 0.19 <= abs(hand_m[0]) <= 0.25 and 0.33 <= hand_m[1] <= 0.38 and 0.02 <= hand_m[2] <= 0.10, f"Driver {side} hand out of range: {hand_m}"
    print("  Driver assertions PASSED.")


def build_passenger(src_path, out_path):
    txt = open(src_path, "r", encoding="utf-8").read()
    txt = txt.replace("AnimationSet Bob_SatChair", "AnimationSet Bob_ATV4x4_Passenger", 1)
    frames = parse_frames(txt)
    txt_ref = [txt]
    modified = [
        "Bip01_L_Thigh", "Bip01_L_Calf", "Bip01_L_Foot",
        "Bip01_R_Thigh", "Bip01_R_Calf", "Bip01_R_Foot",
    ]

    for side, sign in (("L", 1.0), ("R", -1.0)):
        thigh = f"Bip01_{side}_Thigh"
        calf = f"Bip01_{side}_Calf"
        foot = f"Bip01_{side}_Foot"
        toe = f"Bip01_{side}_Toe0"
        aim_bone(txt_ref, frames, thigh, calf, (sign * 0.110, -0.028, -0.202))
        aim_bone(txt_ref, frames, calf, foot, (-sign * 0.010, -0.195, 0.065))
        if toe in frames:
            aim_bone(txt_ref, frames, foot, toe, (sign * 0.015, -0.015, -0.100))
        else:
            modified.remove(foot)

    final_txt = finalize_frame_matrices(txt_ref[0], frames, modified)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(final_txt)

    world = verify_anim_file(out_path, "Bob_ATV4x4_Passenger", modified)
    print(f"\n=== Bob_ATV4x4_Passenger ({out_path}) ===")
    for b in ["Bip01_Pelvis", "Bip01_L_Thigh", "Bip01_L_Calf", "Bip01_L_Foot", "Bip01_R_Thigh", "Bip01_R_Calf", "Bip01_R_Foot"]:
        px = bone_pos(world, b)
        print(f"  {b:14s}: .x=({px[0]:+.3f},{px[1]:+.3f},{px[2]:+.3f})")

    lk = bone_pos(world, "Bip01_L_Calf")
    rk = bone_pos(world, "Bip01_R_Calf")
    assert abs(lk[0]) >= 0.145 and abs(rk[0]) >= 0.145, f"Passenger knees not wide enough: L={lk}, R={rk}"
    assert abs(lk[0] + rk[0]) < 0.02, f"Passenger knees not symmetric: L={lk}, R={rk}"
    print("  Passenger assertions PASSED.")


def main():
    parser = argparse.ArgumentParser(description="Build ATVB42 straddle animations from vanilla Bob .x files.")
    parser.add_argument(
        "--pz-dir",
        default=os.path.expanduser("~/.local/share/Steam/steamapps/common/ProjectZomboid/projectzomboid"),
    )
    parser.add_argument(
        "--repo",
        default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    )
    args = parser.parse_args()

    bob_src = os.path.join(args.pz_dir, "media", "anims_X", "Bob")
    bob_out = os.path.join(args.repo, "42", "media", "anims_X", "Bob")

    build_driver(
        os.path.join(bob_src, "Bob_IdleDriving.x"),
        os.path.join(bob_out, "Bob_ATV4x4_Driver.x"),
    )
    build_passenger(
        os.path.join(bob_src, "Bob_SatChair.x"),
        os.path.join(bob_out, "Bob_ATV4x4_Passenger.x"),
    )


if __name__ == "__main__":
    main()
