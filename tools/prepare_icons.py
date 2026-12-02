"""Create Android density variants from the supplied icon using ImageMagick."""
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]

def prepare():
    tool = shutil.which('magick') or shutil.which('convert')
    if not tool:
        raise RuntimeError('ImageMagick is required to prepare launcher icons (magick or convert).')
    source = ROOT / 'branding/icon.png'
    for density, legacy, adaptive in [('mdpi-v4',48,108), ('hdpi-v4',72,162), ('xhdpi-v4',96,216), ('xxhdpi-v4',144,324), ('xxxhdpi-v4',192,432), ('',192,432)]:
        dest = ROOT/'branding/android'/('mipmap'+('-'+density if density else ''))
        dest.mkdir(parents=True, exist_ok=True)
        def run(*args): subprocess.run([tool, *map(str,args)], check=True)
        run(source, '-filter', 'Lanczos', '-resize', f'{legacy}x{legacy}', '-strip', dest/'icon.png')
        foreground = int(adaptive*2/3)
        run(source, '-filter', 'Lanczos', '-resize', f'{foreground}x{foreground}', '-background', 'none', '-gravity', 'center', '-extent', f'{adaptive}x{adaptive}', '-strip', dest/'icon_foreground.png')
        run('-size', f'{adaptive}x{adaptive}', 'xc:#008cff', '-strip', dest/'icon_background.png')
        run(dest/'icon_foreground.png', '-colorspace', 'Gray', '-threshold', '35%', '-negate', '-alpha', 'copy', '-strip', dest/'icon_monochrome.png')

if __name__ == '__main__': prepare()
