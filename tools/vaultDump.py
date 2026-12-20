# vaultDump.py
# Made by Ring0 at 2026-12-20
# Updated at 2026-12-20

import sys, os, hashlib, threading
sys.setrecursionlimit(400000)
threading.stack_size(512 * 1024 * 1024)
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
import jvm, jvmInvoke

VAULT_ACCESSOR = 'hazexd/\u00e4\u030c'
VAULT_METHOD = ('\u0219\u1e27\u00ee\u1e5b', '(Ljava/lang/String;)[B')
BROWSER_CORE = 'hazexd/\u0227\u0308'
MORVAY_METHOD = ('\u0127\u00ec\u0157\u00e2', '()[B')
SLOTS = ['d0.dat', 'd1.dat', 'd2.dat', 'd3.dat', 'd4.dat']

def spillPayload(outDir, name, raw):
    if raw is None:
        print('[!] empty slot ' + name)
        return
    blob = bytes(x & 255 for x in raw)
    path = os.path.join(outDir, name + '.dll')
    open(path, 'wb').write(blob)
    print('[+] ' + name)
    print('[*] bytes ' + str(len(blob)))
    print('[*] sha256 ' + hashlib.sha256(blob).hexdigest())

def crackVault(root, outDir):
    vm = jvm.VM(root, step_limit=8_000_000_000)
    vm.tolerant = True
    vm.init(VAULT_ACCESSOR)
    accessor = vm.classes[VAULT_ACCESSOR].cf.methods[VAULT_METHOD]
    for slot in SLOTS:
        del vm.frames[:]
        try:
            spillPayload(outDir, slot, vm.run(accessor, [slot]))
        except (jvm.JavaThrow, jvm.Unsupported) as e:
            print('[!] ' + slot + ' isnt in this build')
    vm.skip = True
    vm.init(BROWSER_CORE)
    vm.skip = False
    del vm.frames[:]
    try:
        spillPayload(outDir, 'morvay.flu', vm.run(vm.classes[BROWSER_CORE].cf.methods[MORVAY_METHOD], []))
    except (jvm.JavaThrow, jvm.Unsupported) as e:
        print('[!] morvay.flu wouldnt open')

if __name__ == '__main__':
    os.makedirs(sys.argv[2], exist_ok=True)
    worker = threading.Thread(target=crackVault, args=(sys.argv[1], sys.argv[2]))
    worker.start()
    worker.join()
