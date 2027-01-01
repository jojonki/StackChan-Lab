"""組み立て手順の絵。 python render_steps.py → print/steps-drive.png（後輪まで）、print/steps-steer.png（前輪とハンドル）"""
import json, subprocess
import numpy as np
import design as D
from render import geo, CHROME, OUT
from render_fit import RED
from manifold3d import Manifold

A = D.assembly(robot=False)
GREY, BLUE, GREEN, ORANGE, YELLOW, PURPLE, SILVER = "#c3cbd3", "#4d8fd6", "#35a48f", "#f0883e", "#ffd24a", "#9a7fd1", "#8b97a3"
def arrow(a, b, r=1.8):
    a, b = np.array(a, float), np.array(b, float); d = b - a; n = np.linalg.norm(d); d /= n
    m = Manifold.cylinder(n - 10, r, r, 24) + Manifold.cylinder(10, 4.8, 0.05, 24).translate((0, 0, n - 10))
    return geo(m.rotate((0, np.degrees(np.arccos(d[2])), np.degrees(np.arctan2(d[1], d[0])))).translate(tuple(a)), RED)
def turn(r, z, t0, t1):
    arc = [((r + s) * np.cos(t), (r + s) * np.sin(t)) for s, ts in ((1.8, np.radians(np.linspace(t0, t1, 50))), (-1.8, np.radians(np.linspace(t1, t0, 50)))) for t in ts]
    e = np.radians(t1)
    tip = D.polygon([(0, -5.5), (12, 0), (0, 5.5)]).rotate(t1 + 90).translate((r * np.cos(e), r * np.sin(e)))
    return geo((D.polygon(arc) + tip).extrude(2).translate((0, 0, z)), RED)

STEPS = [  # 見出し, 説明, 新しい部品 {名前: (表示名, 色, 動かす量)}, 矢印, カメラの向き, 合格, 不合格
    ("側板 右に、デッキと前の板", "デッキと前の板のツメを、側板の四角い穴にカチッと差す。どちらも丸い筒を上に向ける",
     dict(side_r=("側板 右", BLUE, (42, 0, 0)), deck=("デッキ", ORANGE, (0, 0, 0)), nose=("前の板", PURPLE, (0, 0, 0))), [((95, 0, 5), (62, 0, 5))], (1, .55, .95), "4 本とも、外側にツメの先が出る", None),
    ("かさ歯車をはさんで、側板 左", "歯車の歯を右、細い筒を左にして、デッキの下へ。筒を側板の丸穴に通しながら、左の板をカチッとはめる",
     dict(side_l=("側板 左", BLUE, (-62, 0, 0)), pinion=("かさ歯車", GREEN, (-31, 0, 0))), [((-120, 0, 5), (-94, 0, 5))], (-1, .6, .8), "左の丸穴から筒の先が見え、指で軽く回る", None),
    ("大歯車と短い軸", "右から大歯車を丸穴に差す。短い軸を右から左まで通し、両端の溝にクリップを 1 個ずつ",
     dict(drive_gear=("大歯車", GREEN, (30, 0, 0)), drive_shaft=("短い軸", SILVER, (88, 0, 0)), clip_d1=("クリップ ×2", YELLOW, (100, 0, 26)), clip_d2=(None, YELLOW, (-14, 0, 26))), [((170, 0, 0), (145, 0, 0))], (1, .35, .6), "大歯車を回すと、奥のかさ歯車も一緒に回る", "重い、空回りする"),
    ("後ろの軸と後輪", "右から小歯車、左から軸受けを、後ろの丸穴に差す。長いほうの軸（約 120 mm）を通し、両側に後輪、その外の溝にクリップ",
     dict(driven_gear=("小歯車", ORANGE, (24, 0, 0)), spacer=("軸受け", PURPLE, (-24, 0, 0)), rear_axle=("後ろの軸", SILVER, (0, 0, 0)), wheel_rr=("後輪 ×2（大きい、六角の穴）", BLUE, (45, 0, 0)), wheel_rl=(None, BLUE, (-45, 0, 0)), clip_r1=("クリップ ×2", YELLOW, (62, 0, 0)), clip_r2=(None, YELLOW, (-62, 0, 0))),
     [((150, D.REAR_Y, D.REAR_Z), (126, D.REAR_Y, D.REAR_Z))], (1, -.9, .8), "後輪の外に軸が約 4 mm ずつ出て、横にはほとんど動かない。回すと大歯車も回る", "重い、歯が引っ掛かる。軸が 1 cm 以上あまる（小さい前輪を付けている）"),
    ("回る台をのせて試す", "回る台の軸を、上からデッキの筒に落とす。台を軽く押さえながら、ゆっくり回す",
     dict(table=("回る台", GREEN, (0, 0, 48))), [((0, 0, 104), (0, 0, 80))], (1, -.75, .95), "台を回すと、左右の後輪が一緒に回る", "重い所がある、歯が飛ぶ、後輪が回らない"),
]
RED2, PINK = "#e4572e", "#e64980"
BAIL0 = D.bail(0); P0 = A["pin_r"].translate((0, 0, -D.PITCH_Z)).rotate((-D.NEUTRAL, 0, 0)).translate((0, 0, D.PITCH_Z))   # 枠をまっすぐ立てた姿
AZ = D.ARM_Z1
STEER = [
    ("前輪の梁と、うで", "梁の軸を、前の板の穴へ下から通す。上から「うで」をかぶせる。うでの小さい穴は左を向く。軸の先の溝にクリップ",
     dict(beam=("前輪の梁", BLUE, (0, 0, -38)), steer_arm=("うで", ORANGE, (0, 0, 34)), clip_k=("クリップ", YELLOW, (0, 0, 56))), [((-58, D.FRONT_Y, -62), (-58, D.FRONT_Y, -34))], (-1, .9, .5), "うでを左右に振ると、梁も一緒に向きが変わる", "重い、うでだけが回る"),
    ("前の軸と前輪", "短いほうの軸（約 116 mm）を梁の六角の穴に通す。両側に前輪（小さい、丸い穴）、出っぱった筒を内側に。外の溝にクリップ",
     dict(front_axle=("前の軸", SILVER, (0, 0, 0)), wheel_fl=("前輪 ×2（小さい、丸い穴）", BLUE, (-36, 0, 0)), wheel_fr=(None, BLUE, (36, 0, 0)), clip_f1=("クリップ ×2", YELLOW, (54, 0, 0)), clip_f2=(None, YELLOW, (-54, 0, 0))), [((-142, D.FRONT_Y, D.FRONT_Z), (-118, D.FRONT_Y, D.FRONT_Z))], (-1, .9, .6), "前輪は、軸の上で 1 つずつ軽く回る", "重い、外れる"),
    ("座席と、頭をはさむ輪", "座席のツメ 3 本を、回る台の穴に合わせてのせる。その上から輪を下ろし、側板の 4 本のツメに四隅の四角い穴を押し込む。輪の前後はどちら向きでもよい",
     dict(socket=("座席", GREEN, (0, 0, 34)), yoke=("頭をはさむ輪", ORANGE, (0, 0, 72))), [((0, 0, 168), (0, 0, 144))], (-1, .75, .8), "4 か所ともツメの先が出る。座席を回すと後輪が回る", "座席が輪にこすれて重い"),
    ("背中の枠", "先に「ピン」を、枠の左のうでの穴へ内側から通す。枠をまっすぐ立て、横の棒を後ろにして真上から下ろす。左右を少し広げて、輪の丸い突起にはめる",
     dict(bail=("背中の枠", BLUE, (0, 0, 46), BAIL0), pin_r=("ピン", PINK, (0, 0, 46), P0)), [((-50, 0, 128), (-50, 0, 104))], (-1, -.75, .55), "枠が前後に軽く揺れる", "硬くて入らない（無理に押さない）"),
    ("赤い棒", "棒の立った輪を枠のピンに横から通し、クリップ。前の輪は、うでの穴に重ねて、下からピンを通し、上にクリップ",
     dict(rod=("棒", RED2, (-26, 0, 0)), clip_pr=("クリップ ×2", YELLOW, (-44, 0, 0)), pin_f=("ピン", PINK, (0, 0, -17)), clip_pf=(None, YELLOW, (-26, 0, 18))), [], (-1, .55, .6), "枠を前後に傾けると、前輪が左右に向きを変える", "途中で引っ掛かる、棒が外れる"),
]
R = D.assembly()                                          # スタックチャンが乗った姿
A |= {k: v for k, v in R.items() if k.startswith("r_")}
UP = (0, 0, 75)
ROBOT = [("スタックチャンを載せる（電源は切る）", "顔を前輪の側に向け、真上からそっと下ろす。頭は左右の板の間、足元の土台は座席のくぼみへ。背中の枠は、頭の後ろのふちに当たる",
          dict(r_shell=("スタックチャン", "#f4f1ea", UP), r_core=(None, "#39434d", UP), r_neck=(None, "#39434d", UP), r_base=(None, "#f4f1ea", UP)), [((0, 62, 150), (0, 62, 112))], (-1, .8, .55), "するっと入り、土台が座席に落ち着く", "途中で止まる、こすれる（押さずに抜く）")]
def html(steps=STEPS, start=(), first=1):
    """start = 先に付いている部品、first = 最初の番号。"""
    done, cards, data = list(start), "", []
    for i, (title, how, parts, arrows, cam, ok, ng) in enumerate(steps):
        old = [geo(A[k], GREY) for k in done]
        a = old + [geo((v[3] if len(v) > 3 else A[k]).translate(v[2]), v[1]) for k, v in parts.items()] + [arrow(*x) for x in arrows]
        b = old + [geo(A[k], v[1]) for k, v in parts.items()]
        if "table" in parts: b.append(turn(38, A["table"].bounding_box()[5] + 2, -150, 120))
        done += parts; data.append(dict(a=a, b=b, cam=cam))
        chips = "".join(f'<span><i style="background:{c}"></i>{n}</span>' for n, c, *_ in parts.values() if n)
        cards += (f'<section><h2><b>{i + first}</b>{title}</h2><p>{how}</p><div class="c">{chips}</div><div class="r"><figure><img id="a{i}"><figcaption>はめる前</figcaption></figure><figure><img id="b{i}"><figcaption>はめた後</figcaption></figure></div>'
                  f'<p class="ok">◯ {ok}</p>' + (f'<p class="ng">✕ {ng}</p>' if ng else "") + "</section>")
    return f"""<meta charset=utf-8><style>*{{box-sizing:border-box;margin:0}}body{{width:1100px;padding:24px;font-family:"Hiragino Sans",sans-serif;background:#fff;color:#26323d;display:grid;gap:20px}}
section{{border:1px solid #d5dce2;border-radius:14px;padding:18px}}h2{{font-size:26px;margin-bottom:8px}}h2 b{{display:inline-block;background:#26323d;color:#fff;border-radius:50%;width:38px;height:38px;line-height:38px;text-align:center;margin-right:10px;font-size:22px;letter-spacing:-1px;vertical-align:2px}}
p{{font-size:19px;line-height:1.5}}.c{{display:flex;gap:22px;margin-top:8px;font-size:18px;font-weight:600}}.c i{{display:inline-block;width:18px;height:18px;border-radius:4px;margin-right:7px;vertical-align:-2px}}.r{{display:flex;gap:12px;margin:12px 0}}figure{{flex:1}}img{{width:100%;border-radius:10px;display:block}}figcaption{{text-align:center;font-size:16px;color:#66737f;margin-top:4px}}.ok{{color:#1d7a46;font-weight:600}}.ng{{color:#c92a2a;font-weight:600}}</style>{cards}
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script><script>
const T=THREE,P={json.dumps(data)},W=620,H=500,r=new T.WebGLRenderer({{antialias:true,preserveDrawingBuffer:true}});r.outputEncoding=T.sRGBEncoding;r.setSize(W,H);
function shot(items,dir){{const s=new T.Scene();s.background=new T.Color('#f1f4f7');s.add(new T.HemisphereLight(0xffffff,0x8894a0,.7));const l=new T.DirectionalLight(0xffffff,.55);l.position.set(dir[0]*90-40,dir[1]*160,200);s.add(l);const box=new T.Box3();
for(const g of items){{const b=Uint8Array.from(atob(g.d),c=>c.charCodeAt(0)),q=new T.BufferGeometry();q.setAttribute('position',new T.BufferAttribute(new Float32Array(b.buffer),3));q.computeVertexNormals();q.computeBoundingBox();box.union(q.boundingBox);s.add(new T.Mesh(q,new T.MeshStandardMaterial({{color:new T.Color(g.c).convertSRGBToLinear(),roughness:.65}})));
s.add(new T.LineSegments(new T.EdgesGeometry(q,28),new T.LineBasicMaterial({{color:0x26323d,transparent:true,opacity:.35}})))}}
const mid=box.getCenter(new T.Vector3()),c=new T.PerspectiveCamera(26,W/H,1,5000),d=new T.Vector3(...dir).normalize();c.up.set(0,0,1);
let dist=200;for(;dist<1500;dist+=10){{c.position.copy(mid).addScaledVector(d,dist);c.lookAt(mid);c.updateMatrixWorld();let ok=true;for(let i=0;i<8;i++){{const p=new T.Vector3(i&1?box.max.x:box.min.x,i&2?box.max.y:box.min.y,i&4?box.max.z:box.min.z).project(c);if(Math.abs(p.x)>.97||Math.abs(p.y)>.97)ok=false}}if(ok)break}}
r.render(s,c);return r.domElement.toDataURL()}}
P.forEach((p,i)=>{{document.getElementById('a'+i).src=shot(p.a,p.cam);document.getElementById('b'+i).src=shot(p.b,p.cam)}});
</script>"""
def save(name, height, page):
    f = OUT / f"{name}.html"; f.write_text(page)
    subprocess.run([CHROME, "--headless=new", f"--user-data-dir={OUT}/chrome_{name}", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars", f"--window-size=1100,{height}", "--virtual-time-budget=8000", f"--screenshot={D.HERE}/print/{name}.png", f"file://{f}"], capture_output=True, timeout=90)
if __name__ == "__main__": 
    save("steps-drive", 3550, html()); save("steps-steer", 3600, html(STEER, [k for s in STEPS for k in s[2]], 6))
    save("step-robot", 745, html(ROBOT, [k for s in STEPS + STEER for k in s[2]], 11))
