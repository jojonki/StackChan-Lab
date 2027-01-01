"""組み立てた姿で、動かしながら部品どうしがぶつからないかを調べる。"""
import itertools, sys
import numpy as np
import design as D

# 触れて当然の組(歯のかみ合い、差し込み)は、小さな重なりまで許す
def overlaps(a, limit=0.3):
    bb = {k: np.array(m.bounding_box()) for k, m in a.items()}
    out = []
    for i, j in itertools.combinations(a, 2):
        if i.startswith("r_") and j.startswith("r_"): continue
        if (bb[i][:3] < bb[j][3:]).all() and (bb[j][:3] < bb[i][3:]).all():
            v = (a[i] ^ a[j]).volume()
            if v > limit: out.append((i, j, round(v, 1), np.round((a[i] ^ a[j]).bounding_box(), 1).tolist()))
    return out

if __name__ == "__main__":
    bad = 0
    print("1 つながった 1 個の部品か")
    for k, m in D.shapes().items():
        n = len(m.decompose()); b = D.printable(k).bounding_box()
        if n != 1: bad += 1
        print(f"  {k:12s} {b[3]-b[0]:6.1f} x {b[4]-b[1]:6.1f} x {b[5]:5.1f}  {m.volume()/1000*1.24:5.1f} g {'' if n == 1 else f'★ {n} 個に分かれている'}")
    print("2 頭を振って、部品どうしの重なり")
    lo, hi = D.NEUTRAL - D.SWING, D.NEUTRAL + D.SWING
    seen = {}
    for pitch in np.linspace(lo, hi, 11):
        for i, j, v, b in overlaps(D.assembly(pitch, 0.0)): seen.setdefault((i, j), []).append((round(pitch), v, b))
    for base in np.linspace(0, 90, 13):
        for i, j, v, b in overlaps({k: m for k, m in D.assembly(D.NEUTRAL, base).items()}): seen.setdefault((i, j), []).append((f"回転{base:.0f}", v, b))
    for k, v in seen.items(): print("  ★", *k, len(v), "回", max(v, key=lambda t: t[1]))
    bad += len(seen)
    print("3 ハンドル: 頭の角度 → 前輪の角度")
    print("  ", {round(p): round(D.steer(p)[0], 1) for p in np.linspace(lo, hi, 5)}, "回転半径 cm", round((D.FRONT_Y - D.REAR_Y) / np.tan(np.radians(D.steer(hi)[0])) / 10, 1))
    print("4 本体を上から入れられるか")
    from manifold3d import Manifold, OpType
    for pitch in (10, 20, 30):
        a = D.assembly(pitch, 0)
        car = Manifold.batch_boolean([m for k, m in a.items() if not k.startswith("r_")], OpType.Add)
        v = max(sum((m.translate((0, 0, dz)) ^ car).volume() for k, m in a.items() if k.startswith("r_")) for dz in (0, 2, 5, 10, 20, 35, 50))
        print(f"   頭 {pitch}°: 重なり {v:.1f} mm3"); bad += v > 1
    print("5 すきま [mm]")
    near = {}
    for pitch, base in itertools.product((lo, D.NEUTRAL, hi), (0, 45, 90, 180)):
        a = D.assembly(pitch, base)
        for i, j in (("bail", "yoke"), ("bail", "r_neck"), ("bail", "r_base"), ("rod", "yoke"), ("rod", "bail"), ("wheel_fl", "side_l"), ("wheel_fr", "side_r"), ("drive_gear", "table"), ("driven_gear", "deck"), ("wheel_rr", "yoke")):
            near[i, j] = min(near.get((i, j), 9), round(a[i].min_gap(a[j], 5), 2))
    for k, g in near.items(): print("  ", *k, g); bad += g < 0.2
    print("6 横の遊び [mm]（クリップで留めた軸ごと左右にずらす）")
    a = D.assembly(robot=False)
    for name, ks in (("駆動の軸", ("pinion", "drive_gear", "drive_shaft", "clip_d1", "clip_d2")), ("後ろの軸", ("driven_gear", "spacer", "rear_axle", "wheel_rr", "wheel_rl", "clip_r1", "clip_r2")), ("前の軸", ("front_axle", "clip_f1", "clip_f2"))):
        m, o = (Manifold.batch_boolean([v for k, v in a.items() if (k in ks) == t], OpType.Add) for t in (True, False))
        go = [next((d for d in np.arange(0.1, 10, 0.1) if (m.translate((s * d, 0, 0)) ^ o).volume() > 0.3), 10) for s in (-1, 1)]
        print(f"   {name}: 左 {go[0]:.1f}、右 {go[1]:.1f}"); bad += max(go) > 1
    print("不合格:", bad or "なし"); sys.exit(bool(bad))
