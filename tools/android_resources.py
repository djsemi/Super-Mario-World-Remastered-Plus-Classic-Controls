"""Small Android binary-resource helpers; preserve resource IDs and string indices."""
import struct

def u16(data, pos): return struct.unpack_from('<H', data, pos)[0]
def u32(data, pos): return struct.unpack_from('<I', data, pos)[0]

def length8(data, pos):
    first = data[pos]
    return (((first & 127) << 8) | data[pos+1], pos+2) if first & 128 else (first, pos+1)

def length16(data, pos):
    first = u16(data, pos)
    return (((first & 32767) << 16) | u16(data, pos+2), pos+4) if first & 32768 else (first, pos+2)

def pack8(n): return bytes([n]) if n < 128 else bytes([(n >> 8) | 128, n & 255])
def pack16(n): return struct.pack('<H', n) if n < 32768 else struct.pack('<HH', (n >> 16) | 32768, n & 65535)

def pool_strings(chunk):
    header_size = u16(chunk, 2)
    count, _, flags, start, _ = struct.unpack_from('<IIIII', chunk, 8)
    result = []
    for i in range(count):
        pos = start + u32(chunk, header_size + i*4)
        if flags & 256:
            _, pos = length8(chunk, pos)
            size, pos = length8(chunk, pos)
            result.append(chunk[pos:pos+size].decode('utf-8'))
        else:
            size, pos = length16(chunk, pos)
            result.append(chunk[pos:pos+size*2].decode('utf-16le'))
    return result

def rewrite_pool(chunk, replacements):
    header_size = u16(chunk, 2)
    count, styles, flags, old_start, old_styles_start = struct.unpack_from('<IIIII', chunk, 8)
    original = pool_strings(chunk)
    strings = [replacements.get(s, s) for s in original]
    data = bytearray()
    offsets = []
    for s in strings:
        offsets.append(len(data))
        units = len(s.encode('utf-16le')) // 2
        if flags & 256:
            raw = s.encode('utf-8')
            data += pack8(units) + pack8(len(raw)) + raw + b'\0'
        else:
            data += pack16(units) + s.encode('utf-16le') + b'\0\0'
    data += b'\0' * (-len(data) % 4)
    start = header_size + (count + styles)*4
    style_offsets = chunk[header_size+count*4:header_size+(count+styles)*4]
    style_data = chunk[old_styles_start:] if old_styles_start else b''
    styles_start = start + len(data) if old_styles_start else 0
    header = bytearray(chunk[:header_size])
    size = start + len(data) + len(style_data)
    struct.pack_into('<I', header, 4, size)
    struct.pack_into('<IIIII', header, 8, count, styles, flags & ~1, start, styles_start)
    result = bytes(header) + b''.join(struct.pack('<I', n) for n in offsets) + style_offsets + data + style_data
    assert pool_strings(result) == strings
    return result

def rewrite_top_level_strings(data, replacements):
    header_size = u16(data, 2)
    result = bytearray(data[:header_size])
    pos = header_size
    while pos < len(data):
        size = u32(data, pos+4)
        assert size >= 8 and pos + size <= len(data)
        chunk = data[pos:pos+size]
        result += rewrite_pool(chunk, replacements) if u16(chunk, 0) == 1 else chunk
        pos += size
    struct.pack_into('<I', result, 4, len(result))
    return bytes(result)

def bump_manifest_version(data, version_code):
    data = bytearray(data)
    pos = u16(data, 2)
    strings = None
    changed = False
    while pos < len(data):
        kind, _, size = struct.unpack_from('<HHI', data, pos)
        if kind == 1: strings = pool_strings(data[pos:pos+size])
        if kind == 0x102:
            attr_start, attr_size, attr_count = struct.unpack_from('<HHH', data, pos+24)
            for i in range(attr_count):
                a = pos + 16 + attr_start + i*attr_size
                if strings[u32(data, a+4)] == 'versionCode':
                    assert data[a+15] in (0x10, 0x11)
                    struct.pack_into('<I', data, a+16, version_code)
                    changed = True
        pos += size
    assert changed
    return bytes(data)
