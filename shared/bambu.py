"""STL を並べて Bambu Studio のプロジェクト(3MF)を作り、そのファイルを開き直してスライスし、確かめる。"""
import json, re, shutil, subprocess
from pathlib import Path
import numpy as np
import trimesh

APP = Path("/Applications/BambuStudio.app/Contents")
PROFILES = APP / "Resources/profiles/BBL"
MACHINE = "Bambu Lab P1S 0.4 nozzle"
LAYER02, LAYER028 = "0.20mm Standard @BBL X1C", "0.28mm Extra Draft @BBL X1C"
PLA, PLA_PLUS = "Generic PLA", "eSUN PLA+ @BBL X1C"


def flatten(kind, name):
    d = json.loads((PROFILES / kind / f"{name}.json").read_text())
    base = flatten(kind, d["inherits"]) if d.get("inherits") else {}
    for inc in d.get("include", []):
        base.update({k: v for k, v in flatten(kind, inc).items() if k not in ("name", "type", "instantiation")})
    base.update(d)
    base.pop("inherits", None)
    return base


def save_stl(m, path):
    me = m.simplify(0.01).to_mesh()
    trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts)).export(path)
    t = trimesh.load(path)  # STL で頂点がまとまったあとも閉じているか
    n = np.unique(np.sort(t.edges, axis=1), axis=0, return_counts=True)[1]
    assert not (n % 2).any(), f"{path.name}: 面に穴がある"


def _run(cmd, log):
    r = subprocess.run(cmd + ["--debug", "2"], capture_output=True, text=True)
    log.write_text(r.stdout + r.stderr)
    if r.returncode: raise RuntimeError(f"Bambu Studio エラー {r.returncode}: {(r.stdout + r.stderr)[-1500:]}")


def make(dest, plates, stl, out, process=LAYER02, filament=PLA_PLUS):
    """plates = [(プレート名, [(部品名, 個数, 印刷設定), ...]), ...]。戻り値 = [(名前, 分, g, 警告)]"""
    shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    for kind, preset in (("machine", MACHINE), ("process", process), ("filament", filament)):
        d = flatten(kind, preset); d["from"] = "system"
        if kind == "process": d["curr_bed_type"] = "Textured PEI Plate"
        (out / f"{kind}.json").write_text(json.dumps(d, ensure_ascii=False))
    pl = [{"plate_name": n, "need_arrange": True, "plate_params": {"curr_bed_type": "Textured PEI Plate"},
           "objects": [{"path": str(stl / f"{k}.stl"), "count": c, "filaments": [1] * c, "print_params": pp} for k, c, pp in objs]} for n, objs in plates]
    (out / "assemble.json").write_text(json.dumps({"plates": pl}, ensure_ascii=False, indent=1))
    exe = str(APP / "MacOS/BambuStudio")
    _run([exe, "--load-settings", f"{out}/machine.json;{out}/process.json", "--load-filaments", f"{out}/filament.json", "--load-assemble-list", str(out / "assemble.json"),
          "--outputdir", str(out), "--export-3mf", dest.name], out / "project.log")
    shutil.copy(out / dest.name, dest)
    _run([exe, "--slice", "0", "--outputdir", str(out), "--export-3mf", "sliced.3mf", str(dest)], out / "slice.log")
    sliced = json.loads((out / "result.json").read_text())["sliced_plates"]
    assert len(sliced) == len(plates), f"プレートに載りきらず {len(sliced)} 枚になった"
    return [(n, p["total_predication"] / 60, sum(f["total_used_g"] for f in p["filaments"]), p["warning_message"]) for (n, _), p in zip(plates, sliced)]
