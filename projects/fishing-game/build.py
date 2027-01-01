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
MACHINE = "Bambu Lab P1S 0.4 nozzle"
PLA, PLA_PLUS = "Generic PLA", "eSUN PLA+ @BBL X1C"  # どちらも P1S 対応・220℃。PLA+ のほうが吐出が速い
STANDARD, DRAFT = "0.20mm Standard @BBL X1C", "0.28mm Extra Draft @BBL X1C"

STRONG = {"wall_loops": "4", "sparse_infill_density": "40%", "sparse_infill_pattern": "gyroid"}
LIGHT = {"wall_loops": "2", "sparse_infill_density": "10%", "sparse_infill_pattern": "lightning"}
PLATES = [
    ("1 さおと いかり", [("rod", 1, STRONG), ("hanger", 2, STRONG)]),
    ("2 船", [("boat", 1, LIGHT)]),
    ("3 魚・たこ・くじら", [("fish", 1, LIGHT), ("octopus", 1, LIGHT), ("whale", 1, LIGHT)]),
    ("4 長靴・宝箱・いけす", [("boot", 1, LIGHT), ("chest", 1, LIGHT), ("tank", 1, LIGHT)]),
    ("5 予備のさお(ゆるめ・きつめ)", [("rod_loose", 1, STRONG), ("rod_tight", 1, STRONG)]),
]
# 長靴と予備を除いて 1 枚にまとめた時短版。層は 0.28 mm、寸法が大事なさおといかりだけ 0.2 mm
FINE = {**STRONG, "layer_height": "0.2"}
ONE = [("1 枚にまとめた時短版", [("rod", 1, FINE), ("hanger", 1, FINE)] +
        [(k, 1, LIGHT) for k in ("boat", "tank", "fish", "octopus", "whale", "chest")])]
PROJECTS = {"stackchan-fishing-game": (STANDARD, PLA, PLATES), "stackchan-fishing-game-1plate": (DRAFT, PLA_PLUS, ONE)}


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
    for name, (process, filament, plates) in PROJECTS.items():
        project(name, process, filament, plates)


def project(name, process, filament, plate_list):
    out, dest = OUT / name, HERE / "print" / f"{name}.3mf"
    out.mkdir()
    for kind, preset in (("machine", MACHINE), ("process", process), ("filament", filament)):
        d = flatten(kind, preset)
        d["from"] = "system"
        if kind == "process": d["curr_bed_type"] = "Textured PEI Plate"
        (out / f"{kind}.json").write_text(json.dumps(d, ensure_ascii=False))
    print(dest.name)
    plates = [{"plate_name": n, "need_arrange": True, "plate_params": {"curr_bed_type": "Textured PEI Plate"},
               "objects": [{"path": str(STL / f"{k}.stl"), "count": c, "filaments": [1] * c, "print_params": pp} for k, c, pp in objs]}
              for n, objs in plate_list]
    (out / "assemble.json").write_text(json.dumps({"plates": plates}, ensure_ascii=False, indent=1))
    exe = str(APP / "MacOS/BambuStudio")
    run([exe, "--load-settings", f"{out}/machine.json;{out}/process.json", "--load-filaments", f"{out}/filament.json",
         "--load-assemble-list", str(out / "assemble.json"), "--outputdir", str(out), "--export-3mf", dest.name], out / "project.log")
    shutil.copy(out / dest.name, dest)
    # 渡すファイルそのものを開き直してスライスする
    run([exe, "--slice", "0", "--outputdir", str(out), "--export-3mf", "sliced.3mf", str(dest)], out / "slice.log")
    sliced = json.loads((out / "result.json").read_text())["sliced_plates"]
    assert len(sliced) == len(plate_list), "プレートに載りきらず、枚数が増えた"
    for p, (name, _) in zip(sliced, plate_list):
        g = sum(f["total_used_g"] for f in p["filaments"])
        print(f"  {name}: 約 {p['total_predication'] / 60:.0f} 分、{g:.0f} g  {p['warning_message'] or '警告なし'}")


def run(cmd, log):
    r = subprocess.run(cmd + ["--debug", "2"], capture_output=True, text=True)
    log.write_text(r.stdout + r.stderr)
    if r.returncode:
        print("Bambu Studio エラー", r.returncode, (r.stdout + r.stderr)[-2000:]); sys.exit(1)


if __name__ == "__main__":
    main()
