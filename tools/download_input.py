"""Download and verify the exact upstream APK used by this patch."""
from pathlib import Path
import hashlib
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
NAME = 'SuperMarioWorldRemasteredPlus.No.Touch.UI.apk'
URL = 'https://github.com/BTFighter/Super-Mario-World-Remastered-Plus/releases/download/v1.1/' + NAME
SHA256 = 'ca864848bce4a06da437970a78935ed921c5c85815c65da7c92fd9a450e9b73e'

def verify(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise SystemExit('Upstream APK SHA-256 mismatch; refusing to patch a different build.')

def main():
    target = ROOT / NAME
    if target.exists():
        verify(target)
        print('Existing upstream APK hash verified.')
        return
    temporary = target.with_suffix('.download')
    request = urllib.request.Request(URL, headers={'User-Agent': 'smw-handheld-patch'})
    with urllib.request.urlopen(request, timeout=120) as response, temporary.open('wb') as out:
        while chunk := response.read(1024 * 1024):
            out.write(chunk)
    verify(temporary)
    temporary.replace(target)
    print('Downloaded upstream APK; SHA-256 verified.')

if __name__ == '__main__': main()
