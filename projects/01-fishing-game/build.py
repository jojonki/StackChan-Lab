"""STL と Bambu Studio のプロジェクト(3MF)を作り、全プレートをスライスして確かめる。"""
import json, shutil, subprocess, sys
from pathlib import Path
import numpy as np
import trimesh
import design as D

HERE = Path(__file__).parent
OUT, STL = HERE / "out", HERE / "print" / "stl"
APP = Path("/Applications/BambuStudio.app/Contents")
PROFILES = APP / "Resources/profiles/BBL"
MACHINE, PROCESS, FILAMENT = "Bambu Lab P1S 0.4 nozzle", "0.20mm Standard @BBL X1C", "Generic PLA"
PROJECT = HERE / "print" / "stackchan-fishing-game.3mf"

STRONG = {"wall_loops": "4", "sparse_infill_density": "40%", "sparse_infill_pattern": "gyroid"}
LIGHT = {"wall_loops": "2", "sparse_infill_density": "10%", "sparse_infill_pattern": "lightning"}
PLATES = [
    ("1 さおと いかり", [("rod", 1, STRONG), ("hanger", 2, STRONG)]),
    ("2 船", [("boat", 1, LIGHT)]),
    ("3 魚・たこ・くじら", [("fish", 1, LIGHT), ("octopus", 1, LIGHT), ("whale", 1, LIGHT)]),
    ("4 長靴・宝箱・いけす", [("boot", 1, LIGHT), ("chest", 1, LIGHT), ("tank", 1, LIGHT)]),
    ("5 予備のさお(ゆるめ・きつめ)", [("rod_loose", 1, STRONG), ("rod_tight", 1, STRONG)]),
]


def parts():
    p = {"rod": D.rod(), "rod_loose": D.rod(-0.15, 1), "rod_tight": D.rod(0.10, 2),
         "hanger": D.hanger().rotate((90, 0, 0)), "boat": D.boat(), "tank": D.tank()}
    p.update({k: f() for k, f in D.CATCHES.items()})
    return {k: m.translate((0, 0, -m.bounding_box()[2])) for k, m in p.items()}


def flatten(kind, name):
    d = json.loads((PROFILES / kind / f"{name}.json").read_text())
    base = flatten(kind, d["inherits"]) if d.get("inherits") else {}
    for inc in d.get("include", []):
        base.update({k: v for k, v in flatten(kind, inc).items() if k not in ("name", "type", "instantiation")})
    base.update(d)
    base.pop("inherits", None)
    return base


def main():
    shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir(); STL.mkdir(parents=True, exist_ok=True)
    for k, m in parts().items():
        me = m.simplify(0.01).to_mesh()
        t = trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts))
        t.export(STL / f"{k}.stl")
        t = trimesh.load(STL / f"{k}.stl")  # STL で頂点がまとまったあとも閉じているか
        n = np.unique(np.sort(t.edges, axis=1), axis=0, return_counts=True)[1]
        assert not (n % 2).any(), f"{k}: 面に穴がある"
    for kind, name in (("machine", MACHINE), ("process", PROCESS), ("filament", FILAMENT)):
        d = flatten(kind, name)
        d["from"] = "system"
        if kind == "process": d["curr_bed_type"] = "Textured PEI Plate"
        (OUT / f"{kind}.json").write_text(json.dumps(d, ensure_ascii=False))
    plates = [{"plate_name": n, "need_arrange": True, "plate_params": {"curr_bed_type": "Textured PEI Plate"},
               "objects": [{"path": str(STL / f"{k}.stl"), "count": c, "filaments": [1] * c, "print_params": pp} for k, c, pp in objs]}
              for n, objs in PLATES]
    (OUT / "assemble.json").write_text(json.dumps({"plates": plates}, ensure_ascii=False, indent=1))
    exe = str(APP / "MacOS/BambuStudio")
    run([exe, "--load-settings", f"{OUT}/machine.json;{OUT}/process.json", "--load-filaments", f"{OUT}/filament.json",
         "--load-assemble-list", str(OUT / "assemble.json"), "--outputdir", str(OUT), "--export-3mf", PROJECT.name], "project.log")
    shutil.copy(OUT / PROJECT.name, PROJECT)
    # 渡すファイルそのものを開き直してスライスする
    run([exe, "--slice", "0", "--outputdir", str(OUT), "--export-3mf", "sliced.3mf", str(PROJECT)], "slice.log")
    for p, (name, _) in zip(json.loads((OUT / "result.json").read_text())["sliced_plates"], PLATES):
        g = sum(f["total_used_g"] for f in p["filaments"])
        print(f"{name}: 約 {p['main_predication'] / 60:.0f} 分、{g:.0f} g  {p['warning_message'] or '警告なし'}")


def run(cmd, log):
    r = subprocess.run(cmd + ["--debug", "2"], capture_output=True, text=True)
    (OUT / log).write_text(r.stdout + r.stderr)
    if r.returncode:
        print("Bambu Studio エラー", r.returncode, (r.stdout + r.stderr)[-2000:]); sys.exit(1)


if __name__ == "__main__":
    main()
