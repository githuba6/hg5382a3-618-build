import sys
sys.path.insert(0, "/tmp")
from fdt_parse import parse_fdt
import struct

BEGIN_NODE, END_NODE, PROP, NOP, END = 1, 2, 3, 4, 9

def build(src, dst, drop_props=("pinctrl-0", "pinctrl-names")):
    blob = open(src, "rb").read()
    nodes, hdr = parse_fdt(blob)
    tree = {"props": {}, "children": {}}
    for n in nodes:
        parts = [p for p in n["path"].split("/") if p]
        cur = tree
        for p in parts:
            cur = cur["children"].setdefault(p, {"props": {}, "children": {}})
        cur["props"] = dict(n["props"])
    # 1. add brcm,nand-bcm63138 to /periph/nand/compatible
    nand = tree["children"]["periph"]["children"]["nand"]
    vals = [x for x in nand["props"]["compatible"].split(b"\0") if x]
    if b"brcm,nand-bcm63138" not in vals:
        vals.insert(0, b"brcm,nand-bcm63138")
    nand["props"]["compatible"] = b"\0".join(vals) + b"\0"
    # 2. strip all pinctrl-* properties that reference /periph/pinctrl
    removed = [0]
    def strip(t):
        for k in drop_props:
            if k in t["props"]:
                del t["props"][k]
                removed[0] += 1
        for c in t["children"].values():
            strip(c)
    strip(tree)
    strings = bytearray(); smap = {}
    def soff(s):
        b = s.encode("utf-8") + bytes([0])
        if b not in smap:
            smap[b] = len(strings); strings.extend(b)
        return smap[b]
    def reg_tree(t):
        for k in t["props"]:
            soff(k)
        for c in t["children"].values():
            reg_tree(c)
    reg_tree(tree)
    def pad4(buf):
        while len(buf) % 4:
            buf.append(0)
    sb = bytearray()
    def emit(name, t):
        sb.extend(struct.pack(">I", BEGIN_NODE)); sb.extend(name.encode("utf-8") + bytes([0])); pad4(sb)
        for k, v in t["props"].items():
            sb.extend(struct.pack(">III", PROP, len(v), soff(k)))
            sb.extend(v); pad4(sb)
        for cn, ct in t["children"].items():
            emit(cn, ct)
        sb.extend(struct.pack(">I", END_NODE))
    emit("", tree)
    sb.extend(struct.pack(">I", END))
    off_struct = 56; off_strings = off_struct + len(sb); totalsize = off_strings + len(strings)
    hdrb = struct.pack(">10I", 0xd00dfeed, totalsize, off_struct, off_strings, 40, 17, 16, 0, len(strings), len(sb))
    out = bytearray(hdrb) + bytes(16) + sb + strings
    assert len(out) == totalsize
    open(dst, "wb").write(out)
    print("WROTE", dst, "len", len(out), "removed props", removed)
    chk, _ = parse_fdt(open(dst, "rb").read())
    for x in chk:
        if x["path"] == "/periph/nand":
            print("NAND compat=", x["props"]["compatible"])
            print("NAND pinctrl-0 present=", "pinctrl-0" in x["props"])

if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
