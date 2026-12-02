"""Read vendor_boot.img + dtbo.img from a Pixel inner image zip (in memory) and write each FDT blob to outdir.
Usage: python3 -I scripts/extract_dtb.py <image-*.zip> <outdir>
import sys, zipfile, struct, os
inner_zip, outdir = sys.argv[1], sys.argv[2]
FDT_MAGIC = 0xd00dfeed
def split_fdts(buf, prefix):
    n, off = 0, 0
    while off + 8 <= len(buf):
        magic, size = struct.unpack_from('>II', buf, off)
        if magic != FDT_MAGIC: break
        p = os.path.join(outdir, f'{prefix}{n}.dtb'); open(p, 'wb').write(buf[off:off+size])
        print(f'  {p}  size={size}'); n += 1; off += size
    return n
with zipfile.ZipFile(inner_zip) as z:
    vb = z.read('vendor_boot.img')
    magic = vb[:8]; hv, page, _, _, vr_size = struct.unpack_from('<5I', vb, 8)
    hdr_size, dtb_size = struct.unpack_from('<II', vb, 8 + 20 + 2048 + 4 + 16)
    print('vendor_boot', magic, 'header_version', hv, 'page', page, 'vendor_ramdisk_size', vr_size, 'header_size', hdr_size, 'dtb_size', dtb_size)
    al = lambda x: (x + page - 1) // page * page
    dtb_off = al(hdr_size) + al(vr_size)
    print('dtb blobs in vendor_boot:'); split_fdts(vb[dtb_off:dtb_off + dtb_size], 'vendor_boot_dtb')
    do = z.read('dtbo.img')
    m, total, hsz, esz, cnt, eoff = struct.unpack_from('>6I', do, 0)
    print(f'dtbo: magic=0x{m:x} total={total} entries={cnt}')
    for i in range(cnt):
        sz, off, id_, rev = struct.unpack_from('>4I', do, eoff + i * esz)
        p = os.path.join(outdir, f'dtbo{i}.dtbo'); open(p, 'wb').write(do[off:off+sz])
        print(f'  {p} size={sz} id=0x{id_:x} rev=0x{rev:x}')
