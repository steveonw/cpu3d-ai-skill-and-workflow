"""Check a finished GLB from any camera with the CPU3D engine (cpu3d-phyon).

The kit's preview.py only orbits the whole model. This tool places real perspective cameras anywhere: close-ups on
named parts (framed and measured by the engine's Framer, which reports how much of each part is visible and what
blocks it), eye-level views inside rooms, a straight-down plan, views from below, or any camera you give it.

    python inspect_views.py model.glb --out inspect --checks character
    python inspect_views.py house.glb --out inspect --checks building --env outdoor
    python inspect_views.py model.glb --out inspect --part "face" --part "boot@below" --cam door 9.7 1.6 2.2 9.7 1.1 -3.2 70

Outputs: one PNG per view, sheet.png (all views, labelled) and report.json (cameras, shadows, part visibility).
Needs the engine: --engine PATH, or CPU3D_ENGINE, or an importable cpu3d. Without it the kit's orbit preview runs
instead and the report says the inspect views were skipped. Units are assumed to be metres for eye heights.
"""
import argparse, io, json, os, re, struct, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

DIRS = {  # camera side relative to the model centre; glTF fronts face +Z
    "front": (0, 0, 1), "back": (0, 0, -1), "left": (-1, 0, 0), "right": (1, 0, 0),
    "hero": (.55, .4, .75), "above": (0, 1, 0), "below": (0, -1, 0)}
ENVS = {  # engine environment presets; fog and the default checkerboard ground are always off unless a file sets them
    "studio": dict(background=dict(top="#e6e8ec", bottom="#a7adb5"),
                   light=dict(direction=[.45, .8, .55], color="#fff4e6", intensity=1.0, softness=0),
                   lights=[dict(direction=[-.55, .35, -.4], color="#dfe7ff", intensity=.45), dict(direction=[0, .2, -1], color="#ffffff", intensity=.2)]),
    "outdoor": dict(background=dict(top="#9fc3e6", bottom="#e8eef4"),
                    light=dict(direction=[.6, .6, .55], color="#fff3e0", intensity=1.0, softness=0),
                    lights=[dict(direction=[-.4, .5, -.6], color="#dfe8ff", intensity=.45)]),
    "dim": dict(background=dict(top="#05070f", bottom="#1a2036"),
                light=dict(direction=[.3, .85, -.4], color="#ffe2bf", intensity=.9, softness=0),
                lights=[dict(direction=[-.4, .5, .7], color="#9fb4ff", intensity=.4)])}
CHAR_GROUPS = {  # character checks: one close-up per carved part (up to 6), then one per group of matching parts
    "face": ("face", "mouth", "eye", "nose"), "head and hair": ("head", "hair", "cranial", "ear", "bun"),
    "hands": ("hand", "finger", "thumb", "glove", "fist"), "feet": ("foot", "feet", "boot", "shoe", "sole", "heel")}

def srgb_to_linear(x): return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
def linear_to_srgb(x): return np.where(x <= .0031308, 12.92 * x, 1.055 * np.maximum(x, 0) ** (1 / 2.4) - .055)

def read_parts(path):
    """Static GLB -> list of dict(name, p world positions, f triangles, c sRGB 0-1). One entry per triangle primitive in each mesh node,
    unique names (a repeated name gets ' #2', ' #3'). Colour = base colour x texture (sampled at vertices) x COLOR_0."""
    raw = Path(path).read_bytes(); n, _ = struct.unpack_from("<I4s", raw, 12); doc = json.loads(raw[20:20 + n]); buf = memoryview(raw)[28 + n:]
    def view(i):
        v = doc["bufferViews"][i]; off = v.get("byteOffset", 0); return buf[off:off + v["byteLength"]]
    def acc(i):
        a = doc["accessors"][i]; dt = np.dtype({5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
        cols = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]; v = doc["bufferViews"][a["bufferView"]]
        arr = np.ndarray((a["count"], cols), dtype=dt, buffer=view(a["bufferView"]), offset=a.get("byteOffset", 0),
                         strides=(v.get("byteStride", cols * dt.itemsize), dt.itemsize))
        if a.get("normalized") and dt.kind in "iu": return arr.astype("f4") / np.iinfo(dt).max
        return np.array(arr)
    imgs = {}
    def tex(ti, uv):
        s = doc["textures"][ti]["source"]
        if s not in imgs: imgs[s] = np.asarray(Image.open(io.BytesIO(bytes(view(doc["images"][s]["bufferView"])))).convert("RGB"), "f4") / 255
        im = imgs[s]; h, w = im.shape[:2]
        return im[(np.mod(uv[:, 1], 1) * (h - 1)).astype(int), (np.mod(uv[:, 0], 1) * (w - 1)).astype(int)]
    def quat(q):
        x, y, z, w = q
        return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    parts, seen = [], {}
    def walk(i, parent):
        node = doc["nodes"][i]
        if "matrix" in node: M = np.array(node["matrix"], "f8").reshape(4, 4).T
        else:
            M = np.eye(4); M[:3, :3] = quat(node.get("rotation", [0, 0, 0, 1])) @ np.diag(node.get("scale", [1, 1, 1])); M[:3, 3] = node.get("translation", [0, 0, 0])
        M = parent @ M; A = M[:3, :3]
        if "mesh" in node:
            mesh = doc["meshes"][node["mesh"]]; base = node.get("name", mesh.get("name", f"node {i}"))
            for q in mesh["primitives"]:
                if q.get("mode", 4) != 4: continue
                at = q["attributes"]; p = acc(at["POSITION"]).astype("f8") @ A.T + M[:3, 3]
                f = (acc(q["indices"]).ravel() if "indices" in q else np.arange(len(p))).reshape(-1, 3).astype(np.int64)
                if np.linalg.det(A) < 0: f = f[:, [0, 2, 1]]
                mat = doc["materials"][q["material"]].get("pbrMetallicRoughness", {}) if "material" in q else {}
                c = np.tile(np.array(mat.get("baseColorFactor", [1, 1, 1, 1])[:3], "f4"), (len(p), 1))
                if "baseColorTexture" in mat and "TEXCOORD_0" in at: c *= srgb_to_linear(tex(mat["baseColorTexture"]["index"], acc(at["TEXCOORD_0"])))
                if "COLOR_0" in at: c *= acc(at["COLOR_0"])[:, :3]
                seen[base] = seen.get(base, 0) + 1; name = base if seen[base] == 1 else f"{base} #{seen[base]}"
                if len(f): parts.append(dict(name=name, p=p, f=f, c=np.clip(linear_to_srgb(c), 0, 1)))
        for ch in node.get("children", []): walk(ch, M)
    for i in doc["scenes"][doc.get("scene", 0)]["nodes"]: walk(i, np.eye(4))
    if not parts: raise ValueError("No triangle meshes in the GLB")
    return parts

def load_engine(path):
    """Return (cpu3d, Framer). A checkout (--engine or CPU3D_ENGINE) goes first on the import path: the kit and the
    engine both ship a preview.py and the engine's must win. Otherwise use the pip-installed cpu3d package."""
    for cand in [path, os.environ.get("CPU3D_ENGINE")]:
        if cand and (Path(cand) / "cpu3d.py").exists():
            sys.path.insert(0, str(Path(cand).resolve())); sys.modules.pop("preview", None)
            import cpu3d, framing
            return cpu3d, framing.Framer
        if cand: raise FileNotFoundError(f"no cpu3d.py in {cand}")
    if Path(__file__).with_name("preview.py").exists():  # keep the kit folder from shadowing the installed package
        here = str(Path(__file__).parent.resolve()); sys.path[:] = [q for q in sys.path if q and Path(q).resolve() != Path(here)]
    import cpu3d
    return cpu3d, cpu3d.Framer

def unit(v): v = np.asarray(v, "f8"); return v / np.linalg.norm(v)
def up_for(d): return [0, 0, -1] if d[1] > .95 else [0, 0, 1] if d[1] < -.95 else [0, 1, 0]

def whole_view(lo, hi, side, aspect, fov=35, fill=1.1):
    """Camera on SIDE that fits the box lo..hi: every corner inside the frame with a small margin."""
    c = (lo + hi) / 2; d = unit(DIRS[side]); up = np.array(up_for(d), "f8")
    right = unit(np.cross(up, d)); upv = np.cross(d, right)
    tv = np.tan(np.radians(fov) / 2); th = tv * aspect; dist = 0.
    for k in range(8):
        q = np.where([k & 1, k & 2, k & 4], hi, lo) - c
        dist = max(dist, abs(q @ right) / th + q @ d, abs(q @ upv) / tv + q @ d)
    dist = max(dist * fill, 1e-3); r = np.linalg.norm(hi - lo) / 2
    return dict(position=(c + d * dist).tolist(), target=c.tolist(), up=up.tolist(), fov=fov, near=max(.01, dist - 1.3 * r), far=dist + 1.6 * r)

def rooms(parts, eye):
    """Flat slabs whose name starts with Floor or Room -> an eye-level camera in a free corner, looking at the opposite corner."""
    boxes = [(q["p"].min(0), q["p"].max(0)) for q in parts if not q["name"].lower().startswith(("floor", "room"))]
    out = []
    for q in parts:
        nm = q["name"].lower(); lo, hi = q["p"].min(0), q["p"].max(0); ext = hi - lo
        if not (nm.startswith(("floor", "room")) and ext[1] < .4 and ext[0] > .8 and ext[2] > .8): continue
        inset = min(.35, ext[0] / 4, ext[2] / 4); y = hi[1] + eye
        for sx, sz in ((1, 1), (0, 0), (1, 0), (0, 1)):
            eye_p = np.array([(hi if sx else lo)[0] - (inset if sx else -inset), y, (hi if sz else lo)[2] - (inset if sz else -inset)])
            if not any(np.all(eye_p > b0 - .05) and np.all(eye_p < b1 + .05) for b0, b1 in boxes): break
        else:
            continue  # every corner is inside something: no clear standing point
        far_c = [(lo if sx else hi)[0] + (inset if sx else -inset), hi[1] + eye * .6, (lo if sz else hi)[2] + (inset if sz else -inset)]
        out.append((q["name"], dict(position=eye_p.tolist(), target=far_c, up=[0, 1, 0], fov=75, near=.05, far=200)))
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", type=Path); ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--engine", help="cpu3d-phyon checkout (else CPU3D_ENGINE or an importable cpu3d)")
    ap.add_argument("--checks", choices=["object", "character", "building", "none"], default="object")
    ap.add_argument("--part", action="append", default=[], metavar="PATTERN[@SIDE]",
                    help="close-up on parts whose name contains PATTERN (case-insensitive); SIDE = " + "/".join(DIRS))
    ap.add_argument("--cam", action="append", nargs=8, default=[], metavar=("NAME", "PX", "PY", "PZ", "TX", "TY", "TZ", "FOV"),
                    help="any camera: eye position, look-at point, vertical field of view in degrees")
    ap.add_argument("--env", default="studio", help="studio, outdoor, dim, or an engine environment JSON file")
    ap.add_argument("--shadows", choices=["auto", "on", "off"], default="auto",
                    help="auto: on for whole-model views and the plan, off for close-ups and room views")
    ap.add_argument("--eye", type=float, default=1.6, help="eye height above a floor for room views (model units)")
    ap.add_argument("--frame-ignore", default="ground,lawn,terrain", help="parts left out when framing whole-model views (still drawn)")
    ap.add_argument("--width", type=int, default=960); ap.add_argument("--height", type=int, default=540)
    a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True); t0 = time.monotonic()
    report = dict(model=str(a.model), views=[], engine=None)
    try:
        cpu3d, Framer = load_engine(a.engine)
    except Exception as e:  # graceful fallback: the kit's own orbit preview
        report.update(skipped=f"inspect views skipped: CPU3D engine not available ({type(e).__name__}: {e})",
                      fallback=str(a.out / "fallback"))
        fallback = subprocess.run([sys.executable, str(Path(__file__).with_name("preview.py")), str(a.model), "--out", str(a.out / "fallback"), "--frames", "0"], check=False)
        report["fallback_ok"] = fallback.returncode == 0
        (a.out / "report.json").write_text(json.dumps(report, indent=2) + "\n"); print(report["skipped"]); return 3
    parts = read_parts(a.model)
    env = json.loads(Path(a.env).read_text()) if Path(a.env).is_file() else dict(ENVS[a.env])
    env = dict(dict(fog=None, ground=False), **env)
    objs = [dict(id=q["name"], shape=dict(type="mesh", positions=q["p"].ravel().tolist(), indices=q["f"].ravel().tolist(), colors=q["c"].ravel().tolist()),
                 material=dict(color="#ffffff", specular=0, doubleSided=True)) for q in parts]
    scene = dict(environment=env, objects=objs)
    ignore = [w.strip().lower() for w in a.frame_ignore.split(",") if w.strip()]
    keep = [q for q in parts if not any(w in q["name"].lower() for w in ignore)] or parts
    allp = np.concatenate([q["p"] for q in keep]); lo, hi = allp.min(0), allp.max(0)
    names = [q["name"] for q in parts]; W, H = a.width, a.height
    report.update(engine=str(Path(cpu3d.__file__).parent), backend=cpu3d.native.resolve("auto"), parts=len(parts),
                  triangles=int(sum(len(q["f"]) for q in parts)), bounds=[lo.tolist(), hi.tolist()], environment=a.env)
    plan = []  # (label, camera, shadow default, ids to measure or None, frame-with-search?)
    sides = {"object": ["hero", "front", "back", "left", "right", "above"], "character": ["hero", "front", "back", "left", "right", "below"],
             "building": ["hero", "front", "back"], "none": []}[a.checks]
    plan += [(f"whole {s}", whole_view(lo, hi, s, W / H), True, None, False) for s in sides]
    if a.checks == "building":
        c = (lo + hi) / 2; span = max(hi[0] - lo[0], hi[2] - lo[2]) * .5 / np.tan(np.radians(20)) * 1.08
        plan.append(("plan (straight down)", dict(position=[c[0], hi[1] + span, c[2]], target=[c[0], lo[1], c[2]], up=[0, 0, -1], fov=40, near=.05, far=span * 3), True, None, False))
        plan += [(f"room {n}", cam, False, None, False) for n, cam in rooms(parts, a.eye)]
    wants = []  # (part name or list of names, side, label or flag, allow direction search)
    if a.checks == "character":
        wants += [(n, "hero", True, True) for n in [n for n in names if "carved" in n.lower()][:6]]
        for group, words in CHAR_GROUPS.items():
            rx = re.compile(r"(?<![a-z])(" + "|".join(words) + r")s?(?![a-z])", re.I)  # whole words: 'face' is not 'surface'
            hit = [n for n in names if rx.search(n)]
            if hit: wants.append((hit, "hero", group, False))
    for spec in a.part:
        pat, explicit_side, side = spec.partition("@"); side = side or "hero"
        if side not in DIRS: ap.error(f"unknown side {side!r}")
        exact = [n for n in names if n.lower() == pat.lower()]
        wants.append((exact or [n for n in names if pat.lower() in n.lower()], side, pat, not explicit_side))
    for target, side, single, search in wants:  # single: a group label, or a flag
        ids = [target] if isinstance(target, str) else target
        if not ids: report["views"].append(dict(label=f"part {single}", ok=False, reason="no part name matches")); continue
        sub = np.concatenate([q["p"] for q in parts if q["name"] in ids]); slo, shi = sub.min(0), sub.max(0)
        seed = whole_view(slo, shi, side, W / H, fov=30, fill=1.6)
        what = single if isinstance(single, str) else ids[0] if len(ids) == 1 else f"{ids[0]} (+{len(ids) - 1})"
        plan.append((f"part {what} @{side}", seed, False, ids, search))
    for nm, px, py, pz, tx, ty, tz, fov in a.cam:
        eye = np.array([float(px), float(py), float(pz)]); target = np.array([float(tx), float(ty), float(tz)])
        delta = eye - target; field = float(fov)
        if not np.isfinite(np.r_[eye, target, field]).all() or np.linalg.norm(delta) < 1e-9 or not 0 < field < 179:
            ap.error(f"invalid camera {nm!r}: finite distinct eye/target and 0 < fov < 179 required")
        plan.append((f"cam {nm}", dict(position=eye.tolist(), target=target.tolist(), up=up_for(unit(delta)), fov=field, near=.05, far=1e4), False, None, False))
    if not plan: ap.error("nothing to render: give --checks, --part or --cam")
    framer = Framer(scene, W, H) if any(p[3] for p in plan) else None
    views = {}
    def view(sh):
        if sh not in views: views[sh] = cpu3d.StaticView(scene, W, H, shadows=sh, backend="auto")
        return views[sh]
    tiles = []
    for i, (label, cam, shadow_default, ids, search) in enumerate(plan):
        row = dict(label=label)
        if ids:
            group = len(ids) > 1  # a group keeps the requested side and passes if most of it is visible:
            shot = framer.frame(ids, camera=cam, search=search and not group, margin=int(.06 * min(W, H)), min_visible=.5)  # pieces may hide each other
            cam = shot["camera"] or cam
            ok, reason = shot["ok"], shot.get("reason")
            if group and shot["camera"]:
                seen = sum(s["pixels"] for s in shot["subjects"]) / max(1, sum(s["isolated_pixels"] for s in shot["subjects"]))
                ok, reason = None, "group visibility is informational"  # layered pieces may hide one another
                row.update(group_visible=round(seen, 3), hidden=[s["id"] for s in shot["subjects"] if s["pixels"] == 0][:10])
            row.update(ok=ok, reason=reason, parts=[dict(id=s["id"], pixels=s["pixels"], visible_fraction=round(s["visible_fraction"], 3),
                       blockers=[dict(id=b["id"], pixels=b["pixels"]) for b in s.get("blockers", [])][:3]) for s in shot["subjects"]])
        sh = {"on": True, "off": False}.get(a.shadows, shadow_default)
        img = np.asarray(view(sh).frame(cam))[:, :, :3].astype(np.uint8)
        fn = f"{i:02d}_{''.join(ch if ch.isalnum() else '_' for ch in label)[:48]}.png"
        Image.fromarray(img).save(a.out / fn)
        row.update(file=fn, camera={k: (np.round(v, 4).tolist() if isinstance(v, (list, tuple, np.ndarray)) else v) for k, v in cam.items()}, shadows=sh)
        report["views"].append(row); tiles.append((label + (f"  [{row['reason']}]" if row.get("ok") is False else ""), img))
    tw = 480; th = int(tw * H / W); cols = 2; rows_n = -(-len(tiles) // cols)
    sheet = Image.new("RGB", (cols * tw, rows_n * (th + 22)), "white"); d = ImageDraw.Draw(sheet)
    for k, (label, img) in enumerate(tiles):
        x, y = (k % cols) * tw, (k // cols) * (th + 22)
        sheet.paste(Image.fromarray(img).resize((tw, th), Image.LANCZOS), (x, y + 22)); d.text((x + 6, y + 5), label[:70], fill=(20, 20, 20))
    sheet.save(a.out / "sheet.png")
    report["seconds"] = round(time.monotonic() - t0, 1)
    (a.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    bad = [v for v in report["views"] if v.get("ok") is False]
    print(json.dumps(dict(views=len(report["views"]), failed_parts=[(v["label"], v.get("reason")) for v in bad], seconds=report["seconds"])))
    return 0

if __name__ == "__main__":
    sys.exit(main())
