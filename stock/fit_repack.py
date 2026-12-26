import struct,hashlib,sys,os
sys.path.insert(0,'/tmp')
from fdt_parse import parse_fdt
ORIG=os.environ.get('FIT_ORIG','/tmp/hg_bootfs2_full.bin')
KERNEL_POS=0x319ae8
def patch_fit(new_kernel, out='/tmp/bootfs2_new.bin', dtb=None):
    orig=open(ORIG,'rb').read()
    nodes,hdr=parse_fdt(orig)
    props={n['path']:n['props'] for n in nodes}
    if dtb is None:
        p=struct.unpack('>I',props['/images/fdt_968560REF']['data-position'])[0]
        sz=struct.unpack('>I',props['/images/fdt_968560REF']['data-size'])[0]
        dtb=orig[p:p+sz]
    # find exact byte offsets of the 4 properties in FDT struct
    buf=bytearray(orig[:KERNEL_POS])
    so=hdr['off_struct']; ss=hdr['off_strings']; strings=orig[ss:ss+hdr['size_strings']]
    pos=so; stack=[]; targets={}
    def sname(off):
        e=strings.find(bytes([0]),off); return strings[off:e].decode()
    while pos < so+hdr['size_struct']:
        tok=struct.unpack_from('>I',orig,pos)[0]; pos+=4
        if tok==1:
            e=orig.find(bytes([0]),pos); name=orig[pos:e].decode(); pos=((e+1+3)//4)*4
            stack.append(name)
        elif tok==2: stack.pop()
        elif tok==3:
            ln,noff=struct.unpack_from('>II',orig,pos); pos+=8
            path=('/' + '/'.join(stack[1:])) if len(stack)>1 else ''
            key=sname(noff)
            if (path,key) in [('/images/kernel','data-size'),('/images/kernel/hash-1','value'),('/images/fdt_968560REF','data-position'),('/images/fdt_968560REF','data-size'),('/images/fdt_968560REF/hash-1','value')]:
                targets[(path,key)]=pos
            pos+=((ln+3)//4)*4
        elif tok==9: break
    assert len(targets)==5, targets
    dtb_pos=(KERNEL_POS+len(new_kernel)+3)//4*4
    totalsize=dtb_pos+len(dtb)
    assert totalsize<=0x7e3e58, ('too large',totalsize,0x7e3e58)
    # patch header totalsize
    struct.pack_into('>I',buf,4,totalsize)
    # patch kernel data-size, kernel hash, fdt_968560REF data-position
    struct.pack_into('>I',buf,targets[('/images/kernel','data-size')],len(new_kernel))
    buf[targets[('/images/kernel/hash-1','value')]:targets[('/images/kernel/hash-1','value')]+32]=hashlib.sha256(new_kernel).digest()
    struct.pack_into('>I',buf,targets[('/images/fdt_968560REF','data-position')],dtb_pos)
    if dtb: struct.pack_into('>I',buf,targets[('/images/fdt_968560REF','data-size')],len(dtb))
    buf[targets[('/images/fdt_968560REF/hash-1','value')]:targets[('/images/fdt_968560REF/hash-1','value')]+32]=hashlib.sha256(dtb).digest()
    outb=bytearray(buf)+new_kernel
    while len(outb)<dtb_pos: outb.append(0)
    outb.extend(dtb)
    open(out,'wb').write(outb)
    return len(outb),totalsize
if __name__=='__main__':
    k=open('/tmp/fit_kernel.bin','rb').read() if len(sys.argv)<2 else open(sys.argv[1],'rb').read()
    out=sys.argv[2] if len(sys.argv)>2 else '/tmp/bootfs2_new.bin'
    dtbp=os.environ.get('FIT_DTB')
    dtb=open(dtbp,'rb').read() if dtbp else None
    n,sz=patch_fit(k,out=out,dtb=dtb)
    print('WROTE',out,'len',n,'totalsize',hex(sz))
    fit=open(out,'rb').read();nodes,h=parse_fdt(fit);d={x['path']:x['props'] for x in nodes}
    for name in ['atf','uboot','fdt_uboot','kernel','fdt_968560REF']:
        p=struct.unpack('>I',d['/images/'+name]['data-position'])[0]; s=struct.unpack('>I',d['/images/'+name]['data-size'])[0]
        calc=hashlib.sha256(fit[p:p+s]).hexdigest(); exp=d['/images/'+name+'/hash-1']['value'].hex()
        print(name,'pos',hex(p),'size',s,'sha256', 'OK' if calc==exp else 'MISMATCH')
