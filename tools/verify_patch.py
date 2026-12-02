"""Decode Godot settings and verify APK contents without executing game code."""
import hashlib
import json
import struct
import zipfile
from build_patch import ROOT, settings_read

class Decoder:
    def __init__(self, data):
        self.data, self.pos = data, 0
    def uint(self):
        n = struct.unpack_from('<I', self.data, self.pos)[0]
        self.pos += 4
        return n
    def text(self):
        size = self.uint()
        data = self.data[self.pos:self.pos+size]
        self.pos += (size + 3) & ~3
        return data.decode()
    def variant(self):
        header = self.uint()
        kind = header & 0xffff
        if kind == 0: return None
        if kind == 1: return bool(self.uint())
        if kind in (2, 3):
            size = 8 if header & (1 << 16) else 4
            fmt = ('q' if size == 8 else 'i') if kind == 2 else ('d' if size == 8 else 'f')
            value = struct.unpack_from('<' + fmt, self.data, self.pos)[0]
            self.pos += size
            return value
        if kind in (4, 21): return self.text()
        if kind == 27:
            out = {}
            for _ in range(self.uint() & 0x7fffffff):
                key = self.variant()
                out[key] = self.variant()
            return out
        if kind == 28: return [self.variant() for _ in range(self.uint() & 0x7fffffff)]
        if kind == 24:
            out = {'class': self.text()}
            for _ in range(self.uint()):
                key = self.text()
                out[key] = self.variant()
            return out
        raise ValueError((kind, self.pos))

def decode(data):
    d = Decoder(data)
    result = d.variant()
    assert d.pos == len(data)
    return result

def verify():
    checks = []
    def check(ok, label):
        assert ok, label
        checks.append(label)
    with zipfile.ZipFile(ROOT/'SuperMarioWorldRemasteredPlus.No.Touch.UI.apk') as original, zipfile.ZipFile(ROOT/'output/SMW-Classic-Controls.apk') as patched:
        check(patched.testzip() is None, 'APK ZIP CRCs valid')
        config = settings_read(patched.read('assets/project.binary'))
        original_config = settings_read(original.read('assets/project.binary'))
        spin = decode(config['input/spin_jump_0'])['events']
        check(any(e['class'] == 'InputEventJoypadButton' and e['button_index'] == 1 and e['device'] == 0 for e in spin), 'Player 1 east face button maps to spin jump')
        for player in range(1):
            events = decode(config[f'input/jump_{player}'])['events']
            check(not any(e['class'] == 'InputEventJoypadButton' and e['button_index'] == 1 for e in events), f'Player {player+1} A no longer also triggers regular jump')
        check(decode(config['autoload/HandheldFix']) == '*res://patch/HandheldFix.gd', 'Back handler registered as autoload')
        check(decode(config['application/config/quit_on_go_back']) is False, 'Android Back auto-quit disabled in project settings')
        allowed_config = {'input/spin_jump_0', 'input/jump_0', 'application/config/name'}
        check(all(original_config[k] == config[k] for k in original_config if k not in allowed_config), 'Unrelated project settings unchanged')
        for name in ('spin_jump', 'jump_2'):
            remap = patched.read(f'assets/Resources/Inputs/{name}.tres.remap').decode()
            check(f'res://patch/{name}.tres' in remap, f'{name} controller reassignment uses patched resource')
        check(b'button_index = 1' in patched.read('assets/patch/spin_jump.tres'), 'Controller assignment restores A for spin jump')
        check(b'button_index = 0' in patched.read('assets/patch/jump_2.tres'), 'Controller assignment keeps normal jump on south face button')
        report = json.loads((ROOT/'output/build-report.json').read_text())
        allowed = set(report['changed_entries'])
        changed = [n for n in original.namelist() if n in patched.namelist() and not n.startswith('META-INF/') and original.read(n) != patched.read(n)]
        check(set(changed) <= allowed, 'Only intended APK entries changed; native libraries, DEX, and game content preserved')
        manifest = patched.read('AndroidManifest.xml')
        check('com.example.supermarioworldremasteredtest'.encode('utf-16le') in manifest, 'Test package has separate Android identity')
        check('com.example.supermarioworldremasteredplus'.encode('utf-16le') not in manifest, 'Original file-provider authority removed from test manifest')
        check(patched.read('assets/patch/HandheldFix.gd') == (ROOT/'patch/HandheldFix.gd').read_bytes(), 'Packaged Back handler matches editable source')
        check(decode(config['autoload/ClassicBranding']) == '*res://patch/ClassicBranding.gd', 'Title-screen branding autoload registered')
        check(decode(config['application/config/name']) == 'Super Mario World Remastered+ CC', 'App title has final Classic Controls branding')
        check(patched.read('assets/branding/banner.png') == (ROOT/'branding/banner.png').read_bytes(), 'Title-screen atlas uses the supplied original banner')
        for image in (ROOT/'branding/android').rglob('*.png'):
            check(patched.read('res/' + image.relative_to(ROOT/'branding/android').as_posix()) == image.read_bytes(), 'Launcher icon matches: '+image.parent.name+'/'+image.name)
    out = {'structural_checks': checks, 'structural_checks_passed': len(checks), 'apk_sha256': hashlib.sha256((ROOT/'output/SMW-Classic-Controls.apk').read_bytes()).hexdigest(), 'runtime_tested': False, 'runtime_limitation': 'Core controls and Back fix were hardware-confirmed on RP6 in v1.1.1; the v1.1.2 branding update still needs RP6 confirmation.'}
    (ROOT/'output/verification.json').write_text(json.dumps(out, indent=2)+'\n')
    print(json.dumps(out, indent=2))

if __name__ == '__main__': verify()
