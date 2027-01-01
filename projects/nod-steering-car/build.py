"""STL と Bambu Studio のプロジェクト(3MF)を作り、開き直して全プレートをスライスする。"""
import design as D
from shared import bambu as B

def pp(walls, infill, layer="0.28", pattern="gyroid"):
    return {"wall_loops": str(walls), "sparse_infill_density": f"{infill}%", "sparse_infill_pattern": pattern, "layer_height": layer,
            "top_shell_layers": "3", "bottom_shell_layers": "3"}
TEETH, AXLE = pp(3, 15, "0.24"), pp(4, 30, "0.2")   # 歯と、クリップの溝がある部品は細かめに
BODY, LIGHT = pp(3, 10), pp(2, 8)
def objs(setting, *names): return [(k, D.PRINT[k][0], setting) for k in names]
PLATES = [
    ("1 歯車と軸", objs(TEETH, "table", "pinion") + objs(pp(3, 12), "drive_gear", "driven_gear", "spacer") + objs(AXLE, "drive_shaft", "rear_axle", "front_axle", "rod", "pin", "clip")),
    ("2 車体と車輪", objs(pp(2, 12), "side_r", "side_l", "nose") + objs(BODY, "deck") + objs(LIGHT, "rear_wheel", "front_wheel")),
    ("3 座席とハンドル", objs(BODY, "yoke", "bail", "steer_arm") + objs(LIGHT, "socket", "beam")),
]
# 暫定: 古いプレート 1 を印刷済みの人用。プレート 3 に、段を足した小歯車と軸受けを足したもの。いらなくなったら消す
TEMP = [("4 暫定 (3 と修正部品)", PLATES[2][1] + objs(pp(3, 12), "driven_gear", "spacer"))]

if __name__ == "__main__":
    stl = D.HERE / "print" / "stl"; stl.mkdir(parents=True, exist_ok=True)
    assert sorted(k for _, o in PLATES for k, _, _ in o) == sorted(D.PRINT), "印刷に入っていない部品がある"
    for k in D.PRINT: B.save_stl(D.printable(k), stl / f"{k}.stl")
    total = 0
    for n, t, g, w in B.make(D.HERE / "print" / "stackchan-car.3mf", PLATES + TEMP, stl, D.HERE / "out" / "car", process=B.LAYER028):
        total += t * (not n.startswith("4")); print(f"{n}: 約 {t:.0f} 分、{g:.0f} g  {w or '警告なし'}")
    print(f"合計(1〜3) 約 {total / 60:.1f} 時間")
