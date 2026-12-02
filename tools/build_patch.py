"""Patch only game data in the supplied APK; preserve the Android engine/code.

Maintains the Classic Controls package identity and applies branding updates.
No external Python packages required. Run from the task directory.
"""
from pathlib import Path
import hashlib
import struct
import zipfile
import json
from android_resources import rewrite_top_level_strings, bump_manifest_version

ROOT = Path(__file__).resolve().parents[1]
U32 = lambda n: struct.pack('<I', n)

def string(s):
    b = s.encode()
    return U32(len(b)) + b + b'\0' * (-len(b) % 4)

def settings_read(data):
    assert data[:4] == b'ECFG'
    count = struct.unpack_from('<I', data, 4)[0]
    pos = 8
    settings = {}
    for _ in range(count):
        size = struct.unpack_from('<I', data, pos)[0]; pos += 4
        key = data[pos:pos+size].decode(); pos += size
        size = struct.unpack_from('<I', data, pos)[0]; pos += 4
        settings[key] = data[pos:pos+size]; pos += size
    assert pos == len(data)
    return settings

def settings_write(settings):
    out = b'ECFG' + U32(len(settings))
    for key, value in settings.items():
        b = key.encode()
        out += U32(len(b)) + b + U32(len(value)) + value
    return out

def replace_button(data, old, new):
    # Godot Variant: property-name string followed by an int32 Variant.
    pattern = string('button_index') + U32(2) + U32(old)
    replacement = string('button_index') + U32(2) + U32(new)
    return data.replace(pattern, replacement), data.count(pattern)

def build():
    from prepare_icons import prepare
    prepare()
    original = ROOT / 'SuperMarioWorldRemasteredPlus.No.Touch.UI.apk'
    from download_input import verify
    verify(original)
    result = ROOT / 'output/SMW-Classic-Controls-unsigned.apk'
    result.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(original) as zin:
        config = settings_read(zin.read('assets/project.binary'))
        assert settings_write(config) == zin.read('assets/project.binary')
        config['input/spin_jump_0'], count = replace_button(config['input/spin_jump_0'], 10, 1)
        assert count == 1
        config['input/jump_0'], _ = replace_button(config['input/jump_0'], 1, 0)
        config['autoload/HandheldFix'] = U32(4) + string('*res://patch/HandheldFix.gd')
        config['autoload/ClassicBranding'] = U32(4) + string('*res://patch/ClassicBranding.gd')
        config['application/config/name'] = U32(4) + string('Super Mario World Remastered+ CC')
        config['application/config/version'] = U32(4) + string('1.1.2')
        # Disable auto-exit even before autoload scripts enter the tree.
        config['application/config/quit_on_go_back'] = U32(1) + U32(0)
        patched = settings_write(config)
        assert settings_read(patched) == config
        script = (ROOT / 'patch/HandheldFix.gd').read_bytes()
        spin = b'[gd_resource type="InputEventJoypadButton" format=3]\n\n[resource]\ndevice = -1\nbutton_index = 1\npressed = true\n'
        jump2 = b'[gd_resource type="InputEventJoypadButton" format=3]\n\n[resource]\ndevice = -1\nbutton_index = 0\npressed = true\n'
        replacements = {
            'assets/project.binary': patched,
            'assets/patch/HandheldFix.gd': script,
            'assets/patch/ClassicBranding.gd': (ROOT / 'patch/ClassicBranding.gd').read_bytes(),
            'assets/branding/banner.png': (ROOT / 'branding/banner.png').read_bytes(),
            'assets/patch/spin_jump.tres': spin,
            'assets/patch/jump_2.tres': jump2,
            'assets/Resources/Inputs/spin_jump.tres.remap': b'[remap]\npath="res://patch/spin_jump.tres"\n',
            'assets/Resources/Inputs/jump_2.tres.remap': b'[remap]\npath="res://patch/jump_2.tres"\n',
        }
        oldpkg = 'com.example.supermarioworldremasteredplus'
        newpkg = 'com.example.supermarioworldremasteredtest'
        oldlabel = 'Super Mario World Remastered+'
        newlabel = 'Super Mario World Remastered+ CC'
        assert len(oldpkg) == len(newpkg)
        for name in ('AndroidManifest.xml', 'resources.arsc'):
            data = zin.read(name)
            # Package/authority strings retain their lengths and IDs for updates.
            for encoding in ('utf-8', 'utf-16le'):
                data = data.replace(oldpkg.encode(encoding), newpkg.encode(encoding))
            data = rewrite_top_level_strings(data, {oldlabel: newlabel, '1.0.0': '1.1.2'})
            if name == 'AndroidManifest.xml':
                data = bump_manifest_version(data, 2)
            replacements[name] = data
        assert newpkg.encode('utf-16le') in replacements['AndroidManifest.xml']
        for image in sorted((ROOT / 'branding/android').rglob('*.png')):
            resource_path = 'res/' + image.relative_to(ROOT / 'branding/android').as_posix()
            assert resource_path in zin.namelist()
            replacements[resource_path] = image.read_bytes()
        with zipfile.ZipFile(result, 'w') as zout:
            seen = set()
            for info in zin.infolist():
                if info.filename.startswith('META-INF/'):
                    continue
                data = replacements.get(info.filename, zin.read(info.filename))
                # Original native libraries are compressed (extractNativeLibs=true).
                zout.writestr(info, data)
                seen.add(info.filename)
            for name, data in replacements.items():
                if name not in seen:
                    zout.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(result) as z:
        assert z.testzip() is None
    report = {'original_sha256': hashlib.sha256(original.read_bytes()).hexdigest(), 'package_id': newpkg, 'app_label': newlabel, 'version_name': '1.1.2', 'version_code': 2, 'unsigned_apk': str(result.relative_to(ROOT)), 'engine': 'Original Godot 4.4.0 Android libraries and DEX retained', 'changed_entries': sorted(replacements)}
    (ROOT / 'output/build-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    build()
