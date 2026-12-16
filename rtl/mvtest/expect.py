import sys, zlib, numpy as np
d = np.frombuffer(open("backup/flash_origine.bin","rb").read()[1261568:], np.uint8); open("rtl/build/sim/flash.bin","wb").write(d[:262144].tobytes())
s, x = 0x1234, []
for _ in range(1024): x.append(np.int8(np.uint8(s >> 8))); s = (s * 25173 + 13849) & 0xFFFF
x = np.array(x, np.int64)
for rows, g in ((704, 8), (256, 22)):
    b = d[:rows * g * 17].reshape(rows, g, 17); n = np.stack((b[..., :16] >> 4, b[..., :16] & 15), -1).reshape(rows, g, 32).astype(np.int64); n -= 16 * (n > 7)
    y = ((n * x[:32 * g].reshape(g, 32)).sum(-1) * b[..., 16].astype(np.int8).astype(np.int64)).sum(-1)
    print("%08X" % zlib.crc32(y.astype("<i4").tobytes()), "y min/max", y.min(), y.max())
