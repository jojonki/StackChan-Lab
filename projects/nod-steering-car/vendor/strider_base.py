"""stackchan-strider (Yeq6X, MIT。vendor/LICENSE) の walker/design.py から、土台を回す部分だけを抜き出したもの。

座標(mm): X = 右、Y = 前、Z = 上。原点 = 傘歯車の軸とヨー軸の交点。形は元のまま。変えたのは TABLE_Z0(脚が無いので低くした)と、
stackchan_base の読み込み元だけ。
"""
import math
from functools import lru_cache
import numpy as np
import trimesh
from manifold3d import CrossSection, JoinType, Manifold, Mesh
from vendor.gears import BevelSpec, bevel_teeth_mesh, mesh_phase_offset
from shared import stackchan as sc

SEG = 72
GEAR = BevelSpec(module=2.0, teeth=20, mate_teeth=20, face_width=8.0, backlash=0.25)
GEAR_BACK = 22.3
PLATE_IN, PLATE_T = 23.5, 5.0
PLATE_OUT = PLATE_IN + PLATE_T
L0 = PLATE_OUT + 0.2
SHAFT_AF, SHAFT_BORE_CLEARANCE, SHAFT_UNDERSIZE = 8.0, 0.3, 0.2
SLEEVE_R, HOLE_FIT = 6.0, 0.2
DECK_Z0, DECK_Z1, HUB_Z0 = 6.5, 9.5, 15.6
BOSS_R, SPINDLE_FIT, BOSS_GAP, SPINDLE_R = 10.5, 0.2, 0.4, 7.8
TABLE_R, TABLE_T, FRAME_H = 41.0, 2.0, 6.0
COLLAR_R_IN = TABLE_R + 0.7
COLLAR_R_OUT = COLLAR_R_IN + 3.0
HORN_Y = 41.6
TABLE_Z0 = GEAR_BACK + 0.5
BOSS_TOP = TABLE_Z0 - 2.0
TABLE_Z1 = TABLE_Z0 + TABLE_T
FRAME_Z1 = TABLE_Z1 + FRAME_H
COLLAR_Z0 = TABLE_Z0 + 0.4
COLLAR_Z1 = FRAME_Z1 + 3.4
FRAME_TABS = [(33.0, -6.0), (-33.0, -6.0), (0.0, -33.5)]
TAB_L, TAB_W = 6.0, 3.0
PINION_FRONT = 12.5
SNAP_BARB, TENON_W, DECK_TENON_Y, COLLAR_LUG_T = 0.5, 6.0, 32.0, 4.0


def cyl(radius: float, z0: float, z1: float, seg: int = SEG) -> Manifold:
    return Manifold.cylinder(z1 - z0, radius, radius, seg).translate((0, 0, z0))


def cyl_x(radius: float, x0: float, x1: float, y: float = 0.0, z: float = 0.0, seg: int = SEG) -> Manifold:
    """X軸方向の円柱。"""
    return cyl(radius, x0, x1, seg).transform(AXIS_Z_TO_X[:3]).translate((0, y, z))


def box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> Manifold:
    return Manifold.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def circle(radius: float, cx: float = 0.0, cy: float = 0.0, seg: int = SEG) -> CrossSection:
    return CrossSection.circle(radius, seg).translate((cx, cy))


def rect(x0: float, x1: float, y0: float, y1: float) -> CrossSection:
    return CrossSection.square((x1 - x0, y1 - y0)).translate((x0, y0))


def polygon(points) -> CrossSection:
    return CrossSection([np.asarray(points, dtype=np.float64)])


def hull2(*sections: CrossSection) -> CrossSection:
    return CrossSection.batch_hull(list(sections))


def hexagon(across_flats: float) -> CrossSection:
    radius = across_flats / math.sqrt(3)
    return polygon([(radius * math.cos(math.radians(60 * n)), radius * math.sin(math.radians(60 * n))) for n in range(6)])


def mat(rows) -> np.ndarray:
    out = np.eye(4)
    out[:3, :] = np.asarray(rows, dtype=np.float64)
    return out


def rot_z(angle: float) -> np.ndarray:
    c, s = math.cos(angle), math.sin(angle)
    return mat([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0]])


AXIS_Z_TO_X = mat([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])
ROT180_Y = mat([[-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, -1, 0]])
ROT180_Z = mat([[-1, 0, 0, 0], [0, -1, 0, 0], [0, 0, 1, 0]])


def apply(shape: Manifold, matrix: np.ndarray) -> Manifold:
    return shape.transform(matrix[:3, :])


def from_trimesh(mesh: trimesh.Trimesh) -> Manifold:
    out = Manifold(Mesh(np.asarray(mesh.vertices, dtype=np.float32), np.asarray(mesh.faces, dtype=np.uint32)))
    if out.status().name != "NoError":
        raise RuntimeError(f"メッシュを Manifold にできない: {out.status()}")
    return out


def plate_yz(section: CrossSection, x0: float, x1: float) -> Manifold:
    """(y, z) の断面を x0..x1 に押し出す。"""
    return apply(section.extrude(x1 - x0), AXIS_Z_TO_X).translate((x0, 0, 0))


@lru_cache(maxsize=None)
def _teeth() -> Manifold:
    return from_trimesh(bevel_teeth_mesh(GEAR))


@lru_cache(maxsize=None)
def gear_table_part() -> Manifold:
    """ターンテーブル歯車: 歯は下向き。上面の円板がスタックチャン土台の受け床になる。"""
    teeth = apply(_teeth(), ROT180_Y).trim_by_plane((0, 0, -1), -GEAR_BACK)
    neck = cyl(GEAR.tip_radius + 0.1, GEAR_BACK, TABLE_Z0)
    disc = cyl(TABLE_R, TABLE_Z0, TABLE_Z1, 128)
    hub = cyl(13.0, HUB_Z0, GEAR_BACK)
    # デッキのボスが入る逃がし溝(天井がスラスト面)。その中心に軸を立てる
    relief = cyl(BOSS_R + BOSS_GAP, HUB_Z0 - 1, BOSS_TOP)
    spindle = cyl(SPINDLE_R, DECK_Z0, BOSS_TOP + 0.5)
    body = teeth + neck + disc + hub - relief + spindle
    for x, y in FRAME_TABS:
        body -= box(x - TAB_L / 2 - 0.2, x + TAB_L / 2 + 0.2, y - TAB_W / 2 - 0.2, y + TAB_W / 2 + 0.2, TABLE_Z0 - 1, TABLE_Z1 + 1)
    return body


@lru_cache(maxsize=None)
def pinion_part() -> Manifold:
    """ピニオン(ローカル: 軸 = X、頂点 = 原点、歯は -X 向き、背面は x = GEAR_BACK の平面)。"""
    teeth = apply(apply(_teeth(), rot_z(mesh_phase_offset(GEAR))), ROT180_Y @ mat([[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, 0]]))
    teeth = teeth.trim_by_plane((-1, 0, 0), -GEAR_BACK)
    hub = cyl_x(9.0, PINION_FRONT, GEAR_BACK)
    # 歯の側へ伸ばした筒が左側板の軸受を兼ねる(別部品の長いスリーブを無くす)
    snout = cyl_x(SLEEVE_R, -L0, PINION_FRONT)
    bore = apply(hexagon(SHAFT_AF + SHAFT_BORE_CLEARANCE).extrude(L0 + GEAR_BACK + 2), AXIS_Z_TO_X).translate((-L0 - 1, 0, 0))
    return teeth + hub + snout - bore


def _snap_tenon(width: float, length: float, slot_depth: float) -> CrossSection:
    """2本爪のスナップほぞ(ローカル: 根元 y=0 から +y へ length、先端に返し)。幅方向 = x。"""
    half = width / 2
    body = polygon(
        [
            (-half, 0),
            (half, 0),
            (half, length),
            (half + SNAP_BARB, length + 0.2),
            (half + SNAP_BARB, length + 0.9),
            (half - 1.0, length + 2.8),
            (-half + 1.0, length + 2.8),
            (-half - SNAP_BARB, length + 0.9),
            (-half - SNAP_BARB, length + 0.2),
            (-half, length),
        ]
    )
    slot = rect(-0.8, 0.8, length + 2.8 - slot_depth, length + 3.0) + circle(0.8, 0, length + 2.8 - slot_depth, 24)
    return body - slot


@lru_cache(maxsize=None)
def deck_part() -> Manifold:
    """左右の側板をつなぎ、ターンテーブルの軸を受けるデッキ。"""
    half_y = DECK_TENON_Y + TENON_W / 2 + 2.0
    plan = rect(-PLATE_IN + 0.1, PLATE_IN - 0.1, -half_y, half_y)
    plan -= rect(PINION_FRONT - 1.0, PLATE_IN, -(GEAR.tip_radius + 1.6), GEAR.tip_radius + 1.6)
    for sx in (1, -1):
        for sy in (1, -1):
            tenon = _snap_tenon(TENON_W, PLATE_T + 0.2, 11.0).rotate(-90 * sx).translate((sx * (PLATE_IN - 0.1), sy * DECK_TENON_Y))
            plan += tenon
    # 軽量化の窓(左側)
    for sy in (1, -1):
        plan -= hull2(circle(3.0, -15.5, sy * 13.0), circle(3.0, -15.5, sy * 21.0), circle(3.0, -6.0, sy * 21.0))
    deck = plan.extrude(DECK_Z1 - DECK_Z0).translate((0, 0, DECK_Z0))
    boss = cyl(BOSS_R, DECK_Z0, BOSS_TOP)
    return deck + boss - cyl(SPINDLE_R + SPINDLE_FIT, DECK_Z0 - 1, BOSS_TOP + 1)


def _signed_area(points: np.ndarray) -> float:
    x, y = points[:, 0], points[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


@lru_cache(maxsize=None)
def socket_frame_part() -> Manifold:
    """土台がちょうどはまる枠(円の中に土台形の穴)。下面のツメでターンテーブル歯車と回り止め。"""
    # 投影の外周だけを使う(レゴ穴や USB 開口の内側に柱を残さない)
    outline = max(sc.base().project().to_polygons(), key=lambda pts: abs(_signed_area(np.asarray(pts))))
    pocket = polygon(outline).offset(0.25, JoinType.Round)
    chamfer = 2.0
    profile = polygon([(0, TABLE_Z1), (TABLE_R, TABLE_Z1), (TABLE_R, FRAME_Z1 - chamfer), (TABLE_R - chamfer, FRAME_Z1), (0, FRAME_Z1)])
    ring = profile.revolve(128)
    frame = ring - pocket.extrude(FRAME_H + 2).translate((0, 0, TABLE_Z1 - 1))
    # 指掛かり(土台を持ち上げるための切り欠き、左右)
    for sx in (1, -1):
        frame -= cyl(7.0, TABLE_Z1 - 1, FRAME_Z1 + 1).translate((sx * 24.5, 6.0, 0))
    for x, y in FRAME_TABS:
        frame += box(x - TAB_L / 2, x + TAB_L / 2, y - TAB_W / 2, y + TAB_W / 2, TABLE_Z0 + 0.2, TABLE_Z1 + 0.01)
    return frame
