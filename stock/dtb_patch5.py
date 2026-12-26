import sys, struct
sys.path.insert(0, "/tmp")
from fdt_parse import parse_fdt
BEGIN_NODE, END_NODE, PROP, NOP, END = 1, 2, 3, 4, 9

def drop(src, dst, path="/ethernet@82d00000/mdio/ethernet-phy@7", keys=("reset-gpios","reset-assert-us","reset-deassert-us")):
    blob = open(src, "rb").read()
    nodes, hdr = parse_fdt(blob)
    tree = {"props": {}, "children": {}}
    for n in nodes:
        cur = tree
        for p in [x for x in n["path"].split("/") if x]:
            cur = cur["children"].setdefault(p, {"props": {}, "children": {}})
        cur["props"] = dict(n["props"])
    cur = tree
    for p in path.split("/"):
        if p: cur = cur["children"][p]
    for k in keys: cur["props"].pop(k, None)
    strings = bytearray(); smap = {}
    def soff(s):
        b = s.encode("utf-8") + bytes([0])
        if b not in smap: smap[b] = len(strings); strings.extend(b)
        return smap[b]
    def reg_tree(t):
        for k in t["props"]: soff(k)
        for c in t["children"].values(): reg_tree(c)
    reg_tree(tree)
    def pad4(buf):
        while len(buf) % 4: buf.append(0)
    sb = bytearray()
    def emit(name, t):
        sb.extend(struct.pack(">I", BEGIN_NODE)); sb.extend(name.encode("utf-8") + bytes([0])); pad4(sb)
        for k, v in t["props"].items():
            sb.extend(struct.pack(">III", PROP, len(v), soff(k)))
            sb.extend(v); pad4(sb)
        for cn, ct in t["children"].items(): emit(cn, ct)
        sb.extend(struct.pack(">I", END_NODE))
    emit("", tree)
    sb.extend(struct.pack(">I", END))
    off_struct = 56; off_strings = off_struct + len(sb); totalsize = off_strings + len(strings)
    hdrb = struct.pack(">10I", 0xd00dfeed, totalsize, off_struct, off_strings, 40, 17, 16, 0, len(strings), len(sb))
    out = bytearray(hdrb) + bytes(16) + sb + strings
    assert len(out) == totalsize
    open(dst, "wb").write(out)
    chk, _ = parse_fdt(open(dst, "rb").read())
    print("WROTE", dst, "len", len(out))
    for x in chk:
        if x["path"] == path: print("PHY7 props", sorted(x["props"].keys()))

if __name__ == "__main__":
    drop(sys.argv[1], sys.argv[2])
