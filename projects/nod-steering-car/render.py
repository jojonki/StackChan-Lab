"""組み立てた姿の絵を作る(Chrome で描画)。 python render.py → print/*.png"""
import base64, json, subprocess
import numpy as np
import design as D
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
OUT = D.HERE / "out"; OUT.mkdir(exist_ok=True); (D.HERE / "print").mkdir(exist_ok=True)
ORANGE, DARK, GREY, TEAL = "#f0883e", "#39424d", "#c9cfd6", "#3fa796"
COL = dict(side_r=DARK, side_l=DARK, deck=DARK, nose=DARK, yoke=ORANGE, table=TEAL, socket=ORANGE, pinion=TEAL, drive_gear=TEAL, driven_gear="#e8564a", spacer=GREY, drive_shaft=GREY, rear_axle=GREY, front_axle=GREY,
           beam=ORANGE, steer_arm=ORANGE, rod="#e8564a", bail="#4d8fd6", r_base="#8d9399", r_neck="#a7acb1", r_shell="#f3f2ee", r_core="#f3f2ee")

def geo(m, color):
    me = m.to_mesh(); t = np.asarray(me.vert_properties)[:, :3][np.asarray(me.tri_verts)].astype("<f4")
    return {"c": color, "d": base64.b64encode(t.tobytes()).decode()}
def color(k): return COL.get(k) or (DARK if k.startswith("wheel") else "#ffd24a")
def face(pitch):
    sc = D.sc; up = lambda m: sc.pose(m, pitch).translate((0, 0, D.DESK))
    y = lambda cs, a, b: cs.extrude(b - a).rotate((90, 0, 0)).translate((0, b, 0))
    scr = y(D.rect(-26, 26, 17.5, 69.5), 33.4, 33.9)
    e = y(D.circle(2.4, -10.5, 48) + D.circle(2.4, 10.5, 48) + D.rect(-6, 6, 38.4, 39.6), 33.8, 34.2)
    return [geo(up(scr), "#15171b"), geo(up(e), "#ffffff")]
def shot(items, cam, tgt, name, size=(1100, 800), fov=28, ground=D.GROUND, labels=()):
    html = """<body style="margin:0"><script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script><script>
const T=THREE,D=%s,[W,H]=%s,r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});r.setPixelRatio(1);r.setSize(W,H);r.outputEncoding=T.sRGBEncoding;r.shadowMap.enabled=true;document.body.append(r.domElement);
const s=new T.Scene();s.background=new T.Color('#eef3f7');s.add(new T.HemisphereLight(0xffffff,0x8894a0,.65));const l=new T.DirectionalLight(0xffffff,.6);l.position.set(120,220,420);l.castShadow=true;l.shadow.mapSize.set(2048,2048);Object.assign(l.shadow.camera,{left:-200,right:200,top:200,bottom:-200,far:1000});l.shadow.bias=-.0006;l.shadow.normalBias=.4;s.add(l);
for(const g of D){const b=Uint8Array.from(atob(g.d),c=>c.charCodeAt(0)),q=new T.BufferGeometry();q.setAttribute('position',new T.BufferAttribute(new Float32Array(b.buffer),3));q.computeVertexNormals();const m=new T.Mesh(q,new T.MeshStandardMaterial({color:new T.Color(g.c).convertSRGBToLinear(),roughness:.6}));m.castShadow=m.receiveShadow=true;s.add(m)}
const f=new T.Mesh(new T.PlaneGeometry(3000,3000),new T.MeshStandardMaterial({color:new T.Color('#e7d9c3').convertSRGBToLinear(),roughness:.9}));f.position.z=%f;f.receiveShadow=true;s.add(f);
const c=new T.PerspectiveCamera(%f,W/H,1,5000);c.up.set(0,0,1);c.position.set(...%s);c.lookAt(...%s);r.render(s,c);document.body.style.position="relative";for(const[x,y,z,t]of %s){const p=new T.Vector3(x,y,z).project(c),e=document.createElement("div");e.textContent=t;e.style.cssText=`position:absolute;left:${(p.x+1)/2*W}px;top:${(1-p.y)/2*H}px;transform:translate(-50%%,0);font:600 17px sans-serif;color:#26323d;white-space:nowrap`;document.body.append(e)}</script>""" % (json.dumps(items), list(size), ground - 0.05, fov, list(cam), list(tgt), json.dumps(labels, ensure_ascii=False))
    f = OUT / f"{name}.html"; f.write_text("<meta charset=utf-8>" + html)
    subprocess.run([CHROME, "--headless=new", f"--user-data-dir={OUT}/chrome_{name}", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars", f"--window-size={size[0]},{size[1]}",
                    "--virtual-time-budget=4000", f"--screenshot={D.HERE}/print/{name}.png", f"file://{f}"], capture_output=True, timeout=60)

NAMES = dict(table="回る台", pinion="かさ歯車", drive_gear="大歯車", driven_gear="小歯車", spacer="軸受け", drive_shaft="短い軸", rear_axle="後ろの軸", front_axle="前の軸", rod="棒", pin="ピン ×2", clip="クリップ ×12",
             side_r="側板 右", side_l="側板 左", deck="デッキ", nose="前の板", rear_wheel="後輪(六角穴)", front_wheel="前輪(丸穴)", yoke="頭をはさむ輪", socket="座席", beam="前輪の梁", steer_arm="うで", bail="背中の枠")
def sheet():
    """部品一覧。印刷される向きで並べる。"""
    import build
    items, labels, y = [], [], 0
    for _, objs in build.PLATES:
        row, x, h = [], 0, 0
        for k, _, _ in objs:
            m = D.printable(k); b = m.bounding_box()
            if k in ("rear_axle", "front_axle", "drive_shaft"): m = m.rotate((0, 0, 90)); b = m.bounding_box()
            w = max(b[3] - b[0], 34); row.append((k, m, x + w / 2)); x += w + 13; h = max(h, b[4] - b[1])
        for k, m, cx in row:
            items.append(geo(m.translate((cx - x / 2, y - h / 2, 0)), color(k) if k in COL else (DARK if "wheel" in k else "#ffd24a")))
            labels.append((cx - x / 2, y - h / 2 + m.bounding_box()[1] - 5, 0, NAMES[k]))
        y -= h + 34
    shot(items, (0, y / 2 - 330, 880), (0, y / 2 + 8, 0), "parts", size=(1400, 900), fov=30, ground=0, labels=labels)

if __name__ == "__main__":
    sheet()
    a = D.assembly(50, 20); full = [geo(m, color(k)) for k, m in a.items()] + face(50)
    shot(full, (-290, 330, 190), (0, 18, 30), "front")
    a = D.assembly(D.NEUTRAL, 0); shot([geo(m, color(k)) for k, m in a.items()] + face(D.NEUTRAL), (-330, -270, 170), (0, 18, 30), "back")
    shot([geo(m, color(k)) for k, m in a.items() if not k.startswith("r_") and k not in ("yoke", "bail", "socket", "table", "wheel_rr", "wheel_fr")], (330, 120, 230), (0, 20, 0), "drive")
