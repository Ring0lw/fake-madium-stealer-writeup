# decryptAll.py
# Made by Ring0 at 2026-12-20
# Updated at 2026-12-20

import sys, os, json, time, traceback, multiprocessing
sys.setrecursionlimit(400000)
import threading
threading.stack_size(512 * 1024 * 1024)
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
import jvm
def traceRun(vm, dm, args, frames):
    ins = dm.insns or vm.decode(dm); log = []; saved = {}
    def mk(orig):
        def h(vm_, st, loc, a, b):
            log.append(st[-1] ^ st[-2]); return orig(vm_, st, loc, a, b)
        return h
    for pc, t in enumerate(ins):
        if t is not None and (t[0] is jvm.hIcmpeq or t[0] is jvm.hIcmpne):
            saved[pc] = t; ins[pc] = (mk(t[0]), t[1], t[2], t[3])
    res = None
    del vm.frames[:]; vm.frames.extend(frames)
    try:
        res = vm.run(dm, list(args))
    except Exception:
        pass
    finally:
        for pc, t in saved.items(): ins[pc] = t
        del vm.frames[:]
    return log, res
def rotl32(x, r): x &= 0xFFFFFFFF; r %= 32; return jvm.i32(((x << r) | (x >> (32 - r))) & 0xFFFFFFFF)
def decInfo(vm, cf, dm):
    fr = [(cf.name, '<clinit>')]
    w0, _ = traceRun(vm, dm, (0, 0), fr); w1, _ = traceRun(vm, dm, (1, 0), fr)
    if not w0 or len(w0) != len(w1): return None
    ds = [x ^ y for x, y in zip(w0, w1)]
    best = max(set(ds), key=ds.count)
    d = best & 0xFFFFFFFF
    if d == 0 or d & (d - 1): return None
    r = (32 - (d.bit_length() - 1)) % 32
    ws = [w0[i] for i in range(len(w0)) if ds[i] == best]
    return [rotl32(w, r) for w in ws]
def runDec(vm, cf, dm, v0, caller):
    del vm.frames[:]; vm.frames.append((cf.name, caller))
    try:
        r = vm.run(dm, [v0, 0])
        return r if type(r) is str else None
    except Exception:
        return None
    finally:
        del vm.frames[:]
def work(job):
    root, name = job
    t0 = time.time(); out = {'cls': name, 'sites': [], 'fail': [], 'statics': {}, 'log': [], 'orphans': []}
    def body():
        vm = jvm.VM(root, step_limit=400_000_000); vm.tolerant = True; vm.skip = True
        try:
            lc = vm.init(name)
        except BaseException as e:
            out['log'].append('[!] init died %s %s' % (type(e).__name__, str(e)[:200])); lc = vm.classes.get(name)
        if lc is None: return
        cf = lc.cf; out['partial'] = lc.partial
        for k, v in lc.statics.items():
            if type(v) is str: out['statics'][k] = v
        vm.step_limit = 10 ** 15
        sites = []
        for (mn, md), m in cf.methods.items():
            if not m.code: continue
            ins = m.insns or vm.decode(m)
            for pc, t in enumerate(ins):
                if t is None or t[0] is not jvm.hIndy: continue
                a = t[1]
                if a[0][3] != jvm.STRING_BSM or a[3] != '(II)Ljava/lang/String;': continue
                sites.append((mn, md, pc, a[1][1].name, a[1][1].desc, a[1][2]))
            if mn != '<clinit>' and len(m.code) > 20000: m.insns = None
        info = {}; cache = {}; used = {}
        for mn, md, pc, dn, dd, idx in sites:
            dm = cf.methods[(dn, dd)]
            if dn not in info:
                try: info[dn] = decInfo(vm, cf, dm)
                except Exception as e: info[dn] = None; out['log'].append('[!] no table for decryptor %s' % e)
                used[dn] = set()
            cand = info[dn]
            key = (dn, idx, mn)
            if key not in cache:
                got = None
                if cand:
                    order = ([idx] if 0 <= idx < len(cand) else []) + [j for j in range(len(cand)) if j != idx]
                    for j in order:
                        got = runDec(vm, cf, dm, cand[j], mn)
                        if got is not None: used[dn].add(j); break
                cache[key] = got
            got = cache[key]
            if got is None: out['fail'].append([mn, md, pc, idx])
            else: out['sites'].append([mn, md, pc, got])
        out['ndec'] = len(info); out['nocand'] = sum(1 for v in info.values() if not v)
        out['log'].extend(vm.log[:20]); out['unsup'] = sorted(vm.unsup.items(), key=lambda x: -x[1])[:40]
    th = threading.Thread(target=body); th.start(); th.join()
    out['time'] = round(time.time() - t0, 1)
    return out
if __name__ == '__main__':
    root = sys.argv[1]; outp = sys.argv[2]; only = sys.argv[3:]
    names = []
    for pk in ('hazexd', '\u1e13/\u00e9'):
        for f in sorted(os.listdir(os.path.join(root, pk))):
            if f.endswith('.class'): names.append(pk + '/' + f[:-6])
    if only: names = [n for n in names if n.encode('unicode_escape').decode() in only]
    names.sort(key=lambda n: -os.path.getsize(os.path.join(root, n + '.class')))
    tot = 0; fails = 0
    with multiprocessing.Pool(16, maxtasksperchild=1) as pool, open(outp, 'w') as fo:
        for o in pool.imap_unordered(work, [(root, n) for n in names]):
            fo.write(json.dumps(o, ensure_ascii=True) + '\n'); fo.flush()
            tot += len(o['sites']); fails += len(o['fail'])
            if not o['sites'] and not o['fail']: continue
            print('[+] ' + o['cls'].encode('unicode_escape').decode(), flush=True)
            print('[*] strings ' + str(len(o['sites'])), flush=True)
            if o['fail']: print('[!] missed ' + str(len(o['fail'])), flush=True)
    print('[+] total strings ' + str(tot))
    print('[!] total missed ' + str(fails))
