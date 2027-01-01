"""組み上がった車の全部品について、遊び・クリップの差し口・組む順番を調べる。 python audit.py"""
import numpy as np, sys
from manifold3d import Manifold, OpType
import design as D

A = D.assembly(robot=False)
U = lambda ks: Manifold.batch_boolean([A[k] for k in ks], OpType.Add)
GROUPS = {  # クリップやツメで 1 つになって動く組
    "駆動の軸": ("pinion", "drive_gear", "drive_shaft", "clip_d1", "clip_d2"), "後ろの軸": ("driven_gear", "spacer", "rear_axle", "wheel_rr", "wheel_rl", "clip_r1", "clip_r2"),
    "前の軸": ("front_axle", "clip_f1", "clip_f2"), "前輪 右": ("wheel_fr",), "前輪 左": ("wheel_fl",), "梁とうで": ("beam", "steer_arm", "clip_k"), "回る台と座席": ("table", "socket"),
    "背中の枠": ("bail",), "棒": ("rod",), "後ろのピン": ("pin_r", "clip_pr"), "前のピン": ("pin_f", "clip_pf")}
AX = {"clip_d1": "x", "clip_d2": "x", "clip_r1": "x", "clip_r2": "x", "clip_f1": "x", "clip_f2": "x", "clip_k": "z", "clip_pf": "z", "clip_pr": "x"}
SHAFT = dict(clip_d1="drive_shaft", clip_d2="drive_shaft", clip_r1="rear_axle", clip_r2="rear_axle", clip_f1="front_axle", clip_f2="front_axle", clip_k="beam", clip_pf="pin_f", clip_pr="pin_r")

def play():
    bad = 0; print("1 遊び [mm]: 組ごとに、ぶつかるまで動かす（5 以上は '-'）")
    for n, ks in GROUPS.items():
        m, o = U(ks), U([k for k in A if k not in ks]); r = []
        for ax in range(3):
            for s in (-1, 1):
                v = np.zeros(3); d = 0
                while d < 5:
                    d += .1; v[ax] = s * d
                    if (m.translate(tuple(v)) ^ o).volume() > .3: break
                r.append(d)
        flag = any(a + b > 1.5 for a, b in zip(r[::2], r[1::2])); bad += flag
        print(f"   {n:8s}", "  ".join(f"{'左右前後上下'[i*2:i*2+2]} {r[2*i]:.1f}+{r[2*i+1]:.1f}" for i in range(3)), "★" if flag else "")
    return bad

def clips():
    bad = 0; print("2 クリップを横から差せる向き（30° きざみ、12 mm 手前から）")
    for k, ax in AX.items():
        b = A[k].bounding_box(); c = [(b[i] + b[i + 3]) / 2 for i in range(3)]
        c = np.array([*c]); sh = A[SHAFT[k]].bounding_box()
        o = U([x for x in A if x not in (k, SHAFT[k])]); ok = []
        for t in range(0, 360, 30):
            base = D.clip().translate((0, 0, -D.CLIP_T / 2)).rotate((0, 0, t)); d = np.array([np.cos(np.radians(t)), np.sin(np.radians(t)), 0])
            if ax == "x": base = base.rotate((0, 90, 0)); d = np.array([0, d[1], -d[0]])
            # 中心は軸の中心に合わせる
            cc = {"clip_d1": (c[0], 0, 0), "clip_d2": (c[0], 0, 0), "clip_r1": (c[0], D.REAR_Y, D.REAR_Z), "clip_r2": (c[0], D.REAR_Y, D.REAR_Z), "clip_f1": (c[0], D.FRONT_Y, D.FRONT_Z), "clip_f2": (c[0], D.FRONT_Y, D.FRONT_Z),
                  "clip_k": (0, D.FRONT_Y, c[2])}.get(k, tuple(D.rod_points()[1][:2]) + (c[2],) if k == "clip_pf" else (c[0], *D.rod_points()[0][1:]))
            if all((base.translate(tuple(np.array(cc) - d * s)) ^ o).volume() < .3 for s in np.arange(0, 12.5, 1)): ok.append(t)
        bad += not ok; print(f"   {k}: {len(ok)}/12 方向 {'' if ok else '★'}")
    return bad

def order():
    """後輪まで組んだあと、プレート 3 と前輪を付ける順番。部品を逆に抜いて、先に付いた物とぶつからないか。"""
    bad = 0; print("3 組む順番: 付ける向きに動かしたときの重なり [mm3]")
    done = [k for k in ("side_r", "side_l", "deck", "nose") + GROUPS["駆動の軸"] + GROUPS["後ろの軸"]]
    A["bail0"] = D.bail(0) + A["pin_r"].translate((0, 0, -D.PITCH_Z)).rotate((-D.NEUTRAL, 0, 0)).translate((0, 0, D.PITCH_Z))   # 立てた向き。左右が 1.3 mm ずつ開けば突起を越える
    for n, ks, v, snap in (("梁を下から", ("beam",), (0, 0, -1), 0), ("うでを上から", ("steer_arm",), (0, 0, 1), 0), ("首のクリップ", ("clip_k",), None, 0), ("前の軸を横から", ("front_axle",), (1, 0, 0), 0), ("前輪 右", ("wheel_fr",), (1, 0, 0), 0), ("前輪 左", ("wheel_fl",), (-1, 0, 0), 0), ("前のクリップ", ("clip_f1", "clip_f2"), None, 0),
                          ("回る台を上から", ("table",), (0, 0, 1), 0), ("座席を上から", ("socket",), (0, 0, 1), 0), ("頭をはさむ輪を上から(ツメ)", ("yoke",), (0, 0, 1), 30), ("枠を立てて上から(突起を乗り越える)", ("bail0",), (0, 0, 1), 100), ("枠と後ろのピン", ("bail", "pin_r"), None, 0),
                          ("棒を左から", ("rod",), (-1, 0, 0), 0), ("後ろのピンのクリップ", ("clip_pr",), None, 0), ("前のピンを下から", ("pin_f",), (0, 0, -1), 0), ("前のピンのクリップ", ("clip_pf",), None, 0)):
        if v:
            m, o = U(ks), U(done); far = 16 if n == "前のピンを下から" else 90
            vol = [(round((m.translate(tuple(np.array(v) * s)) ^ o).volume(), 1), s) for s in np.arange(0, far, 1.0)]
            w = max(vol); flag = w[0] > max(snap, .5); bad += flag; print(f"   {n}: {w[0]} (途中 {w[1]:.0f} mm) {'★' if flag else ''}")
        if ks != ("bail0",): done += ks
    return bad

if __name__ == "__main__":
    bad = play() + clips(); bad += order(); print("不合格:", bad or "なし"); sys.exit(bool(bad))
