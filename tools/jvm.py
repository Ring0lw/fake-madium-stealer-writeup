# jvm.py
# Made by Ring0 at 2026-12-20
# Updated at 2026-12-20

import sys, os, struct, hashlib, base64, math
from classFile import ClassFile, parseDesc, insnLen

M32 = 0xFFFFFFFF
M64 = (1 << 64) - 1
def i32(x): return ((x + 0x80000000) & M32) - 0x80000000
def i64(x): return ((x + 0x8000000000000000) & M64) - 0x8000000000000000
def i8(x): return ((x + 128) & 255) - 128
def i16(x): return ((x + 32768) & 65535) - 32768
def f32(x):
    try: return struct.unpack('f', struct.pack('f', x))[0]
    except OverflowError: return math.copysign(math.inf, x)

class Top:
    def __repr__(self): return 'TOP'
TOP = Top()
class JavaThrow(Exception):
    def __init__(self, obj): self.obj = obj
    def __str__(self): return 'JavaThrow(%s %r)' % (self.obj.cls, self.obj.f.get('message'))
class Unsupported(Exception): pass
class StepLimit(Exception): pass
def defret(d):
    c = d[d.index(')') + 1]
    return 0 if c in 'IZBCSJ' else 0.0 if c in 'FD' else None
class JObj:
    __slots__ = ('cls', 'f')
    def __init__(self, cls, f=None): self.cls = cls; self.f = {} if f is None else f
    def __repr__(self): return '<%s>' % self.cls
class JSB:
    __slots__ = ('s',)
    def __init__(self): self.s = ''
class JCls:
    __slots__ = ('name',)
    def __init__(self, name): self.name = name
    def __repr__(self): return 'Class(%s)' % self.name
class JMH:
    __slots__ = ('kind', 'cls', 'name', 'desc')
    def __init__(self, kind, cls, name, desc): self.kind = kind; self.cls = cls; self.name = name; self.desc = desc
class JMT:
    __slots__ = ('desc',)
    def __init__(self, desc): self.desc = desc

def jdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q

def hNop(vm, st, loc, a, b): pass
def hPush(vm, st, loc, a, b): st.append(a)
def hPush2(vm, st, loc, a, b): st.append(a); st.append(TOP)
def hLdcClass(vm, st, loc, a, b): st.append(vm.jcls(a))
def hLoad(vm, st, loc, a, b): st.append(loc[a])
def hLoad2(vm, st, loc, a, b): st.append(loc[a]); st.append(TOP)
def hStore(vm, st, loc, a, b): loc[a] = st.pop()
def hStore2(vm, st, loc, a, b): st.pop(); loc[a] = st.pop(); loc[a + 1] = TOP
def hAload(vm, st, loc, a, b):
    i = st.pop(); arr = st.pop()
    if arr is None: vm.throw('java/lang/NullPointerException')
    if i < 0 or i >= len(arr): vm.throw('java/lang/ArrayIndexOutOfBoundsException', str(i))
    st.append(arr[i])
def hAload2(vm, st, loc, a, b):
    i = st.pop(); arr = st.pop()
    if arr is None: vm.throw('java/lang/NullPointerException')
    if i < 0 or i >= len(arr): vm.throw('java/lang/ArrayIndexOutOfBoundsException', str(i))
    st.append(arr[i]); st.append(TOP)
def hAstore(vm, st, loc, a, b):
    v = st.pop(); i = st.pop(); arr = st.pop()
    if arr is None: vm.throw('java/lang/NullPointerException')
    if i < 0 or i >= len(arr): vm.throw('java/lang/ArrayIndexOutOfBoundsException', str(i))
    arr[i] = v
def hAstore2(vm, st, loc, a, b):
    st.pop(); v = st.pop(); i = st.pop(); arr = st.pop()
    if arr is None: vm.throw('java/lang/NullPointerException')
    if i < 0 or i >= len(arr): vm.throw('java/lang/ArrayIndexOutOfBoundsException', str(i))
    arr[i] = v
def hBastore(vm, st, loc, a, b):
    v = st.pop(); i = st.pop(); arr = st.pop()
    if arr is None: vm.throw('java/lang/NullPointerException')
    if i < 0 or i >= len(arr): vm.throw('java/lang/ArrayIndexOutOfBoundsException', str(i))
    arr[i] = ((v + 128) & 255) - 128
def hCastore(vm, st, loc, a, b):
    v = st.pop(); i = st.pop(); arr = st.pop()
    if arr is None: vm.throw('java/lang/NullPointerException')
    if i < 0 or i >= len(arr): vm.throw('java/lang/ArrayIndexOutOfBoundsException', str(i))
    arr[i] = v & 0xFFFF
def hSastore(vm, st, loc, a, b):
    v = st.pop(); i = st.pop(); arr = st.pop()
    if arr is None: vm.throw('java/lang/NullPointerException')
    if i < 0 or i >= len(arr): vm.throw('java/lang/ArrayIndexOutOfBoundsException', str(i))
    arr[i] = i16(v)
def hPop(vm, st, loc, a, b): st.pop()
def hPop2(vm, st, loc, a, b): st.pop(); st.pop()
def hDup(vm, st, loc, a, b): st.append(st[-1])
def hDupX1(vm, st, loc, a, b):
    v1 = st.pop(); v2 = st.pop(); st.append(v1); st.append(v2); st.append(v1)
def hDupX2(vm, st, loc, a, b):
    v1 = st.pop(); v2 = st.pop(); v3 = st.pop(); st.append(v1); st.append(v3); st.append(v2); st.append(v1)
def hDup2(vm, st, loc, a, b): st.extend(st[-2:])
def hDup2X1(vm, st, loc, a, b):
    v1 = st.pop(); v2 = st.pop(); v3 = st.pop(); st.extend((v2, v1, v3, v2, v1))
def hDup2X2(vm, st, loc, a, b):
    v1 = st.pop(); v2 = st.pop(); v3 = st.pop(); v4 = st.pop(); st.extend((v2, v1, v4, v3, v2, v1))
def hSwap(vm, st, loc, a, b): st[-1], st[-2] = st[-2], st[-1]

def hIadd(vm, st, loc, a, b): y = st.pop(); st[-1] = ((st[-1] + y + 0x80000000) & M32) - 0x80000000
def hIsub(vm, st, loc, a, b): y = st.pop(); st[-1] = ((st[-1] - y + 0x80000000) & M32) - 0x80000000
def hImul(vm, st, loc, a, b): y = st.pop(); st[-1] = ((st[-1] * y + 0x80000000) & M32) - 0x80000000
def hIdiv(vm, st, loc, a, b):
    y = st.pop()
    if y == 0: vm.throw('java/lang/ArithmeticException', '/ by zero')
    st[-1] = i32(jdiv(st[-1], y))
def hIrem(vm, st, loc, a, b):
    y = st.pop()
    if y == 0: vm.throw('java/lang/ArithmeticException', '/ by zero')
    x = st[-1]; st[-1] = i32(x - y * jdiv(x, y))
def hIneg(vm, st, loc, a, b): st[-1] = i32(-st[-1])
def hIshl(vm, st, loc, a, b): y = st.pop(); st[-1] = i32(st[-1] << (y & 31))
def hIshr(vm, st, loc, a, b): y = st.pop(); st[-1] = st[-1] >> (y & 31)
def hIushr(vm, st, loc, a, b): y = st.pop(); st[-1] = i32((st[-1] & M32) >> (y & 31))
def hIand(vm, st, loc, a, b): y = st.pop(); st[-1] &= y
def hIor(vm, st, loc, a, b): y = st.pop(); st[-1] |= y
def hIxor(vm, st, loc, a, b): y = st.pop(); st[-1] ^= y
def hLadd(vm, st, loc, a, b): st.pop(); y = st.pop(); st[-2] = i64(st[-2] + y)
def hLsub(vm, st, loc, a, b): st.pop(); y = st.pop(); st[-2] = i64(st[-2] - y)
def hLmul(vm, st, loc, a, b): st.pop(); y = st.pop(); st[-2] = i64(st[-2] * y)
def hLdiv(vm, st, loc, a, b):
    st.pop(); y = st.pop()
    if y == 0: vm.throw('java/lang/ArithmeticException', '/ by zero')
    st[-2] = i64(jdiv(st[-2], y))
def hLrem(vm, st, loc, a, b):
    st.pop(); y = st.pop()
    if y == 0: vm.throw('java/lang/ArithmeticException', '/ by zero')
    x = st[-2]; st[-2] = i64(x - y * jdiv(x, y))
def hLneg(vm, st, loc, a, b): st[-2] = i64(-st[-2])
def hLshl(vm, st, loc, a, b): y = st.pop(); st[-2] = i64(st[-2] << (y & 63))
def hLshr(vm, st, loc, a, b): y = st.pop(); st[-2] = st[-2] >> (y & 63)
def hLushr(vm, st, loc, a, b): y = st.pop(); st[-2] = i64((st[-2] & M64) >> (y & 63))
def hLand(vm, st, loc, a, b): st.pop(); y = st.pop(); st[-2] &= y
def hLor(vm, st, loc, a, b): st.pop(); y = st.pop(); st[-2] |= y
def hLxor(vm, st, loc, a, b): st.pop(); y = st.pop(); st[-2] ^= y
def hFadd(vm, st, loc, a, b): y = st.pop(); st[-1] = f32(st[-1] + y)
def hFsub(vm, st, loc, a, b): y = st.pop(); st[-1] = f32(st[-1] - y)
def hFmul(vm, st, loc, a, b): y = st.pop(); st[-1] = f32(st[-1] * y)
def hFdiv(vm, st, loc, a, b):
    y = st.pop(); x = st[-1]
    st[-1] = f32(x / y) if y != 0 else (math.nan if x == 0 or x != x else math.copysign(math.inf, x) * math.copysign(1, y))
def hFrem(vm, st, loc, a, b): y = st.pop(); st[-1] = f32(math.fmod(st[-1], y)) if y != 0 else math.nan
def hFneg(vm, st, loc, a, b): st[-1] = -st[-1]
def hDadd(vm, st, loc, a, b): st.pop(); y = st.pop(); st[-2] = st[-2] + y
def hDsub(vm, st, loc, a, b): st.pop(); y = st.pop(); st[-2] = st[-2] - y
def hDmul(vm, st, loc, a, b): st.pop(); y = st.pop(); st[-2] = st[-2] * y
def hDdiv(vm, st, loc, a, b):
    st.pop(); y = st.pop(); x = st[-2]
    st[-2] = x / y if y != 0 else (math.nan if x == 0 or x != x else math.copysign(math.inf, x) * math.copysign(1, y))
def hDrem(vm, st, loc, a, b): st.pop(); y = st.pop(); st[-2] = math.fmod(st[-2], y) if y != 0 else math.nan
def hDneg(vm, st, loc, a, b): st[-2] = -st[-2]
def hIinc(vm, st, loc, a, b): loc[a] = i32(loc[a] + b)
def hI2l(vm, st, loc, a, b): st.append(TOP)
def hI2f(vm, st, loc, a, b): st[-1] = f32(float(st[-1]))
def hI2d(vm, st, loc, a, b): st[-1] = float(st[-1]); st.append(TOP)
def hL2i(vm, st, loc, a, b): st.pop(); st[-1] = i32(st[-1])
def hL2f(vm, st, loc, a, b): st.pop(); st[-1] = f32(float(st[-1]))
def hL2d(vm, st, loc, a, b): st[-2] = float(st[-2])
def fl2int(x, bits):
    if x != x: return 0
    lo = -(1 << (bits - 1)); hi = (1 << (bits - 1)) - 1
    if x <= lo: return lo
    if x >= hi: return hi
    return int(x)
def hF2i(vm, st, loc, a, b): st[-1] = fl2int(st[-1], 32)
def hF2l(vm, st, loc, a, b): st[-1] = fl2int(st[-1], 64); st.append(TOP)
def hF2d(vm, st, loc, a, b): st.append(TOP)
def hD2i(vm, st, loc, a, b): st.pop(); st[-1] = fl2int(st[-1], 32)
def hD2l(vm, st, loc, a, b): st[-2] = fl2int(st[-2], 64)
def hD2f(vm, st, loc, a, b): st.pop(); st[-1] = f32(st[-1])
def hI2b(vm, st, loc, a, b): st[-1] = ((st[-1] + 128) & 255) - 128
def hI2c(vm, st, loc, a, b): st[-1] &= 0xFFFF
def hI2s(vm, st, loc, a, b): st[-1] = i16(st[-1])
def hLcmp(vm, st, loc, a, b):
    st.pop(); y = st.pop(); st.pop(); x = st.pop(); st.append((x > y) - (x < y))
def hFcmpl(vm, st, loc, a, b):
    y = st.pop(); x = st.pop(); st.append(-1 if (x != x or y != y) else (x > y) - (x < y))
def hFcmpg(vm, st, loc, a, b):
    y = st.pop(); x = st.pop(); st.append(1 if (x != x or y != y) else (x > y) - (x < y))
def hDcmpl(vm, st, loc, a, b):
    st.pop(); y = st.pop(); st.pop(); x = st.pop(); st.append(-1 if (x != x or y != y) else (x > y) - (x < y))
def hDcmpg(vm, st, loc, a, b):
    st.pop(); y = st.pop(); st.pop(); x = st.pop(); st.append(1 if (x != x or y != y) else (x > y) - (x < y))
def hIfeq(vm, st, loc, a, b):
    if st.pop() == 0: return a
def hIfne(vm, st, loc, a, b):
    if st.pop() != 0: return a
def hIflt(vm, st, loc, a, b):
    if st.pop() < 0: return a
def hIfge(vm, st, loc, a, b):
    if st.pop() >= 0: return a
def hIfgt(vm, st, loc, a, b):
    if st.pop() > 0: return a
def hIfle(vm, st, loc, a, b):
    if st.pop() <= 0: return a
def hIcmpeq(vm, st, loc, a, b):
    y = st.pop()
    if st.pop() == y: return a
def hIcmpne(vm, st, loc, a, b):
    y = st.pop()
    if st.pop() != y: return a
def hIcmplt(vm, st, loc, a, b):
    y = st.pop()
    if st.pop() < y: return a
def hIcmpge(vm, st, loc, a, b):
    y = st.pop()
    if st.pop() >= y: return a
def hIcmpgt(vm, st, loc, a, b):
    y = st.pop()
    if st.pop() > y: return a
def hIcmple(vm, st, loc, a, b):
    y = st.pop()
    if st.pop() <= y: return a
def refeq(x, y):
    if x is y: return True
    if type(x) is int and type(y) is int and -128 <= x <= 127: return x == y
    return False
def hAcmpeq(vm, st, loc, a, b):
    y = st.pop()
    if refeq(st.pop(), y): return a
def hAcmpne(vm, st, loc, a, b):
    y = st.pop()
    if not refeq(st.pop(), y): return a
def hGoto(vm, st, loc, a, b): return a
def hIfnull(vm, st, loc, a, b):
    if st.pop() is None: return a
def hIfnonnull(vm, st, loc, a, b):
    if st.pop() is not None: return a
def hTableswitch(vm, st, loc, a, b):
    v = st.pop() - a[1]
    return a[2][v] if 0 <= v < len(a[2]) else a[0]
def hLookupswitch(vm, st, loc, a, b): return a[1].get(st.pop(), a[0])
def hRet1(vm, st, loc, a, b): return (st.pop(),)
def hRet2(vm, st, loc, a, b): st.pop(); return (st.pop(),)
def hRet0(vm, st, loc, a, b): return (None,)
def hGetstatic(vm, st, loc, a, b):
    st.append(vm.getstatic(a))
    if b: st.append(TOP)
def hPutstatic(vm, st, loc, a, b):
    if b: st.pop()
    vm.putstatic(a, st.pop())
def hGetfield(vm, st, loc, a, b):
    o = st.pop()
    if o is None: vm.throw('java/lang/NullPointerException')
    v = o.f.get(a[1], vm)
    if v is vm: v = vm.default(a[2])
    st.append(v)
    if b: st.append(TOP)
def hPutfield(vm, st, loc, a, b):
    if b: st.pop()
    v = st.pop(); o = st.pop()
    if o is None: vm.throw('java/lang/NullPointerException')
    o.f[a[1]] = v
def hNew(vm, st, loc, a, b): st.append(vm.new(a))
def hNewarray(vm, st, loc, a, b):
    n = st.pop()
    if n < 0: vm.throw('java/lang/NegativeArraySizeException')
    st.append([a] * n)
def hMultianew(vm, st, loc, a, b):
    dims = [st.pop() for _ in range(b)][::-1]
    def mk(d, t):
        if d == len(dims) - 1: return [vm.default(t[1:])] * dims[d]
        return [mk(d + 1, t[1:]) for _ in range(dims[d])]
    st.append(mk(0, a))
def hArraylength(vm, st, loc, a, b):
    arr = st.pop()
    if arr is None: vm.throw('java/lang/NullPointerException')
    st.append(len(arr))
def hAthrow(vm, st, loc, a, b):
    o = st.pop()
    if o is None: vm.throw('java/lang/NullPointerException')
    raise JavaThrow(o)
def hCheckcast(vm, st, loc, a, b):
    o = st[-1]
    if o is not None and type(o) is JObj and vm.load(o.cls) is not None and vm.load(a) is not None and not vm.instanceof(o, a): vm.throw('java/lang/ClassCastException', a)
def hInstanceof(vm, st, loc, a, b): st[-1] = 1 if vm.instanceof(st[-1], a) else 0
def hInvoke(vm, st, loc, a, b):
    kind, cls, name, desc, cat2rev, nargs, retk = a
    args = [None] * nargs; i = nargs
    for c2 in cat2rev:
        if c2: st.pop()
        i -= 1; args[i] = st.pop()
    if i: args[0] = st.pop()
    try:
        r = vm.call(kind, cls, name, desc, args, st, loc)
    except Unsupported:
        if not vm.skip: raise
        r = defret(desc)
    if retk == 1: st.append(r)
    elif retk == 2: st.append(r); st.append(TOP)
def hIndy(vm, st, loc, a, b):
    cat2rev, nargs, retk = a[4], a[5], a[6]
    args = [None] * nargs; i = nargs
    for c2 in cat2rev:
        if c2: st.pop()
        i -= 1; args[i] = st.pop()
    try:
        r = vm.indy(a, args)
    except Unsupported:
        if not vm.skip: raise
        r = defret(a[3])
    if retk == 1: st.append(r)
    elif retk == 2: st.append(r); st.append(TOP)
def hUnsup(vm, st, loc, a, b): raise Unsupported('opcode %d' % a)

SIMPLE = {0: hNop, 87: hPop, 88: hPop2, 89: hDup, 90: hDupX1, 91: hDupX2, 92: hDup2, 93: hDup2X1, 94: hDup2X2, 95: hSwap,
    96: hIadd, 97: hLadd, 98: hFadd, 99: hDadd, 100: hIsub, 101: hLsub, 102: hFsub, 103: hDsub, 104: hImul, 105: hLmul, 106: hFmul, 107: hDmul,
    108: hIdiv, 109: hLdiv, 110: hFdiv, 111: hDdiv, 112: hIrem, 113: hLrem, 114: hFrem, 115: hDrem, 116: hIneg, 117: hLneg, 118: hFneg, 119: hDneg,
    120: hIshl, 121: hLshl, 122: hIshr, 123: hLshr, 124: hIushr, 125: hLushr, 126: hIand, 127: hLand, 128: hIor, 129: hLor, 130: hIxor, 131: hLxor,
    133: hI2l, 134: hI2f, 135: hI2d, 136: hL2i, 137: hL2f, 138: hL2d, 139: hF2i, 140: hF2l, 141: hF2d, 142: hD2i, 143: hD2l, 144: hD2f,
    145: hI2b, 146: hI2c, 147: hI2s, 148: hLcmp, 149: hFcmpl, 150: hFcmpg, 151: hDcmpl, 152: hDcmpg,
    172: hRet1, 173: hRet2, 174: hRet1, 175: hRet2, 176: hRet1, 177: hRet0, 190: hArraylength, 191: hAthrow, 194: hPop, 195: hPop,
    46: hAload, 47: hAload2, 48: hAload, 49: hAload2, 50: hAload, 51: hAload, 52: hAload, 53: hAload,
    79: hAstore, 80: hAstore2, 81: hAstore, 82: hAstore2, 83: hAstore, 84: hBastore, 85: hCastore, 86: hSastore}
BRANCH = {153: hIfeq, 154: hIfne, 155: hIflt, 156: hIfge, 157: hIfgt, 158: hIfle, 159: hIcmpeq, 160: hIcmpne, 161: hIcmplt, 162: hIcmpge,
    163: hIcmpgt, 164: hIcmple, 165: hAcmpeq, 166: hAcmpne, 167: hGoto, 198: hIfnull, 199: hIfnonnull}
NEWARR = {4: 0, 5: 0, 6: 0.0, 7: 0.0, 8: 0, 9: 0, 10: 0, 11: 0}
STRING_BSM = '(Ljava/lang/invoke/MethodHandles$Lookup;Ljava/lang/String;Ljava/lang/invoke/MethodType;ILjava/lang/invoke/MethodHandle;ILjava/lang/invoke/MethodHandle;Ljava/lang/invoke/MethodHandle;)Ljava/lang/invoke/CallSite;'

EXC_SUPER = {}
def linkSuper(parent, *kids):
    for k in kids: EXC_SUPER['java/lang/' + k if '/' not in k else k] = 'java/lang/' + parent if '/' not in parent else parent
linkSuper('Object', 'Throwable'); linkSuper('Throwable', 'Exception', 'Error')
linkSuper('Exception', 'RuntimeException', 'java/io/IOException', 'ReflectiveOperationException', 'java/security/GeneralSecurityException', 'InterruptedException', 'CloneNotSupportedException', 'java/sql/SQLException')
linkSuper('RuntimeException', 'IllegalStateException', 'IllegalArgumentException', 'ArithmeticException', 'NullPointerException', 'ClassCastException', 'IndexOutOfBoundsException', 'NegativeArraySizeException', 'SecurityException', 'UnsupportedOperationException', 'ArrayStoreException', 'java/util/NoSuchElementException', 'java/util/ConcurrentModificationException')
linkSuper('IllegalArgumentException', 'NumberFormatException'); linkSuper('IndexOutOfBoundsException', 'ArrayIndexOutOfBoundsException', 'StringIndexOutOfBoundsException')
linkSuper('ReflectiveOperationException', 'ClassNotFoundException', 'NoSuchMethodException', 'NoSuchFieldException', 'IllegalAccessException', 'InstantiationException', 'java/lang/reflect/InvocationTargetException')
linkSuper('java/security/GeneralSecurityException', 'java/security/NoSuchAlgorithmException', 'java/security/InvalidKeyException')
linkSuper('Error', 'LinkageError', 'VirtualMachineError', 'AssertionError'); linkSuper('LinkageError', 'BootstrapMethodError', 'ExceptionInInitializerError', 'NoClassDefFoundError', 'IncompatibleClassChangeError', 'UnsatisfiedLinkError', 'VerifyError')
linkSuper('VirtualMachineError', 'StackOverflowError', 'OutOfMemoryError', 'InternalError'); linkSuper('IncompatibleClassChangeError', 'NoSuchMethodError', 'NoSuchFieldError', 'IllegalAccessError', 'AbstractMethodError')
linkSuper('java/io/IOException', 'java/io/FileNotFoundException', 'java/io/UncheckedIOException', 'java/io/EOFException')

class Loaded:
    __slots__ = ('cf', 'statics', 'state', 'partial')

class VM:
    def __init__(self, root, step_limit=200_000_000):
        self.root = root; self.classes = {}; self.frames = []; self.interned = {}; self.jclsc = {}
        self.sfcache = {}; self.mcache = {}; self.steps = 0; self.step_limit = step_limit
        self.strings = []; self.log = []; self.site = None; self.tolerant = False; self.unsup = {}; self.skip = False; self.name_mode = {}
    def intern(self, s):
        v = self.interned.get(s)
        if v is None: v = self.interned[s] = s
        return v
    def jcls(self, name):
        v = self.jclsc.get(name)
        if v is None: v = self.jclsc[name] = JCls(name)
        return v
    def load(self, name):
        lc = self.classes.get(name, self)
        if lc is not self: return lc
        p = os.path.join(self.root, name + '.class'); lc = None
        if not name.startswith('[') and os.path.isfile(p):
            lc = Loaded(); lc.cf = ClassFile(open(p, 'rb').read()); lc.state = 0; lc.partial = None; lc.statics = {}
            for fl, n, d, cv in lc.cf.fields:
                if fl & 8:
                    v = self.default(d)
                    if cv is not None:
                        t, val = lc.cf.cp[cv]
                        v = self.intern(lc.cf.utf(val)) if t == 8 else val
                    lc.statics[n] = v
        self.classes[name] = lc
        return lc
    def default(self, d):
        c = d[0]
        if c in 'IZBCSJ': return 0
        if c in 'FD': return 0.0
        return None
    def init(self, name):
        lc = self.load(name)
        if lc is None or lc.state: return lc
        lc.state = 1
        if lc.cf.super: self.init(lc.cf.super)
        m = lc.cf.methods.get(('<clinit>', '()V'))
        if m is not None:
            if self.tolerant:
                try: self.run(m, [])
                except (Unsupported, JavaThrow, StepLimit, TypeError, AttributeError, KeyError, IndexError, ValueError, RecursionError) as e:
                    del self.frames[:]
                    lc.partial = '%s: %s' % (type(e).__name__, e)
                    self.log.append('clinit %s partial %s' % (name.encode('unicode_escape').decode(), lc.partial))
            else:
                self.run(m, [])
        lc.state = 2
        return lc
    def throw(self, cls, msg=None):
        raise JavaThrow(JObj(cls, {'message': msg}))
    def supers(self, name):
        seen = []; todo = [name]
        while todo:
            n = todo.pop()
            if n is None or n in seen: continue
            seen.append(n)
            lc = self.load(n)
            if lc is not None:
                todo.append(lc.cf.super); todo.extend(lc.cf.interfaces)
            else:
                todo.append(EXC_SUPER.get(n))
        return seen
    def instanceof(self, o, target):
        if o is None: return False
        if target == 'java/lang/Object': return True
        t = type(o)
        if t is JObj: return target in self.supers(o.cls)
        if t is str: return target in ('java/lang/String', 'java/lang/CharSequence', 'java/lang/Comparable')
        if t is list: return target.startswith('[')
        if t is int: return target in ('java/lang/Integer', 'java/lang/Long', 'java/lang/Number', 'java/lang/Character', 'java/lang/Boolean', 'java/lang/Byte', 'java/lang/Short', 'java/lang/Comparable')
        if t is float: return target in ('java/lang/Double', 'java/lang/Float', 'java/lang/Number')
        if t is JSB: return target in ('java/lang/StringBuilder', 'java/lang/CharSequence')
        if t is JCls: return target == 'java/lang/Class'
        return False
    def new(self, cls):
        if cls == 'java/lang/StringBuilder' or cls == 'java/lang/StringBuffer': return JSB()
        lc = self.init(cls)
        return JObj(cls)
    def fieldOwner(self, cls, name):
        c = cls
        while c is not None:
            lc = self.load(c)
            if lc is None: return None
            if name in lc.statics: return lc
            for i in lc.cf.interfaces:
                li = self.load(i)
                if li is not None and name in li.statics: return li
            c = lc.cf.super
        return None
    def getstatic(self, a):
        d = self.sfcache.get(a)
        if d is None:
            lc = self.fieldOwner(a[0], a[1])
            if lc is None:
                v = JSTAT.get((a[0], a[1]), self)
                if v is self: raise Unsupported('getstatic %s.%s' % (a[0], a[1]))
                return v
            self.init(lc.cf.name); d = self.sfcache[a] = lc.statics
        return d[a[1]]
    def putstatic(self, a, v):
        d = self.sfcache.get(a)
        if d is None:
            lc = self.fieldOwner(a[0], a[1])
            if lc is None: raise Unsupported('putstatic %s.%s' % (a[0], a[1]))
            self.init(lc.cf.name); d = self.sfcache[a] = lc.statics
        d[a[1]] = v
    def findMethod(self, cls, name, desc):
        k = (cls, name, desc); m = self.mcache.get(k, self)
        if m is not self: return m
        m = None; todo = [cls]; seen = set()
        while todo:
            c = todo.pop(0)
            if c is None or c in seen: continue
            seen.add(c); lc = self.load(c)
            if lc is None: continue
            mm = lc.cf.methods.get((name, desc))
            if mm is not None and mm.code is not None: m = mm; break
            todo.insert(0, lc.cf.super); todo.extend(lc.cf.interfaces)
        self.mcache[k] = m
        return m
    def call(self, kind, cls, name, desc, args, st=None, loc=None):
        m = None
        if kind == 184:
            m = self.findMethod(cls, name, desc)
            if m is not None: self.init(m.cls.name)
        elif kind == 183:
            m = self.findMethod(cls, name, desc)
        else:
            r = args[0]
            if r is None: self.throw('java/lang/NullPointerException', name)
            if type(r) is JObj:
                m = self.findMethod(r.cls, name, desc)
            else:
                m = None
        if m is not None: return self.run(m, args)
        f = NAT.get((cls, name, desc)) or NAT.get((cls, name))
        if f is None and kind != 184 and type(args[0]) is JObj:
            for c in self.supers(args[0].cls):
                f = NAT.get((c, name, desc)) or NAT.get((c, name))
                if f is not None: break
        if f is None and kind != 184:
            t = type(args[0])
            c = 'java/lang/String' if t is str else 'java/lang/StringBuilder' if t is JSB else 'java/lang/Object'
            f = NAT.get((c, name, desc)) or NAT.get((c, name)) or NAT.get(('java/lang/Object', name, desc)) or NAT.get(('java/lang/Object', name))
        if f is None:
            if name == '<init>' and self.load(cls) is None:
                o = args[0]
                if type(o) is JObj:
                    o.f['args'] = args[1:]
                    for x in args[1:]:
                        if type(x) is str: o.f.setdefault('message', x)
                        elif type(x) is JObj: o.f.setdefault('cause', x)
                    return None
            key = '%s.%s%s' % (cls, name, desc)
            self.unsup[key] = self.unsup.get(key, 0) + 1
            self.last_frames = list(self.frames)
            raise Unsupported('call ' + key)
        r = f(self, args)
        if name == '<init>' and cls == 'java/lang/String':
            o = args[0]
            for i in range(len(st) - 1, -1, -1):
                if st[i] is o: st[i] = r
            for i in range(len(loc)):
                if loc[i] is o: loc[i] = r
            return None
        return r
    def indy(self, a, args):
        bsm, sargs, name, desc = a[0], a[1], a[2], a[3]
        if bsm[1] == 'java/lang/invoke/StringConcatFactory':
            recipe = sargs[0] if sargs else '\x01' * len(args); consts = list(sargs[1:]); ai = 0; out = []
            at = a[7]
            for ch in recipe:
                if ch == '\x01': out.append(jstr(self, args[ai], at[ai])); ai += 1
                elif ch == '\x02': out.append(jstr(self, consts.pop(0), 'L'))
                else: out.append(ch)
            return ''.join(out)
        if bsm[3] == STRING_BSM and desc == '(II)Ljava/lang/String;':
            return self.hashiraString(a, args)
        raise Unsupported('indy %s %s' % (bsm[2].encode('unicode_escape').decode(), desc[:50]))
    def hashiraString(self, a, args, quiet=False):
        sargs = a[1]; dec = sargs[1]; res = sargs[3]; cf = a[8]
        m = cf.methods[(dec.name, dec.desc)]
        names = [None, res.name] + [k[0] for k in cf.methods if k[0] != res.name]
        last = None; depth = len(self.frames)
        for nm in names:
            if nm is not None: self.frames.append((cf.name, nm))
            try:
                r = self.run(m, list(args))
                if not quiet: self.strings.append((cf.name, a[9], a[10], r))
                k = 0 if nm is res.name else 1 if nm is None else 2
                self.name_mode[k] = self.name_mode.get(k, 0) + 1
                return r
            except JavaThrow as e:
                last = e
            finally:
                del self.frames[depth:]
        raise last
    def decode(self, m):
        code = m.code; cf = m.cls; n = len(code); ins = [None] * n; pc = 0; U = struct.unpack
        while pc < n:
            op = code[pc]; l = insnLen(code, pc); npc = pc + l; a = b = None
            fn = SIMPLE.get(op)
            if fn is not None: pass
            elif op in BRANCH: fn = BRANCH[op]; a = pc + U('>h', code[pc+1:pc+3])[0]
            elif op == 1: fn = hPush
            elif op <= 8: fn = hPush; a = op - 3
            elif op <= 10: fn = hPush2; a = op - 9
            elif op <= 13: fn = hPush; a = float(op - 11)
            elif op <= 15: fn = hPush2; a = float(op - 14)
            elif op == 16: fn = hPush; a = U('>b', code[pc+1:pc+2])[0]
            elif op == 17: fn = hPush; a = U('>h', code[pc+1:pc+3])[0]
            elif op <= 20:
                idx = code[pc+1] if op == 18 else U('>H', code[pc+1:pc+3])[0]
                t, val = cf.cp[idx]
                if t in (3, 4): fn = hPush; a = val
                elif t in (5, 6): fn = hPush2; a = val
                elif t == 8: fn = hPush; a = self.intern(cf.utf(val))
                elif t == 7: fn = hLdcClass; a = cf.utf(val)
                elif t == 15: fn = hPush; a = JMH(*cf.mh(idx))
                elif t == 16: fn = hPush; a = JMT(cf.utf(val))
                else: fn = hUnsup; a = 1000 + t
            elif op <= 25: fn = hLoad2 if op in (22, 24) else hLoad; a = code[pc+1]
            elif op <= 45: k = op - 26; fn = hLoad2 if k // 4 in (1, 3) else hLoad; a = k % 4
            elif 54 <= op <= 58: fn = hStore2 if op in (55, 57) else hStore; a = code[pc+1]
            elif 59 <= op <= 78: k = op - 59; fn = hStore2 if k // 4 in (1, 3) else hStore; a = k % 4
            elif op == 132: fn = hIinc; a = code[pc+1]; b = U('>b', code[pc+2:pc+3])[0]
            elif op == 200: fn = hGoto; a = pc + U('>i', code[pc+1:pc+5])[0]
            elif op == 170:
                p = (pc + 4) & ~3; d, lo, hi = U('>iii', code[p:p+12])
                fn = hTableswitch; a = (pc + d, lo, [pc + x for x in U('>%di' % (hi - lo + 1), code[p+12:p+12+4*(hi-lo+1)])])
            elif op == 171:
                p = (pc + 4) & ~3; d, cnt = U('>ii', code[p:p+8]); v = U('>%di' % (cnt * 2), code[p+8:p+8+8*cnt])
                fn = hLookupswitch; a = (pc + d, {v[i]: pc + v[i+1] for i in range(0, len(v), 2)})
            elif op in (178, 179, 180, 181):
                c, nm, d = cf.ref(U('>H', code[pc+1:pc+3])[0])
                fn = {178: hGetstatic, 179: hPutstatic, 180: hGetfield, 181: hPutfield}[op]; a = (c, nm, d); b = d[0] in 'JD'
            elif op in (182, 183, 184, 185):
                c, nm, d = cf.ref(U('>H', code[pc+1:pc+3])[0]); at, rt = parseDesc(d)
                fn = hInvoke; a = (op, c, nm, d, [t in ('J', 'D') for t in reversed(at)], len(at) + (op != 184), 0 if rt == 'V' else 2 if rt in ('J', 'D') else 1)
            elif op == 186:
                bi, nt = cf.cp[U('>H', code[pc+1:pc+3])[0]][1]; nm, d = cf.nat(nt); ref, bargs = cf.bootstrap[bi]; at, rt = parseDesc(d); sa = []
                for x in bargs:
                    t, val = cf.cp[x]
                    sa.append(val if t in (3, 4, 5, 6) else self.intern(cf.utf(val)) if t == 8 else self.jcls(cf.utf(val)) if t == 7 else JMH(*cf.mh(x)) if t == 15 else JMT(cf.utf(val)) if t == 16 else None)
                fn = hIndy; a = (cf.mh(ref), sa, nm, d, [t in ('J', 'D') for t in reversed(at)], len(at), 0 if rt == 'V' else 2 if rt in ('J', 'D') else 1, at, cf, m.name, pc)
            elif op == 187: fn = hNew; a = cf.clsName(U('>H', code[pc+1:pc+3])[0])
            elif op == 188: fn = hNewarray; a = NEWARR[code[pc+1]]
            elif op == 189: fn = hNewarray; a = None
            elif op == 192: fn = hCheckcast; a = cf.clsName(U('>H', code[pc+1:pc+3])[0])
            elif op == 193: fn = hInstanceof; a = cf.clsName(U('>H', code[pc+1:pc+3])[0])
            elif op == 197: fn = hMultianew; a = cf.clsName(U('>H', code[pc+1:pc+3])[0]); b = code[pc+3]
            elif op == 196:
                o2 = code[pc+1]; idx = U('>H', code[pc+2:pc+4])[0]
                if o2 == 132: fn = hIinc; a = idx; b = U('>h', code[pc+4:pc+6])[0]
                elif o2 in (21, 23, 25): fn = hLoad; a = idx
                elif o2 in (22, 24): fn = hLoad2; a = idx
                elif o2 in (54, 56, 58): fn = hStore; a = idx
                elif o2 in (55, 57): fn = hStore2; a = idx
                else: fn = hUnsup; a = op
            else: fn = hUnsup; a = op
            ins[pc] = (fn, a, b, npc); pc = npc
        m.insns = ins
        return ins
    def findHandler(self, m, pc, obj):
        for s, e, h, ct in m.exc:
            if s <= pc < e and (ct == 0 or self.instanceof(obj, m.cls.clsName(ct))): return h
        return None
    def run(self, m, args):
        ins = m.insns or self.decode(m)
        loc = []
        if not (m.flags & 8): loc.append(args[0]); args = args[1:]
        for v, t in zip(args, m.argtypes):
            loc.append(v)
            if t == 'J' or t == 'D': loc.append(TOP)
        loc.extend([None] * (m.max_locals - len(loc)))
        st = []; pc = 0; frames = self.frames
        frames.append((m.cls.name, m.name))
        if len(frames) > 1500: raise StepLimit('stack depth')
        n = 0
        try:
            while True:
                fn, a, b, npc = ins[pc]
                n += 1
                try:
                    r = fn(self, st, loc, a, b)
                except JavaThrow as e:
                    h = self.findHandler(m, pc, e.obj)
                    if h is None: raise
                    del st[:]; st.append(e.obj); pc = h
                    continue
                except (TypeError, AttributeError, KeyError, IndexError, ValueError) as e:
                    if not self.skip: raise
                    o = JObj('java/lang/NullPointerException', {'message': 'py:' + str(e)[:80]})
                    h = self.findHandler(m, pc, o)
                    if h is None: raise JavaThrow(o)
                    del st[:]; st.append(o); pc = h
                    continue
                if r is None: pc = npc
                elif r.__class__ is int: pc = r
                else: return r[0]
                if n & 0xFFFF == 0:
                    self.steps += 0x10000
                    if self.steps > self.step_limit: raise StepLimit('step limit')
        finally:
            frames.pop()

def jstr(vm, v, t='L'):
    if v is None: return 'null'
    ty = type(v)
    if ty is str: return v
    if ty is int:
        if t == 'C': return chr(v)
        if t == 'Z': return 'true' if v else 'false'
        return str(v)
    if ty is float: return repr(v)
    if ty is JSB: return v.s
    if ty is JCls: return 'class ' + v.name.replace('/', '.')
    if ty is JObj:
        m = vm.findMethod(v.cls, 'toString', '()Ljava/lang/String;')
        if m is not None: return vm.run(m, [v])
        return v.cls.replace('/', '.') + '@1'
    return str(v)
def units(s):
    if all(ord(c) < 0x10000 for c in s): return s
    out = []
    for c in s:
        o = ord(c)
        if o >= 0x10000:
            o -= 0x10000; out.append(chr(0xD800 + (o >> 10))); out.append(chr(0xDC00 + (o & 0x3FF)))
        else: out.append(c)
    return ''.join(out)
def decBytes(arr, cs='UTF-8'):
    b = bytes(x & 255 for x in arr)
    cs = (cs or 'UTF-8').upper()
    if cs in ('ISO-8859-1', 'LATIN1'): return b.decode('latin1')
    if cs == 'US-ASCII': return b.decode('ascii', errors='replace')
    if cs.startswith('UTF-16'): return b.decode('utf-16-be' if cs != 'UTF-16LE' else 'utf-16-le', errors='surrogatepass')
    return units(b.decode('utf-8', errors='replace'))
def encBytes(s, cs='UTF-8'):
    cs = (cs or 'UTF-8').upper()
    if cs in ('ISO-8859-1', 'LATIN1'): return [i8(ord(c)) if ord(c) < 256 else 63 for c in s]
    if cs == 'US-ASCII': return [ord(c) if ord(c) < 128 else 63 for c in s]
    out = bytearray(); i = 0; n = len(s)
    while i < n:
        o = ord(s[i])
        if 0xD800 <= o < 0xDC00 and i + 1 < n and 0xDC00 <= ord(s[i+1]) < 0xE000:
            out += chr(0x10000 + ((o - 0xD800) << 10) + (ord(s[i+1]) - 0xDC00)).encode('utf-8'); i += 2; continue
        if 0xD800 <= o < 0xE000: out.append(63)
        else: out += s[i].encode('utf-8')
        i += 1
    return [i8(x) for x in out]
def shash(s):
    h = 0
    for c in s: h = (31 * h + ord(c)) & M32
    return i32(h)
def csname(o): return o if type(o) is str else (o.f.get('name') if o is not None else 'UTF-8')

NAT = {}
JSTAT = {}
def nat(cls, name, desc=None):
    def d(f):
        NAT[(cls, name, desc) if desc else (cls, name)] = f
        return f
    return d
def N(cls, name, f, desc=None): NAT[(cls, name, desc) if desc else (cls, name)] = f

S = 'java/lang/String'
def sidx(vm, s, i):
    if i < 0 or i >= len(s): vm.throw('java/lang/StringIndexOutOfBoundsException', str(i))
    return ord(s[i])
def ssub(vm, a):
    s = a[0]; b = a[1]; e = a[2] if len(a) > 2 else len(s)
    if b < 0 or e > len(s) or b > e: vm.throw('java/lang/StringIndexOutOfBoundsException', '%d %d' % (b, e))
    return s[b:e]
N(S, 'length', lambda vm, a: len(a[0])); N(S, 'charAt', lambda vm, a: sidx(vm, a[0], a[1])); N(S, 'substring', ssub); N(S, 'subSequence', ssub)
N(S, 'toCharArray', lambda vm, a: [ord(c) for c in a[0]]); N(S, 'intern', lambda vm, a: vm.intern(a[0]))
N(S, 'equals', lambda vm, a: 1 if type(a[1]) is str and a[0] == a[1] else 0); N(S, 'hashCode', lambda vm, a: shash(a[0]))
N(S, 'isEmpty', lambda vm, a: 1 if not a[0] else 0); N(S, 'concat', lambda vm, a: a[0] + a[1]); N(S, 'toString', lambda vm, a: a[0])
N(S, 'replace', lambda vm, a: a[0].replace(chr(a[1]), chr(a[2])), '(CC)Ljava/lang/String;')
N(S, 'replace', lambda vm, a: a[0].replace(jstr(vm, a[1]), jstr(vm, a[2])), '(Ljava/lang/CharSequence;Ljava/lang/CharSequence;)Ljava/lang/String;')
N(S, 'indexOf', lambda vm, a: a[0].find(chr(a[1])), '(I)I'); N(S, 'indexOf', lambda vm, a: a[0].find(a[1]), '(Ljava/lang/String;)I')
N(S, 'indexOf', lambda vm, a: a[0].find(chr(a[1]), max(a[2], 0)), '(II)I'); N(S, 'indexOf', lambda vm, a: a[0].find(a[1], max(a[2], 0)), '(Ljava/lang/String;I)I')
N(S, 'lastIndexOf', lambda vm, a: a[0].rfind(chr(a[1])), '(I)I'); N(S, 'lastIndexOf', lambda vm, a: a[0].rfind(a[1]), '(Ljava/lang/String;)I')
N(S, 'startsWith', lambda vm, a: 1 if a[0].startswith(a[1], a[2] if len(a) > 2 else 0) else 0); N(S, 'endsWith', lambda vm, a: 1 if a[0].endswith(a[1]) else 0)
N(S, 'contains', lambda vm, a: 1 if jstr(vm, a[1]) in a[0] else 0); N(S, 'trim', lambda vm, a: a[0].strip(''.join(map(chr, range(33)))))
N(S, 'toLowerCase', lambda vm, a: a[0].lower()); N(S, 'toUpperCase', lambda vm, a: a[0].upper())
N(S, 'equalsIgnoreCase', lambda vm, a: 1 if type(a[1]) is str and a[0].lower() == a[1].lower() else 0)
N(S, 'compareTo', lambda vm, a: (a[0] > a[1]) - (a[0] < a[1])); N(S, 'getBytes', lambda vm, a: encBytes(a[0], csname(a[1]) if len(a) > 1 else 'UTF-8'))
N(S, 'valueOf', lambda vm, a: ''.join(map(chr, a[0])), '([C)Ljava/lang/String;'); N(S, 'valueOf', lambda vm, a: chr(a[0]), '(C)Ljava/lang/String;')
N(S, 'valueOf', lambda vm, a: 'true' if a[0] else 'false', '(Z)Ljava/lang/String;'); N(S, 'valueOf', lambda vm, a: jstr(vm, a[0]))
N(S, 'copyValueOf', lambda vm, a: ''.join(map(chr, a[0])))
N(S, 'repeat', lambda vm, a: a[0] * a[1]); N(S, 'strip', lambda vm, a: a[0].strip()); N(S, 'isBlank', lambda vm, a: 1 if not a[0].strip() else 0)
N(S, 'codePointAt', lambda vm, a: sidx(vm, a[0], a[1]))
N(S, '<init>', lambda vm, a: '', '()V'); N(S, '<init>', lambda vm, a: a[1], '(Ljava/lang/String;)V')
N(S, '<init>', lambda vm, a: ''.join(map(chr, a[1])), '([C)V'); N(S, '<init>', lambda vm, a: ''.join(map(chr, a[1][a[2]:a[2]+a[3]])), '([CII)V')
N(S, '<init>', lambda vm, a: decBytes(a[1]), '([B)V'); N(S, '<init>', lambda vm, a: decBytes(a[1], csname(a[2])), '([BLjava/nio/charset/Charset;)V')
N(S, '<init>', lambda vm, a: decBytes(a[1], a[2]), '([BLjava/lang/String;)V')
N(S, '<init>', lambda vm, a: decBytes(a[1][a[2]:a[2]+a[3]], csname(a[4])), '([BIILjava/nio/charset/Charset;)V'); N(S, '<init>', lambda vm, a: decBytes(a[1][a[2]:a[2]+a[3]]), '([BII)V')
N(S, '<init>', lambda vm, a: a[1].s, '(Ljava/lang/StringBuilder;)V')
for cs in ('UTF_8', 'ISO_8859_1', 'US_ASCII', 'UTF_16', 'UTF_16BE', 'UTF_16LE'): JSTAT[('java/nio/charset/StandardCharsets', cs)] = JObj('java/nio/charset/Charset', {'name': cs.replace('_', '-', 1).replace('8859_1', '8859-1')})
N('java/nio/charset/Charset', 'forName', lambda vm, a: JObj('java/nio/charset/Charset', {'name': a[0]})); N('java/nio/charset/Charset', 'name', lambda vm, a: a[0].f['name'])
N('java/nio/charset/Charset', 'defaultCharset', lambda vm, a: JSTAT[('java/nio/charset/StandardCharsets', 'UTF_8')])

for SB in ('java/lang/StringBuilder', 'java/lang/StringBuffer'):
    def sbInit(vm, a):
        a[0].s = a[1] if len(a) > 1 and type(a[1]) is str else ''
    N(SB, '<init>', sbInit)
    def sbApp(t):
        def f(vm, a): a[0].s += jstr(vm, a[1], t); return a[0]
        return f
    N(SB, 'append', sbApp('L'))
    N(SB, 'append', sbApp('C'), '(C)L%s;' % SB); N(SB, 'append', sbApp('Z'), '(Z)L%s;' % SB)
    def sbAppc(vm, a): a[0].s += ''.join(map(chr, a[1] if len(a) == 2 else a[1][a[2]:a[2]+a[3]])); return a[0]
    N(SB, 'append', sbAppc, '([C)L%s;' % SB); N(SB, 'append', sbAppc, '([CII)L%s;' % SB)
    def sbApps(vm, a): a[0].s += jstr(vm, a[1])[a[2]:a[3]]; return a[0]
    N(SB, 'append', sbApps, '(Ljava/lang/CharSequence;II)L%s;' % SB)
    def sbRev(vm, a):
        r = list(a[0].s[::-1])
        for i in range(len(r) - 1):
            if 0xDC00 <= ord(r[i]) < 0xE000 and 0xD800 <= ord(r[i+1]) < 0xDC00: r[i], r[i+1] = r[i+1], r[i]
        a[0].s = ''.join(r); return a[0]
    N(SB, 'reverse', sbRev); N(SB, 'toString', lambda vm, a: a[0].s); N(SB, 'length', lambda vm, a: len(a[0].s))
    N(SB, 'charAt', lambda vm, a: sidx(vm, a[0].s, a[1]))
    def sbSetlen(vm, a): a[0].s = a[0].s[:a[1]].ljust(a[1], '\0')
    N(SB, 'setLength', sbSetlen)
    def sbSetch(vm, a): s = a[0].s; a[0].s = s[:a[1]] + chr(a[2]) + s[a[1]+1:]
    N(SB, 'setCharAt', sbSetch)
    def sbIns(vm, a): s = a[0].s; a[0].s = s[:a[1]] + jstr(vm, a[2]) + s[a[1]:]; return a[0]
    N(SB, 'insert', sbIns)
    def sbInsc(vm, a): s = a[0].s; a[0].s = s[:a[1]] + chr(a[2]) + s[a[1]:]; return a[0]
    N(SB, 'insert', sbInsc, '(IC)L%s;' % SB)
    def sbDelc(vm, a): s = a[0].s; a[0].s = s[:a[1]] + s[a[1]+1:]; return a[0]
    N(SB, 'deleteCharAt', sbDelc)
    def sbDel(vm, a): s = a[0].s; a[0].s = s[:a[1]] + s[a[2]:]; return a[0]
    N(SB, 'delete', sbDel)
    N(SB, 'isEmpty', lambda vm, a: 1 if not a[0].s else 0); N(SB, 'substring', lambda vm, a: a[0].s[a[1]:a[2] if len(a) > 2 else None])
    N(SB, 'indexOf', lambda vm, a: a[0].s.find(a[1]))

def rotl(x, n, bits):
    m = (1 << bits) - 1; x &= m; n %= bits
    return ((x << n) | (x >> (bits - n))) & m
I = 'java/lang/Integer'; L = 'java/lang/Long'
def ident(vm, a): return a[0]
for B in (I, L, 'java/lang/Character', 'java/lang/Boolean', 'java/lang/Byte', 'java/lang/Short', 'java/lang/Double', 'java/lang/Float', 'java/lang/Number'):
    N(B, 'valueOf', ident)
    for v in ('intValue', 'longValue', 'charValue', 'booleanValue', 'byteValue', 'shortValue'): N(B, v, ident)
    N(B, 'doubleValue', lambda vm, a: float(a[0])); N(B, 'floatValue', lambda vm, a: f32(float(a[0])))
    N(B, 'equals', lambda vm, a: 1 if type(a[1]) is type(a[0]) and a[0] == a[1] else 0)
    N(B, '<init>', lambda vm, a: None)
N(I, 'intValue', lambda vm, a: i32(a[0])); N(L, 'intValue', lambda vm, a: i32(a[0])); N(I, 'byteValue', lambda vm, a: i8(a[0])); N(L, 'longValue', ident)
N(I, 'valueOf', lambda vm, a: pint(vm, a[0], 10, 32), '(Ljava/lang/String;)Ljava/lang/Integer;'); N(L, 'valueOf', lambda vm, a: pint(vm, a[0], 10, 64), '(Ljava/lang/String;)Ljava/lang/Long;')
N(I, 'rotateLeft', lambda vm, a: i32(rotl(a[0], a[1] & 31, 32))); N(I, 'rotateRight', lambda vm, a: i32(rotl(a[0], (32 - (a[1] & 31)) & 31, 32)))
N(L, 'rotateLeft', lambda vm, a: i64(rotl(a[0], a[1] & 63, 64))); N(L, 'rotateRight', lambda vm, a: i64(rotl(a[0], (64 - (a[1] & 63)) & 63, 64)))
N(I, 'reverse', lambda vm, a: i32(int(format(a[0] & M32, '032b')[::-1], 2))); N(L, 'reverse', lambda vm, a: i64(int(format(a[0] & M64, '064b')[::-1], 2)))
N(I, 'reverseBytes', lambda vm, a: struct.unpack('<i', struct.pack('>i', a[0]))[0]); N(L, 'reverseBytes', lambda vm, a: struct.unpack('<q', struct.pack('>q', a[0]))[0])
def udiv(bits):
    m = (1 << bits) - 1; w = i32 if bits == 32 else i64
    def f(vm, a):
        if a[1] == 0: vm.throw('java/lang/ArithmeticException', '/ by zero')
        return w((a[0] & m) // (a[1] & m))
    def g(vm, a):
        if a[1] == 0: vm.throw('java/lang/ArithmeticException', '/ by zero')
        return w((a[0] & m) % (a[1] & m))
    return f, g
N(I, 'divideUnsigned', udiv(32)[0]); N(I, 'remainderUnsigned', udiv(32)[1]); N(L, 'divideUnsigned', udiv(64)[0]); N(L, 'remainderUnsigned', udiv(64)[1])
N(I, 'compareUnsigned', lambda vm, a: ((a[0] & M32) > (a[1] & M32)) - ((a[0] & M32) < (a[1] & M32))); N(L, 'compareUnsigned', lambda vm, a: ((a[0] & M64) > (a[1] & M64)) - ((a[0] & M64) < (a[1] & M64)))
N(I, 'compare', lambda vm, a: (a[0] > a[1]) - (a[0] < a[1])); N(L, 'compare', lambda vm, a: (a[0] > a[1]) - (a[0] < a[1])); N(I, 'compareTo', lambda vm, a: (a[0] > a[1]) - (a[0] < a[1]))
N(I, 'bitCount', lambda vm, a: bin(a[0] & M32).count('1')); N(L, 'bitCount', lambda vm, a: bin(a[0] & M64).count('1'))
N(I, 'numberOfLeadingZeros', lambda vm, a: 32 - (a[0] & M32).bit_length()); N(L, 'numberOfLeadingZeros', lambda vm, a: 64 - (a[0] & M64).bit_length())
N(I, 'numberOfTrailingZeros', lambda vm, a: 32 if a[0] == 0 else ((a[0] & -a[0]) & M32).bit_length() - 1); N(L, 'numberOfTrailingZeros', lambda vm, a: 64 if a[0] == 0 else ((a[0] & -a[0]) & M64).bit_length() - 1)
N(I, 'highestOneBit', lambda vm, a: 0 if a[0] == 0 else i32(1 << ((a[0] & M32).bit_length() - 1))); N(I, 'lowestOneBit', lambda vm, a: i32(a[0] & -a[0]))
N(I, 'signum', lambda vm, a: (a[0] > 0) - (a[0] < 0)); N(L, 'signum', lambda vm, a: (a[0] > 0) - (a[0] < 0))
N(I, 'toUnsignedLong', lambda vm, a: a[0] & M32); N(I, 'sum', lambda vm, a: i32(a[0] + a[1])); N(L, 'sum', lambda vm, a: i64(a[0] + a[1]))
N(I, 'max', lambda vm, a: max(a[0], a[1])); N(I, 'min', lambda vm, a: min(a[0], a[1])); N(L, 'max', lambda vm, a: max(a[0], a[1])); N(L, 'min', lambda vm, a: min(a[0], a[1]))
N(I, 'hashCode', lambda vm, a: a[0]); N(L, 'hashCode', lambda vm, a: i32(a[0] ^ ((a[0] & M64) >> 32)))
N(I, 'toString', lambda vm, a: jint2s(a[0], a[1] if len(a) > 1 else 10)); N(L, 'toString', lambda vm, a: jint2s(a[0], a[1] if len(a) > 1 else 10))
N(I, 'toHexString', lambda vm, a: '%x' % (a[0] & M32)); N(L, 'toHexString', lambda vm, a: '%x' % (a[0] & M64)); N(I, 'toBinaryString', lambda vm, a: bin(a[0] & M32)[2:])
N(I, 'toUnsignedString', lambda vm, a: str(a[0] & M32)); N(L, 'toUnsignedString', lambda vm, a: str(a[0] & M64))
def jint2s(v, radix):
    if radix == 10: return str(v)
    d = '0123456789abcdefghijklmnopqrstuvwxyz'; n = abs(v); o = ''
    while True:
        o = d[n % radix] + o; n //= radix
        if n == 0: break
    return ('-' if v < 0 else '') + o
def pint(vm, s, radix, bits):
    try:
        if s is None or s.strip() != s: raise ValueError
        v = int(s, radix)
        if not -(1 << (bits - 1)) <= v < (1 << (bits - 1)): raise ValueError
        return v
    except (ValueError, TypeError):
        vm.throw('java/lang/NumberFormatException', 'For input string: "%s"' % s)
N(I, 'parseInt', lambda vm, a: pint(vm, a[0], a[1] if len(a) > 1 else 10, 32)); N(L, 'parseLong', lambda vm, a: pint(vm, a[0], a[1] if len(a) > 1 else 10, 64))
N(I, 'parseUnsignedInt', lambda vm, a: i32(int(a[0], a[1] if len(a) > 1 else 10))); N(L, 'parseUnsignedLong', lambda vm, a: i64(int(a[0], a[1] if len(a) > 1 else 10)))
for k, v in (('MAX_VALUE', 0x7FFFFFFF), ('MIN_VALUE', -0x80000000)): JSTAT[(I, k)] = v
for k, v in (('MAX_VALUE', (1 << 63) - 1), ('MIN_VALUE', -(1 << 63))): JSTAT[(L, k)] = v
JSTAT[('java/lang/Boolean', 'TRUE')] = 1; JSTAT[('java/lang/Boolean', 'FALSE')] = 0
C = 'java/lang/Character'
N(C, 'isDigit', lambda vm, a: 1 if chr(a[0]).isdigit() else 0); N(C, 'isLetter', lambda vm, a: 1 if chr(a[0]).isalpha() else 0)
N(C, 'isLetterOrDigit', lambda vm, a: 1 if chr(a[0]).isalnum() else 0); N(C, 'isWhitespace', lambda vm, a: 1 if chr(a[0]).isspace() else 0)
N(C, 'toLowerCase', lambda vm, a: ord(chr(a[0]).lower()[0])); N(C, 'toUpperCase', lambda vm, a: ord(chr(a[0]).upper()[0]))
N(C, 'toString', lambda vm, a: chr(a[0])); N(C, 'hashCode', lambda vm, a: a[0]); N(C, 'toChars', lambda vm, a: [ord(c) for c in units(chr(a[0]))])
N(C, 'digit', lambda vm, a: int(chr(a[0]), a[1]) if chr(a[0]).isalnum() and chr(a[0]).lower() in '0123456789abcdefghijklmnopqrstuvwxyz'[:a[1]] else -1)
N(C, 'getNumericValue', lambda vm, a: int(chr(a[0]), 36) if chr(a[0]).isalnum() and ord(chr(a[0])) < 128 else -1)
N('java/lang/Boolean', 'parseBoolean', lambda vm, a: 1 if a[0] is not None and a[0].lower() == 'true' else 0); N('java/lang/Boolean', 'toString', lambda vm, a: 'true' if a[0] else 'false')
N('java/lang/Boolean', 'hashCode', lambda vm, a: 1231 if a[0] else 1237)
MA = 'java/lang/Math'
N(MA, 'min', lambda vm, a: min(a[0], a[1])); N(MA, 'max', lambda vm, a: max(a[0], a[1]))
N(MA, 'abs', lambda vm, a: i32(abs(a[0])), '(I)I'); N(MA, 'abs', lambda vm, a: i64(abs(a[0])), '(J)J'); N(MA, 'abs', lambda vm, a: abs(a[0]))
N(MA, 'floorMod', lambda vm, a: a[0] % a[1]); N(MA, 'floorDiv', lambda vm, a: a[0] // a[1])
N(MA, 'multiplyHigh', lambda vm, a: i64((a[0] * a[1]) >> 64)); N(MA, 'unsignedMultiplyHigh', lambda vm, a: i64(((a[0] & M64) * (a[1] & M64)) >> 64))
N(MA, 'toIntExact', lambda vm, a: a[0]); N(MA, 'sqrt', lambda vm, a: math.sqrt(a[0])); N(MA, 'floor', lambda vm, a: float(math.floor(a[0]))); N(MA, 'ceil', lambda vm, a: float(math.ceil(a[0])))
N(MA, 'pow', lambda vm, a: math.pow(a[0], a[1])); N(MA, 'round', lambda vm, a: int(math.floor(a[0] + 0.5)))
SY = 'java/lang/System'
def arraycopy(vm, a):
    src, sp, dst, dp, n = a
    if src is None or dst is None: vm.throw('java/lang/NullPointerException')
    if n < 0 or sp < 0 or dp < 0 or sp + n > len(src) or dp + n > len(dst): vm.throw('java/lang/ArrayIndexOutOfBoundsException', 'arraycopy')
    dst[dp:dp+n] = src[sp:sp+n]
N(SY, 'arraycopy', arraycopy); N(SY, 'identityHashCode', lambda vm, a: 0 if a[0] is None else (id(a[0]) >> 4) & 0x7FFFFFFF)
N(SY, 'nanoTime', lambda vm, a: 123456789000); N(SY, 'currentTimeMillis', lambda vm, a: 1766257200000)
N(SY, 'getProperty', lambda vm, a: PROPS.get(a[0], a[1] if len(a) > 1 else None)); N(SY, 'getenv', lambda vm, a: ENVS.get(a[0]), '(Ljava/lang/String;)Ljava/lang/String;')
N(SY, 'lineSeparator', lambda vm, a: '\r\n'); N(SY, 'gc', lambda vm, a: None)
PROPS = {'os.name': 'Windows 10', 'os.arch': 'amd64', 'user.name': 'user', 'user.home': 'C:\\Users\\user', 'java.io.tmpdir': 'C:\\Users\\user\\AppData\\Local\\Temp\\', 'file.separator': '\\', 'line.separator': '\r\n', 'java.version': '17.0.18', 'user.dir': 'C:\\Users\\user', 'path.separator': ';', 'java.vendor': 'Eclipse Adoptium', 'os.version': '10.0', 'java.home': 'C:\\jdk'}
ENVS = {}
AR = 'java/util/Arrays'
def afill(vm, a):
    arr = a[0]
    if len(a) == 2: arr[:] = [a[1]] * len(arr)
    else: arr[a[1]:a[2]] = [a[3]] * (a[2] - a[1])
N(AR, 'fill', afill)
def acopy(vm, a): arr = a[0]; n = a[1]; d = 0 if (not arr or type(arr[0]) is int) else (0.0 if type(arr[0]) is float else None); return arr[:n] + [d] * (n - len(arr))
N(AR, 'copyOf', acopy); N(AR, 'copyOfRange', lambda vm, a: a[0][a[1]:a[2]] + [0] * max(0, a[2] - len(a[0])))
N(AR, 'equals', lambda vm, a: 1 if a[0] == a[1] else 0)
def ahash(vm, a):
    if a[0] is None: return 0
    h = 1
    for x in a[0]: h = (31 * h + (x if type(x) is int else 0)) & M32
    return i32(h)
N(AR, 'hashCode', ahash)
N('java/lang/Object', 'clone', lambda vm, a: list(a[0]))
N('java/lang/Object', '<init>', lambda vm, a: None)
N('java/lang/Object', 'getClass', lambda vm, a: vm.jcls(a[0].cls if type(a[0]) is JObj else 'java/lang/String' if type(a[0]) is str else 'java/lang/Object'))
N('java/lang/Object', 'hashCode', lambda vm, a: shash(a[0]) if type(a[0]) is str else a[0] if type(a[0]) is int else (id(a[0]) >> 4) & 0x7FFFFFFF)
N('java/lang/Object', 'equals', lambda vm, a: 1 if (a[0] is a[1] or (type(a[0]) in (str, int) and type(a[0]) is type(a[1]) and a[0] == a[1])) else 0)
N('java/lang/Object', 'toString', lambda vm, a: jstr(vm, a[0]))
N('java/util/Objects', 'requireNonNull', lambda vm, a: a[0] if a[0] is not None else vm.throw('java/lang/NullPointerException'))
N('java/util/Objects', 'equals', lambda vm, a: NAT[('java/lang/Object', 'equals')](vm, a) if a[0] is not None else (1 if a[1] is None else 0))
N('java/util/Objects', 'hashCode', lambda vm, a: 0 if a[0] is None else NAT[('java/lang/Object', 'hashCode')](vm, a))
TH = 'java/lang/Thread'
N(TH, 'currentThread', lambda vm, a: JObj(TH, {'name': 'main'}))
def stacktrace(vm, a):
    out = [JObj('java/lang/StackTraceElement', {'c': 'java.lang.Thread', 'm': 'getStackTrace'})]
    for c, m in reversed(vm.frames): out.append(JObj('java/lang/StackTraceElement', {'c': c.replace('/', '.'), 'm': m}))
    return out
N(TH, 'getStackTrace', stacktrace); N(TH, 'getName', lambda vm, a: a[0].f.get('name', 'main')); N(TH, 'getId', lambda vm, a: 1); N(TH, 'isInterrupted', lambda vm, a: 0)
N(TH, 'getContextClassLoader', lambda vm, a: JObj('java/lang/ClassLoader'))
N('java/lang/StackTraceElement', 'getClassName', lambda vm, a: a[0].f['c']); N('java/lang/StackTraceElement', 'getMethodName', lambda vm, a: a[0].f['m'])
N('java/lang/StackTraceElement', 'getLineNumber', lambda vm, a: -1); N('java/lang/StackTraceElement', 'getFileName', lambda vm, a: None)
CL = 'java/lang/Class'
def resStream(vm, path):
    p = os.path.normpath(os.path.join(vm.root, path.lstrip('/')))
    if not p.startswith(os.path.abspath(vm.root) + os.sep) or not os.path.isfile(p): return None
    return JObj('java/io/InputStream', {'d': open(p, 'rb').read(), 'p': 0})
def clsRes(vm, a):
    p = a[1]
    if not p.startswith('/'): p = os.path.dirname(a[0].name) + '/' + p
    return resStream(vm, p)
N(CL, 'getName', lambda vm, a: a[0].name.replace('/', '.')); N(CL, 'getResourceAsStream', clsRes); N(CL, 'desiredAssertionStatus', lambda vm, a: 0)
N(CL, 'getTypeName', lambda vm, a: a[0].name.replace('/', '.')); N(CL, 'getSimpleName', lambda vm, a: a[0].name.split('/')[-1].split('$')[-1])
N(CL, 'getClassLoader', lambda vm, a: JObj('java/lang/ClassLoader')); N(CL, 'hashCode', lambda vm, a: shash(a[0].name)); N(CL, 'isArray', lambda vm, a: 1 if a[0].name.startswith('[') else 0)
N(CL, 'forName', lambda vm, a: vm.jcls(a[0].replace('.', '/'))); N(CL, 'getPackageName', lambda vm, a: os.path.dirname(a[0].name).replace('/', '.'))
N('java/lang/ClassLoader', 'getResourceAsStream', lambda vm, a: resStream(vm, a[1])); N('java/lang/ClassLoader', 'getSystemResourceAsStream', lambda vm, a: resStream(vm, a[0]))
N('java/lang/ClassLoader', 'getSystemClassLoader', lambda vm, a: JObj('java/lang/ClassLoader'))
IS = 'java/io/InputStream'
def isRead(vm, a):
    o = a[0]; d = o.f['d']; p = o.f['p']
    if len(a) == 1:
        if p >= len(d): return -1
        o.f['p'] = p + 1; return d[p]
    buf = a[1]; off = a[2] if len(a) > 2 else 0; n = a[3] if len(a) > 2 else len(buf)
    if p >= len(d): return -1
    ch = d[p:p+n]; buf[off:off+len(ch)] = [i8(x) for x in ch]; o.f['p'] = p + len(ch)
    return len(ch)
def isAll(vm, a):
    o = a[0]; d = o.f['d'][o.f['p']:]; o.f['p'] = len(o.f['d']); return [i8(x) for x in d]
N(IS, 'read', isRead); N(IS, 'readAllBytes', isAll); N(IS, 'close', lambda vm, a: None); N(IS, 'available', lambda vm, a: len(a[0].f['d']) - a[0].f['p'])
N('java/lang/AutoCloseable', 'close', lambda vm, a: None); N('java/io/Closeable', 'close', lambda vm, a: None)
MD = 'java/security/MessageDigest'
def mdGet(vm, a):
    n = a[0].replace('-', '').lower()
    if n not in ('sha256', 'sha1', 'md5', 'sha512', 'sha384'): vm.throw('java/security/NoSuchAlgorithmException', a[0])
    return JObj(MD, {'h': hashlib.new(n), 'n': n})
def mdUpd(vm, a):
    o = a[0]
    if type(a[1]) is int: o.f['h'].update(bytes([a[1] & 255]))
    elif len(a) == 2: o.f['h'].update(bytes(x & 255 for x in a[1]))
    else: o.f['h'].update(bytes(x & 255 for x in a[1][a[2]:a[2]+a[3]]))
def mdDig(vm, a):
    o = a[0]
    if len(a) == 2: mdUpd(vm, a)
    r = [i8(x) for x in o.f['h'].digest()]; o.f['h'] = hashlib.new(o.f['n']); return r
N(MD, 'getInstance', mdGet); N(MD, 'update', mdUpd); N(MD, 'digest', mdDig); N(MD, 'isEqual', lambda vm, a: 1 if a[0] == a[1] else 0)
N(MD, 'reset', lambda vm, a: a[0].f.__setitem__('h', hashlib.new(a[0].f['n'])))
B64 = 'java/util/Base64'
N(B64, 'getDecoder', lambda vm, a: JObj(B64 + '$Decoder', {'url': 0})); N(B64, 'getUrlDecoder', lambda vm, a: JObj(B64 + '$Decoder', {'url': 1})); N(B64, 'getMimeDecoder', lambda vm, a: JObj(B64 + '$Decoder', {'url': 0}))
def b64dec(vm, a):
    s = a[1]
    if type(s) is list: s = bytes(x & 255 for x in s).decode('latin1')
    try:
        s2 = s + '=' * (-len(s) % 4)
        return [i8(x) for x in (base64.urlsafe_b64decode(s2) if a[0].f['url'] else base64.b64decode(s2, validate=True))]
    except Exception:
        vm.throw('java/lang/IllegalArgumentException', 'bad base64')
N(B64 + '$Decoder', 'decode', b64dec)
N(B64, 'getEncoder', lambda vm, a: JObj(B64 + '$Encoder', {'url': 0})); N(B64, 'getUrlEncoder', lambda vm, a: JObj(B64 + '$Encoder', {'url': 1}))
N(B64 + '$Encoder', 'encodeToString', lambda vm, a: (base64.urlsafe_b64encode if a[0].f['url'] else base64.b64encode)(bytes(x & 255 for x in a[1])).decode())
N(B64 + '$Encoder', 'withoutPadding', lambda vm, a: a[0])
TW = 'java/lang/Throwable'
N(TW, 'getMessage', lambda vm, a: a[0].f.get('message')); N(TW, 'getCause', lambda vm, a: a[0].f.get('cause')); N(TW, 'printStackTrace', lambda vm, a: None)
N(TW, 'addSuppressed', lambda vm, a: None); N(TW, 'fillInStackTrace', lambda vm, a: a[0]); N(TW, 'getStackTrace', lambda vm, a: []); N(TW, 'toString', lambda vm, a: a[0].cls.replace('/', '.'))
N(TW, 'setStackTrace', lambda vm, a: None); N(TW, 'initCause', lambda vm, a: (a[0].f.__setitem__('cause', a[1]), a[0])[1]); N(TW, 'getLocalizedMessage', lambda vm, a: a[0].f.get('message'))
N('java/lang/reflect/InvocationTargetException', 'getCause', lambda vm, a: a[0].f.get('cause'))
RN = 'java/util/Random'
def rnInit(vm, a): a[0].f['s'] = ((a[1] if len(a) > 1 else 0x1234567) ^ 0x5DEECE66D) & ((1 << 48) - 1)
def rnNext(o, bits):
    o.f['s'] = (o.f['s'] * 0x5DEECE66D + 0xB) & ((1 << 48) - 1)
    return i32(o.f['s'] >> (48 - bits))
def rnInt(vm, a):
    o = a[0]
    if len(a) == 1: return rnNext(o, 32)
    bound = a[1]
    if bound <= 0: vm.throw('java/lang/IllegalArgumentException', 'bound')
    r = rnNext(o, 31); m = bound - 1
    if bound & m == 0: return i32((bound * r) >> 31)
    u = r
    while True:
        r = u % bound
        if u - r + m < (1 << 31): return r
        u = rnNext(o, 31)
def rnBytes(vm, a):
    o = a[0]; arr = a[1]; i = 0
    while i < len(arr):
        r = rnNext(o, 32)
        for _ in range(min(4, len(arr) - i)): arr[i] = i8(r); r >>= 8; i += 1
N(RN, '<init>', rnInit); N(RN, 'nextInt', rnInt); N(RN, 'nextLong', lambda vm, a: i64((rnNext(a[0], 32) << 32) + rnNext(a[0], 32)))
N(RN, 'nextBoolean', lambda vm, a: 1 if rnNext(a[0], 1) != 0 else 0); N(RN, 'nextBytes', rnBytes); N(RN, 'setSeed', rnInit)
import zlib, gzip
BO = 'java/io/ByteArrayOutputStream'
def boInit(vm, a): a[0].f['b'] = bytearray()
def boWrite(vm, a):
    o = a[0]
    if type(a[1]) is int: o.f['b'].append(a[1] & 255)
    elif len(a) == 2: o.f['b'] += bytes(x & 255 for x in a[1])
    else: o.f['b'] += bytes(x & 255 for x in a[1][a[2]:a[2]+a[3]])
N(BO, '<init>', boInit); N(BO, 'write', boWrite); N(BO, 'writeBytes', boWrite); N(BO, 'toByteArray', lambda vm, a: [i8(x) for x in a[0].f['b']])
N(BO, 'size', lambda vm, a: len(a[0].f['b'])); N(BO, 'reset', lambda vm, a: a[0].f['b'].clear()); N(BO, 'close', lambda vm, a: None); N(BO, 'flush', lambda vm, a: None)
N(BO, 'toString', lambda vm, a: decBytes(a[0].f['b']))
N('java/io/OutputStream', 'write', boWrite); N('java/io/OutputStream', 'close', lambda vm, a: None); N('java/io/OutputStream', 'flush', lambda vm, a: None)
def biInit(vm, a):
    d = a[1]; a[0].f['d'] = bytes(x & 255 for x in (d if len(a) == 2 else d[a[2]:a[2]+a[3]])); a[0].f['p'] = 0
N('java/io/ByteArrayInputStream', '<init>', biInit)
def wrapInit(vm, a): a[0].f = a[1].f
for w in ('java/io/DataInputStream', 'java/io/BufferedInputStream', 'java/io/FilterInputStream', 'java/io/PushbackInputStream'): N(w, '<init>', wrapInit)
def gzInit(vm, a):
    inner = a[1].f; raw = inner['d'][inner['p']:]; inner['p'] = len(inner['d'])
    try: a[0].f['d'] = gzip.decompress(raw)
    except Exception: vm.throw('java/io/IOException', 'gzip')
    a[0].f['p'] = 0
def inflInit(vm, a):
    inner = a[1].f; raw = inner['d'][inner['p']:]; inner['p'] = len(inner['d'])
    try: a[0].f['d'] = zlib.decompress(raw, -15 if (len(a) > 2 and type(a[2]) is JObj and a[2].f.get('nowrap')) else 15)
    except Exception: vm.throw('java/io/IOException', 'inflate')
    a[0].f['p'] = 0
N('java/util/zip/GZIPInputStream', '<init>', gzInit); N('java/util/zip/InflaterInputStream', '<init>', inflInit)
N('java/util/zip/Inflater', '<init>', lambda vm, a: a[0].f.__setitem__('nowrap', a[1] if len(a) > 1 else 0))
def isTake(vm, o, n):
    d = o.f['d']; p = o.f['p']
    if p + n > len(d): vm.throw('java/io/EOFException')
    o.f['p'] = p + n; return d[p:p+n]
DI = 'java/io/DataInputStream'
N(DI, 'readInt', lambda vm, a: struct.unpack('>i', isTake(vm, a[0], 4))[0]); N(DI, 'readLong', lambda vm, a: struct.unpack('>q', isTake(vm, a[0], 8))[0])
N(DI, 'readShort', lambda vm, a: struct.unpack('>h', isTake(vm, a[0], 2))[0]); N(DI, 'readUnsignedShort', lambda vm, a: struct.unpack('>H', isTake(vm, a[0], 2))[0])
N(DI, 'readByte', lambda vm, a: struct.unpack('>b', isTake(vm, a[0], 1))[0]); N(DI, 'readUnsignedByte', lambda vm, a: isTake(vm, a[0], 1)[0]); N(DI, 'readBoolean', lambda vm, a: 1 if isTake(vm, a[0], 1)[0] else 0)
N(DI, 'readChar', lambda vm, a: struct.unpack('>H', isTake(vm, a[0], 2))[0])
def diFull(vm, a):
    buf = a[1]; off = a[2] if len(a) > 2 else 0; n = a[3] if len(a) > 2 else len(buf)
    buf[off:off+n] = [i8(x) for x in isTake(vm, a[0], n)]
N(DI, 'readFully', diFull)
N(DI, 'readUTF', lambda vm, a: units(isTake(vm, a[0], struct.unpack('>H', isTake(vm, a[0], 2))[0]).replace(b'\xc0\x80', b'\x00').decode('utf-8', errors='surrogatepass')))
for w in (IS, DI, 'java/io/ByteArrayInputStream', 'java/io/BufferedInputStream', 'java/util/zip/GZIPInputStream', 'java/util/zip/InflaterInputStream'):
    N(w, 'read', isRead); N(w, 'readAllBytes', isAll); N(w, 'close', lambda vm, a: None); N(w, 'available', lambda vm, a: len(a[0].f['d']) - a[0].f['p'])
    def isSkip(vm, a): o = a[0]; n = min(a[1], len(o.f['d']) - o.f['p']); o.f['p'] += n; return n
    N(w, 'skip', isSkip); N(w, 'skipBytes', isSkip)
    def isReadn(vm, a):
        o = a[0]
        if len(a) == 2: d = o.f['d'][o.f['p']:o.f['p']+a[1]]; o.f['p'] += len(d); return [i8(x) for x in d]
        d = o.f['d'][o.f['p']:o.f['p']+a[3]]; o.f['p'] += len(d); a[1][a[2]:a[2]+len(d)] = [i8(x) for x in d]; return len(d)
    N(w, 'readNBytes', isReadn)
AL = 'java/util/ArrayList'
class JList(JObj): pass
def jkey(o):
    t = type(o)
    if t is str: return ('s', o)
    if t is int: return ('i', o)
    if o is None: return None
    return id(o)
MAPS = ('java/util/Map', 'java/util/HashMap', 'java/util/LinkedHashMap', 'java/util/concurrent/ConcurrentHashMap', 'java/util/TreeMap', 'java/util/Hashtable', 'java/util/concurrent/ConcurrentMap', 'java/util/IdentityHashMap', 'java/util/WeakHashMap', 'java/util/AbstractMap', 'java/util/SortedMap')
LISTS = ('java/util/List', 'java/util/ArrayList', 'java/util/LinkedList', 'java/util/Collection', 'java/util/concurrent/CopyOnWriteArrayList', 'java/util/Vector', 'java/util/ArrayDeque', 'java/util/Deque', 'java/util/Queue', 'java/lang/Iterable', 'java/util/AbstractList', 'java/util/Stack')
SETS = ('java/util/Set', 'java/util/HashSet', 'java/util/LinkedHashSet', 'java/util/TreeSet')
def mkList(items): return JObj('java/util/ArrayList', {'l': list(items)})
def mkMap(pairs=()):
    o = JObj('java/util/HashMap', {'m': {}})
    for k, v in pairs: o.f['m'][jkey(k)] = (k, v)
    return o
def collItems(o):
    if o is None: return []
    if type(o) is list: return o
    if 'l' in o.f: return o.f['l']
    if 'm' in o.f: return [kv[0] for kv in o.f['m'].values()]
    return []
def mInit(vm, a):
    a[0].f['m'] = {}
    if len(a) > 1 and type(a[1]) is JObj and 'm' in a[1].f: a[0].f['m'].update(a[1].f['m'])
def mPut(vm, a):
    m = a[0].f['m']; k = jkey(a[1]); old = m.get(k); m[k] = (a[1], a[2]); return old[1] if old else None
def mPutabs(vm, a):
    m = a[0].f['m']; k = jkey(a[1]); old = m.get(k)
    if old is None or old[1] is None: m[k] = (a[1], a[2]); return None
    return old[1]
def mGet(vm, a): v = a[0].f['m'].get(jkey(a[1])); return v[1] if v else None
def mGetdef(vm, a): v = a[0].f['m'].get(jkey(a[1])); return v[1] if v else a[2]
def mRem(vm, a): v = a[0].f['m'].pop(jkey(a[1]), None); return v[1] if v else None
def mEntries(vm, a): return JObj('java/util/HashSet', {'l': [JObj('java/util/Map$Entry', {'k': k, 'v': v}) for k, v in a[0].f['m'].values()]})
def mPutall(vm, a): a[0].f['m'].update(a[1].f['m'])
for c in MAPS:
    N(c, '<init>', mInit); N(c, 'put', mPut); N(c, 'get', mGet); N(c, 'containsKey', lambda vm, a: 1 if jkey(a[1]) in a[0].f['m'] else 0)
    N(c, 'remove', mRem); N(c, 'size', lambda vm, a: len(a[0].f['m'])); N(c, 'isEmpty', lambda vm, a: 0 if a[0].f['m'] else 1); N(c, 'getOrDefault', mGetdef)
    N(c, 'putIfAbsent', mPutabs); N(c, 'keySet', lambda vm, a: JObj('java/util/HashSet', {'l': [kv[0] for kv in a[0].f['m'].values()]}))
    N(c, 'values', lambda vm, a: mkList(kv[1] for kv in a[0].f['m'].values())); N(c, 'entrySet', mEntries); N(c, 'clear', lambda vm, a: a[0].f['m'].clear()); N(c, 'putAll', mPutall)
ME = 'java/util/Map$Entry'
N(ME, 'getKey', lambda vm, a: a[0].f['k']); N(ME, 'getValue', lambda vm, a: a[0].f['v'])
def lInit(vm, a):
    a[0].f['l'] = list(collItems(a[1])) if len(a) > 1 and type(a[1]) is not int else []
def lAdd(vm, a):
    if len(a) == 3: a[0].f['l'].insert(a[1], a[2]); return None
    a[0].f['l'].append(a[1]); return 1
def lGet(vm, a):
    l = a[0].f['l']
    if a[1] < 0 or a[1] >= len(l): vm.throw('java/lang/IndexOutOfBoundsException', str(a[1]))
    return l[a[1]]
def lSet(vm, a): l = a[0].f['l']; old = l[a[1]]; l[a[1]] = a[2]; return old
def lContains(vm, a): k = jkey(a[1]); return 1 if any(jkey(x) == k for x in a[0].f['l']) else 0
def lRemove(vm, a):
    l = a[0].f['l']
    if type(a[1]) is int and 0 <= a[1] < len(l): return l.pop(a[1])
    k = jkey(a[1])
    for i, x in enumerate(l):
        if jkey(x) == k: del l[i]; return 1
    return 0
def lIter(vm, a): return JObj('java/util/Iterator', {'l': list(collItems(a[0])), 'i': 0})
def lAddall(vm, a): a[0].f['l'].extend(collItems(a[-1])); return 1
def lIndexof(vm, a):
    k = jkey(a[1])
    for i, x in enumerate(a[0].f['l']):
        if jkey(x) == k: return i
    return -1
for c in LISTS + SETS:
    N(c, '<init>', lInit); N(c, 'get', lGet); N(c, 'size', lambda vm, a: len(collItems(a[0]))); N(c, 'isEmpty', lambda vm, a: 0 if collItems(a[0]) else 1)
    N(c, 'set', lSet); N(c, 'remove', lRemove); N(c, 'contains', lContains); N(c, 'clear', lambda vm, a: a[0].f['l'].clear()); N(c, 'iterator', lIter)
    N(c, 'toArray', lambda vm, a: list(collItems(a[0]))); N(c, 'addAll', lAddall); N(c, 'indexOf', lIndexof)
    N(c, 'addLast', lambda vm, a: a[0].f['l'].append(a[1])); N(c, 'push', lambda vm, a: a[0].f['l'].insert(0, a[1])); N(c, 'addFirst', lambda vm, a: a[0].f['l'].insert(0, a[1]))
    N(c, 'poll', lambda vm, a: a[0].f['l'].pop(0) if a[0].f['l'] else None); N(c, 'pop', lambda vm, a: a[0].f['l'].pop(0)); N(c, 'peek', lambda vm, a: a[0].f['l'][0] if a[0].f['l'] else None)
    N(c, 'offer', lambda vm, a: (a[0].f['l'].append(a[1]), 1)[1])
for c in LISTS: N(c, 'add', lAdd)
def sAdd(vm, a):
    if lContains(vm, a): return 0
    a[0].f['l'].append(a[1]); return 1
for c in SETS: N(c, 'add', sAdd)
IT = 'java/util/Iterator'
N(IT, 'hasNext', lambda vm, a: 1 if a[0].f['i'] < len(a[0].f['l']) else 0)
def itNext(vm, a):
    o = a[0]
    if o.f['i'] >= len(o.f['l']): vm.throw('java/util/NoSuchElementException')
    o.f['i'] += 1; return o.f['l'][o.f['i'] - 1]
N(IT, 'next', itNext)
N(AR, 'asList', lambda vm, a: mkList(a[0])); N('java/util/List', 'of', lambda vm, a: mkList(a[0] if len(a) == 1 and type(a[0]) is list else a)); N('java/util/Set', 'of', lambda vm, a: JObj('java/util/HashSet', {'l': list(a[0] if len(a) == 1 and type(a[0]) is list else a)}))
N('java/util/Map', 'of', lambda vm, a: mkMap(zip(a[0::2], a[1::2])))
CO = 'java/util/Collections'
for n in ('unmodifiableMap', 'unmodifiableList', 'unmodifiableSet', 'synchronizedMap', 'synchronizedList', 'unmodifiableCollection', 'synchronizedSet'): N(CO, n, ident)
N(CO, 'emptyList', lambda vm, a: mkList([])); N(CO, 'emptyMap', lambda vm, a: mkMap()); N(CO, 'singletonList', lambda vm, a: mkList([a[0]]))
N(CO, 'newSetFromMap', lambda vm, a: JObj('java/util/HashSet', {'l': []})); N(CO, 'emptySet', lambda vm, a: JObj('java/util/HashSet', {'l': []}))
AT = 'java/util/concurrent/atomic/'
def atInit(vm, a): a[0].f['v'] = a[1] if len(a) > 1 else (None if a[0].cls.endswith('Reference') else 0)
def atCas(vm, a):
    if refeq(a[0].f['v'], a[1]) or a[0].f['v'] == a[1]: a[0].f['v'] = a[2]; return 1
    return 0
def atAdd(ret_new):
    def f(vm, a):
        o = a[0]; old = o.f['v']; w = i32 if o.cls.endswith('Integer') else i64; o.f['v'] = w(old + (a[1] if len(a) > 1 else 1)); return o.f['v'] if ret_new else old
    return f
def atDec(ret_new):
    def f(vm, a):
        o = a[0]; old = o.f['v']; w = i32 if o.cls.endswith('Integer') else i64; o.f['v'] = w(old - 1); return o.f['v'] if ret_new else old
    return f
for c in ('AtomicInteger', 'AtomicLong', 'AtomicBoolean', 'AtomicReference'):
    c = AT + c
    N(c, '<init>', atInit); N(c, 'get', lambda vm, a: a[0].f['v']); N(c, 'set', lambda vm, a: a[0].f.__setitem__('v', a[1])); N(c, 'lazySet', lambda vm, a: a[0].f.__setitem__('v', a[1]))
    N(c, 'compareAndSet', atCas); N(c, 'getAndSet', lambda vm, a: (a[0].f['v'], a[0].f.__setitem__('v', a[1]))[0]); N(c, 'getPlain', lambda vm, a: a[0].f['v']); N(c, 'getAcquire', lambda vm, a: a[0].f['v'])
    N(c, 'incrementAndGet', atAdd(True)); N(c, 'getAndIncrement', atAdd(False)); N(c, 'addAndGet', atAdd(True)); N(c, 'getAndAdd', atAdd(False))
    N(c, 'decrementAndGet', atDec(True)); N(c, 'getAndDecrement', atDec(False)); N(c, 'intValue', lambda vm, a: a[0].f['v']); N(c, 'longValue', lambda vm, a: a[0].f['v'])
ARA = AT + 'AtomicReferenceArray'
def araInit(vm, a): a[0].f['a'] = [None] * a[1] if type(a[1]) is int else list(a[1])
def araCas(vm, a):
    arr = a[0].f['a']
    if refeq(arr[a[1]], a[2]): arr[a[1]] = a[3]; return 1
    return 0
N(ARA, '<init>', araInit); N(ARA, 'get', lambda vm, a: a[0].f['a'][a[1]]); N(ARA, 'set', lambda vm, a: a[0].f['a'].__setitem__(a[1], a[2])); N(ARA, 'length', lambda vm, a: len(a[0].f['a']))
N(ARA, 'compareAndSet', araCas); N(ARA, 'lazySet', lambda vm, a: a[0].f['a'].__setitem__(a[1], a[2])); N(ARA, 'getAndSet', lambda vm, a: (a[0].f['a'][a[1]], a[0].f['a'].__setitem__(a[1], a[2]))[0])
N(ARA, 'getPlain', lambda vm, a: a[0].f['a'][a[1]]); N(ARA, 'getAcquire', lambda vm, a: a[0].f['a'][a[1]]); N(ARA, 'setRelease', lambda vm, a: a[0].f['a'].__setitem__(a[1], a[2]))
