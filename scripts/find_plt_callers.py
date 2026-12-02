"""Find AArch64 BL/B call sites to PLT entries whose symbol matches a regex, in a stripped .so.
No disassembler needed. Reports the nearest preceding exported function (a hint only: internal
functions are not exported, so a large +offset means "somewhere after that export").

Usage: python3 -I scripts/find_plt_callers.py <lib.so> '<regex>'
Assumes the lld AArch64 PLT layout: 32-byte header, then 16-byte entries in .rela.plt order.
"""
import sys, struct, re, bisect, collections

def elf(path):
    b = open(path, 'rb').read()
    shoff, = struct.unpack_from('<Q', b, 0x28)
    shentsize, shnum, shstrndx = struct.unpack_from('<HHH', b, 0x3a)
    secs = []
    for i in range(shnum):
        name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIQQQQIIQQ', b, shoff + i * shentsize)
        secs.append(dict(name=name, type=typ, addr=addr, off=off, size=size, link=link, entsize=entsize))
    strtab = secs[shstrndx]
    for s in secs:
        e = b.index(b'\0', strtab['off'] + s['name']); s['name'] = b[strtab['off'] + s['name']:e].decode()
    return b, {s['name']: s for s in secs}, secs

def dynsyms(b, secs, secmap):
    ds = secmap['.dynsym']; st = secs[ds['link']]
    out = []
    for i in range(ds['size'] // 24):
        nm, info, other, shndx, val, size = struct.unpack_from('<IBBHQQ', b, ds['off'] + 24 * i)
        e = b.index(b'\0', st['off'] + nm); out.append((b[st['off'] + nm:e].decode(), info & 0xf, shndx, val))
    return out

def main(path, pattern):
    b, sm, secs = elf(path)
    syms = dynsyms(b, secs, sm)
    rp = sm['.rela.plt']
    plt_names = [syms[struct.unpack_from('<QQq', b, rp['off'] + 24 * i)[1] >> 32][0] for i in range(rp['size'] // 24)]
    plt = sm['.plt']['addr']
    want = re.compile(pattern)
    targets = {plt + 32 + 16 * i: n for i, n in enumerate(plt_names) if want.search(n)}
    funcs = sorted((v, n) for n, t, sh, v in syms if t == 2 and sh != 0)  # STT_FUNC, defined
    fa = [v for v, _ in funcs]
    tx = sm['.text']; delta = tx['addr'] - tx['off']
    words = struct.unpack_from('<%dI' % (tx['size'] // 4), b, tx['off'])
    res = collections.defaultdict(list)
    for i, w in enumerate(words):
        op = w >> 26
        if op not in (0b100101, 0b000101): continue
        imm = w & 0x3ffffff
        if imm & 0x2000000: imm -= 0x4000000
        pc = tx['off'] + 4 * i + delta; t = pc + imm * 4
        if t in targets:
            j = bisect.bisect_right(fa, pc) - 1
            res[targets[t]].append((pc, funcs[j][1] if j >= 0 else '?', pc - funcs[j][0] if j >= 0 else 0, 'BL' if op == 0b100101 else 'B'))
    for n in sorted(targets.values()):
        v = res.get(n, [])
        print(f'--- {n}  ({len(v)} call sites)')
        for pc, f, off, k in v[:10]:
            print(f'    {k} at 0x{pc:x}  nearest export before: {f} (+0x{off:x})')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
