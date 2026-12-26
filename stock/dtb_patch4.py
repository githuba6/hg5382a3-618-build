import sys, struct
sys.path.insert(0, "/tmp")
from fdt_parse import parse_fdt

BEGIN_NODE, END_NODE, PROP, NOP, END = 1, 2, 3, 4, 9

def u32(*vals): return struct.pack(">%dI" % len(vals), *vals)
def u64(*vals): return struct.pack(">%dQ" % len(vals), *vals)
def s(x): return x.encode() + b"\0"
def slist(*xs): return b"".join(s(x) for x in xs)

def reg(*pairs): return b"".join(u64(a, sz) for a, sz in pairs)

def node(props=None, children=None):
    return {"props": props or {}, "children": children or {}}

def build_xrdp_node():
    mdio = node({
        "compatible": slist("brcm,bcm6856-mdio5"),
        "#address-cells": u32(1), "#size-cells": u32(0),
        "brcm,external-phy-mask": u32(0),
    }, {
        "ethernet-phy@1": node({"reg": u32(1), "phandle": u32(0x101)}),
        "ethernet-phy@2": node({"reg": u32(2), "phandle": u32(0x102)}),
        "ethernet-phy@3": node({"reg": u32(3), "phandle": u32(0x103)}),
        "ethernet-phy@7": node({
            "reg": u32(7), "phandle": u32(0x107),
            "reset-gpios": u32(0x43, 13, 1),
            "reset-assert-us": u32(100000),
            "reset-deassert-us": u32(50000),
        }),
    })
    def port(regv, label, phyh, mode, mac_last):
        return node({
            "reg": u32(regv), "label": s(label),
            "phy-handle": u32(phyh), "phy-mode": s(mode),
            "mac-address": bytes([0x6c,0x9e,0x7c,0x00,0x00,mac_last]),
        })
    ports = node({"#address-cells": u32(1), "#size-cells": u32(0)}, {
        "port@0": port(0, "eth3", 0x101, "gmii", 4),
        "port@1": port(1, "eth2", 0x102, "gmii", 3),
        "port@2": port(2, "eth1", 0x103, "gmii", 2),
        "port@5": port(5, "eth0", 0x107, "sgmii", 1),
    })
    return node({
        "compatible": slist("brcm,bcm6856-xrdp-enet"),
        "reg": reg(
            (0x82d00000, 0x100000),
            (0x82c00000, 0x080000),
            (0x82600000, 0x200000),
            (0xffb20100, 0x20),
            (0xff800500, 0x60),
            (0xff802060, 0x10),
            (0xff85a068, 0x4),
        ),
        "reg-names": slist("xrdp","bbh","sbpm-buf","bpcm","gpio","mdio5","mdio5-aux"),
        "interrupts": u32(128, 4),
        "status": s("okay"),
    }, {"mdio": mdio, "ports": ports})

def patch(src, dst):
    blob = open(src, "rb").read()
    nodes, hdr = parse_fdt(blob)
    tree = node()
    for n in nodes:
        cur = tree
        for p in [x for x in n["path"].split("/") if x]:
            cur = cur["children"].setdefault(p, node())
        cur["props"] = dict(n["props"])
    # add wp-not-connected to silence brcmnand status poll spam
    nand = tree["children"]["periph"]["children"]["nand"]
    nand["props"]["brcm,wp-not-connected"] = b""
    # add XRDP Ethernet node
    tree["children"]["ethernet@82d00000"] = build_xrdp_node()
    strings = bytearray(); smap = {}
    def soff(s):
        b = s.encode("utf-8") + bytes([0])
        if b not in smap:
            smap[b] = len(strings); strings.extend(b)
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
    print("WROTE", dst, "len", len(out), "nodes", len(chk))
    for x in chk:
        if x["path"].startswith("/ethernet@82d00000"):
            print("  ", x["path"], sorted(x["props"].keys()))

if __name__ == "__main__":
    patch(sys.argv[1], sys.argv[2])
