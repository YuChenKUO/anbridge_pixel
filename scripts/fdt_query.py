"""Minimal FDT parser (no dtc needed). Usage: fdt_query.py <file.dtb> [mode]
Prints: the Mali node; every node with an 'iommus' property (resolved); sysmmu/s2mpu nodes; nodes mentioning g3d."""
import sys, struct
def parse(buf):
    magic, tot, off_s, off_str, off_map, ver = struct.unpack_from('>6I', buf, 0)
    assert magic == 0xd00dfeed
    def s(o): e = buf.index(b'\0', off_str + o); return buf[off_str + o:e].decode()
    p = off_s; stack = []; nodes = []
    while True:
        tok = struct.unpack_from('>I', buf, p)[0]; p += 4
        if tok == 1:
            e = buf.index(b'\0', p); name = buf[p:e].decode(); p = (e + 4) & ~3
            n = {'name': name, 'path': '/'.join([x['name'] for x in stack] + [name]) or '/', 'props': {}}
            stack.append(n); nodes.append(n)
        elif tok == 2: stack.pop()
        elif tok == 3:
            ln, no = struct.unpack_from('>II', buf, p); p += 8
            stack[-1]['props'][s(no)] = buf[p:p + ln]; p = (p + ln + 3) & ~3
        elif tok == 4: continue
        elif tok == 9: break
    return nodes
def fmt(k, v):
    if v and v[-1:] == b'\0' and all(32 <= c < 127 or c == 0 for c in v):
        return ' | '.join(x.decode() for x in v.split(b'\0')[:-1])
    if len(v) % 4 == 0 and v: return '<' + ' '.join('0x%x' % x for x in struct.unpack('>%dI' % (len(v)//4), v)) + '>'
    return v.hex()
buf = open(sys.argv[1], 'rb').read(); nodes = parse(buf)
ph = {struct.unpack('>I', n['props'][k])[0]: n['path'] for n in nodes for k in ('phandle', 'linux,phandle') if k in n['props']}
def u32s(v): return struct.unpack('>%dI' % (len(v)//4), v)
print('model:', fmt('', nodes[0]['props'].get('model', b'')), '| compatible:', fmt('', nodes[0]['props'].get('compatible', b'')))
print('\n### Mali node(s)')
for n in nodes:
    c = n['props'].get('compatible', b'')
    if b'mali' in c or n['name'].startswith('mali'):
        print(n['path'])
        for k, v in n['props'].items():
            extra = ''
            if k in ('iommus', 'power-domains', 's2mpus', 'samsung,iommu', 'sysmmu', 'memory-region') :
                extra = '  -> ' + ', '.join(ph.get(x, '?') for x in u32s(v) if x in ph)
            print(f'   {k} = {fmt(k, v)[:200]}{extra}')
print('\n### all nodes with an iommus property')
for n in nodes:
    if 'iommus' in n['props']:
        tg = [ph.get(x, hex(x)) for x in u32s(n['props']['iommus'])]
        print(f'   {n["path"]}  ->  {", ".join(t.split("/")[-1] for t in tg)}')
print('\n### sysmmu / s2mpu nodes (name, compatible, reg, status)')
for n in nodes:
    if 'sysmmu' in n['name'] or 's2mpu' in n['name']:
        pr = n['props']
        print(f'   {n["name"]:28} {fmt("", pr.get("compatible", b""))[:40]:40} reg={fmt("", pr.get("reg", b""))[:40]} status={fmt("", pr.get("status", b"")) or "-"}')
print('\n### anything mentioning g3d (node names or string props)')
for n in nodes:
    hits = [k for k, v in n['props'].items() if b'g3d' in v.lower()]
    if 'g3d' in n['name'].lower() or hits: print('   ', n['path'], hits[:5])
