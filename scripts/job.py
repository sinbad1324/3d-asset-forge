"""The notebook of one 3D job: the steps in order, each ticked with its proof, kept in <folder>/JOB.md so that another session can go on.
python scripts/job.py new  <folder> "<what the user asked>"
python scripts/job.py next <folder>                   where are we, what is the next step, which proof it needs
python scripts/job.py done <folder> <step> "<proof>"  a file that exists, a number, or the words of the user
python scripts/job.py skip <folder> <step> "<why>"    a stone has no rig
python scripts/job.py note <folder> "<text>"          decision, seed, file, link: whatever the next session must know
python scripts/job.py list [root]                     unfinished jobs (default ~/Documents/3d_models)"""
import datetime, glob, os, re, sys
STEPS = [('Brief: object, route, target, budget, animations', 'the brief, as a note', 'references/routes.md'),
 ('Every picture opened at full size, analysis written', 'proportions, hidden sides, what must move', 'references/reconstruction.md, A'),
 ('List of the parts: head apart, repeated parts grouped, flat parts marked', 'the list with the number of copies', 'references/part-by-part.md'),
 ('Cutting plan WRITTEN by agy, checked by the chef and Codex; more than 3 parts: shown to the user', 'the plan of agy, what Codex said, what was changed', 'references/part-by-part.md, "Who plans, who joins, who checks"'),
 ('Picture of each part: restored by Gemini, or prompts given to the user', 'for EACH part "1 picture" or "4 pictures" and why (table of references/pixal3d.md), the files, neutral light, no coloured reflection; the user makes them? another AI still looks at them', 'references/reconstruction.md, C'),
 ('THE USER accepted the pictures', 'their own words, or "they sent the pictures themselves"', 'SKILL.md, RULE 2 line 8'),
 ('Parts generated one at a time, flat parts cut out', 'the files', 'references/hunyuan3d.md'),
 ('Each part checked from five sides next to its picture, agy asked', 'the sheets of qa/views.py, what agy said', 'references/reconstruction.md, D'),
 ('Assembled: joins WRITTEN by agy, checked by the chef and Codex', 'the file, close-ups of each join, what Codex said', 'references/part-by-part.md, "Who plans, who joins, who checks" and step 5'),
 ('Coloured, never white; colours compared with the picture', 'the textured render', 'references/coloring.md (the generator paints the parts; the retouch scripts, and a mesh that came without colours, need the skeleton: skip this step with that reason, colour after step 12 and before 13)'),
 ('Whole model compared with the ORIGINAL picture', 'the sheet and the list of what is NOT faithful', 'references/reconstruction.md, E'),
 ('Rig, tried in several poses', 'numbers and pictures', 'references/rigging.md, references/unirig.md'),
 ('Animated', 'the file', 'references/reconstruction.md, F'),
 ('Animation checked by numbers, from the FRONT and from the side, agy asked', 'PASS line, pictures, what agy said', 'SKILL.md, RULE 2 line 7'),
 ('Page for the phone: private, same link as before, tested alone', 'the link; nothing to publish with on this PC: the path of the page', 'SKILL.md, phase 8'),
 ('RULE 2 read again line by line, the user told what changed and what is still bad', 'what they were told', 'SKILL.md, RULE 2'),
 ('Answer of the user: each defect corrected AND turned into an automatic check', 'their words, and the new test if there was a defect', 'PROJECT.md, "Changing this skill"'),
 ('Export, only when asked (else skip), file read back', 'the file', 'references/roblox-export.md')]
sys.stdout.reconfigure(encoding='utf8')
def read(d): return open(os.path.join(d, 'JOB.md'), encoding='utf8').read()
def write(d, s): open(os.path.join(d, 'JOB.md'), 'w', encoding='utf8', newline='\n').write(s)
ASK = {4, 5, 8, 9, 11, 12, 14, 16}      # checkpoints: another AI is asked, its name and its words are the proof (references/ask-agy.md)
CHECK = {4, 9}      # agy writes the plan and the joins: the proof names the one who checked them
def put(s, pattern, text):      # one line of the notebook; a notebook changed by hand is never damaged in silence
    s, n = re.subn(pattern, lambda m: text(m[0]), s, count=1, flags=re.M)
    if not n: sys.exit('JOB.md was changed by hand: "## Steps" or the line of this step is missing, put it back')
    return s
def exists(why, end, d):        # "see final model.glb": the name may hold spaces, so every start of a word is tried
    return any(os.path.exists(p) for i in range(end) if i == 0 or why[i-1] in ' "\'(:,;=`[*' for p in (why[i:end], os.path.join(d, why[i:end])))
def opened(s): return [int(x) for x in re.findall(r'^- \[ \] (\d+)\.', s, re.M)]
def show(d):
    s = read(d); o = opened(s); print(s.split('\n## Steps')[0].strip(), f'\n{len(STEPS)-len(o)} of {len(STEPS)} steps behind us.')
    if o: t, proof, where = STEPS[o[0]-1]; print(f'NEXT {o[0]}. {t}\n  proof: {proof}{" + ANOTHER AI ASKED: its name and what it said" if o[0] in ASK else ""}{" (the checker: Codex, else a sub-agent)" if o[0] in CHECK else ""}\n  read:  {where}')
    else: print('FINISHED')
def main(a):
    if not a or a[0] not in ('new', 'next', 'done', 'skip', 'note', 'list'): sys.exit(__doc__)
    if a[0] == 'list':
        root = a[1] if len(a) > 1 else os.path.expanduser('~/Documents/3d_models'); f = [x for p in ('JOB.md', '*/JOB.md', '*/*/JOB.md') for x in glob.glob(os.path.join(root, p))]; f = [x for x in f if opened(read(os.path.dirname(x)))]
        return print('\n'.join(f'{os.path.dirname(x)}  next: {opened(read(os.path.dirname(x)))[0]}' for x in f) or 'no unfinished job')
    if len(a) < {'next': 2, 'done': 4, 'skip': 4}.get(a[0], 3): sys.exit(__doc__)
    if a[0] in ('new', 'note'): a = a[:2]+[' '.join(a[2:])]      # text sent without quotes is kept whole
    a = a[:2]+[' '.join(x.split()) for x in a[2:]]; d, now = a[1], datetime.date.today().isoformat()
    if a[0] == 'new':
        if os.path.exists(os.path.join(d, 'JOB.md')): sys.exit('this job exists already: use next')
        os.makedirs(d, exist_ok=True); write(d, f'# Job: {a[2]}\nStarted {now}. Written by scripts/job.py of 3d-asset-forge. To go on: `python scripts/job.py next <this folder>`.\n\n## Notes\n\n## Steps\n'+''.join(f'- [ ] {i}. {t}\n' for i, (t, _, _) in enumerate(STEPS, 1))); return show(d)
    if not os.path.exists(os.path.join(d, 'JOB.md')): sys.exit(f'no JOB.md in {d}: use list, or new')
    s = read(d)
    if a[0] == 'note': write(d, put(s, r'\n*^## Steps$', lambda m: f'\n- {now}: {a[2]}\n\n## Steps'))
    if a[0] in ('done', 'skip'):
        if not a[2].isdigit(): sys.exit('the step is a number: '+a[0]+' <folder> <step> "<text>"')
        n, why, o = int(a[2]), ' '.join(a[3:]), opened(s)
        if n not in o: sys.exit(f'step {n} is not open')
        if n != o[0]: sys.exit(f'step {o[0]} comes first: {STEPS[o[0]-1][0]}')
        if a[0] == 'skip' and n == 16: sys.exit('RULE 2 is never skipped')
        if len(why) < 8: sys.exit(f'a proof is needed: {STEPS[n-1][1]}' if a[0] == 'done' else 'say why')
        if a[0] == 'done' and n in ASK and not re.search(r'agy|gemini|neon|carbon|codex|gpt|asked claude|sub-?agent', why, re.I): sys.exit('another AI must be asked here (agy, else "Codex", "asked Claude" or a "sub-agent" with a fresh context): write its name and what it said')
        if a[0] == 'done' and n in CHECK and not re.search(r'codex|gpt|asked claude|sub-?agent', why, re.I): sys.exit('agy wrote it, who checked it? Codex (else a "sub-agent" with a fresh context): write its name and what it said')
        if a[0] == 'done' and n == 5 and not re.search(r'\b(1|one|une|4|four|quatre)[ -](\w+ )?(image|picture|photo|view|vue)', why, re.I): sys.exit('one picture or four? write for each part "1 picture" or "4 pictures", and why: head, body, anything seen from behind or whose join stays visible = 4 (references/pixal3d.md)')
        lost = [m[0] for m in re.finditer(r'[^\s,;"\'`\[\]*]+\.(?:glb|png|jpg|json|fbx|html)\b', why) if '://' not in m[0] and not exists(why, m.end(), d)]
        if lost and a[0] == 'done': sys.exit(f'file not found: {lost[0]} (a file that does not exist yet: write its name without the ending)')
        write(d, put(s, rf'^- \[ \] {n}\. .*$', lambda m: m.replace('[ ]', '[x]', 1)+f'\n  - {now}, {"proof" if a[0] == "done" else "SKIPPED"}: {why}'))
    show(d)
if __name__ == '__main__': main(sys.argv[1:])
