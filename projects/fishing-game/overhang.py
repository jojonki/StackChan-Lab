"""0.2 mm の層ごとに、下の層に載っていない部分(宙に浮く所)を探す。"""
import sys
import numpy as np
from build import parts

def scan(m, lh=0.2, island=0.05, reach=1.5):
    out, prev = [], None
    for z in np.arange(lh / 2, m.bounding_box()[5], lh):
        cs = m.slice(float(z)).offset(-0.03).offset(0.03)
        if prev is not None:
            for c in cs.decompose():
                if c.area() > island and (c ^ prev).area() < 1e-3: out.append(("島", round(float(z), 1), np.round(c.bounds(), 1).tolist(), round(c.area(), 2)))
            far = (cs - prev.offset(reach)).area()  # 1 層で reach mm 以上張り出す
            if far > 0.5: out.append(("張り出し", round(float(z), 1), np.round((cs - prev.offset(reach)).bounds(), 1).tolist(), round(far, 1)))
        prev = cs
    return out

if __name__ == "__main__":
    for k, m in parts().items():
        if len(sys.argv) > 1 and k not in sys.argv[1:]: continue
        r = scan(m); print(k, len(r)); [print("  ", *x) for x in r[:14]]
