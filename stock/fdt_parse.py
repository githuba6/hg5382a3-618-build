import struct,sys
BEGIN_NODE, END_NODE, PROP, NOP, END = 1,2,3,4,9
def parse_fdt(blob):
    magic,totalsize,off_struct,off_strings,off_rsv,ver,lastver,cpuid,size_strings,size_struct = struct.unpack_from('>10I', blob, 0)
    assert magic == 0xd00dfeed, hex(magic)
    strings = blob[off_strings:off_strings+size_strings]
    def sname(off):
        e = strings.find(bytes([0]), off)
        return strings[off:e].decode('utf-8','replace')
    pos = off_struct; stack = []; nodes = []
    while pos < off_struct + size_struct:
        tok = struct.unpack_from('>I', blob, pos)[0]; pos += 4
        if tok == BEGIN_NODE:
            e = blob.find(bytes([0]), pos)
            name = blob[pos:e].decode('utf-8','replace')
            pos = ((e+1+3)//4)*4
            node = {'path': ('' if not stack else '/' + '/'.join(stack[1:] + [name])), 'props':{}}
            nodes.append(node); stack.append(name)
        elif tok == END_NODE:
            if len(stack) > 1: stack.pop()
        elif tok == PROP:
            ln,noff = struct.unpack_from('>II', blob, pos); pos += 8
            data = blob[pos:pos+ln]; pos = ((pos+ln+3)//4)*4
            nodes[-1]['props'][sname(noff)] = data
        elif tok == NOP:
            pass
        elif tok == END:
            break
        else:
            raise ValueError('bad token %d at %d'%(tok,pos))
    return nodes, dict(magic=magic,totalsize=totalsize,off_struct=off_struct,off_strings=off_strings,size_struct=size_struct,size_strings=size_strings)
def fmt(d):
    if len(d)<=8 and all(b==0 or 32<=b<127 for b in d):
        return repr(d.decode('ascii','replace'))
    return d.hex()
if __name__=='__main__':
    path=sys.argv[1]; off=int(sys.argv[2],0) if len(sys.argv)>2 else 0
    blob=open(path,'rb').read()[off:]
    nodes,hdr=parse_fdt(blob)
    print('HDR',hdr)
    for n in nodes:
        print('NODE',n['path'])
        for k,v in n['props'].items():
            print('   ',k,'=',fmt(v))
