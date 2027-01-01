"""印刷の向きで、下の層に載っていない部分(宙に浮く所)を探す。"""
import sys
import numpy as np
import design as D

def scan(m, lh=0.2, island=0.05, reach=1.2):
    out, prev = [], None
    for z in np.arange(lh / 2, m.bounding_box()[5], lh):
        cs = m.slice(float(z)).offset(-0.03).offset(0.03)
        if prev is not None:
            for c in cs.decompose():
                if c.area() > island and (c ^ prev).area() < 1e-3: out.append(("島", round(float(z), 1), np.round(c.bounds(), 1).tolist(), round(c.area(), 1)))
            far = cs - prev.offset(reach)
            if far.area() > 1.0: out.append(("張り出し", round(float(z), 1), np.round(far.bounds(), 1).tolist(), round(far.area(), 1)))
        prev = cs
    return out

if __name__ == "__main__":
    for k in sys.argv[1:] or D.PRINT:
        r = scan(D.printable(k)); base = D.printable(k).slice(0.1).area()
        print(k, f"接地 {base:.0f} mm2", len(r) or "問題なし"); [print("   ", *x) for x in r[:8]]
