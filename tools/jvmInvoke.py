# jvmInvoke.py
# Made by Ring0 at 2026-12-20
# Updated at 2026-12-20

import hashlib, hmac as pyhmac
import jvm
from jvm import N, NAT, JSTAT, JObj, JCls, JMH, JMT, Unsupported, parseDesc, i8, i32, i64, jstr
PRIM = {'int': 'I', 'long': 'J', 'boolean': 'Z', 'byte': 'B', 'char': 'C', 'short': 'S', 'float': 'F', 'double': 'D', 'void': 'V'}
RPRIM = {v: k for k, v in PRIM.items()}
BOX = {'Integer': 'int', 'Long': 'long', 'Boolean': 'boolean', 'Byte': 'byte', 'Character': 'char', 'Short': 'short', 'Float': 'float', 'Double': 'double', 'Void': 'void'}
for b, p in BOX.items(): JSTAT[('java/lang/' + b, 'TYPE')] = None
def c2d(c):
    n = c.name
    if n in PRIM: return PRIM[n]
    return n if n.startswith('[') else 'L' + n + ';'
def d2c(vm, d):
    if d in RPRIM: return vm.jcls(RPRIM[d])
    return vm.jcls(d if d.startswith('[') else d[1:-1])
def mt(pt, rt): return JMT('(' + ''.join(pt) + ')' + rt)
def mtp(m): return parseDesc(m.desc)
class MH:
    __slots__ = ('fn', 'pt', 'rt', 'tag')
    def __init__(self, fn, pt, rt, tag=''): self.fn = fn; self.pt = list(pt); self.rt = rt; self.tag = tag
def toMH(vm, h):
    if type(h) is MH: return h
    k, c, n, d = h.kind, h.cls, h.name, h.desc
    if k in (1, 2, 3, 4):
        key = (c, n, d)
        if k == 2: return MH(lambda vm, a: vm.getstatic(key), [], d, 'getstatic ' + c + '.' + n)
        if k == 4: return MH(lambda vm, a: vm.putstatic(key, a[0]), [d], 'V', 'putstatic ' + c + '.' + n)
        if k == 1: return MH(lambda vm, a: getf(vm, a[0], n, d), ['L' + c + ';'], d, 'getfield ' + c + '.' + n)
        return MH(lambda vm, a: a[0].f.__setitem__(n, a[1]), ['L' + c + ';', d], 'V', 'putfield ' + c + '.' + n)
    pt, rt = parseDesc(d)
    if k == 6: return MH(lambda vm, a: vm.call(184, c, n, d, list(a), [], []), pt, rt, 'static ' + c + '.' + n + d)
    if k in (5, 9): return MH(lambda vm, a: vm.call(182, c, n, d, list(a), [], []), ['L' + c + ';'] + pt, rt, 'virtual ' + c + '.' + n + d)
    if k == 7: return MH(lambda vm, a: vm.call(183, c, n, d, list(a), [], []), ['L' + c + ';'] + pt, rt, 'special ' + c + '.' + n + d)
    if k == 8: return MH(lambda vm, a: construct(vm, c, d, list(a)), pt, 'L' + c + ';', 'new ' + c + d)
    raise Unsupported('mh kind %d' % k)
def getf(vm, o, n, d):
    v = o.f.get(n, vm)
    return vm.default(d) if v is vm else v
def construct(vm, c, d, a):
    o = vm.new(c); st = [o]
    vm.call(183, c, '<init>', d, [o] + a, st, [])
    return st[0]
vm_calls = []
def hook(tag):
    vm_calls.append(tag)
LK = 'java/lang/invoke/MethodHandles$Lookup'; MHS = 'java/lang/invoke/MethodHandles'; MHC = 'java/lang/invoke/MethodHandle'; MT = 'java/lang/invoke/MethodType'
N(MHS, 'lookup', lambda vm, a: JObj(LK, {'cls': vm.frames[-1][0] if vm.frames else 'java/lang/Object'})); N(MHS, 'publicLookup', lambda vm, a: JObj(LK, {'cls': 'java/lang/Object'}))
N(MHS, 'privateLookupIn', lambda vm, a: JObj(LK, {'cls': a[0].name})); N(LK, 'lookupClass', lambda vm, a: vm.jcls(a[0].f['cls'])); N(LK, 'in', lambda vm, a: JObj(LK, {'cls': a[1].name}))
N(LK, 'lookupModes', lambda vm, a: 31); N(LK, 'hasFullPrivilegeAccess', lambda vm, a: 1); N(LK, 'hasPrivateAccess', lambda vm, a: 1)
def lkFind(kind):
    def f(vm, a):
        c = a[1].name; n = a[2]; d = a[3].desc
        hook('%s %s.%s%s' % (kind, c, n, d))
        return toMH(vm, JMH({'static': 6, 'virtual': 5, 'special': 7}[kind], c, n, d))
    return f
N(LK, 'findStatic', lkFind('static')); N(LK, 'findVirtual', lkFind('virtual')); N(LK, 'findSpecial', lkFind('special'))
def lkCtor(vm, a):
    hook('new %s%s' % (a[1].name, a[2].desc)); return toMH(vm, JMH(8, a[1].name, '<init>', a[2].desc))
N(LK, 'findConstructor', lkCtor)
def lkField(k, nm):
    def f(vm, a):
        hook('%s %s.%s' % (nm, a[1].name, a[2])); return toMH(vm, JMH(k, a[1].name, a[2], c2d(a[3])))
    return f
N(LK, 'findGetter', lkField(1, 'getfield')); N(LK, 'findStaticGetter', lkField(2, 'getstatic')); N(LK, 'findSetter', lkField(3, 'putfield')); N(LK, 'findStaticSetter', lkField(4, 'putstatic'))
def mtMake(vm, a):
    rt = c2d(a[0]); pt = []
    for x in a[1:]:
        if type(x) is JCls: pt.append(c2d(x))
        elif type(x) is list: pt.extend(c2d(y) for y in x)
        elif type(x) is JMT: pt.extend(mtp(x)[0])
        elif type(x) is JObj and 'l' in x.f: pt.extend(c2d(y) for y in x.f['l'])
    return mt(pt, rt)
N(MT, 'methodType', mtMake); N(MT, 'fromMethodDescriptorString', lambda vm, a: JMT(a[0])); N(MT, 'parameterCount', lambda vm, a: len(mtp(a[0])[0]))
N(MT, 'parameterType', lambda vm, a: d2c(vm, mtp(a[0])[0][a[1]])); N(MT, 'returnType', lambda vm, a: d2c(vm, mtp(a[0])[1]))
N(MT, 'parameterArray', lambda vm, a: [d2c(vm, x) for x in mtp(a[0])[0]]); N(MT, 'parameterList', lambda vm, a: jvm.mkList([d2c(vm, x) for x in mtp(a[0])[0]]))
N(MT, 'lastParameterType', lambda vm, a: d2c(vm, mtp(a[0])[0][-1]))
N(MT, 'dropParameterTypes', lambda vm, a: mt(mtp(a[0])[0][:a[1]] + mtp(a[0])[0][a[2]:], mtp(a[0])[1]))
def clList(x): return [c2d(y) for y in (x if type(x) is list else x.f['l'])]
N(MT, 'insertParameterTypes', lambda vm, a: mt(mtp(a[0])[0][:a[1]] + clList(a[2]) + mtp(a[0])[0][a[1]:], mtp(a[0])[1]))
N(MT, 'appendParameterTypes', lambda vm, a: mt(mtp(a[0])[0] + clList(a[1]), mtp(a[0])[1]))
N(MT, 'changeReturnType', lambda vm, a: mt(mtp(a[0])[0], c2d(a[1])))
def mtChg(vm, a): p = list(mtp(a[0])[0]); p[a[1]] = c2d(a[2]); return mt(p, mtp(a[0])[1])
N(MT, 'changeParameterType', mtChg); N(MT, 'toMethodDescriptorString', lambda vm, a: a[0].desc); N(MT, 'descriptorString', lambda vm, a: a[0].desc)
OBJ = 'Ljava/lang/Object;'
N(MT, 'generic', lambda vm, a: mt([OBJ] * len(mtp(a[0])[0]), OBJ)); N(MT, 'erase', lambda vm, a: mt([x if len(x) == 1 else OBJ for x in mtp(a[0])[0]], mtp(a[0])[1] if len(mtp(a[0])[1]) == 1 else OBJ))
N(MT, 'wrap', lambda vm, a: a[0]); N(MT, 'unwrap', lambda vm, a: a[0]); N(MT, 'equals', lambda vm, a: 1 if type(a[1]) is JMT and a[1].desc == a[0].desc else 0); N(MT, 'hashCode', lambda vm, a: jvm.shash(a[0].desc))
N(MT, 'genericMethodType', lambda vm, a: mt([OBJ] * a[0], OBJ)); N(MT, 'toString', lambda vm, a: a[0].desc)
def H(x, vm): return toMH(vm, x)
N(MHC, 'type', lambda vm, a: mt(H(a[0], vm).pt, H(a[0], vm).rt))
def mhAstype(vm, a):
    h = H(a[0], vm); p, r = mtp(a[1]); return MH(h.fn, p, r, h.tag)
N(MHC, 'asType', mhAstype); N(MHC, 'asFixedArity', lambda vm, a: H(a[0], vm)); N(MHC, 'withVarargs', lambda vm, a: H(a[0], vm))
N(MHS, 'explicitCastArguments', mhAstype)
def mhInvoke(vm, a): return H(a[0], vm).fn(vm, list(a[1:]))
N(MHC, 'invoke', mhInvoke); N(MHC, 'invokeExact', mhInvoke)
def mhInvargs(vm, a):
    x = a[1]; return H(a[0], vm).fn(vm, list(x if type(x) is list else x.f['l']))
N(MHC, 'invokeWithArguments', mhInvargs)
def mhBind(vm, a):
    h = H(a[0], vm); v = a[1]; return MH(lambda vm, x: h.fn(vm, [v] + list(x)), h.pt[1:], h.rt, h.tag)
N(MHC, 'bindTo', mhBind)
def mhSpread(vm, a):
    h = H(a[0], vm); n = a[-1]; k = len(h.pt) - n
    return MH(lambda vm, x: h.fn(vm, list(x[:k]) + list(x[k] or [])[:n]), h.pt[:k] + ['[Ljava/lang/Object;'], h.rt, h.tag)
N(MHC, 'asSpreader', mhSpread)
def mhCollect(vm, a):
    h = H(a[0], vm); n = a[-1]; k = len(h.pt) - 1
    return MH(lambda vm, x: h.fn(vm, list(x[:k]) + [list(x[k:k+n])]), h.pt[:k] + [OBJ] * n, h.rt, h.tag)
N(MHC, 'asCollector', mhCollect)
def mhsDrop(vm, a):
    h = H(a[0], vm); pos = a[1]; ts = clList(a[2]) if len(a) > 2 and type(a[2]) is not JCls else [c2d(x) for x in a[2:]]
    n = len(ts); return MH(lambda vm, x: h.fn(vm, list(x[:pos]) + list(x[pos+n:])), h.pt[:pos] + ts + h.pt[pos:], h.rt, h.tag)
N(MHS, 'dropArguments', mhsDrop)
def mhsInsert(vm, a):
    h = H(a[0], vm); pos = a[1]; vals = list(a[2]); n = len(vals)
    return MH(lambda vm, x: h.fn(vm, list(x[:pos]) + vals + list(x[pos:])), h.pt[:pos] + h.pt[pos+n:], h.rt, h.tag)
N(MHS, 'insertArguments', mhsInsert)
def mhsFilter(vm, a):
    h = H(a[0], vm); pos = a[1]; fs = [None if f is None else H(f, vm) for f in a[2]]
    pt = list(h.pt)
    for i, f in enumerate(fs):
        if f is not None: pt[pos + i] = f.pt[0] if f.pt else pt[pos + i]
    def fn(vm, x):
        x = list(x)
        for i, f in enumerate(fs):
            if f is not None: x[pos + i] = f.fn(vm, [x[pos + i]])
        return h.fn(vm, x)
    return MH(fn, pt, h.rt, h.tag)
N(MHS, 'filterArguments', mhsFilter)
def mhsFret(vm, a):
    h = H(a[0], vm); f = H(a[1], vm)
    return MH(lambda vm, x: f.fn(vm, [h.fn(vm, x)] if h.rt != 'V' else (h.fn(vm, x), [])[1]), h.pt, f.rt, h.tag)
N(MHS, 'filterReturnValue', mhsFret)
def mhsGuard(vm, a):
    t = H(a[0], vm); h = H(a[1], vm); fb = H(a[2], vm); k = len(t.pt)
    return MH(lambda vm, x: h.fn(vm, x) if t.fn(vm, list(x[:k])) else fb.fn(vm, x), h.pt, h.rt, 'guard(' + h.tag + ')')
N(MHS, 'guardWithTest', mhsGuard)
N(MHS, 'constant', lambda vm, a: MH((lambda v: lambda vm, x: v)(a[1]), [], c2d(a[0]), 'const')); N(MHS, 'identity', lambda vm, a: MH(lambda vm, x: x[0], [c2d(a[0])], c2d(a[0]), 'identity'))
N(MHS, 'zero', lambda vm, a: MH((lambda v: lambda vm, x: v)(vm.default(c2d(a[0]))), [], c2d(a[0]), 'zero'))
def mhsEmpty(vm, a):
    p, r = mtp(a[0]); v = None if r == 'V' else vm.default(r); return MH(lambda vm, x: v, p, r, 'empty')
N(MHS, 'empty', mhsEmpty)
def mhsPerm(vm, a):
    h = H(a[0], vm); p, r = mtp(a[1]); order = list(a[2]); return MH(lambda vm, x: h.fn(vm, [x[i] for i in order]), p, r, h.tag)
N(MHS, 'permuteArguments', mhsPerm)
def mhsFold(vm, a):
    h = H(a[0], vm); c = H(a[-1], vm); pos = a[1] if len(a) == 3 else 0; k = len(c.pt)
    if c.rt == 'V': return MH(lambda vm, x: (c.fn(vm, list(x[pos:pos+k])), h.fn(vm, x))[1], h.pt, h.rt, h.tag)
    return MH(lambda vm, x: h.fn(vm, list(x[:pos]) + [c.fn(vm, list(x[pos:pos+k]))] + list(x[pos:])), h.pt[:pos] + h.pt[pos+1:], h.rt, h.tag)
N(MHS, 'foldArguments', mhsFold)
def mhsInvoker(vm, a):
    p, r = mtp(a[0]); return MH(lambda vm, x: H(x[0], vm).fn(vm, list(x[1:])), ['L' + MHC + ';'] + p, r, 'invoker')
N(MHS, 'exactInvoker', mhsInvoker); N(MHS, 'invoker', mhsInvoker)
def mhsCatch(vm, a):
    h = H(a[0], vm); ex = a[1].name; hd = H(a[2], vm)
    def fn(vm, x):
        try: return h.fn(vm, x)
        except jvm.JavaThrow as e:
            if not vm.instanceof(e.obj, ex): raise
            return hd.fn(vm, [e.obj] + list(x)[:len(hd.pt) - 1])
    return MH(fn, h.pt, h.rt, h.tag)
N(MHS, 'catchException', mhsCatch)
def mhsThrow(vm, a):
    def fn(vm, x): raise jvm.JavaThrow(x[0])
    return MH(fn, [c2d(a[1])], c2d(a[0]), 'throw')
N(MHS, 'throwException', mhsThrow)
CS = 'java/lang/invoke/'
def csInit(vm, a):
    x = a[1]
    if type(x) is JMT: a[0].f['type'] = x; a[0].f['target'] = None
    else: h = H(x, vm); a[0].f['target'] = h; a[0].f['type'] = mt(h.pt, h.rt)
def csDyn(vm, a):
    s = a[0]; p, r = mtp(s.f['type'])
    def fn(vm, x):
        t = s.f['target']
        if t is None: vm.throw('java/lang/IllegalStateException', 'uninitialized call site')
        return t.fn(vm, x)
    return MH(fn, p, r, 'dynamicInvoker')
for c in ('ConstantCallSite', 'MutableCallSite', 'VolatileCallSite', 'CallSite'):
    c = CS + c
    N(c, '<init>', csInit); N(c, 'setTarget', lambda vm, a: a[0].f.__setitem__('target', H(a[1], vm))); N(c, 'getTarget', lambda vm, a: a[0].f['target'])
    N(c, 'dynamicInvoker', csDyn); N(c, 'type', lambda vm, a: a[0].f['type'])
def genericIndy(vm, a, args):
    site = vm.sites.get(id(a))
    if site is None:
        bk, bcls, bname, bdesc = a[0]
        lookup = JObj(LK, {'cls': a[8].name})
        bargs = [lookup, a[2], JMT(a[3])] + [toMH(vm, x) if type(x) is JMH else x for x in a[1]]
        site = vm.call(184, bcls, bname, bdesc, bargs, [], [])
        if site is None or type(site) is not JObj: raise Unsupported('bootstrap returned %r' % site)
        vm.sites[id(a)] = site; vm.sitekeep.append(a)
    t = site.f.get('target')
    if t is None: raise Unsupported('callsite without target')
    return t.fn(vm, args)
_old_indy = jvm.VM.indy
def indy(self, a, args):
    bsm = a[0]
    if bsm[1] == 'java/lang/invoke/StringConcatFactory' or (bsm[3] == jvm.STRING_BSM and a[3] == '(II)Ljava/lang/String;'): return _old_indy(self, a, args)
    if bsm[1] == 'java/lang/invoke/LambdaMetafactory':
        impl = toMH(self, a[1][1]); cap = list(args); iface = parseDesc(a[3])[1][1:-1]
        return JObj('$Lambda', {'impl': impl, 'cap': cap, 'iface': iface, 'name': a[2]})
    if not hasattr(self, 'sites'): self.sites = {}; self.sitekeep = []
    return genericIndy(self, a, args)
jvm.VM.indy = indy
_old_call = jvm.VM.call
def call(self, kind, cls, name, desc, args, st=None, loc=None):
    if kind != 184 and args and type(args[0]) is JObj and args[0].cls == '$Lambda' and name == args[0].f['name']:
        o = args[0]; return o.f['impl'].fn(self, o.f['cap'] + list(args[1:]))
    return _old_call(self, kind, cls, name, desc, args, st, loc)
jvm.VM.call = call
for b, p in BOX.items(): JSTAT[('java/lang/' + b, 'TYPE')] = JCls(p)
_old_jcls = jvm.VM.jcls
def jcls(self, name):
    if name in PRIM:
        v = JSTAT[('java/lang/' + [b for b, p in BOX.items() if p == name][0], 'TYPE')]
        self.jclsc.setdefault(name, v); return v
    return _old_jcls(self, name)
jvm.VM.jcls = jcls
N('java/lang/Class', 'forName', lambda vm, a: vm.jcls(a[0].replace('.', '/')))
N('java/lang/Class', 'isPrimitive', lambda vm, a: 1 if a[0].name in PRIM else 0); N('java/lang/Class', 'isInstance', lambda vm, a: 1 if vm.instanceof(a[1], a[0].name) else 0)
N('java/lang/Class', 'cast', lambda vm, a: a[1]); N('java/lang/Class', 'isAssignableFrom', lambda vm, a: 1 if (a[1].name == a[0].name or a[0].name in vm.supers(a[1].name) or a[0].name == 'java/lang/Object') else 0)
N('java/lang/Class', 'descriptorString', lambda vm, a: c2d(a[0])); N('java/lang/Class', 'getComponentType', lambda vm, a: d2c(vm, a[0].name[1:]) if a[0].name.startswith('[') else None)
N('java/lang/Class', 'equals', lambda vm, a: 1 if a[0] is a[1] else 0); N('java/lang/Class', 'isInterface', lambda vm, a: 1 if (vm.load(a[0].name) and vm.load(a[0].name).cf.access & 0x200) else 0)
from cryptography.hazmat.primitives.ciphers import Cipher as PC, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import padding as ppad
def bts(a): return bytes(x & 255 for x in a)
def sb(b): return [i8(x) for x in b]
MAC = 'javax/crypto/Mac'; CI = 'javax/crypto/Cipher'
HN = {'hmacsha256': 'sha256', 'hmacsha1': 'sha1', 'hmacsha512': 'sha512', 'hmacmd5': 'md5', 'hmacsha384': 'sha384'}
N(MAC, 'getInstance', lambda vm, a: JObj(MAC, {'alg': HN[a[0].lower()], 'buf': bytearray()}))
N(MAC, 'init', lambda vm, a: a[0].f.update(key=a[1].f['key'], buf=bytearray()))
def macUpd(vm, a):
    x = a[1]; a[0].f['buf'] += bytes([x & 255]) if type(x) is int else bts(x if len(a) == 2 else x[a[2]:a[2]+a[3]])
def macFin(vm, a):
    if len(a) > 1: macUpd(vm, a)
    o = a[0]; r = pyhmac.new(o.f['key'], bytes(o.f['buf']), o.f['alg']).digest(); o.f['buf'] = bytearray(); return sb(r)
N(MAC, 'update', macUpd); N(MAC, 'doFinal', macFin); N(MAC, 'getMacLength', lambda vm, a: hashlib.new(a[0].f['alg']).digest_size); N(MAC, 'reset', lambda vm, a: a[0].f.__setitem__('buf', bytearray()))
N('javax/crypto/spec/SecretKeySpec', '<init>', lambda vm, a: a[0].f.update(key=bts(a[1] if len(a) == 3 else a[1][a[2]:a[2]+a[3]]), alg=a[-1]))
N('javax/crypto/spec/SecretKeySpec', 'getEncoded', lambda vm, a: sb(a[0].f['key'])); N('java/security/Key', 'getEncoded', lambda vm, a: sb(a[0].f['key']))
N('javax/crypto/spec/IvParameterSpec', '<init>', lambda vm, a: a[0].f.update(iv=bts(a[1] if len(a) == 2 else a[1][a[2]:a[2]+a[3]])))
N('javax/crypto/spec/GCMParameterSpec', '<init>', lambda vm, a: a[0].f.update(iv=bts(a[2] if len(a) == 3 else a[2][a[3]:a[3]+a[4]]), tlen=a[1]))
N(CI, 'getInstance', lambda vm, a: JObj(CI, {'t': a[0], 'buf': bytearray(), 'aad': b''}))
def ciInit(vm, a): a[0].f.update(mode=a[1], key=a[2].f['key'], iv=(a[3].f.get('iv') if len(a) > 3 and type(a[3]) is JObj else None), buf=bytearray(), aad=b'')
def ciUpd(vm, a):
    a[0].f['buf'] += bts(a[1] if len(a) == 2 else a[1][a[2]:a[2]+a[3]]); return []
def ciFin(vm, a):
    o = a[0]
    if len(a) > 1: ciUpd(vm, a)
    data = bytes(o.f['buf']); o.f['buf'] = bytearray(); t = o.f['t'].upper(); key = o.f['key']; dec = o.f['mode'] == 2
    try:
        if 'GCM' in t:
            g = AESGCM(key); return sb(g.decrypt(o.f['iv'], data, o.f['aad'] or None) if dec else g.encrypt(o.f['iv'], data, o.f['aad'] or None))
        alg = algorithms.TripleDES(key) if t.startswith('DESEDE') else algorithms.AES(key)
        md = modes.ECB() if '/ECB' in t or '/' not in t else modes.CBC(o.f['iv']) if '/CBC' in t else modes.CTR(o.f['iv'])
        c = PC(alg, md); x = c.decryptor() if dec else c.encryptor(); bs = alg.block_size
        if 'PKCS5' in t or 'PKCS7' in t or '/' not in t:
            if dec:
                r = x.update(data) + x.finalize(); u = ppad.PKCS7(bs).unpadder(); return sb(u.update(r) + u.finalize())
            p = ppad.PKCS7(bs).padder(); return sb(x.update(p.update(data) + p.finalize()) + x.finalize())
        return sb(x.update(data) + x.finalize())
    except Exception as e:
        vm.throw('javax/crypto/BadPaddingException' if dec else 'java/security/GeneralSecurityException', str(e)[:60])
N(CI, 'init', ciInit); N(CI, 'update', ciUpd); N(CI, 'doFinal', ciFin); N(CI, 'updateAAD', lambda vm, a: a[0].f.__setitem__('aad', a[0].f['aad'] + bts(a[1])))
N(CI, 'getBlockSize', lambda vm, a: 8 if a[0].f['t'].upper().startswith('DES') else 16)
jvm.linkSuper('java/security/GeneralSecurityException', 'javax/crypto/BadPaddingException', 'javax/crypto/IllegalBlockSizeException', 'javax/crypto/AEADBadTagException')
def mhsCollectargs(vm, a):
    h = H(a[0], vm); pos = a[1]; f = H(a[2], vm); k = len(f.pt)
    if f.rt == 'V':
        return MH(lambda vm, x: (f.fn(vm, list(x[pos:pos+k])), h.fn(vm, list(x[:pos]) + list(x[pos+k:])))[1], h.pt[:pos] + f.pt + h.pt[pos:], h.rt, h.tag)
    return MH(lambda vm, x: h.fn(vm, list(x[:pos]) + [f.fn(vm, list(x[pos:pos+k]))] + list(x[pos+k:])), h.pt[:pos] + f.pt + h.pt[pos+1:], h.rt, h.tag)
N(MHS, 'collectArguments', mhsCollectargs)
def mhsDropto(vm, a):
    h = H(a[0], vm); skip = a[1]; ts = clList(a[2]); pos = a[3]
    return MH(lambda vm, x: h.fn(vm, list(x[:skip]) + list(x[pos:pos + len(h.pt) - skip])), h.pt[:skip] + ts, h.rt, h.tag)
N(MHS, 'dropArgumentsToMatch', mhsDropto)
N(MHS, 'arrayElementGetter', lambda vm, a: MH(lambda vm, x: x[0][x[1]], [c2d(a[0]), 'I'], c2d(a[0])[1:], 'aget'))
N(MHS, 'arrayElementSetter', lambda vm, a: MH(lambda vm, x: x[0].__setitem__(x[1], x[2]), [c2d(a[0]), 'I', c2d(a[0])[1:]], 'V', 'aset'))
N(MHS, 'arrayLength', lambda vm, a: MH(lambda vm, x: len(x[0]), [c2d(a[0])], 'I', 'alen'))
jvm.linkSuper('java/lang/invoke/CallSite', 'java/lang/invoke/ConstantCallSite', 'java/lang/invoke/MutableCallSite', 'java/lang/invoke/VolatileCallSite')
jvm.linkSuper('java/io/InputStream', 'java/io/ByteArrayInputStream', 'java/io/FilterInputStream', 'java/io/FileInputStream'); jvm.linkSuper('java/io/FilterInputStream', 'java/io/DataInputStream', 'java/io/BufferedInputStream', 'java/util/zip/InflaterInputStream')
jvm.linkSuper('java/util/zip/InflaterInputStream', 'java/util/zip/GZIPInputStream'); jvm.linkSuper('java/io/OutputStream', 'java/io/ByteArrayOutputStream')
import re as _re, struct as _st
def jre(p): return _re.compile(p.replace('\\p{Alpha}', 'a-zA-Z').replace('(?i)', '(?i)'))
def jsplit(vm, a):
    s = a[0]; lim = a[2] if len(a) > 2 else 0
    parts = jre(a[1]).split(s, maxsplit=max(lim - 1, 0)) if len(a[1]) != 1 or a[1] in '.$|()[{^?*+\\' else s.split(a[1], max(lim - 1, -1) if lim > 0 else -1)
    if lim == 0:
        while len(parts) > 1 and parts[-1] == '': parts.pop()
        if parts == [''] and s == '': parts = ['']
    return parts
N(jvm.S, 'split', jsplit); N(jvm.S, 'matches', lambda vm, a: 1 if jre(a[1]).fullmatch(a[0]) else 0)
def jrepl(p): return _re.sub(r'\$(\d)', r'\\\1', p)
N(jvm.S, 'replaceAll', lambda vm, a: jre(a[1]).sub(jrepl(a[2]), a[0])); N(jvm.S, 'replaceFirst', lambda vm, a: jre(a[1]).sub(jrepl(a[2]), a[0], count=1))
N(jvm.S, 'lines', lambda vm, a: jvm.mkList(a[0].splitlines())); N(jvm.S, 'chars', lambda vm, a: jvm.mkList([ord(c) for c in a[0]]))
N(jvm.S, 'join', lambda vm, a: jstr(vm, a[0]).join(jstr(vm, x) for x in (a[1] if type(a[1]) is list else jvm.collItems(a[1]))))
def jformat(vm, a):
    fmt = a[0] if type(a[0]) is str else a[1]; args = a[-1]
    try: return _re.sub(r'%(\d+\$)?([-0-9.]*)([sdxXcbn%])', lambda m, it=iter(args or []): '%' if m.group(3) == '%' else '\n' if m.group(3) == 'n' else (('%' + m.group(2) + {'s': 's', 'd': 'd', 'x': 'x', 'X': 'X', 'c': 'c', 'b': 's'}[m.group(3)]) % ((lambda v: jstr(vm, v) if m.group(3) in 'sb' else (v & 0xFFFFFFFF if m.group(3) in 'xX' and v < 0 else v))(next(it)))), fmt)
    except Exception: return fmt
N(jvm.S, 'format', jformat); N(jvm.S, 'formatted', lambda vm, a: jformat(vm, [a[0], a[1]]))
BB = 'java/nio/ByteBuffer'
def bbNew(d, big=True): return JObj(BB, {'d': d, 'p': 0, 'big': big, 'lim': len(d)})
N(BB, 'wrap', lambda vm, a: bbNew(a[0]) if len(a) == 1 else JObj(BB, {'d': a[0], 'p': a[1], 'big': True, 'lim': a[1] + a[2]}))
N(BB, 'allocate', lambda vm, a: bbNew([0] * a[0])); N(BB, 'allocateDirect', lambda vm, a: bbNew([0] * a[0]))
def bbOrder(vm, a):
    if len(a) == 1: return JSTAT[('java/nio/ByteOrder', 'BIG_ENDIAN' if a[0].f['big'] else 'LITTLE_ENDIAN')]
    a[0].f['big'] = a[1].f['big']; return a[0]
for n, b in (('BIG_ENDIAN', True), ('LITTLE_ENDIAN', False)): JSTAT[('java/nio/ByteOrder', n)] = JObj('java/nio/ByteOrder', {'big': b})
N(BB, 'order', bbOrder)
def bbGet(fmt, n):
    def f(vm, a):
        o = a[0]; p = a[1] if len(a) > 1 else o.f['p']
        if p + n > o.f['lim']: vm.throw('java/nio/BufferUnderflowException')
        if len(a) == 1: o.f['p'] = p + n
        return _st.unpack(('>' if o.f['big'] else '<') + fmt, bytes(x & 255 for x in o.f['d'][p:p+n]))[0]
    return f
def bbPut(fmt, n, mask):
    def f(vm, a):
        o = a[0]; p = a[1] if len(a) > 2 else o.f['p']; v = a[-1]
        o.f['d'][p:p+n] = [i8(x) for x in _st.pack(('>' if o.f['big'] else '<') + fmt, v & mask)]
        if len(a) == 2: o.f['p'] = p + n
        return o
    return f
N(BB, 'getInt', bbGet('i', 4)); N(BB, 'getLong', bbGet('q', 8)); N(BB, 'getShort', bbGet('h', 2)); N(BB, 'getChar', bbGet('H', 2))
N(BB, 'putInt', bbPut('I', 4, 0xFFFFFFFF)); N(BB, 'putLong', bbPut('Q', 8, (1 << 64) - 1)); N(BB, 'putShort', bbPut('H', 2, 0xFFFF))
def bbGetb(vm, a):
    o = a[0]
    if len(a) == 1: o.f['p'] += 1; return o.f['d'][o.f['p'] - 1]
    if type(a[1]) is int: return o.f['d'][a[1]]
    dst = a[1]; off = a[2] if len(a) > 2 else 0; n = a[3] if len(a) > 2 else len(dst)
    dst[off:off+n] = o.f['d'][o.f['p']:o.f['p']+n]; o.f['p'] += n; return o
def bbPutb(vm, a):
    o = a[0]
    if type(a[1]) is int and len(a) == 2: o.f['d'][o.f['p']] = i8(a[1]); o.f['p'] += 1; return o
    if type(a[1]) is int: o.f['d'][a[1]] = i8(a[2]); return o
    src = a[1] if type(a[1]) is list else a[1].f['d'][a[1].f['p']:a[1].f['lim']]
    if len(a) > 2: src = src[a[2]:a[2]+a[3]]
    o.f['d'][o.f['p']:o.f['p']+len(src)] = src; o.f['p'] += len(src); return o
N(BB, 'get', bbGetb); N(BB, 'put', bbPutb); N(BB, 'array', lambda vm, a: a[0].f['d']); N(BB, 'remaining', lambda vm, a: a[0].f['lim'] - a[0].f['p'])
N(BB, 'hasRemaining', lambda vm, a: 1 if a[0].f['lim'] > a[0].f['p'] else 0); N(BB, 'limit', lambda vm, a: a[0].f['lim'] if len(a) == 1 else (a[0].f.__setitem__('lim', a[1]), a[0])[1])
N(BB, 'position', lambda vm, a: a[0].f['p'] if len(a) == 1 else (a[0].f.__setitem__('p', a[1]), a[0])[1]); N(BB, 'capacity', lambda vm, a: len(a[0].f['d']))
N(BB, 'flip', lambda vm, a: (a[0].f.update(lim=a[0].f['p'], p=0), a[0])[1]); N(BB, 'rewind', lambda vm, a: (a[0].f.update(p=0), a[0])[1]); N(BB, 'clear', lambda vm, a: (a[0].f.update(p=0, lim=len(a[0].f['d'])), a[0])[1])
import zlib as _z
INF = 'java/util/zip/Inflater'
def infSet(vm, a): a[0].f['in'] = jvmbytes(a[1] if len(a) == 2 else a[1][a[2]:a[2]+a[3]]); a[0].f['out'] = None; a[0].f['op'] = 0
def jvmbytes(x): return bytes(v & 255 for v in x)
def infRun(vm, a):
    o = a[0]
    if o.f.get('out') is None:
        try: o.f['out'] = _z.decompress(o.f['in'], -15 if o.f.get('nowrap') else 15)
        except Exception: vm.throw('java/util/zip/DataFormatException', 'bad data')
    buf = a[1]; off = a[2] if len(a) > 2 else 0; n = a[3] if len(a) > 2 else len(buf)
    ch = o.f['out'][o.f['op']:o.f['op']+n]; buf[off:off+len(ch)] = [i8(x) for x in ch]; o.f['op'] += len(ch); return len(ch)
N(INF, 'setInput', infSet); N(INF, 'inflate', infRun); N(INF, 'finished', lambda vm, a: 1 if a[0].f.get('out') is not None and a[0].f['op'] >= len(a[0].f['out']) else 0)
N(INF, 'end', lambda vm, a: None); N(INF, 'needsInput', lambda vm, a: 0); N(INF, 'getTotalOut', lambda vm, a: a[0].f.get('op', 0)); N(INF, 'reset', lambda vm, a: None)
jvm.linkSuper('java/lang/Exception', 'java/util/zip/DataFormatException'); jvm.linkSuper('java/lang/RuntimeException', 'java/nio/BufferUnderflowException')
