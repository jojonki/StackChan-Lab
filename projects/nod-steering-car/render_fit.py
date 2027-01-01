"""はめ合いの試しの手順の絵を作る。 python render_fit.py → print/fit-test.png"""
import json, subprocess
import numpy as np
import design as D, fit_test as F
from render import geo, CHROME, OUT
from manifold3d import Manifold

GREY, ORANGE, BLUE, YELLOW, PURPLE, RED = "#aab3bd", "#f0883e", "#4d8fd6", "#ffd24a", "#9a7fd1", "#e03131"
L = D.GEAR_X1 - 23                                        # 軸受けの長さ
coupon, tab, pin, clip = F.coupon(), F.tab(), D.printable("pin"), D.shapes()["clip"]
sleeve = D.printable("spacer")                            # つばが下
axle = F.short_axle().rotate((0, 90, 0)).translate((0, 0, L / 2))
tab_v = tab.rotate((-90, 0, 0)).rotate((0, 0, 90)); b = tab_v.bounding_box(); tab_v = tab_v.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, 0))
def arrow(a, b, r=1.0):
    a, b = np.array(a, float), np.array(b, float); d = b - a; n = np.linalg.norm(d); d /= n
    m = Manifold.cylinder(n - 5, r, r, 24) + Manifold.cylinder(5, 2.6, 0.05, 24).translate((0, 0, n - 5))
    az, pol = np.degrees(np.arctan2(d[1], d[0])), np.degrees(np.arccos(d[2]))
    return geo(m.rotate((0, pol, az)).translate(tuple(a)), RED)
def turn(c, r, z):                                        # 回す向きの矢印
    arc = [(rr * np.cos(t), rr * np.sin(t)) for rr, ts in ((r + 1, np.radians(np.linspace(-150, 100, 50))), (r - 1, np.radians(np.linspace(100, -150, 50)))) for t in ts]
    tip = D.polygon([(0, -3.2), (6.5, 0), (0, 3.2)][::1]).rotate(190).translate((r * np.cos(np.radians(100)), r * np.sin(np.radians(100))))
    return geo((D.polygon(arc) + tip).extrude(1.2).translate((c[0], c[1], z)), RED)
up = lambda m, z: m.translate((0, 0, z))
sl = sleeve.rotate((180, 0, 0)).translate((-14, 0, 5 + D.GEAR_X1 - D.SHOULDER + 0.1))    # つばが上、筒が板の穴へ
gz = L + 0.1 + (D.GROOVE_W - D.CLIP_T) / 2
PANELS = [
    ("1", "軸 → 軸受け", "灰色の六角の軸を、オレンジの六角の穴に差す", "指でするっと通る", "押し込まないと入らない",
     [geo(sleeve, ORANGE), geo(up(axle, 23), GREY), arrow((13, 0, 33), (13, 0, 17))], [geo(sleeve, ORANGE), geo(axle, GREY)], (48, -62, 46), (0, 0, 17)),
    ("2", "軸受け → 板の大きい丸穴", "オレンジの細い側を、青い板のいちばん大きい穴に入れて回す", "指で軽く、くるくる回る", "回すと重い、引っ掛かる",
     [geo(coupon, BLUE), geo(up(sl, 17), ORANGE), arrow((-29, 0, 34), (-29, 0, 14))], [geo(coupon, BLUE), geo(sl, ORANGE), turn((-14, 0), 12, 12)], (45, -75, 62), (-4, 0, 10)),
    ("3", "クリップ → 軸の溝", "1 の軸を差したまま、はみ出た先の細い溝に、黄色の C の口を横から押す", "パチッとはまり、落ちない", "硬くて入らない、割れる、ゆるくて落ちる",
     [geo(sleeve, ORANGE), geo(axle, GREY), geo(clip.translate((-21, 0, gz)), YELLOW), arrow((-37, 0, gz + .7), (-29, 0, gz + .7), 0.8)], [geo(sleeve, ORANGE), geo(axle, GREY), geo(clip.translate((0, 0, gz)), YELLOW)], (-4, -78, 40), (-9, 0, 10)),
    ("4", "ツメ → 板の四角い穴", "紫の 2 本ヅメを、板の四角い穴に上からまっすぐ押す", "カチッと入り、裏にツメの先が出て、引いても抜けない", "入らない、ツメが折れる、すぐ抜ける",
     [geo(coupon, BLUE), geo(tab_v.translate((14, 0, 21)), PURPLE), arrow((29, 0, 30), (29, 0, 12))], [geo(coupon, BLUE), geo(tab_v.translate((14, 0, 5)), PURPLE)], (45, -75, 40), (2, 0, 11), (50, -78, -30)),
    ("5", "ピン → 板の小さい丸穴", "黄色のピンを、板の真ん中の丸穴に下から通して回す", "指で軽く回る", "入らない、回すと重い",
     [geo(up(coupon, 18), BLUE), geo(pin.translate((3, 0, 0)), YELLOW), arrow((-10, 0, 2), (-10, 0, 15))], [geo(up(coupon, 18), BLUE), geo(pin.translate((3, 0, 16.6)), YELLOW), turn((3, 0), 9, 24)], (45, -75, 45), (0, 0, 13)),
]
def html():
    data = [dict(a=p[5], b=p[6], cam=p[7], tgt=p[8], camb=p[9] if len(p) > 9 else p[7]) for p in PANELS]
    st = F.D  # 印刷される部品の一覧
    row = [(coupon, BLUE, "板"), (tab, PURPLE, "ツメ"), (F.PARTS["t_axle"][0](), GREY, "軸"), (sleeve, ORANGE, "軸受け"), (pin, YELLOW, "ピン"), (clip, YELLOW, "クリップ")]
    x, items, names = 0, [], []
    for m, c, n in row:
        bb = m.bounding_box(); w = max(bb[3] - bb[0], 20); items.append(geo(m.translate((x + w / 2 - (bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, 0)), c)); names.append([x + w / 2, n]); x += w + 9
    mid = (x - 9) / 2
    cards = "".join(f'<section><h2><b>{n}</b>{t}</h2><p>{how}</p><div class="r"><figure><img id="a{i}"><figcaption>はめる前</figcaption></figure><figure><img id="b{i}"><figcaption>{"はめた後（裏から見た図）" if n == "4" else "はめた後"}</figcaption></figure></div>'
                    f'<p class="ok">◯ {ok}</p><p class="ng">✕ {ng}</p></section>' for i, (n, t, how, ok, ng, *_) in enumerate(PANELS))
    return f"""<meta charset=utf-8><style>*{{box-sizing:border-box;margin:0}}body{{width:1200px;padding:24px;font-family:"Hiragino Sans",sans-serif;background:#fff;color:#26323d;display:grid;grid-template-columns:1fr 1fr;gap:20px}}
section{{border:1px solid #d5dce2;border-radius:14px;padding:16px}}h2{{font-size:22px;margin-bottom:6px}}h2 b{{display:inline-block;background:#26323d;color:#fff;border-radius:50%;width:34px;height:34px;line-height:34px;text-align:center;margin-right:10px}}
p{{font-size:16px;line-height:1.5}}.r{{display:flex;gap:10px;margin:10px 0}}figure{{flex:1}}img{{width:100%;border-radius:10px;display:block}}figcaption{{text-align:center;font-size:14px;color:#66737f;margin-top:4px}}.ok{{color:#1d7a46;font-weight:600}}.ng{{color:#c92a2a;font-weight:600}}
#top{{position:relative}}#top span{{position:absolute;transform:translateX(-50%);font-weight:600;font-size:16px;white-space:nowrap}}</style>
<section><h2>印刷される部品</h2><p>同じ色が、下の絵の同じ部品です。</p><div id="top" style="margin-top:44px"><img id="t"></div></section>{cards}
<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script><script>
const T=THREE,P={json.dumps(data)},r=new T.WebGLRenderer({{antialias:true,preserveDrawingBuffer:true}});r.outputEncoding=T.sRGBEncoding;
function shot(items,cam,tgt,W,H,fov){{r.setSize(W,H);const s=new T.Scene();s.background=new T.Color('#f1f4f7');s.add(new T.HemisphereLight(0xffffff,0x8894a0,.7));const l=new T.DirectionalLight(0xffffff,.55);l.position.set(60,-90,160);s.add(l);
for(const g of items){{const b=Uint8Array.from(atob(g.d),c=>c.charCodeAt(0)),q=new T.BufferGeometry();q.setAttribute('position',new T.BufferAttribute(new Float32Array(b.buffer),3));q.computeVertexNormals();s.add(new T.Mesh(q,new T.MeshStandardMaterial({{color:new T.Color(g.c).convertSRGBToLinear(),roughness:.65}})));
s.add(new T.LineSegments(new T.EdgesGeometry(q,28),new T.LineBasicMaterial({{color:0x26323d,transparent:true,opacity:.35}})))}}
const c=new T.PerspectiveCamera(fov,W/H,1,2000);c.up.set(0,0,1);c.position.set(...cam);c.lookAt(...tgt);c.updateMatrixWorld();r.render(s,c);return[r.domElement.toDataURL(),c]}}
P.forEach((p,i)=>{{document.getElementById('a'+i).src=shot(p.a,p.cam,p.tgt,520,460,36)[0];document.getElementById('b'+i).src=shot(p.b,p.camb,p.tgt,520,460,36)[0]}});
const[u,c]=shot({json.dumps(items)},[{mid},-150,165],[{mid},0,0],1040,480,{30});document.getElementById('t').src=u;
for(const[x,n]of {json.dumps(names, ensure_ascii=False)}){{const p=new T.Vector3(x,-16,0).project(c),e=document.createElement('span');e.textContent=n;e.style.left=(p.x+1)*50+'%';e.style.top=(1-p.y)*50+3+'%';document.getElementById('top').append(e)}}
</script>"""
if __name__ == "__main__":
    f = OUT / "fit.html"; f.write_text(html())
    subprocess.run([CHROME, "--headless=new", f"--user-data-dir={OUT}/chrome_fit", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars", "--window-size=1200,1500", "--virtual-time-budget=6000", f"--screenshot={D.HERE}/print/fit-test.png", f"file://{f}"], capture_output=True, timeout=60)
