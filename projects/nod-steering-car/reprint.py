"""刷り直し（段を足した小歯車と軸受け）のファイルと、後ろの軸の断面図。 python reprint.py"""
import design as D, build as X
from render_steps import save
from shared import bambu as B
A = D.assembly(robot=False)
COL = dict(side_r="#9aa5b1", side_l="#9aa5b1", driven_gear="#f0883e", spacer="#9a7fd1", wheel_rr="#4d8fd6", wheel_rl="#4d8fd6", rear_axle="#e3e8ec", clip_r1="#ffd24a", clip_r2="#ffd24a")
K = 7.6                                                   # 1 mm を何画素で描くか
X_ = lambda x: 510 + x * K
def section(old):
    """後ろの軸の高さで水平に切り、上から見た図。"""
    Y = lambda y: 250 - (y - D.REAR_Y) * K; out = ""
    for k, c in COL.items():
        m = A[k]
        if old and k in ("driven_gear", "spacer"):
            s = 1 if k == "driven_gear" else -1
            cut = (D.cyl_x(20, D.SHOULDER - .05, D.GEAR_X0) - D.cyl_x(6, 0, 60)).translate((0, D.REAR_Y, D.REAR_Z)); m = m - (cut if s > 0 else cut.mirror((1, 0, 0)))
        d = "".join("M" + "L".join(f"{X_(x):.1f},{Y(y):.1f}" for x, y in p) + "Z" for p in (m.slice(D.REAR_Z) ^ D.rect(-70, 70, D.REAR_Y - 29, D.REAR_Y + 15)).to_polygons())
        out += f'<path d="{d}" fill="{c}" fill-rule="evenodd" stroke="#26323d" stroke-width="1.2"/>'
    t = lambda x, y, s, c="#26323d", a="middle": f'<text x="{x:.0f}" y="{y}" fill="{c}" text-anchor="{a}">{s}</text>'
    for s in (1, -1):
        a, b = X_(s * D.S.PLATE_OUT), X_(s * D.GEAR_X0); l, w = min(a, b), abs(a - b)
        col = "#e03131" if old else "#1d7a46"
        for y in (-8.2, 6.2): out += f'<rect x="{l:.1f}" y="{Y(D.REAR_Y + y + 2):.1f}" width="{w:.1f}" height="{2*K:.1f}" fill="{col if old else "none"}" fill-opacity=".35" stroke="{col}" stroke-width="2.5"/>'
        mx = (a + b) / 2; out += f'<path d="M{mx:.0f},{Y(D.REAR_Y - 8.4):.0f}V372" stroke="{col}" stroke-width="2"/>' + t(mx - s * 75, 394, "3.3 mm のすき間" if old else "段で埋めた", col)
        e, f = X_(s * 56), X_(s * 59.85); out += f'<path d="M{(e+f)/2:.0f},{Y(D.REAR_Y)-34:.0f}V150" stroke="#66737f" stroke-width="1.5"/>' + t(X_(s * 55), 120, "約 4 mm 出る", "#66737f") + t(X_(s * 55), 142, "（クリップ用）", "#66737f")
    for x, s in ((26, "側板"), (-26, "側板")): out += t(X_(x), 130, s)
    for x, s, c in ((34.8, "小歯車", "#b85a12"), (-35, "軸受け", "#6a4fa8")): out += t(X_(x), 106, s, c)
    for x in (51, -51): out += t(X_(x * .9), 350, "後輪", "#2b62a0")
    return f'<svg width="1020" height="465" font-size="19" font-weight="600" font-family="Hiragino Sans">{out}{t(510, 242, "軸 約 120 mm")}</svg>'
if __name__ == "__main__":
    for n, t, g, w in B.make(D.HERE / "print" / "rear-axle-fix.3mf", [("小歯車と軸受け", X.objs(X.pp(3, 12), "driven_gear", "spacer"))], D.HERE / "print" / "stl", D.HERE / "out" / "fix", process=B.LAYER028):
        print(f"{n}: 約 {t:.0f} 分、{g:.1f} g  {w or '警告なし'}")
    save("rear-axle", 1140, f'''<meta charset=utf-8><style>*{{margin:0;box-sizing:border-box}}body{{width:1100px;padding:24px;background:#fff;color:#26323d;font-family:"Hiragino Sans"}}h2{{font-size:25px;margin:6px 0 4px}}div{{border:1px solid #d5dce2;border-radius:14px;padding:12px 14px;margin-bottom:18px}}</style>
<div><h2>今の部品: 歯車と軸受けが、側板に当たって止まらない</h2>{section(True)}</div><div><h2>新しい部品: 段が側板に当たって、位置が決まる</h2>{section(False)}</div>''')
