import json, socket, os, urllib.parse

NB = [[-1] * 4 for _ in range(32)]
JM = [[-1] * 4 for _ in range(32)]
for s in range(32):
    r, f = s >> 2, (s & 3) * 2 | (s >> 2 & 1)
    for d, (dr, df) in enumerate(((1, -1), (1, 1), (-1, -1), (-1, 1))):
        a, b = r + dr, f + df
        if 0 <= a < 8 and 0 <= b < 8:
            NB[s][d] = a * 4 + (b >> 1)
            a, b = a + dr, b + df
            if 0 <= a < 8 and 0 <= b < 8:
                JM[s][d] = a * 4 + (b >> 1)
FB, FW, AD = (0, 1), (2, 3), (0, 1, 2, 3)
GL = {"b": 0xF0000000, "w": 15}


def fil(s):
    return (s & 3) * 2 | (s >> 2 & 1)


def txt(m):
    return "".join(chr(97 + fil(s)) + str((s >> 2) + 1) for s in m[0])


def gen(bs, ws, ks, side, q):
    us, th = (bs, ws) if side == "b" else (ws, bs)
    occ = us | th
    out = []
    p = us
    while p:
        b = p & -p
        p ^= b
        s = b.bit_length() - 1
        ds = AD if ks & b else (FB if side == "b" else FW)
        for d in ds:
            m = NB[s][d]
            if m < 0 or not th >> m & 1:
                continue
            l = JM[s][d]
            if l < 0 or occ >> l & 1:
                continue
            wk(th & ~(1 << m), occ & ~b & ~(1 << m) | 1 << l, ks & ~b, side, l, ds, 1, [s], out, b, 1)
    if out or q >= 40:
        return out
    p = us
    while p:
        b = p & -p
        p ^= b
        s = b.bit_length() - 1
        ds = AD if ks & b else (FB if side == "b" else FW)
        for d in ds:
            t = NB[s][d]
            if t >= 0 and not occ >> t & 1:
                out.append(([s, t], 0, not ks & b and bool(1 << t & GL[side])))
    return out


def wk(th, occ, ks, side, l, ds, c, path, out, b, mb):
    path.append(l)
    if not ks & b and 1 << l & GL[side]:
        out.append((path[:], c, True))
        path.pop()
        return
    a = 0
    for d in ds:
        m = NB[l][d]
        if m < 0 or not th >> m & 1:
            continue
        ll = JM[l][d]
        if ll < 0 or occ >> ll & 1:
            continue
        a = 1
        wk(th & ~(1 << m), occ & ~(1 << m) | 1 << ll, ks, side, ll, ds, c + 1, path, out, b, 1 << m)
    if not a:
        out.append((path[:], c, False))
    path.pop()


def put(bs, ws, ks, side, m):
    p, c, k = m
    if side == "b":
        bs, t = bs & ~(1 << p[0]) | 1 << p[-1], ws
    else:
        ws, t = ws & ~(1 << p[0]) | 1 << p[-1], bs
    for i in range(1, len(p)):
        x = 1 << ((p[i] + p[i - 1]) >> 1)
        if t & x:
            if side == "b":
                ws &= ~x
            else:
                bs &= ~x
            ks &= ~x
    ks &= ~(1 << p[0])
    if k:
        ks |= 1 << p[-1]
    return bs, ws, ks


P = [100 + (s >> 2) * 7 + (8 if s >> 2 == 2 else 0) + (14 if s >> 2 == 7 else 0)
     + (6 if fil(s) in (2, 5) else 0) for s in range(32)]
Q = [100 + (7 - s >> 2) * 7 + (8 if 7 - s >> 2 == 2 else 0) + (14 if s >> 2 == 0 else 0)
     + (6 if fil(s) in (2, 5) else 0) for s in range(32)]
K = [150 + min(s >> 2, 7 - s >> 2) * 14 + (6 if 1 < s >> 2 < 6 else 0) for s in range(32)]
MW = 99000


def ev(bs, ws, ks, side):
    v = n = 0
    p = bs
    while p:
        b = p & -p
        p ^= b
        s = b.bit_length() - 1
        v += K[s] if ks & b else P[s]
        n += 1
    p = ws
    while p:
        b = p & -p
        p ^= b
        s = b.bit_length() - 1
        v -= K[31 - s] if ks & b else Q[s]
        n += 1
    v += (24 - n) * (2 if v > 0 else -2)
    return v if side == "b" else -v


NODES = [0]
TOP = [0]


class Stop(Exception):
    pass


def order(bs, ws, ks, side, mv, tt, kil, ply):
    out = []
    for m in mv:
        s = m[1] * 40 + (20 if m[2] else 0)
        if tt and m[0] == tt:
            s += 5000
        elif m[1] == 0:
            s += kil.get((m[0][0], m[0][-1]), 0)
        out.append((-s, m))
    out.sort()
    return [m for _, m in out]


def sr(bs, ws, ks, side, q, g, ply, d, a, b, tt, kil, hist):
    NODES[0] += 1
    if NODES[0] > TOP[0]:
        raise Stop
    mv = gen(bs, ws, ks, side, q)
    if not mv:
        return -MW + ply
    if q >= 40 or g > 400:
        return 0
    if d <= 0 and not mv[0][1]:
        return ev(bs, ws, ks, side)
    k = (bs, ws, ks, side, q >= 40)
    e = tt.get(k)
    if e and e[0] >= d:
        if e[2] == 1:
            return e[1]
        if e[2] == 2 and e[1] >= b:
            return e[1]
        if e[2] == 3 and e[1] <= a:
            return e[1]
    if e and e[3]:
        tm = e[3]
    else:
        tm = None
    best = -MW - 1
    bs0 = a
    for i, m in enumerate(order(bs, ws, ks, side, mv, tm, kil, ply)):
        t = put(bs, ws, ks, side, m)
        if i == 0:
            v = -sr(t[0], t[1], t[2], "w" if side == "b" else "b", 0 if m[1] else q + 1, g + 1, ply + 1, d - 1, -b, -a, tt, kil, hist)
        else:
            v = -sr(t[0], t[1], t[2], "w" if side == "b" else "b", 0 if m[1] else q + 1, g + 1, ply + 1, d - 1, -a - 1, -a, tt, kil, hist)
            if a < v < b:
                v = -sr(t[0], t[1], t[2], "w" if side == "b" else "b", 0 if m[1] else q + 1, g + 1, ply + 1, d - 1, -b, -v, tt, kil, hist)
        if v > best:
            best, bm = v, m[0]
        if best > a:
            a = best
        if a >= b:
            if not m[1]:
                kil[(m[0][0], m[0][-1])] = 40 + d * d
            break
    f = 1 if best > bs0 and best < b else 2 if best >= b else 3
    tt[k] = (d, best, f, bm)
    return best


def pick(bs, ws, ks, side, q, g, budget):
    NODES[0] = 0
    TOP[0] = budget
    mv = gen(bs, ws, ks, side, q)
    if len(mv) < 2:
        return mv[0] if mv else None
    tt = {}
    kil = {}
    hist = {}
    best = mv[0]
    tm = None
    for d in range(1, 60):
        v = -MW - 1
        try:
            for i, m in enumerate(order(bs, ws, ks, side, mv, tm, kil, 0)):
                t = put(bs, ws, ks, side, m)
                if i:
                    x = -sr(t[0], t[1], t[2], "w" if side == "b" else "b", 0 if m[1] else q + 1, g + 1, 1, d - 1,
                           -v, -v + 1, tt, kil, hist)
                    if v < x < MW:
                        x = -sr(t[0], t[1], t[2], "w" if side == "b" else "b", 0 if m[1] else q + 1, g + 1, 1, d - 1,
                               -MW, -v, tt, kil, hist)
                else:
                    x = -sr(t[0], t[1], t[2], "w" if side == "b" else "b", 0 if m[1] else q + 1, g + 1, 1, d - 1,
                           -MW, MW, tt, kil, hist)
                if x > v:
                    v, best = x, m
                    tm = m[0]
        except Stop:
            return best
        if v > MW - 500 or v < -MW + 500:
            break
    return best


def post(rq, f, path, body):
    d = json.dumps(body).encode()
    rq.sendall(b"POST " + path.encode() + b" HTTP/1.1\r\nHost: h\r\nContent-Type: application/json\r\nConnection: keep-alive\r\nContent-Length: " + str(len(d)).encode() + b"\r\n\r\n" + d)
    f.readline()
    n = 0
    while True:
        h = f.readline()
        if not h or h == b"\r\n":
            break
        if h[:15].lower() == b"content-length:":
            n = int(h[15:])
    return json.loads(f.read(n))


def main():
    u = urllib.parse.urlsplit(os.environ["MAKEFUN_ENV_URL"])
    rq = socket.create_connection((u.hostname, u.port or 80))
    f = rq.makefile("rb")
    while True:
        a = post(rq, f, u.path + "/game", {})
        if a["status"] == "done":
            return
        while a["status"] == "your_move":
            sq, side, q = a["position"].split()
            bs = ws = ks = 0
            for i, c in enumerate(sq):
                if c in "bB":
                    bs |= 1 << i
                if c in "wW":
                    ws |= 1 << i
                if c in "BW":
                    ks |= 1 << i
            ply = a["plies"]
            n = 60000
            if ply > 26:
                n = 36000
            if ply > 60:
                n = 20000
            if int(q) > 12:
                n = min(n, 24000)
            a = post(rq, f, u.path + "/move", {"game": a["game"], "move": txt(pick(bs, ws, ks, side, int(q), ply, n))})


main()
