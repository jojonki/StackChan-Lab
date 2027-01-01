"""はめ合いだけを確かめる小さな試し印刷。寸法は本番の部品と同じ式から作る。"""
from manifold3d import OpType, CrossSection
import design as D
from design import S, circle, rect
from shared import bambu as B
import build as X

def coupon():
    """側板と同じ厚み。軸の穴(12.4)、ピンの穴(8.3)、ツメの穴。"""
    s = rect(-24, 24, -11, 11) - circle(6.2, -14, 0) - circle(4.15, 3, 0) - rect(14 - 1.65, 14 + 1.65, -3.2, 3.2)
    return s.extrude(S.PLATE_T)
def tab():
    """デッキと同じツメ。"""
    return (rect(-9, 9, -14, 0) + S._snap_tenon(S.TENON_W, S.PLATE_T + 0.2, 11.0)).extrude(3.0)
def short_axle(): return D.axle(-(D.GEAR_X1 - 23) / 2, (D.GEAR_X1 - 23) / 2)   # 軸受けの長さに合わせる

PARTS = dict(t_coupon=(coupon, 1, X.pp(2, 12)), t_tab=(tab, 1, X.pp(3, 10)), t_axle=(lambda: D.flat(short_axle()), 1, X.AXLE), t_sleeve=(lambda: D.printable("spacer"), 1, X.pp(3, 12)),
             t_pin=(lambda: D.printable("pin"), 1, X.AXLE), t_clip=(lambda: D.printable("clip"), 3, X.AXLE))
if __name__ == "__main__":
    stl = D.HERE / "out" / "fit_stl"; stl.mkdir(parents=True, exist_ok=True)
    for k, (f, _, _) in PARTS.items():
        m = f(); assert len(m.decompose()) == 1, k; B.save_stl(m, stl / f"{k}.stl")
    for n, t, g, w in B.make(D.HERE / "print" / "fit-test.3mf", [("はめ合いの試し", [(k, c, p) for k, (_, c, p) in PARTS.items()])], stl, D.HERE / "out" / "fit", process=B.LAYER028):
        print(f"{n}: 約 {t:.0f} 分、{g:.0f} g  {w or '警告なし'}")
