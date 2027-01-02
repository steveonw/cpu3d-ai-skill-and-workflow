"""Maintenance-only stale-atlas detector, no runtime dependencies beyond Python.
Pass --skill /path/to/skill; exits nonzero on missing/changed source, guide,
inventory, or signature. Does not silently regenerate or bless changes.
"""
import argparse,ast,hashlib,json,sys
from pathlib import Path
here=Path(__file__).resolve().parent
ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--skill',type=Path,required=True);args=ap.parse_args()
s=args.skill;d=json.loads((here/'tool_atlas.json').read_text());snap=json.loads((here/'source_snapshot.json').read_text())
errors=[];stable=s/'scripts/stable';cards={x['module']:x for x in d['tools']}
def fail(msg):errors.append(msg)
actual={p.stem for p in stable.glob('*.py') if not p.name.startswith('smoke')}
if actual!=set(cards):fail(f"module inventory: added {sorted(actual-set(cards))}, absent {sorted(set(cards)-actual)}")
for glob,key in [('smoke*.py','smoke_tests'),('*.cpp','cpp_backend_sources')]:
    actual={str(p.relative_to(s)) for p in stable.glob(glob)}
    if actual!=set(d[key]):fail(f"{key} inventory changed")
for rel,expected in snap.items():
    p=s/rel
    if not p.is_file():fail(f"missing {rel}")
    elif hashlib.sha256(p.read_bytes()).hexdigest()!=expected:fail(f"changed {rel}; review meaning and regenerate after approval")
def symbols(tree):
    out={}
    for n in tree.body:
        if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):out[n.name]=n
        if isinstance(n,ast.ClassDef):
            out[n.name]=next((x for x in n.body if isinstance(x,ast.FunctionDef) and x.name=='__init__'),None)
            for a in n.body:
                if isinstance(a,ast.FunctionDef):out[n.name+'.'+a.name]=a
    return out
for m,r in cards.items():
    p=s/r['source'];card=here/'cards'/(m+'.md')
    if not card.is_file():fail(f"missing card {m}")
    if not p.is_file():continue
    apis=symbols(ast.parse(p.read_text()))
    for sig in r['entrypoints']:
        n=sig.split('(',1)[0].strip()
        if n not in apis:fail(f"missing signature {m}.{n}");continue
        a=apis[n];actual=n+'('+ast.unparse(a.args)+')' if a else n+' (class; inspect constructor/fields)'
        if actual!=sig:fail(f"signature drift {m}: {sig} => {actual}")
        if card.is_file() and sig not in card.read_text():fail(f"card signature mismatch {m}.{n}")
for route in d['routes']:
    for c in route['candidates']:
        if c not in cards or not (here/'cards'/f'{c}.md').is_file():fail(f"bad route {c}")
for name in ['flat_cut.py','local_reuse.py','texture_label.py','smooth_enclosure.py']:
    p=here/'examples'/name
    if not p.is_file():fail(f"missing example {name}")
    else:ast.parse(p.read_text())
if errors:
    print('Atlas needs review:\n'+'\n'.join(errors));sys.exit(1)
print(f"Atlas synchronized: {len(cards)} modules / {sum(len(r['entrypoints']) for r in cards.values())} selected signatures / {len(snap)} source/guide hashes / {len(d['routes'])} routes.")
