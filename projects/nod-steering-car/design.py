"""うなずきハンドルのラジコンカーの全部品。単位 mm。X = 右、Y = 前、Z = 上。原点 = 首のヨー軸と、駆動軸の交点。

動き: 頭をヨークで挟んで回れなくする → 首振りサーボで土台(ターンテーブル)が回る → 傘歯車 1:1 → 平歯車 33:22 → 後輪。
      頭のうなずき → 背中に当てた枠(bail) → 棒(rod) → 前輪の軸を丸ごと回す(beam)。上を向くと右、下を向くと左。
土台を回す部分は stackchan-strider (Yeq6X, MIT) から。vendor/ を参照。
"""
import math, sys
from functools import lru_cache
from pathlib import Path
import numpy as np
from manifold3d import CrossSection, JoinType, Manifold
from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from shared import stackchan as sc
from vendor import strider_base as S
from vendor.strider_base import cyl, cyl_x, box, circle, rect, polygon, hull2, hexagon, plate_yz

# ---- 主な寸法
DESK = S.TABLE_Z1                    # スタックチャンの置き面
PITCH_Z = DESK + sc.PITCH_Z          # うなずき軸
GROUND = -32.0
MOD, N_DRIVE, N_DRIVEN = 1.25, 33, 22  # 平歯車(増速 1.5 倍)
CENTER = MOD * (N_DRIVE + N_DRIVEN) / 2 + 0.1
REAR_Z, REAR_R = -4.0, 28.0
REAR_Y = -math.sqrt(CENTER ** 2 - REAR_Z ** 2)
FRONT_Y, FRONT_Z, FRONT_R = 72.0, -12.0, 20.0
WHEEL_IN, WHEEL_W = 46.0, 10.0       # 後輪の内面 |x| と幅
FWHEEL_IN = 44.0
GEAR_X0, GEAR_X1 = 31.8, 37.8        # 平歯車の位置(デッキのツメの先より外)
HEX, BORE = 7.8, 8.3                 # 六角軸と六角穴の二面幅
PIN_R, GROOVE_R, GROOVE_W, PIN_L = 3.9, 2.9, 1.65, 8.1
CLIP_T, CLIP_OUT = 1.4, 6.5
KING_AF = 10.2
NEUTRAL, SWING = 30.0, 25.0          # 直進になる頭の角度と、左右いっぱいまでの振れ [度]
LEVER, ARM = 25.0, 27.0              # 枠側と前輪側のうでの長さ
EAR_X0, EAR_X1 = 27.2, 31.4          # 頭を挟む板
BAIL_X0, BAIL_X1, LEVER_X1 = 31.8, 34.4, 36.2
ROD_X0, ROD_X1 = 36.9, 40.9
ROD_Z0, ROD_T, ROD_H = 36.8, 4.0, 6.0  # 棒の下面、厚み、後ろの穴の高さ
ARM_Z1, ARM_T = 36.4, 3.6


def rings(x):  # 六角軸に彫る、クリップの溝
    return cyl_x(9, x, x + GROOVE_W, seg=48) - cyl_x(GROOVE_R, x - 1, x + GROOVE_W + 1, seg=48)
def hex_x(af, x0, x1):                 # 平らな面が下に来る六角柱
    return plate_yz(hexagon(af), x0, x1)
def spur(n, backlash=0.25):
    """インボリュート平歯車の断面(圧力角 20°)。"""
    rp, a = MOD * n / 2, math.radians(20)
    rb, ra, rf = rp * math.cos(a), rp + MOD, rp - 1.25 * MOD
    inv = lambda t: math.tan(t) - t
    half = (math.pi * MOD / 2 - backlash / 1) / (2 * rp) + inv(a)
    ang = lambda r: half - (inv(math.acos(rb / r)) if r > rb else 0)
    rs = [rf - 0.5] + list(np.linspace(max(rb, rf), ra, 9))
    tooth = [(r * math.cos(-ang(r)), r * math.sin(-ang(r))) for r in rs] + [(r * math.cos(ang(r)), r * math.sin(ang(r))) for r in rs[::-1]]
    return CrossSection.batch_boolean([circle(rf)] + [polygon(tooth).rotate(360 * i / n) for i in range(n)], __import__("manifold3d").OpType.Add)


# ---- 駆動
def drive_gear():
    return plate_yz(spur(N_DRIVE), GEAR_X0, GEAR_X1) + cyl_x(6, S.GEAR_BACK + 0.1, GEAR_X0) - hex_x(BORE, 0, 60)
SHOULDER = S.PLATE_OUT + 0.1            # 段を側板に当てて横の位置を決める。歯はデッキのツメの先(31.3)より外に置くため、段がないと横に動く
def driven_gear():
    return plate_yz(spur(N_DRIVEN), GEAR_X0, GEAR_X1) + cyl_x(8, SHOULDER, GEAR_X0) + cyl_x(6, 23, GEAR_X0) - hex_x(BORE, 0, 60)
def spacer():  # 左後輪の軸受け
    return cyl_x(8, SHOULDER, GEAR_X1) + cyl_x(6, 23, GEAR_X0) - hex_x(BORE, 0, 60)
def axle(x0, x1):
    """x0, x1 = 左右のいちばん外の部品の外面。その外にクリップの溝を彫る。"""
    return hex_x(HEX, x0 - GROOVE_W - 2.2, x1 + GROOVE_W + 2.2) - rings(x0 - 0.1 - GROOVE_W) - rings(x1 + 0.1)
def drive_shaft(): return axle(-S.L0, GEAR_X1)
def rear_axle(): return axle(-WHEEL_IN - WHEEL_W, WHEEL_IN + WHEEL_W)
def front_axle(): return axle(-FWHEEL_IN - WHEEL_W, FWHEEL_IN + WHEEL_W)


def wheel(r, x0, hub_x0, bore):
    """右の車輪。外の面が x0+WHEEL_W。真ん中の浅い溝は輪ゴム(すべり止め)用。"""
    x1 = x0 + WHEEL_W
    rim = polygon([(r - 3, x0), (r - 0.6, x0), (r, x0 + 0.6), (r, x0 + 2.2), (r - 0.8, x0 + 3), (r - 0.8, x1 - 3), (r, x1 - 2.2), (r, x1 - 0.6), (r - 0.6, x1), (r - 3, x1)])
    m = rim.revolve(120)
    web = circle(r - 2) - circle(8)
    n, mid = 5, (r - 3 + 8) / 2
    for i in range(n):
        web -= hull2(*[circle((r - 13) / 2 * 0.72, mid * math.cos(t), mid * math.sin(t), 40) for t in np.radians(np.linspace(-12, 12, 3) + 360 / n * i)])
    m += web.extrude(3.4).translate((0, 0, x1 - 3.4)) + cyl(8, hub_x0, x1)
    return m.rotate((0, 90, 0)) - bore
def rear_wheel(): return wheel(REAR_R, WHEEL_IN, GEAR_X1 + 0.1, hex_x(BORE, 0, 80))
def front_wheel(): return wheel(FRONT_R, FWHEEL_IN, 43.0, cyl_x(4.75, 0, 80))
def clip():
    ring = circle(CLIP_OUT) - circle(GROOVE_R + 0.1) - rect(0, 9, -2.55, 2.55)
    return ring.extrude(CLIP_T)
def pin():
    z = PIN_L
    p = [(0, -1.4), (6, -1.4), (6, 0), (PIN_R, 0), (PIN_R, z), (GROOVE_R, z), (GROOVE_R, z + GROOVE_W), (PIN_R, z + GROOVE_W + 1), (PIN_R, z + GROOVE_W + 1.6), (PIN_R - 1, z + GROOVE_W + 2.6), (0, z + GROOVE_W + 2.6)]
    return polygon(p).revolve(64)


# ---- 車体
NOSE_Z0, NOSE_T, NOSE_Y = 2.0, 3.0, (FRONT_Y - 8, FRONT_Y + 8)
def side_plate():
    """右の側板。左は鏡映し。"""
    s = hull2(circle(10, REAR_Y, REAR_Z), circle(10, 0, 0)) + hull2(circle(10, 0, 0), rect(FRONT_Y - 22, FRONT_Y + 13, -1, 9))
    s += hull2(circle(10, REAR_Y, REAR_Z), circle(8.5, -30.5, 8), rect(-S.HORN_Y - 4, -S.HORN_Y + 4, 14, S.COLLAR_Z0))
    s += hull2(circle(10, 28, 0), circle(8.5, 32, 8), rect(S.HORN_Y - 4, S.HORN_Y + 4, 14, S.COLLAR_Z0))
    for y in (S.HORN_Y, -S.HORN_Y):
        s += S._snap_tenon(S.TENON_W, S.COLLAR_LUG_T, 11.0).translate((y, S.COLLAR_Z0))
    s -= circle(6.2) + circle(6.2, REAR_Y, REAR_Z)
    s -= hull2(circle(3, 47, 4), circle(2.6, 24, -1.5), circle(3, 47, 3.5)) + hull2(circle(2, REAR_Y + 14, -7), circle(2, -14, -6))   # 軽くする窓
    slot = lambda y, z0, z1: rect(y - 3.2, y + 3.2, z0 - 0.15, z1 + 0.15)
    for y in (S.DECK_TENON_Y, -S.DECK_TENON_Y): s -= slot(y, S.DECK_Z0, S.DECK_Z1)
    for y in NOSE_Y: s -= slot(y, NOSE_Z0, NOSE_Z0 + NOSE_T)
    return plate_yz(s, S.PLATE_IN, S.PLATE_OUT)


def nose():
    """側板の前どうしをつなぎ、前輪の首軸を受ける。"""
    x = S.PLATE_IN - 0.1
    p = rect(-x, x, FRONT_Y - 13, FRONT_Y + 13)
    for sx in (1, -1):
        for y in NOSE_Y: p += S._snap_tenon(S.TENON_W, S.PLATE_T + 0.2, 11.0).rotate(-90 * sx).translate((sx * x, y))
    m = p.extrude(NOSE_T).translate((0, 0, NOSE_Z0)) + cyl(10.5, NOSE_Z0, 12.3).translate((0, FRONT_Y, 0))
    return m - cyl(6.2, -5, 20).translate((0, FRONT_Y, 0))


def beam():
    """前輪の軸を通す梁と、上へ伸びる首軸。原点は首軸の中心。"""
    m = plate_yz(rect(-6.5, 6.5, FRONT_Z - 7, FRONT_Z + 7).offset(-1.5, JoinType.Round).offset(1.5, JoinType.Round), -42.6, 42.6)
    m += box(-12, 12, -9, 9, FRONT_Z - 7, FRONT_Z + 7)
    m += cyl(9, FRONT_Z + 6, NOSE_Z0 - 0.3) + cyl(6, -4, 12.6)
    top = ARM_Z1 - 1.6
    m += hexagon(KING_AF).extrude(top - 12.0).translate((0, 0, 12.0))
    g = ARM_Z1 + 0.1
    m += polygon([(0, top - 1), (PIN_R, top - 1), (PIN_R, g), (GROOVE_R, g), (GROOVE_R, g + GROOVE_W), (PIN_R, g + GROOVE_W + 1), (PIN_R - 0.8, g + GROOVE_W + 2), (0, g + GROOVE_W + 2)]).revolve(64)
    return m - hex_x(BORE, -60, 60).translate((0, 0, FRONT_Z))


def steer_arm():
    p = hull2(circle(8.5), circle(7.5, -ARM, 0)) - circle(4.15, -ARM, 0) - circle(4.15)
    m = p.extrude(ARM_T).translate((0, 0, ARM_Z1 - ARM_T)) + cyl(8.5, 12.6, ARM_Z1 - 1) - cyl(4.15, 0, 60)
    return m - hexagon(KING_AF + 0.35).extrude(ARM_Z1 - 1.5 - 5).translate((0, 0, 5))


# ---- ハンドル
def rod_points():
    """直進のとき: 枠のピン、前のうでのピンの (x, y, z)。"""
    return np.array([(ROD_X0 + ROD_X1) / -2, 0.0, ROD_Z0 + ROD_H]), np.array([-ARM, FRONT_Y, ROD_Z0 + ROD_T / 2])


def rod():
    a, b = rod_points()
    ring = hull2(circle(7, 0, a[2]), rect(-7, 7, ROD_Z0, ROD_Z0 + 1)) ^ rect(-9, 9, ROD_Z0, 60)
    m = plate_yz(ring, -ROD_X1, -ROD_X0)
    body = rect(-ROD_X1, -ROD_X0, 5, 46) + hull2(rect(-ROD_X1, -ROD_X0, 42, 46), circle(3.2, b[0], b[1] - 6)) + circle(7.5, b[0], b[1])
    m += (body ^ rect(-ROD_X1, 0, -20, 100)).extrude(ROD_T).translate((0, 0, ROD_Z0))
    # 後ろの輪と棒の付け根を斜めに補強
    m += Manifold.batch_hull([box(-ROD_X1, -ROD_X0, 5, 6.5, ROD_Z0, ROD_Z0 + 11), box(-ROD_X1, -ROD_X0, 6, 16, ROD_Z0, ROD_Z0 + ROD_T)])
    return m - cyl_x(4.15, -60, 0, a[1], a[2]) - cyl(4.15, 0, 60).translate((b[0], b[1], 0))


def yoke():
    """回る台の浮き上がり止めの輪と、頭を左右から挟む板。輪は strider のまま、板はアーチ型に作り直した。"""
    lip_r = S.TABLE_R - 1.4
    lip_z = S.FRAME_Z1 - 2.0 - (S.COLLAR_R_IN - S.TABLE_R) + 0.6
    prof = polygon([(S.COLLAR_R_IN, S.COLLAR_Z0), (S.COLLAR_R_OUT, S.COLLAR_Z0), (S.COLLAR_R_OUT, S.COLLAR_Z1), (lip_r, S.COLLAR_Z1), (lip_r, lip_z + S.COLLAR_R_IN - lip_r), (S.COLLAR_R_IN, lip_z)])
    m = prof.revolve(128)
    outside = CrossSection.circle(80, 96) - CrossSection.circle(S.COLLAR_R_IN, 128)
    for sx in (1, -1):
        for sy in (1, -1):
            cx, w, t = sx * (S.PLATE_IN + S.PLATE_T / 2), S.TENON_W / 2, S.PLATE_T / 2
            lug = rect(cx - t - 2.6, cx + t + 2.6, sy * S.HORN_Y - 6.2, sy * S.HORN_Y + 6.2)
            slot = rect(cx - t - 0.2, cx + t + 0.2, sy * S.HORN_Y - w - 0.2, sy * S.HORN_Y + w + 0.2)
            m += ((lug ^ outside) - slot).extrude(S.COLLAR_LUG_T).translate((0, 0, S.COLLAR_Z0))
            m -= slot.extrude(S.COLLAR_LUG_T + 2).translate((0, 0, S.COLLAR_Z0 - 1))
    z = S.COLLAR_Z1
    arch = circle(13, 0, PITCH_Z, 96) - polygon([(0, PITCH_Z - 4), (-16, PITCH_Z - 20), (16, PITCH_Z - 20)])  # 下を山形に切り、宙に浮く層をなくす
    for sy in (1, -1):
        arch += hull2(circle(6, sy * 3, PITCH_Z), rect(sy * 29.5 - 4, sy * 29.5 + 4, z - 0.01, z + 1))
    arch += hull2(circle(3, 9.6, PITCH_Z), rect(25.5, 33.5, z - 0.01, z + 1))  # 後ろの足は、背中の枠が通るので細い
    side = plate_yz(arch, EAR_X0, EAR_X1)
    ring = CrossSection.circle(S.COLLAR_R_OUT, 128) - CrossSection.circle(lip_r, 128)
    for sy in (1, -1):
        foot = lambda x1, z1: (rect(EAR_X0, x1, sy * 29.5 - 5.5, sy * 29.5 + 5.5) ^ ring)
        side += foot(EAR_X1, 0).extrude(1.0).translate((0, 0, z - 1))
        side += Manifold.batch_hull([foot(36, 0).extrude(0.2).translate((0, 0, z - 0.1)), box(EAR_X0 + 1, EAR_X1, sy * 28.5 - 3.5, sy * 28.5 + 3.5, z, z + 8)]) ^ box(0, 40, -50, 50, z - 1, z + 8)
    stud = polygon([(0, EAR_X1 - 1), (5, EAR_X1 - 1), (5, EAR_X1 + 1.6), (3.6, EAR_X1 + 3.0), (0, EAR_X1 + 3.0)]).revolve(64).rotate((0, 90, 0))
    side += stud.translate((0, 0, PITCH_Z))
    return m + side + side.mirror((1, 0, 0))


def bail(pitch=0.0):
    """頭の背中のふちに当たる枠。耳の丸い突起を軸に、頭と一緒にうなずく。pitch=0 の姿勢で作る。"""
    n = math.radians(NEUTRAL)
    ly, lz = -LEVER * math.sin(n), -LEVER * math.cos(n)
    y0, y1, top = -30.3, -27.5, 23.0
    side = hull2(circle(9), rect(y0, -7, top - 1, top), rect(y0, y1, 12, top))
    m = plate_yz(side, BAIL_X0, BAIL_X1)
    m += box(-BAIL_X1, BAIL_X1, y0, y1, 12, top)
    for x in (-26.6, 23.4): m += box(x, x + 3.2, y0 - 1.2, y1, -9, top)   # 頭のふちに当たる 2 本
    m += plate_yz(side, BAIL_X0, BAIL_X1).mirror((1, 0, 0))
    lever = plate_yz(hull2(circle(8.5, ly, lz), circle(8.5, -5, -2), circle(6, -24, -4)), -LEVER_X1, -BAIL_X0)
    lever += Manifold.batch_hull([plate_yz(circle(7, -8, -4), -LEVER_X1, -BAIL_X0), plate_yz(circle(7, -8, 6), -BAIL_X1, -BAIL_X0)])
    m += lever - cyl_x(4.15, -50, 0, ly, lz) - cyl_x(6.4, -BAIL_X0 - 1.6, 0, ly, lz)
    m -= cyl_x(5.3, -50, 50)
    slot = rect(-5.3, 5.3, -30, 0)       # 上からはめるとき、突起が通る浅い溝
    m -= plate_yz(slot, BAIL_X0 - 1, BAIL_X0 + 1.3) + plate_yz(slot, -BAIL_X0 - 1.3, -BAIL_X0 + 1)
    return m.rotate((pitch, 0, 0)).translate((0, 0, PITCH_Z))


def steer(pitch):
    """頭の角度 → (前輪の角度[度]、右が正, 枠のピンの位置)。"""
    a = math.radians(pitch - NEUTRAL)
    p = np.array([rod_points()[0][0], LEVER * math.sin(a), PITCH_Z - LEVER * math.cos(a)])
    q0 = rod_points()
    length = np.linalg.norm(q0[1] - q0[0])
    tip = lambda t: np.array([-ARM * math.cos(t), FRONT_Y + ARM * math.sin(t), q0[1][2]])
    t = brentq(lambda t: np.linalg.norm(tip(t) - p) - length, -1.0, 1.0)
    return math.degrees(t), p, tip(t)


# ---- 部品表: 名前 → (形, 個数, 印刷の向き)
def flat(m, rot=(0, 0, 0)):
    m = m.rotate(rot); b = m.bounding_box()
    return m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))


@lru_cache(None)
def shapes():
    return dict(side_r=side_plate(), side_l=side_plate().mirror((1, 0, 0)), deck=S.deck_part(), nose=nose(), yoke=yoke(), table=S.gear_table_part(), socket=S.socket_frame_part(),
                pinion=S.pinion_part(), drive_gear=drive_gear(), driven_gear=driven_gear(), spacer=spacer(), drive_shaft=drive_shaft(), rear_axle=rear_axle(), front_axle=front_axle(),
                rear_wheel=rear_wheel(), front_wheel=front_wheel(), beam=beam(), steer_arm=steer_arm(), rod=rod(), bail=bail(), pin=pin(), clip=clip())


PRINT = dict(side_r=(1, (0, -90, 0)), side_l=(1, (0, 90, 0)), deck=(1, (0, 0, 0)), nose=(1, (0, 0, 0)), yoke=(1, (0, 0, 0)), table=(1, (180, 0, 0)), socket=(1, (180, 0, 0)),
             pinion=(1, (0, 90, 0)), drive_gear=(1, (0, 90, 0)), driven_gear=(1, (0, 90, 0)), spacer=(1, (0, 90, 0)), drive_shaft=(1, (0, 0, 0)), rear_axle=(1, (0, 0, 0)), front_axle=(1, (0, 0, 0)),
             rear_wheel=(2, (0, 90, 0)), front_wheel=(2, (0, 90, 0)), beam=(1, (0, 0, 0)), steer_arm=(1, (180, 0, 0)), rod=(1, (0, 0, 0)), bail=(1, (180, 0, 0)), pin=(2, (0, 0, 0)), clip=(12, (0, 0, 0)))


def printable(k): return flat(shapes()[k], PRINT[k][1])


def assembly(pitch=NEUTRAL, base=0.0, robot=True):
    """組み上がった姿。base = 土台の回転 [度]。"""
    p = shapes()
    ang, rp, fp = steer(pitch)
    front = lambda m: m.rotate((0, 0, -ang)).translate((0, FRONT_Y, 0))
    spin = lambda m, a, y=0, z=0: m.rotate((a, 0, 0)).translate((0, y, z))
    pa, da = -base, base * N_DRIVE / N_DRIVEN
    phase = math.degrees(math.atan2(REAR_Z, REAR_Y))
    # かみ合わせ: 駆動側の歯を中心線に、相手は歯みぞを中心線に向ける
    d_ph, n_ph = phase % (360 / N_DRIVE), (phase + 180) % (360 / N_DRIVEN) + 180 / N_DRIVEN
    a, b = rod_points()
    v, w = b - a, fp - rp
    yaw = math.degrees(math.atan2(w[1], w[0]) - math.atan2(v[1], v[0]))
    tilt = math.degrees(math.asin(w[2] / np.linalg.norm(w)) - math.asin(v[2] / np.linalg.norm(v)))
    clip_x = lambda x: p["clip"].rotate((0, 90, 0)).translate((x, 0, 0))
    mir = lambda m: m.mirror((1, 0, 0))
    out = {k: p[k] for k in ("side_r", "side_l", "deck", "nose", "yoke")}
    out |= dict(table=p["table"].rotate((0, 0, base)), socket=p["socket"].rotate((0, 0, base)), pinion=spin(p["pinion"], pa), drive_gear=spin(p["drive_gear"], pa + d_ph), drive_shaft=spin(p["drive_shaft"], pa),
                driven_gear=spin(p["driven_gear"], da + n_ph, REAR_Y, REAR_Z), spacer=spin(mir(p["spacer"]), da + n_ph, REAR_Y, REAR_Z), rear_axle=spin(p["rear_axle"], da + n_ph, REAR_Y, REAR_Z),
                wheel_rr=spin(p["rear_wheel"], da + n_ph, REAR_Y, REAR_Z), wheel_rl=spin(mir(p["rear_wheel"]), da + n_ph, REAR_Y, REAR_Z),
                beam=front(p["beam"]), steer_arm=front(p["steer_arm"]), front_axle=front(p["front_axle"].translate((0, 0, FRONT_Z))),
                wheel_fr=front(p["front_wheel"].translate((0, 0, FRONT_Z))), wheel_fl=front(mir(p["front_wheel"]).translate((0, 0, FRONT_Z))),
                bail=bail(pitch), rod=p["rod"].translate(tuple(-a)).rotate((tilt, 0, yaw)).translate(tuple(rp)),
                pin_r=p["pin"].rotate((0, -90, 0)).translate((-BAIL_X0 - 1.5, rp[1], rp[2])), pin_f=p["pin"].translate((fp[0], fp[1], ARM_Z1 - ARM_T)))
    if robot:
        up = lambda m: m.translate((0, 0, DESK))
        out |= dict(r_base=up(sc.base().rotate((0, 0, base))), r_neck=up(sc.neck()), r_shell=up(sc.pose(sc.shell(), pitch)), r_core=up(sc.pose(sc.core(), pitch)))
    c = GROOVE_W / 2 - CLIP_T / 2 + 0.1
    out |= dict(clip_d1=clip_x(GEAR_X1 + c), clip_d2=clip_x(-S.L0 - c - CLIP_T), clip_r1=clip_x(WHEEL_IN + WHEEL_W + c).translate((0, REAR_Y, REAR_Z)), clip_r2=clip_x(-WHEEL_IN - WHEEL_W - c - CLIP_T).translate((0, REAR_Y, REAR_Z)),
                clip_f1=front(clip_x(FWHEEL_IN + WHEEL_W + c).translate((0, 0, FRONT_Z))), clip_f2=front(clip_x(-FWHEEL_IN - WHEEL_W - c - CLIP_T).translate((0, 0, FRONT_Z))),
                clip_k=p["clip"].translate((0, FRONT_Y, ARM_Z1 + c)), clip_pf=p["clip"].translate((fp[0], fp[1], ARM_Z1 - ARM_T + PIN_L + c - 0.1)),
                clip_pr=p["clip"].rotate((0, -90, 0)).translate((-BAIL_X0 - 1.5 - PIN_L - c + 0.1, rp[1], rp[2])))
    return out
