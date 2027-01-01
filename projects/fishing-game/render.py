"""遊んでいる場面の絵を作る(Chrome で描画)。 python render.py → print/scene.png, print/parts.png"""
import base64, json, subprocess, sys
from pathlib import Path
import numpy as np
import design as D
from design import sc
from check import tip, TABLE, cats, rod, hang, boat, tank

HERE = Path(__file__).parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

def geo(m, color):
    me = m.to_mesh(); t = np.asarray(me.vert_properties)[:, :3][np.asarray(me.tri_verts)].astype("<f4")
    return {"c": color, "d": base64.b64encode(t.tobytes()).decode()}

def ring_top(c):
    v = np.asarray(c.to_mesh().vert_properties)[:, :3]; return v[v[:, 2].argmax()]

COL = dict(fish="#e8564a", octopus="#e88aa8", whale="#4d8fd6", boot="#8a9a5b", chest="#c98a3c")

def page(items, cam, tgt, size, fov, out, ground):
    html = """<body style="margin:0;background:#fff"><script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script><script>
const T=THREE,D=%s,[W,H]=%s,r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});r.setPixelRatio(2);r.setSize(W,H);r.outputEncoding=T.sRGBEncoding;r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap;document.body.append(r.domElement);
const s=new T.Scene();s.background=new T.Color('#eef3f7');s.add(new T.HemisphereLight(0xffffff,0x8894a0,.62));const l=new T.DirectionalLight(0xffffff,.62);l.position.set(-160,260,420);l.castShadow=true;l.shadow.mapSize.set(4096,4096);Object.assign(l.shadow.camera,{left:-260,right:260,top:260,bottom:-260,far:1200});l.shadow.bias=-.0006;l.shadow.normalBias=.4;s.add(l);
for(const g of D){const b=Uint8Array.from(atob(g.d),c=>c.charCodeAt(0)),q=new T.BufferGeometry();q.setAttribute('position',new T.BufferAttribute(new Float32Array(b.buffer),3));q.computeVertexNormals();const m=new T.Mesh(q,new T.MeshStandardMaterial({color:new T.Color(g.c).convertSRGBToLinear(),roughness:.6}));m.castShadow=m.receiveShadow=true;s.add(m)}
const f=new T.Mesh(new T.PlaneGeometry(4000,4000),new T.MeshStandardMaterial({color:new T.Color('#a9d3ea').convertSRGBToLinear(),roughness:.9}));f.position.z=%f;f.receiveShadow=true;s.add(f);
const c=new T.PerspectiveCamera(%f,W/H,1,5000);c.up.set(0,0,1);c.position.set(...%s);c.lookAt(...%s);r.render(s,c);</script>""" % (json.dumps(items), list(size), ground - 0.05, fov, list(cam), list(tgt))
    f = HERE / "out" / (out + ".html"); f.write_text(html)
    subprocess.run([CHROME, "--headless=new", f"--user-data-dir={HERE}/out/chrome", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars", "--force-device-scale-factor=1.5",
                    f"--window-size={size[0]},{size[1]}", "--virtual-time-budget=4000", f"--screenshot={HERE}/print/{out}.png", f"file://{f}"], capture_output=True, timeout=90)

def chan(pitch, yaw):
    P = lambda m: sc.pose(m, pitch, yaw)
    scr = D.along_y(D.rrect(52, 52, 5).translate((0, 43.5)), 33.4, 33.9)
    e = D.along_y(D.disc(2.4, -10.5, 48) + D.disc(2.4, 10.5, 48) + D.rrect(12, 1.2, 0.5).translate((0, 39)), 33.8, 34.2)
    return [geo(sc.base(), "#8d9399"), geo(sc.neck().rotate((0, 0, yaw)), "#a7acb1"), geo(P(sc.shell()), "#f3f2ee"), geo(P(sc.core()), "#f3f2ee"), geo(P(scr), "#15171b"), geo(P(e), "#ffffff")]

if __name__ == "__main__":
    p, yaw = 40, 14
    t = tip(p); c = cats["fish"]; top = ring_top(c)
    apex = top[2] - (3.6 * 1.414 - 1.2)
    items = chan(p, yaw) + [geo(sc.pose(rod, p, yaw), "#f0883e"), geo(hang.translate(tuple(t)).rotate((0, 0, yaw)), "#454c57"),
        geo(c.translate((4.7, -float(top[1]), -float(apex))).translate((float(t[0]), float(t[1]), float(t[2] - D.HANG))).rotate((0, 0, yaw)), COL["fish"]),
        geo(boat.translate((0, 0, TABLE)), "#d9b48a")]
    R = np.hypot(*tip(10)[:2])
    for k, a in (("octopus", 2), ("whale", -32), ("boot", 34), ("chest", 88)):
        c = cats[k]; items.append(geo(c.translate((0, -float(ring_top(c)[1]) , TABLE)).translate((0, float(R), 0)).rotate((0, 0, a)), COL[k]))
    items.append(geo(tank.translate((0, float(R), TABLE)).rotate((0, 0, -78)), "#5fb3a3"))
    page(items, (190, 420, 250), (5, 42, 28), (1200, 800), 30, "scene", TABLE)
    ps = [geo(m.translate((x, y, 0)), COL[k]) for (k, m), x, y in zip(cats.items(), (-110, -52, 6, 62, 112), (0, 0, 0, 0, 0))]
    page(ps, (60, 330, 170), (0, 0, 22), (1200, 520), 30, "catches", 0)
