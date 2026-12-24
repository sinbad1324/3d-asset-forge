"""What is installed on this PC, what is missing, and how to get it.   python scripts/doctor.py      Reads only, installs nothing."""
import ctypes, glob, os, shutil, subprocess, sys
D = os.path.expanduser('~/Documents'); K = os.path.dirname(os.path.abspath(__file__)); E = os.environ.get; bad = 0
sys.stdout.reconfigure(encoding='utf8')
def ram():       # memory of the PC, and what Windows can still give (memory + page file), in GB
    if os.name != 'nt': return 0, 0
    m = (ctypes.c_ulonglong*8)(); ctypes.cast(m, ctypes.POINTER(ctypes.c_ulong))[0] = 64; ctypes.windll.kernel32.GlobalMemoryStatusEx(m); return m[1]/2**30, m[4]/2**30
def line(ok, name, need, fix):
    global bad; bad += need and not ok; print(f"{'OK     ' if ok else 'MISSING' if need else 'absent '} {name}"+('' if ok else f'\n        -> {fix}'))
def out(*c):      # what a command prints, or nothing
    try: return subprocess.run(c, capture_output=True, text=True, timeout=20).stdout.strip()
    except (OSError, subprocess.TimeoutExpired): return ''
bl = E('BLENDER', 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'); hy = E('HUNYUAN_DIR', D+'/hunyuan3d'); ur = E('UNIRIG_DIR', D+'/unirig'); ki = D+'/kimodo'
gpu = out('nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader,nounits'); mib = max([int(x) for x in (l.split(',')[-1].strip() for l in gpu.splitlines()) if x.isdigit()], default=0); gpu = ' + '.join(gpu.splitlines())
line(os.name == 'nt', 'Windows', True, 'never tried on another system')
line(mib >= 16000, f'NVIDIA card with 16 GB ({gpu or "none"})', True, 'the settings of references/hunyuan3d.md are for 16 GB; less was never tried')
total, free = ram(); line(free >= 42, f'42 GB of memory to give to Hunyuan3D ({free:.0f} GB now, PC of {total:.0f} GB)', False, 'it reserves about 40 GB during the 8 to 11 minutes of the shape: close the big programs (games, Roblox Studio, browser) or enlarge the page file of Windows. Only a PC of 64 GB was tried')
line(os.path.isfile(bl), f'Blender 5.2 ({bl})', True, 'blender.org, or set BLENDER to blender.exe')
line(os.path.exists('C:/Program Files/Git/bin/bash.exe'), 'Git Bash', True, 'git-scm.com')
line(sys.version_info >= (3, 10), f'Python 3.10 or newer ({sys.version.split()[0]})', True, 'python.org')
vs = out('C:/Program Files (x86)/Microsoft Visual Studio/Installer/vswhere.exe', '-products', '*', '-version', '[17,18)', '-requires', 'Microsoft.VisualStudio.Component.VC.Tools.x86.x64', '-property', 'installationPath')
line(bool(vs), 'Visual Studio 2022 with "Desktop development with C++"', True, 'visualstudio.microsoft.com, the free Build Tools are enough; tick that workload, it is not ticked by default')
line(bool(shutil.which('uv')), 'uv (Python environments)', True, 'docs.astral.sh/uv')
line(bool(glob.glob(hy+'/hy3dpaint/custom_rasterizer/custom_rasterizer_kernel*.pyd')) and os.path.exists(hy+'/.venv/Scripts/python.exe') and os.path.exists(hy+'/models.ok'), f'Hunyuan3D 2.1 and its models ({hy})', True, f'bash "{K}/hunyuan3d/install.sh"   about 25 GB, ask the user first; read its licence')
px = E('PIXAL3D_DIR', D+'/pixal3d'); line(os.path.exists(px+'/models.ok') and os.path.exists(px+'/.venv/Scripts/python.exe'), f'Pixal3D ({px}): characters and organic shapes', False, f'bash "{K}/pixal3d/install.sh"   26 GB of models and 5 of packages, ask the user first; read its licence')
line(os.path.exists(ur+'/weights/skin.ckpt'), f'UniRig ({ur}): skeleton of animals, arms of humanoids', False, f'bash "{K}/unirig/install.sh"   10 GB, ask the user first')
line(os.path.exists(ki+'/Launch-Kimodo.ps1'), f'Kimodo ({ki}): movements of humanoids', False, 'INSTALL.md, step 5   25 GB, ask the user first')
p3 = E('P3SAM_DIR', D+'/hunyuan3d_part'); line(os.path.exists(p3+'/.venv/Scripts/python.exe') and os.path.exists(p3+'/weights/sonata/sonata.pth'), f'P3-SAM ({p3}): cuts insects into rigid pieces', False, f'bash "{K}/p3sam/install.sh"   7 GB, ask the user first; read its licence')
im = E('IMAGE_AI_DIR', D+'/image_ai'); got = [n for n, f in (('FLUX 3', 'flux3'), ('Z-Image', 'z-image')) if os.path.exists(f'{im}/{f}/models.ok') and os.path.exists(im+'/.venv/Scripts/python.exe')]; line(bool(got), f'Pictures without quota ({im}): {" and ".join(got) or "none"}{" only, the other one is optional" if len(got) == 1 else ""}', False, f'bash "{K}/images/install.sh"   50 GB for FLUX 3 and Z-Image, 19 for FLUX 3 alone; ask the user first; read the licence of FLUX 3')
line(bool(shutil.which('agy')), 'agy (Gemini): critic, and pictures when the local AIs are missing', False, 'INSTALL.md, step 7; without it ask an AI of another family, SKILL.md, RULE 1')
line(out('node', '-p', 'typeof WebSocket') == 'function' and os.path.exists(E('CHROME', 'C:/Program Files/Google/Chrome/Application/chrome.exe')), 'Node 22 or newer, and Chrome: tests of the pages', False, 'nodejs.org, google.com/chrome')
print('\nREADY: now python scripts/smoke_test.py <empty folder>' if not bad else f'\n{bad} required tools missing: INSTALL.md. The .sh files run in Git Bash; in PowerShell, bash can be Linux (WSL): use & "C:/Program Files/Git/bin/bash.exe" <file>'); sys.exit(bool(bad))
