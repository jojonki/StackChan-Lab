"""製品版スタックチャン(K151)の寸法と形。座標: ヨー軸=Z、置き面 z=0、正面=+Y、単位 mm。

形は M5Stack 公式 STL(MIT、stackchan_ref/LICENSE)。組み合わせ位置は公式の外形図と、
Yeq6X/stackchan-strider(MIT)の計測値を参考にした。PITCH_Z と FRONT は図からの推定値。
"""
from functools import lru_cache
from pathlib import Path
import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold, Mesh

REF = Path(__file__).parent / "stackchan_ref"
HALF_W = 27.0        # 頭の半幅
FRONT = 33.5         # ヨー軸から画面まで(推定)
HEAD_Z = (16.5, 70.5)
PITCH_Z = 43.0       # うなずき軸の高さ(推定)
PITCH_LIMIT = (3, 87)   # 純正ファームの上下の制限 [度]
# 頭の両側面にある LEGO テクニック互換の貫通穴(公式 STL から計測)
SIDE_HOLE_Y = (-10.3, -2.3, 5.7)
SIDE_HOLE_Z = 60.5
SIDE_HOLE_D = 4.85
SIDE_HOLE_INNER = 20.0  # 穴の内側の端(|x|)


def load(name):
    m = trimesh.load(REF / name)
    return Manifold(Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32))), m.bounds


@lru_cache(None)
def base():
    m, b = load("StackChan-Base.stl")
    return m.translate((-b[0][0] - 24, -b[0][1] - 32, -b[0][2])).rotate((0, 0, 180))


@lru_cache(None)
def neck():
    """左右には回り、上下には動かない首の部分。"""
    m, b = load("StackChan-ServoBody.stl")
    c = (b[0] + b[1]) / 2
    return m.translate((-c[0], -c[1], -b[0][2] + 11.3))


@lru_cache(None)
def shell():
    m, b = load("StackChan-MainBody.stl")
    c = (b[0] + b[1]) / 2
    return m.translate((-c[0], -b[0][1], -b[0][2])).rotate((0, 0, 180)).translate((0, FRONT - 16, HEAD_Z[0]))


@lru_cache(None)
def core():
    q = CrossSection.square((46, 46), True).offset(4, JoinType.Round, 2, 32)
    return q.extrude(16).rotate((90, 0, 0)).translate((0, FRONT, 43.5))


def base_outline():
    """土台の外周(穴や切り欠きの内側は拾わない)。"""
    ps = base().project().to_polygons()
    return CrossSection([max(ps, key=lambda p: np.ptp(p[:, 0]))])


def pose(m, pitch=0, yaw=0):
    """頭に付くものを、上向き pitch 度、左右 yaw 度の姿勢へ動かす。"""
    return m.translate((0, 0, -PITCH_Z)).rotate((pitch, 0, 0)).translate((0, 0, PITCH_Z)).rotate((0, 0, yaw))
