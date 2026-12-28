"""組み立てた状態での当たり、引っ掛けやすさ、サーボの負荷を計算で確かめる。不合格なら終了コード 1。"""
import sys
import numpy as np
from manifold3d import Manifold
import design as D
from design import sc

TABLE = -D.DECK
G = 9.81
DENS = 1.24e-3 * 0.42  # 獲物の見かけの密度 g/mm3(外壁 + 少ない充填。build.py の重量で確認する)
bad = []
def report(ok, msg):
    print(("OK  " if ok else "NG  ") + msg)
    if not ok: bad.append(msg)

def tip(p):
    a = np.radians(p); u = sc.SIDE_HOLE_Z + D.HINGE_DZ - sc.PITCH_Z; y = D.TIP[1]
    return np.array([D.TIP[0], y * np.cos(a) - u * np.sin(a), sc.PITCH_Z + y * np.sin(a) + u * np.cos(a)])

rod, hang, boat, tank = D.rod(), D.hanger(), D.boat(), D.tank()
cats = {k: f() for k, f in D.CATCHES.items()}


def main():
    head = sc.shell() + sc.core()
    body = sc.base() + sc.neck()
    boat_w = boat.translate((0, 0, TABLE))
    P = list(range(3, 88, 6)) + [87]

    # 1 差し込み
    report((rod ^ sc.shell()).volume() < 0.05, f"ピンと穴の干渉 {(rod ^ sc.shell()).volume():.3f} mm3、穴とのすきま 直径で {sc.SIDE_HOLE_D - D.PIN_D:.2f} mm")
    report((rod ^ sc.core()).volume() < 0.01, "さおと画面部の干渉なし")
    report((sc.base().translate((0, 0, 0)) ^ boat_w).volume() < 0.05, "土台が船の枠にはまる")
    # 2 首を動かしたとき
    v = max((sc.pose(rod, p) ^ (body + boat_w)).volume() for p in P)
    report(v < 0.05, f"さおが上下 3〜87° で首・土台・船に当たらない ({v:.2f} mm3)")
    v = max(((sc.pose(head, p)) ^ boat_w).volume() for p in P)
    report(v < 0.05, f"頭が船に当たらない ({v:.2f} mm3)")
    v = max((sc.pose(rod, p) ^ hang.translate(tuple(tip(p)))).volume() for p in range(3, 61, 6))
    report(v < 0.05, f"いかりが 3〜60° で真下にぶら下がる ({v:.2f} mm3)")
    low = tip(3)[2] - D.HANG - 5.0 - TABLE
    report(low > 17, f"一番下げても いかりはテーブルから {low:.0f} mm 上(いけすの縁は 14 mm)")

    # 3 獲物ごと
    YAWS = range(-120, 121, 10)
    for k, c in cats.items():
        mesh = np.asarray(c.to_mesh().vert_properties)[:, :3]
        top = mesh[mesh[:, 2].argmax()]; yr = top[1]
        # 輪だけ取り出し、内側の天井の高さを測る
        col = [z for z in np.arange(15, 78, 0.25) if (Manifold.cube((0.5, 0.5, 0.25), True).translate((0, float(yr), float(z))) ^ c).volume() > 0.01]
        gaps = [(a, b) for a, b in zip(col, col[1:]) if b - a > 3]
        lo, apex = gaps[-1]
        # 横から通せる高さの幅: 首を振って(接線方向に)いかりの腕を輪へ入れる
        ok_p = []
        R = np.hypot(*D.TIP); az = np.degrees(np.arctan2(D.TIP[0], D.TIP[1]))
        for p in np.arange(3, 36, 1.0):
            t = tip(p); hit = 0
            h = hang.translate(tuple(t))
            rr = np.hypot(t[0], t[1]); a0 = np.degrees(np.arctan2(-t[0], t[1]))
            # 獲物は輪の面を船へ向けて置く。いかりの半径位置に合わせる
            tgt = c.translate((0, -float(yr), 0)).translate((0, float(np.hypot(*tip(11)[:2])), TABLE)).rotate((0, 0, float(np.degrees(np.arctan2(-tip(11)[0], tip(11)[1])))))
            for y in np.arange(-13, 1.0, 1.0) - 3.4:
                hit = max(hit, (h.rotate((0, 0, float(y))) ^ tgt).volume())
            # 当たらずに通れて、しかも持ち上げると輪に掛かる
            caught = any((h.translate((0, 0, dz)).rotate((0, 0, -3.4)) ^ tgt).volume() > 1 for dz in range(4, 40, 4))
            if hit < 0.05 and caught: ok_p.append(p)
        span = (min(ok_p), max(ok_p)) if ok_p else (0, 0)
        report(len(ok_p) >= (6 if k == 'chest' else 9),  # 宝箱は最難関
                f"{k}: 輪に入れられる首の角度 [{' '.join(str(int(q)) for q in ok_p)}] {span[0]:.0f}〜{span[1]:.0f}°(幅 {len(ok_p)}°)")
        # 掛かった状態
        def hung(p): t = tip(p); return c.translate((4.7, -float(yr), -float(apex))).translate((float(t[0]), float(t[1]), float(t[2] - D.HANG)))
        v = max((hung(p) ^ (sc.pose(head + rod, p) + body)).volume() for p in range(21, 67, 5))
        report(v < 0.05, f"{k}: 釣った獲物が 21〜66° で顔・さおに当たらない ({v:.2f} mm3)")
        first = next((p for p in range(66, 88) if (hung(p) ^ (sc.pose(head + rod, p) + body)).volume() > 0.05), None)
        print(f"      {k}: 触れはじめる角度 {first if first else 'なし'}")
        b45 = tip(45)[2] - D.HANG - apex - TABLE
        v = max((hung(45).rotate((0, 0, y)) ^ (boat_w + tank.translate((0, 125, TABLE)))).volume() for y in YAWS)
        report(v < 0.05, f"{k}: 手を離した高さ(45°)で船といけすを越える。底の高さ {b45:.0f} mm、首 ±120°")
        # 負荷
        g = c.volume() * DENS
        arm = lambda p: tip(p)[1] / 1000
        rg, hg = rod.volume() * 1.24e-3, hang.volume() * 1.24e-3
        T = max((g + hg) * arm(p) * G + rg * 0.055 * G for p in (5, 20))
        report(T < 30, f"{k}: 約 {g:.0f} g、さお {rg:.0f} g、いかり {hg:.0f} g → うなずき軸に {T:.0f} mN·m(目安 30 以下、定格 約 64)")
    # 4 転倒: 船 + 本体の重さに対する、獲物の倒す力
    M = 187 + 60; tipm = 15 * (np.hypot(*tip(5)[:2]) - 30); hold = M * 30
    report(hold > 4 * tipm, f"転倒の余裕 {hold / tipm:.1f} 倍")
    for k, m in dict(rod=rod, hanger=hang, boat=boat, tank=tank, **cats).items():
        report(len(m.decompose()) == 1 and m.status().name == "NoError", f"{k}: ひとつながりの立体")
    print("\n不合格:", bad if bad else "なし"); sys.exit(bool(bad))


if __name__ == "__main__":
    main()
