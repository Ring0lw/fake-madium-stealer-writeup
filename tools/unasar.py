# unasar.py
# Made by Ring0 at 2026-12-20
# Updated at 2026-12-20

import sys, json, struct, os
src, dst = sys.argv[1], sys.argv[2]
f = open(src, 'rb')
hdr = f.read(16)
_, hsize, _, jsize = struct.unpack('<IIII', hdr)
js = json.loads(f.read(jsize))
base = 8 + hsize
def walk(node, path):
    for name, n in node.get('files', {}).items():
        if '/' in name or name in ('..', '.'):
            print('skip weird name', repr(name)); continue
        p = os.path.join(path, name)
        if 'files' in n:
            os.makedirs(p, exist_ok=True); walk(n, p)
        elif n.get('unpacked'):
            print('unpacked', p, n.get('size'))
        elif 'link' in n:
            print('link', p, n['link'])
        else:
            f.seek(base + int(n['offset']))
            open(p, 'wb').write(f.read(n['size']))
            print(n['size'], p)
os.makedirs(dst, exist_ok=True)
walk(js, dst)
