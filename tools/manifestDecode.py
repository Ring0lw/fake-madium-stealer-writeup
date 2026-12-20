# manifestDecode.py
# Made by Ring0 at 2026-12-20
# Updated at 2026-12-20

import sys, json, hashlib, datetime
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

CONTRACT = '0xfa0c09c0bb596666529554c84e1858997bd3eaad'
AES_SEED = bytes.fromhex('e2e1e5347a5fa26808a078f235c6c11dd2e0d5388c27a3d5a8bbe1f52823e0af')
SIGNER = bytes.fromhex('ccd4c5dd5f6986ba8c554ba7cbdd35dcc16fbbc8d3938b8c6312e353bbb5504e')
AES_LABEL = b'0350-ep-aes'
CONTEXT = b'haze.ep.v2\x00chain=1\x00contract=' + CONTRACT.encode() + b'\x00'

def peelAbiBytes(result):
    raw = bytes.fromhex(result[2:])
    size = int.from_bytes(raw[32:64], 'big')
    return raw[64:64 + size]

def openManifest(blob):
    signature, sealed = blob[:64], blob[64:]
    Ed25519PublicKey.from_public_bytes(SIGNER).verify(signature, CONTEXT + sealed)
    key = hashlib.sha256(AES_SEED + AES_LABEL).digest()
    return json.loads(AESGCM(key).decrypt(sealed[:12], sealed[12:], None))

if __name__ == '__main__':
    manifest = openManifest(peelAbiBytes(json.load(open(sys.argv[1]))['result']))
    print('[+] signature ok')
    for endpoint in manifest['ep']:
        print('[*] endpoint ' + endpoint)
    print('[*] version ' + str(manifest['v']))
    print('[*] until ' + datetime.datetime.fromtimestamp(manifest['until'], datetime.UTC).strftime('%Y-%m-%d'))
