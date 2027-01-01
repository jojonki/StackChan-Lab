"""スタックチャン釣りゲームの全部品。寸法を変えたら build.py を実行し直す。"""
import sys
from pathlib import Path
import numpy as np
from manifold3d import CrossSection, FillRule, JoinType, Manifold, OpType
from matplotlib.font_manager import FontProperties
from matplotlib.textpath import TextPath
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from shared import stackchan as sc

# ---- 主な寸法 [mm]
PIN_D = 4.70          # 頭の穴(4.85)に入るピンの太さ
PIN_BARB = 5.45       # 抜け止めの太さ
ROD_T = 5.0           # さおの厚み
PIN_BOTTOM = -2.1     # ピンの中心から印刷面まで(さおと一緒に平らに置くため)
TIP = (-57.0, 108.0)  # さお先(x, y)。横へ逃がして、顔の前をふさがず獲物も顔に当たらないようにする
HINGE_DZ = 2.55       # 穴の中心から蝶番の中心まで
HANG = 63.0           # 蝶番からいかりの腕(つめの付け根の上面)まで
DECK = 22.0           # 船の甲板の高さ
SEG = 64


def poly(pts): return CrossSection([np.asarray(pts, float)], FillRule.NonZero)
def disc(r, x=0, y=0, n=SEG): return CrossSection.circle(r, n).translate((x, y))
def rnd(cs, r): return cs.offset(-r, JoinType.Round, 2, 32).offset(r, JoinType.Round, 2, 32)
def rrect(w, h, r): return CrossSection.square((w - 2 * r, h - 2 * r), True).offset(r, JoinType.Round, 2, 48)
def slab(cs, z0, z1): return cs.extrude(z1 - z0).translate((0, 0, z0))
def along_x(cs, x0, x1):
    """(y, z) に描いた断面を x 方向に押し出す。"""
    return cs.extrude(x1 - x0).transform(np.array([[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]], float))
def along_y(cs, y0, y1):
    """(x, z) に描いた断面を y 方向に押し出す。"""
    return cs.extrude(y1 - y0).transform(np.array([[1, 0, 0, 0], [0, 0, -1, y1], [0, 1, 0, 0]], float))
def ball(r, p=(0, 0, 0), s=(1, 1, 1)): return Manifold.sphere(r, SEG).scale(s).translate(p)
def hull(*ms): return Manifold.batch_hull(list(ms))
def union(ms): return Manifold.batch_boolean(list(ms), OpType.Add)
def bar(a, b, r0, r1): return CrossSection.batch_hull([disc(r0, *a, 32), disc(r1, *b, 32)])


def text(s, size, font="/System/Library/Fonts/ヒラギノ丸ゴ ProN W4.ttc", bold=0.0):
    ps = [np.asarray(p)[:-1] for p in TextPath((0, 0), s, size=size, prop=FontProperties(fname=font)).to_polygons() if len(p) > 3]
    cs = CrossSection(ps, FillRule.NonZero)
    if abs(cs.area()) < 1e-6: cs = CrossSection(ps, FillRule.EvenOdd)
    x0, y0, x1, y1 = cs.bounds()
    return cs.translate((-(x0 + x1) / 2, -(y0 + y1) / 2)).offset(bold, JoinType.Round, 2, 16)


# ---------------------------------------------------------------- さお(頭の左側面の穴に差す)
def rod(d_pin=0.0, dots=0):
    """原点は真ん中の穴の高さ。x,y は本体座標のまま、z=0 が穴の中心。印刷は、この向きで平置き。"""
    z0, z1 = PIN_BOTTOM, PIN_BOTTOM + ROD_T
    X = -sc.HALF_W
    ys = sc.SIDE_HOLE_Y
    plate = CrossSection.batch_hull([disc(2.6, X - 3.1, ys[0] - 1.5, 32), disc(2.6, X - 3.1, ys[2] + 1.5, 32)])
    a, b, c = (X - 3.1, ys[2]), (X - 4.5, 36.0), (TIP[0], TIP[1] - 22)
    arm = plate + bar(a, b, 2.6, 2.9) + bar(b, c, 2.9, 2.4)
    # さお先の二また
    fork = CrossSection.batch_hull([rrect(12.4, 5, 2).translate((TIP[0], TIP[1] - 19)), disc(2.4, *c, 32)])
    fork += CrossSection.square((12.4, 24)).translate((TIP[0] - 6.2, TIP[1] - 19.4))
    fork -= CrossSection.square((5.6, 40)).translate((TIP[0] - 2.8, TIP[1] - 16.5))
    m = slab(arm + fork, z0, z1)
    block = along_x(rnd(CrossSection.square((9.2, 8.2)).translate((TIP[1] - 4.6, z0)), 1.0) + CrossSection.square((9.2, 2)).translate((TIP[1] - 4.6, z0)), TIP[0] - 6.25, TIP[0] + 6.25)
    block -= along_x(CrossSection.square((9.4, 40), True).translate((TIP[1], 0)), TIP[0] - 2.75, TIP[0] + 2.75)
    m += block
    groove = disc(2.3, TIP[1], HINGE_DZ, 40) + poly([(TIP[1] - 1.85, HINGE_DZ + 1), (TIP[1] + 1.85, HINGE_DZ + 1), (TIP[1] + 3.2, HINGE_DZ + 5), (TIP[1] - 3.2, HINGE_DZ + 5)])
    m -= along_x(groove, TIP[0] - 10, TIP[0] + 10)
    # ピン(縦割りで少し縮む)
    r, rb = (PIN_D + d_pin) / 2, (PIN_BARB + d_pin) / 2
    xi = -sc.SIDE_HOLE_INNER
    prof = [(X - 1, 0), (X - 1, r), (xi - 0.1, r), (xi + 0.6, rb), (xi + 0.9, rb), (xi + 1.9, r - 0.7), (xi + 1.9, 0)]
    pin = poly([(rad, x) for x, rad in prof]).revolve(48).rotate((0, 90, 0))
    pin -= Manifold.cube((8, 1.1, 20)).translate((xi - 5.5, -0.55, -10))
    pin = pin.trim_by_plane((0, 0, 1), z0)
    for y in ys:
        m += pin.translate((0, y, 0))
        m += slab(disc(2.95, 0, 0, 32), 0, 0.8).rotate((0, 90, 0)).translate((X - 0.7, y, 0)).trim_by_plane((0, 0, 1), z0)
    for i in range(dots):
        m -= slab(disc(1.0, X - 3.1, 12 + 4 * i, 24), z1 - 0.8, z1 + 1)
    return m.translate((0, 0, sc.SIDE_HOLE_Z))


def hanger():
    """いかり。蝶番の中心が原点、下へぶら下がる向き。印刷は平置き。左右どちらからでも引っ掛かる。"""
    t = 1.9
    stem = CrossSection.square((4.2, HANG + 3)).translate((-2.1, -HANG - 3))
    k = -HANG
    left = poly([(0, k), (0, k - 5.0), (7.5, k - 4.2), (12.8, k - 0.6), (14.0, k + 4.4), (10.4, k + 4.0), (9.0, k + 1.2), (6.5, k)])
    shape = rnd(left + left.mirror((1, 0)) + stem, 0.9) + stem
    m = along_y(shape, -t, t)
    # 横棒は丸くして、さお先の溝で回るようにする
    pin = Manifold.cylinder(17, 2.0, 2.0, 40, True).rotate((0, 90, 0))
    pin = pin.trim_by_plane((0, 1, 0), -t).trim_by_plane((0, -1, 0), -t)
    return m + pin


# ---------------------------------------------------------------- 船
def boat_outline(dx=0.0, bow=80.0, stern=-46.0, half=42.0):
    pts = [(-half + 9 + dx, stern + dx), (half - 9 - dx, stern + dx), (half - dx, stern + 10 + dx), (half - dx, 26)]
    for t in np.linspace(0, 1, 24)[1:]:
        pts.append(((half - dx) * (1 - t ** 1.9), 26 + (bow - 26 - 1.6 * dx) * t))
    left = [(-x, y) for x, y in pts[::-1][1:]]
    return poly(pts + left[:-2]).hull().offset(-2, JoinType.Round, 2, 48).offset(2, JoinType.Round, 2, 48)


def boat():
    top, rim = boat_outline(), DECK + 6
    low = boat_outline(bow=64, stern=-40, half=35)
    hullm = hull(slab(low, 0, 0.4), slab(top, rim - 7, rim))
    m = hullm
    # 舷側の内側をくぼませて甲板にする
    m -= slab(boat_outline(3.0), DECK, rim + 1)
    # 土台がはまる枠
    pocket = sc.base_outline().hull().offset(0.35, JoinType.Round, 2, 32)
    seat = slab(pocket.offset(2.4, JoinType.Round, 2, 32), DECK - 0.01, DECK + 5.5)
    m += seat ^ hull(slab(top, 0, rim))
    m -= slab(pocket, DECK, DECK + 20)
    # 後ろは USB-C のケーブルを通す
    m -= Manifold.cube((17, 40, 20)).translate((-8.5, -62, DECK))
    # 甲板の板目
    grooves = [Manifold.cube((1.0, 200, 1)).translate((x - 0.5, -100, DECK - 0.6)) for x in np.arange(-36, 37, 8)]
    m -= union(grooves) ^ slab(boat_outline(3.0) - pocket.offset(2.4, JoinType.Round, 2, 32), DECK - 1, DECK + 1)
    # 舷側: 木の船のような板の継ぎ目と、船名
    for z in (5.0, 9.6):
        core_ = hullm.slice(z + 0.5).offset(-0.5)
        m -= slab(top.offset(5) - core_, z, z + 1.0)
    name = text("スタックチャン丸", 6.9, bold=0.12)
    n = np.array([rim - 7.4, 0, -7.0]); n /= np.linalg.norm(n)  # 舷側の平らな面の向き
    letters = along_x(name.translate((-5, 16.0)), 30, 60).trim_by_plane(tuple(n), float(n @ [42, 0, rim - 7]) - 0.5)
    m -= letters + letters.rotate((0, 0, 180)).translate((0, -10, 0))
    return max(m.decompose(), key=lambda q: q.volume())  # 彫りで出る粉のような破片を捨てる


# ---------------------------------------------------------------- いけす(ゴール)
def tank():
    o = rrect(92, 92, 14)
    m = slab(o, 0, 14) - slab(o.offset(-1.8), 1.6, 20)
    m -= slab(text("いけす", 21, bold=0.3), 1.0, 5)
    return m


# ---------------------------------------------------------------- 獲物
def ring(body, r, z, w=3.6, t=5.0):
    """いかりを掛ける縦の輪を、重心の真上に付ける。r は内側の半径、z は中心の高さ。
    内側の天井は 45° の屋根形なのでサポート不要。"""
    k = np.sqrt(2)
    inner = disc(r) + poly([(-r / k, r / k), (0, r * k), (r / k, r / k)])
    outer = disc(r + w) + poly([(-(r + w) / k, (r + w) / k), (0, (r + w) * k - 1.2), ((r + w) / k, (r + w) / k)])
    cs = rnd(outer, 1.2) - inner
    cs = cs ^ CrossSection.square((200, 200)).translate((-100, 20 - z))  # 体の中に埋まる分は切る
    m = along_x(cs, -t / 2 + 0.8, t / 2 - 0.8) + along_x(cs.offset(-0.8, JoinType.Round, 2, 24), -t / 2, t / 2)
    v = body.to_mesh()
    tri = np.asarray(v.vert_properties)[:, :3][np.asarray(v.tri_verts)]
    vol = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2]))
    cy = float((vol * tri.sum(1)[:, 1]).sum() / (4 * vol.sum()))
    return body + m.translate((0, cy, z))


def score(m, n):
    """底に点数を彫る(ひっくり返すと読める)。"""
    return m - slab(text(str(n), 15, bold=0.5).mirror((1, 0)), -1, 0.6)


def eye(p, r=3.4, side=1):
    """x 方向を向いた目。まわりの溝と、ひとみの穴。"""
    x, y, z = p
    c = disc(r, y, z, 32) - disc(r - 0.9, y, z, 32) + disc(r * 0.42, y, z, 24)
    return along_x(c, min(x - side * 0.4, x + side * 20), max(x - side * 0.4, x + side * 20))


def fish():
    zc = 12.0
    body = hull(ball(1, (0, 2, zc), (14.5, 23, 12)), slab(disc(1).scale((10.5, 16)).translate((0, 2)), 0, 0.4))
    tail = along_x(rnd(poly([(-15, 6), (-22, 0), (-36, 0), (-31, 11), (-36, 23), (-22, 17), (-15, 18)]), 1.5), -2.6, 2.6)
    fin = hull(slab(disc(3, 8.5, 1, 24), 3.5, 4), slab(disc(5, 14.5, -3, 24), 13, 15))
    m = body + tail.trim_by_plane((0, 0, 1), 0) + fin + fin.mirror((1, 0, 0))
    for s in (1, -1):
        m -= eye((s * 10.6, 14, 16), 3.4, s)
    m -= Manifold.cube((40, 10, 0.8)).translate((-20, 23.5, 8.4))  # 口
    return score(ring(m, 16, 38.5), 1)


def whale():
    b = hull(ball(1, (0, 4, 12), (18, 23, 13)), slab(disc(1).scale((15, 19)).translate((0, 4)), 0, 0.4))
    t = hull(ball(7, (0, -16, 9)).trim_by_plane((0, 0, 1), 0), slab(disc(5, 0, -30), 0, 8), slab(disc(4, 0, -31), 8, 17))
    fl = hull(slab(disc(4, 0, -31), 9, 10), slab(disc(4.5, 12, -33), 20, 23)) + hull(slab(disc(4, 0, -31), 9, 10), slab(disc(4.5, -12, -33), 20, 23))
    m = (b + t + fl).trim_by_plane((0, 0, 1), 0)
    for s in (1, -1):
        m -= eye((s * 14.0, 15, 13), 3.0, s)
        f = hull(slab(disc(4, s * 11, 0, 24), 1.5, 2), slab(disc(4.5, s * 19, -4, 24), 11, 12.5))
        m += f
    belly = [ball(1, (0, 4, 12), (18.6, 23.6, 13.6)) - ball(1, (0, 4, 12), (17.2, 22.2, 12.2))]
    for z in (4.2, 7.0, 9.8):
        m -= (belly[0] ^ slab(rrect(60, 60, 2).translate((0, 34)), z, z + 0.9))
    return score(ring(max(m.decompose(), key=lambda q: q.volume()), 14.5, 38.5), 3)  # 輪は潮ふき


def octopus():
    m = hull(ball(1, (0, 0, 15), (16, 16, 12)), slab(disc(12.5), 0, 6))
    for i in range(8):
        a = np.radians(22.5 + 45 * i)
        p, q, u = [(np.cos(a + d) * r, np.sin(a + d) * r) for r, d in ((9, 0), (19, 0.0), (23, 0.28))]
        m += hull(slab(disc(5, *p, 32), 0, 9), slab(disc(4.2, *q, 32), 0, 5.4)) + hull(slab(disc(4.2, *q, 32), 0, 5.4), slab(disc(3.4, *u, 32), 0, 4.6))
    for s in (1, -1):  # 正面は +y
        c = disc(3.4, s * 6, 17, 32) - disc(2.5, s * 6, 17, 32) + disc(1.4, s * 6, 17, 24)
        m -= along_y(c, 13.4, 40)
    mouth = Manifold.cylinder(7, 4.4, 3.2, 40).rotate((-90, 0, 0)).translate((0, 12.5, 10)) - Manifold.cylinder(9, 1.7, 1.7, 32).rotate((-90, 0, 0)).translate((0, 15, 10))
    return score(ring(m + mouth, 15.5, 39), 2)


def boot():
    side = rnd(poly([(-15, 0), (24, 0), (26, 6), (22, 14), (9, 17), (7, 26), (-15, 26), (-13.5, 14)]), 2.5)
    side += CrossSection.square((30, 2)).translate((-12, 0))
    m = along_x(side.offset(-1.6, JoinType.Round, 2, 32), -10.5, 10.5) + along_x(side, -8.9, 8.9)
    cuff = hull(slab(rrect(20, 21, 5).translate((0, -4)), 19, 19.5), slab(rrect(24, 25, 5).translate((0, -4)), 21.5, 26))
    m += cuff
    sole = along_x(rnd(poly([(-17, 0), (26, 0), (28, 4), (-17, 4)]), 1.0) + CrossSection.square((40, 2)).translate((-15, 0)), -11.8, 11.8)
    m += sole
    for y in np.arange(-13, 25, 5.0):  # 靴底のみぞ
        m -= Manifold.cube((2.0, 2, 2.6)).translate((10.4, y, -0.01)) + Manifold.cube((2.0, 2, 2.6)).translate((-12.4, y, -0.01))
    return score(ring(m, 15, 39), 0)


def chest():
    w, d, h, r = 40, 30, 12, 15
    prof = CrossSection.square((w, h)).translate((-w / 2, 0))
    lid = (disc(r).scale((w / 2 / r, 11.5 / r)).translate((0, h))) ^ CrossSection.square((w, 40)).translate((-w / 2, h))
    m = along_x(prof + lid, -d / 2, d / 2)
    seam = Manifold.cube((60, 80, 1.0)).translate((-30, -40, h - 0.5)) - along_x((prof + lid).offset(-0.8), -d / 2 + 0.8, d / 2 - 0.8)
    m -= seam
    wide = (prof + lid).offset(1.2, JoinType.Round, 2, 32) ^ CrossSection.square((80, 80)).translate((-40, 0))
    for x in (-d / 2 + 2, d / 2 - 6):
        m += along_x(wide, x, x + 4)
    lock = hull(along_y(CrossSection.square((9, 7)).translate((-4.5, 7.5)), w / 2 - 1, w / 2 + 1.8), along_y(CrossSection.square((9, 0.5)).translate((-4.5, 4.5)), w / 2 - 1, w / 2 - 0.2))
    m += lock
    m -= along_y(disc(1.5, 0, 12, 24) + CrossSection.square((1.4, 4)).translate((-0.7, 8)), w / 2 + 0.6, w / 2 + 5)
    return score(ring(m, 13, 37), 5)


CATCHES = {"fish": fish, "octopus": octopus, "whale": whale, "boot": boot, "chest": chest}
