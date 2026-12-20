# classFile.py
# Made by Ring0 at 2026-12-20
# Updated at 2026-12-20

import struct
class Method:
    __slots__ = ('cls', 'name', 'desc', 'flags', 'code', 'max_locals', 'max_stack', 'exc', 'nargs', 'argtypes', 'ret', 'insns')
class ClassFile:
    def __init__(self, data):
        self.data = d = data
        assert d[:4] == b'\xca\xfe\xba\xbe'
        self.major = struct.unpack('>H', d[6:8])[0]
        n = struct.unpack('>H', d[8:10])[0]
        cp = [None] * n; i = 1; o = 10
        while i < n:
            t = d[o]
            if t == 1:
                l = struct.unpack('>H', d[o+1:o+3])[0]
                cp[i] = (1, d[o+3:o+3+l]); o += 3 + l
            elif t == 3: cp[i] = (3, struct.unpack('>i', d[o+1:o+5])[0]); o += 5
            elif t == 4: cp[i] = (4, struct.unpack('>f', d[o+1:o+5])[0]); o += 5
            elif t == 5: cp[i] = (5, struct.unpack('>q', d[o+1:o+9])[0]); o += 9; i += 1
            elif t == 6: cp[i] = (6, struct.unpack('>d', d[o+1:o+9])[0]); o += 9; i += 1
            elif t in (7, 8, 16, 19, 20): cp[i] = (t, struct.unpack('>H', d[o+1:o+3])[0]); o += 3
            elif t in (9, 10, 11, 12, 17, 18): cp[i] = (t, struct.unpack('>HH', d[o+1:o+5])); o += 5
            elif t == 15: cp[i] = (15, struct.unpack('>BH', d[o+1:o+4])); o += 4
            else: raise Exception('cp tag %d' % t)
            i += 1
        self.cp = cp; self._u = {}
        self.access, tc, sc, ni = struct.unpack('>HHHH', d[o:o+8]); o += 8
        self.name = self.utf(cp[tc][1]); self.super = self.utf(cp[sc][1]) if sc else None
        self.interfaces = [self.utf(cp[x][1]) for x in struct.unpack('>%dH' % ni, d[o:o+2*ni])]; o += 2 * ni
        self.fields = []; self.methods = {}; self.bootstrap = []; self.consts = {}
        nf = struct.unpack('>H', d[o:o+2])[0]; o += 2
        for _ in range(nf):
            fl, ni_, di, na = struct.unpack('>HHHH', d[o:o+8]); o += 8
            cv = None
            for _ in range(na):
                an, al = struct.unpack('>HI', d[o:o+6]); o += 6
                if self.utf(an) == 'ConstantValue': cv = struct.unpack('>H', d[o:o+2])[0]
                o += al
            self.fields.append((fl, self.utf(ni_), self.utf(di), cv))
        nm = struct.unpack('>H', d[o:o+2])[0]; o += 2
        for _ in range(nm):
            fl, ni_, di, na = struct.unpack('>HHHH', d[o:o+8]); o += 8
            m = Method(); m.cls = self; m.name = self.utf(ni_); m.desc = self.utf(di); m.flags = fl; m.code = None; m.exc = []; m.insns = None
            for _ in range(na):
                an, al = struct.unpack('>HI', d[o:o+6]); o += 6
                if self.utf(an) == 'Code':
                    ms, ml, cl = struct.unpack('>HHI', d[o:o+8])
                    m.max_stack = ms; m.max_locals = ml; m.code = d[o+8:o+8+cl]
                    p = o + 8 + cl; ne = struct.unpack('>H', d[p:p+2])[0]; p += 2
                    for _ in range(ne):
                        m.exc.append(struct.unpack('>HHHH', d[p:p+8])); p += 8
                o += al
            m.argtypes, m.ret = parseDesc(m.desc)
            self.methods[(m.name, m.desc)] = m
        na = struct.unpack('>H', d[o:o+2])[0]; o += 2
        for _ in range(na):
            an, al = struct.unpack('>HI', d[o:o+6]); o += 6
            if self.utf(an) == 'BootstrapMethods':
                p = o; nb = struct.unpack('>H', d[p:p+2])[0]; p += 2
                for _ in range(nb):
                    ref, nargs = struct.unpack('>HH', d[p:p+4]); p += 4
                    args = struct.unpack('>%dH' % nargs, d[p:p+2*nargs]); p += 2 * nargs
                    self.bootstrap.append((ref, args))
            o += al
    def utf(self, i):
        v = self._u.get(i)
        if v is None:
            b = self.cp[i][1]
            v = self._u[i] = b.replace(b'\xc0\x80', b'\x00').decode('utf-8', errors='surrogatepass')
        return v
    def clsName(self, i): return self.utf(self.cp[i][1])
    def nat(self, i):
        a, b = self.cp[i][1]; return self.utf(a), self.utf(b)
    def ref(self, i):
        c, nt = self.cp[i][1]; n, t = self.nat(nt); return self.clsName(c), n, t
    def mh(self, i):
        kind, r = self.cp[i][1]; return (kind,) + self.ref(r)
def parseDesc(d):
    args = []; i = 1
    while d[i] != ')':
        s = i
        while d[i] == '[': i += 1
        if d[i] == 'L': i = d.index(';', i)
        i += 1; args.append(d[s:i])
    return args, d[i+1:]
OPLEN = {}
def fillOplen():
    one = list(range(0, 16)) + list(range(26, 54)) + list(range(59, 132)) + list(range(133, 153)) + list(range(172, 178)) + [190, 191, 194, 195]
    for x in one: OPLEN[x] = 1
    for x in (16, 18, 21, 22, 23, 24, 25, 54, 55, 56, 57, 58, 169, 188): OPLEN[x] = 2
    for x in (17, 19, 20, 132, 178, 179, 180, 181, 182, 183, 184, 187, 189, 192, 193, 198, 199) + tuple(range(153, 169)): OPLEN[x] = 3
    OPLEN[197] = 4
    for x in (185, 186, 200, 201): OPLEN[x] = 5
fillOplen()
def insnLen(code, pc):
    op = code[pc]
    if op == 170:
        p = (pc + 4) & ~3; lo, hi = struct.unpack('>ii', code[p+4:p+12]); return p + 12 + 4 * (hi - lo + 1) - pc
    if op == 171:
        p = (pc + 4) & ~3; n = struct.unpack('>i', code[p+4:p+8])[0]; return p + 8 + 8 * n - pc
    if op == 196: return 6 if code[pc+1] == 132 else 4
    return OPLEN[op]
