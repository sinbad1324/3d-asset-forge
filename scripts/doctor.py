"""What is installed on this PC, what is missing, and how to get it.   python scripts/doctor.py      Reads only, installs nothing."""
import ctypes, glob, os, shutil, subprocess, sys
D = os.path.expanduser('~/Documents'); K = os.path.dirname(os.path.abspath(__file__)); E = os.environ.get; bad = 0
sys.stdout.reconfigure(encoding='utf8')
def ram():       # memory of the PC, and what Windows can still give (memory + page file), in GB
    if os.name != 'nt': return 0, 0
    m = (ctypes.c_ulonglong*8)(); ctypes.cast(m, ctypes.POINTER(ctypes.c_ulong))[0] = 64; ctypes.windll.kernel32.GlobalMemoryStatusEx(m); return m[1]/2**30, m[4]/2**30
def line(ok, name, need, fix):
    global bad; bad += need and not ok; print(f"{'OK     ' if ok else 'MISSING' if need else 'absent '} {name}"+('' if ok else f'\n        -> {fix}'))
def out(*c):
    try: return subprocess.run(c, capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.TimeoutExpired): return ''
bl = E('BLENDER', 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'); hy = E('HUNYUAN_DIR', D+'/hunyuan3d'); ur = E('UNIRIG_DIR', D+'/unirig'); ki = D+'/kimodo'
gpu = out('nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader,nounits'); mib = max([int(x) for x in (l.split(',')[-1].strip() for l in gpu.splitlines()) if x.isdigit()], default=0); gpu = ' + '.join(gpu.splitlines())
line(os.name == 'nt', 'Windows', True, 'never tried on another system')
line(mib >= 16000, f'NVIDIA card with 16 GB ({gpu or "none"})', True, 'the settings of references/hunyuan3d.md are for 16 GB; less was never tried')
total, free = ram(); line(free >= 52, f'52 GB of memory to give to Hunyuan3D ({free:.0f} GB now, PC of {total:.0f} GB)', False, 'it reserves about 51 GB during the 8 to 11 minutes of the shape: close the big programs (games, Roblox Studio, browser) or enlarge the page file of Windows. Only a PC of 64 GB was tried')
line(os.path.exists(bl), f'Blender 5.2 ({bl})', True, 'blender.org, or set BLENDER to blender.exe')
line(os.path.exists('C:/Program Files/Git/bin/bash.exe'), 'Git Bash', True, 'git-scm.com')
line(bool(shutil.which('uv')), 'uv (Python environments)', True, 'docs.astral.sh/uv')
line(bool(glob.glob(hy+'/hy3dpaint/custom_rasterizer/custom_rasterizer_kernel*.pyd')) and os.path.exists(hy+'/run_paint.py') and os.path.exists(hy+'/.venv/Scripts/python.exe'), f'Hunyuan3D 2.1 ({hy})', True, f'bash "{K}/hunyuan3d/install.sh"   about 25 GB, ask the user first; read its licence')
line(os.path.exists(ur+'/weights/skin.ckpt'), f'UniRig ({ur}): skeleton of animals, arms of humanoids', False, f'bash "{K}/unirig/install.sh"   10 GB, ask the user first')
line(os.path.exists(ki+'/Launch-Kimodo.ps1'), f'Kimodo ({ki}): movements of humanoids', False, 'INSTALL.md, step 5   25 GB, ask the user first')
line(os.path.isdir(D+'/hunyuan3d_part/repo/P3-SAM'), 'P3-SAM: cuts insects into rigid pieces', False, 'INSTALL.md, step 6')
line(bool(shutil.which('agy')), 'agy (Gemini): pictures and critic', False, 'INSTALL.md, step 7; without it: the user makes the pictures, a fresh sub-agent is the critic')
line(bool(shutil.which('node')) and os.path.exists(E('CHROME', 'C:/Program Files/Google/Chrome/Application/chrome.exe')), 'Node and Chrome: test of the phone page', False, 'nodejs.org, google.com/chrome')
print('\nREADY: now python scripts/smoke_test.py <empty folder>' if not bad else f'\n{bad} required tools missing: INSTALL.md'); sys.exit(bool(bad))
