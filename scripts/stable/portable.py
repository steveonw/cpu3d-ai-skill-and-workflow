"""Keeps the skill working on almost any machine that has Python. No Blender or other 3D program is needed.

  python portable.py        shows what this machine has, and what the skill uses instead of anything missing

Drawing pictures: a C++ compiler if there is one, otherwise the NumPy version in soft_raster.py (same picture, slower).
Cutting with FastCut: the system GEOS library, or the copy inside the Python package shapely.
Orbit video: ffmpeg if there is one, otherwise an animated GIF.
"""
import ctypes as ct,ctypes.util,glob,importlib.util,os,shutil,subprocess,sys,tempfile
from pathlib import Path

_NOTE=set()
def note(text):
    if text not in _NOTE:_NOTE.add(text);print('NOTE',text,file=sys.stderr)

def compilers():
    """Commands to try, best first. ziglang is an optional C++ compiler that pip can install on Windows, Mac and Linux."""
    if os.environ.get('CPU3D_NO_COMPILER'):return []
    out=[[c] for c in ([os.environ['CXX']] if os.environ.get('CXX') else [])+['c++','g++','clang++'] if shutil.which(c)]
    if importlib.util.find_spec('ziglang'):out.append([sys.executable,'-m','ziglang','c++'])
    return out

def compile_cpp(src):
    """The compiled library, or None when this machine cannot compile."""
    src=Path(src).resolve();win=os.name=='nt';flags=['-O3','-std=c++17','-shared']+(['-static'] if win else ['-fPIC'])
    for c in compilers():
        try:
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
                lib=Path(d)/(src.stem+('.dll' if win else '.so'));subprocess.run([*c,*flags,str(src),'-o',str(lib)],check=True,capture_output=True);return ct.CDLL(str(lib))
        except (OSError,subprocess.CalledProcessError):continue
    note('No working C++ compiler, so pictures are drawn with NumPy. Same picture, slower.');return None

class NoGeos(RuntimeError):pass
def geos():
    """GEOS C library 3.10 or newer, from the system or from shapely."""
    def names():
        if not os.environ.get('CPU3D_NO_SYSTEM_GEOS'):
            yield 'libgeos_c.so.1';n=ctypes.util.find_library('geos_c')
            if n:yield n
            yield from ('/opt/homebrew/lib/libgeos_c.dylib','/usr/local/lib/libgeos_c.dylib')
        spec=importlib.util.find_spec('shapely')
        if spec:
            import shapely                                  # loads its own GEOS first, so the file below finds what it needs
            here=Path(shapely.__file__).parent
            for pattern in ('../shapely.libs/libgeos_c*','../Shapely.libs/libgeos_c*','.dylibs/libgeos_c*','../shapely.libs/geos_c*.dll','../Shapely.libs/geos_c*.dll'):yield from sorted(glob.glob(str(here/pattern)))
    for n in names():
        try:
            g=ct.CDLL(n);g.GEOSConstrainedDelaunayTriangulation;return g
        except (OSError,AttributeError):continue
    raise NoGeos('Recesses and overlapping cuts need GEOS 3.10 or newer. Fix: python -m pip install shapely. Flat and rounded panels with separate through-holes work without it.')

def video(path,frames,size,rate):
    """Writes frames (Pillow images) as MP4, or as an animated GIF next to it when there is no ffmpeg. Returns the file written."""
    path=Path(path);exe=shutil.which('ffmpeg')
    if not exe and importlib.util.find_spec('imageio_ffmpeg'):
        import imageio_ffmpeg
        exe=imageio_ffmpeg.get_ffmpeg_exe()
    if not exe:
        small=[im.convert('RGB').resize((im.width//2,im.height//2)).quantize(128) for im in frames];path=path.with_suffix('.gif');small[0].save(path,save_all=True,append_images=small[1:],duration=max(20,round(1000/rate)),loop=0);note(f'No ffmpeg, so the orbit is an animated GIF: {path.name}');return path
    ff=subprocess.Popen([exe,'-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{size[0]}x{size[1]}','-framerate',str(rate),'-i','-','-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
    try:
        for im in frames:ff.stdin.write(im.tobytes())
    finally:ff.stdin.close()
    if ff.wait() or not path.stat().st_size:raise RuntimeError('Video encoding failed')
    return path

def main():
    rows=[('Python',sys.version_info>=(3,10),sys.version.split()[0],'needs 3.10 or newer')]
    for m,why in (('numpy','required'),('scipy','required'),('PIL','required: pip install Pillow')):rows.append((m,bool(importlib.util.find_spec(m)),'found',why))
    must=all(r[1] for r in rows)
    if must:
        c=compilers();fast=bool(c) and compile_cpp(Path(__file__).with_name('raster.cpp')) is not None;rows.append(('Drawing',True,'fast (C++)' if fast else 'NumPy version, slower',''))
        try:geos();ok=True
        except RuntimeError:ok=False
        rows.append(('FastCut',ok,'GEOS found','panels and through-holes only; for recesses: pip install shapely'));rows.append(('Carve, join',bool(importlib.util.find_spec('vtk')),'VTK found','optional: pip install vtk'));rows.append(('Orbit video',True,'MP4' if shutil.which('ffmpeg') or importlib.util.find_spec('imageio_ffmpeg') else 'GIF (no ffmpeg)',''))
    for n,ok,good,bad in rows:print(f"{n:<12}{'OK  ' if ok else '--  '} {good if ok else bad}")
    print('Ready to build, look at and check models here.' if must else 'Not ready: install the required packages first.');return int(not must)
if __name__=='__main__':sys.exit(main())
