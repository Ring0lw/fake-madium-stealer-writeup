# dropperDeob.py
# Made by Ring0 at 2026-12-20
# Updated at 2026-12-20

import sys, re, base64, math
src, dst = sys.argv[1], sys.argv[2]
s = open(src, encoding='utf-8').read()
m = re.search(r"const (_0x\w+)=\[(.*?)\];(a0_0x\w+)=function", s, re.S)
arr = re.findall(r"'((?:[^'\\]|\\.)*)'", m.group(2))
off = int(re.search(r"function a0_0x\w+\((_0x\w+),_0x\w+\)\{\1=\1-(0x[0-9a-f]+)", s).group(2), 16)
ALPHA = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+/='
STD = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/='
tr = str.maketrans(ALPHA, STD)
def b64(x):
    x = x.translate(tr)
    x += '=' * (-len(x) % 4)
    return base64.b64decode(x).decode('utf-8', errors='replace')
def rc4(data, key):
    S = list(range(256)); j = 0
    for i in range(256):
        j = (j + S[i] + ord(key[i % len(key)])) % 256
        S[i], S[j] = S[j], S[i]
    i = j = 0; out = []
    for ch in data:
        i = (i + 1) % 256; j = (j + S[i]) % 256
        S[i], S[j] = S[j], S[i]
        out.append(chr(ord(ch) ^ S[(S[i] + S[j]) % 256]))
    return ''.join(out)
def dec(a, idx, key):
    return rc4(b64(a[idx - off]), key)
def jsint(x):
    mm = re.match(r"\s*[+-]?\d+", x)
    return float(mm.group(0)) if mm else float('nan')
chk = re.search(r"const _0x\w+=(-?parseInt.*?);if\(_0x\w+===_0x\w+\)break", s[m.end():], re.S).group(1)
target = int(re.search(r"\}\(a0_0x\w+,(0x[0-9a-f]+)\)\);", s).group(1), 16)
call = re.compile(r"\b[\w$]+\((0x[0-9a-f]+),'((?:[^'\\]|\\.)*?)'\)")
def unesc(k): return re.sub(r"\\(.)", r"\1", k)
rot = None
for r in range(len(arr)):
    a = arr[r:] + arr[:r]
    try:
        e = re.sub(r"parseInt\(" + call.pattern + r"\)", lambda q: repr(jsint(dec(a, int(q.group(1), 16), unesc(q.group(2))))), chk)
        e = e.replace('nan', "float('nan')")
        v = eval(e, {'__builtins__': {}, 'float': float})
        if v == target: rot = r; break
    except Exception:
        pass
print('array', len(arr), 'offset', hex(off), 'rotation', rot, file=sys.stderr)
assert rot is not None
a = arr[rot:] + arr[:rot]
def q(x): return "'" + x.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n').replace('\r', '\\r') + "'"
body = s[s.index('const fs=require'):]
body = call.sub(lambda mm: q(dec(a, int(mm.group(1), 16), unesc(mm.group(2)))), body)
prev = None
while prev != body:
    prev = body
    body = re.sub(r"'((?:[^'\\]|\\.)*)'\+'((?:[^'\\]|\\.)*)'", lambda mm: "'" + mm.group(1) + mm.group(2) + "'", body)
body = re.sub(r"\b0x([0-9a-f]+)\b", lambda mm: str(int(mm.group(1), 16)), body)
out = []; depth = 0; i = 0; n = len(body); line = ''; par = 0
while i < n:
    c = body[i]
    if c in "'\"`":
        j = i + 1
        while body[j] != c:
            j += 2 if body[j] == '\\' else 1
        line += body[i:j+1]; i = j + 1; continue
    if c == '(': par += 1
    if c == ')': par -= 1
    if c == '{':
        line += c; out.append('  ' * depth + line.strip()); line = ''; depth += 1
    elif c == '}':
        if line.strip(): out.append('  ' * depth + line.strip())
        depth -= 1; line = '}'
        if i + 1 < n and body[i+1] in ';,)': 
            pass
        else:
            out.append('  ' * depth + line); line = ''
    elif c == ';' and par == 0:
        line += c; out.append('  ' * depth + line.strip()); line = ''
    else:
        line += c
    i += 1
if line.strip(): out.append(line)
open(dst, 'w').write('\n'.join(out) + '\n')
