"""Motion-graphics engine: edit_plan.json -> HyperFrames / Remotion graphics -> captions -> FFmpeg assembly.

usage:
  python scripts/engine.py render   PLAN.json [--draft] [--only b03,b07] [--force]   # graphics clips -> WORK/clips
  python scripts/engine.py captions PLAN.json [--mov]                               # WORK/captions.ass (+ alpha mov)
  python scripts/engine.py assemble PLAN.json [--draft] [--preview 40] [--no-captions] [--force]  # finished video -> plan.output (--force: past the Director's gate)
  python scripts/engine.py all      PLAN.json [--draft]                             # render + captions + assemble
  python scripts/engine.py check    PLAN.json                                       # pacing / coverage report (run BEFORE render)
  python scripts/engine.py stills   PLAN.json                                       # one frame per beat -> WORK/stills (look at them!)
  python scripts/engine.py flash    VIDEO.mp4                                       # 1-6 frame glitches between scenes
  python scripts/engine.py manifest PLAN.json                                       # clip list for an NLE (DaVinci/Premiere import)

The agent writes PLAN.json from the transcript (knowledge/edit-plan.md has every field and scene type,
knowledge/pacing-and-face-time.md the rules). All plan times are ABSOLUTE seconds on plan.source
(the rough-cut video); this script converts them to beat-relative times for the templates.
Output is 1920x1080 (16:9). For 9:16 run scripts/reframe.py on the finished video.
"""
import hashlib, json, math, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import (ROOT as SKILL, HF_TEMPLATE as TPL, ICONS_DIR as ICONS, FONTS_DIR as FONTS, REMOTION_TEMPLATE,  # noqa: E402
                    STYLES_DIR, config, filter_script_args, need)
import sfx as sfxlib  # noqa: E402
import prefs as prefs_mod  # noqa: E402

FPS = 30

FULL = {"intro", "kinetic", "title", "agenda", "cards", "compare", "checklist", "prompt", "stat", "wave", "chart", "broll", "remotion"}
ALPHA = {"pill", "lowerline", "namecard", "split"}   # rendered as ProRes 4444 with transparency
NO_CAPTIONS = FULL | {"split", "lowerline", "pill", "pip"}       # captions are hidden while these show

THEMES = {  # caption accent colours per built-in theme (ASS colours are &HBBGGRR)
    "dark": "&H5777D9&", "cream": "&H0BA2D4&", "white": "&H5777D9&",
}

# default sound design per scene type: (sound id, offset, volume); "@items" = once per item at its time
SFX_DEFAULTS = {
    "intro": [("riser", 0.0, 0.45), ("hit", "land", 0.7), ("shimmer", "land", 0.3)],
    "kinetic": [("whoosh_soft", 0.0, 0.35), ("swipe", "@acc", 0.3)],
    "title": [("swoosh_up", 0.0, 0.4), ("pop", 0.1, 0.35)],
    "agenda": [("whoosh", 0.0, 0.35), ("click", "@items", 0.45)],
    "cards": [("whoosh_soft", 0.0, 0.3), ("pop", "@items", 0.45), ("click", "@checks", 0.4)],
    "compare": [("whoosh", 0.0, 0.35), ("click", "@items", 0.4), ("ding", "winner", 0.3)],
    "checklist": [("whoosh", 0.0, 0.35), ("click", "@items", 0.45), ("ding", "tag", 0.3)],
    "prompt": [("whoosh_soft", 0.0, 0.3), ("typing", "typing", 0.35)],
    "stat": [("whoosh", 0.0, 0.35), ("ding", "statland", 0.3)],
    "wave": [("whoosh_soft", 0.0, 0.3), ("pop", "@items", 0.4)],
    "split": [("whoosh_soft", 0.0, 0.35), ("click", "@items", 0.4)],
    "pill": [("swipe", 0.0, 0.3)],
    "lowerline": [("swipe", 0.0, 0.3), ("pop", "@items", 0.35)],
    "namecard": [("whoosh_soft", 0.0, 0.3)],
    "broll": [("whoosh_soft", 0.0, 0.25)],
    "pip": [("whoosh_soft", 0.0, 0.25)],
    "remotion": [("whoosh", 0.0, 0.3)],
    "chart": [("whoosh", 0.0, 0.3)],
    "behind": [("whoosh_soft", 0.0, 0.3), ("boom", 0.17, 0.6), ("hit", 0.17, 0.3)],    # lands on frame 6 (behind.py LAND)
}


def is_alpha(b):
    return b["type"] in ALPHA or (b["type"] in ("remotion", "chart") and bool(b.get("alpha")))


def is_full(b):
    return b["type"] in FULL and not is_alpha(b)


TEXT_SCENES = {"intro", "kinetic", "title", "prompt", "pill", "lowerline"}   # scenes that already show the words


def hides_captions(b, plan=None):
    if plan and plan.get("faceless"):     # voice only: captions stay on over cards, stats, charts, b-roll
        return b["type"] in TEXT_SCENES or bool(b.get("no_captions"))
    return is_full(b) or b["type"] in NO_CAPTIONS - FULL or bool(b.get("no_captions"))


_STYLE_CACHE = {}


def style_of(plan):
    """effective style = baseline profile < the user's style < user/preferences.json overrides; plan values win over all.
    The style is plan["style"] (a name in user/styles/ or styles/, a path, or a dict), else the user's default style."""
    key = json.dumps(plan.get("style"), sort_keys=True)
    if key in _STYLE_CACHE:
        return _STYLE_CACHE[key]
    up = prefs_mod.load_prefs()
    st = plan.get("style") or up.get("default_style")
    prof = {}
    if isinstance(st, dict):
        prof = st
    elif st:
        p = prefs_mod.find_style(st)
        if p:
            prof = json.load(open(p, encoding="utf-8"))
        else:
            print(f"   ! style '{st}' not found in user/styles/ or styles/", file=sys.stderr)
    base_name = prof.get("baseline") or (None if prof else "clean-white")   # a learned style names the built-in look it builds on
    bp = os.path.join(STYLES_DIR, f"{base_name}.json")
    base = json.load(open(bp, encoding="utf-8")) if base_name and os.path.exists(bp) and base_name != prof.get("name") else {}
    eff = prefs_mod.deep_merge(prefs_mod.deep_merge(base, prof), up.get("overrides", {}))
    eff["_avoid_sounds"] = list(up.get("avoid_sounds", []))
    _STYLE_CACHE[key] = eff
    return eff


# ----------------------------------------------------------------- helpers
def load(p):
    return json.load(open(p, encoding="utf-8"))


def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower())


def plan_paths(plan):
    work = plan.get("work") or os.path.join(os.path.dirname(os.path.abspath(plan["_path"])))
    os.makedirs(work, exist_ok=True)
    return work


def words_of(plan):
    tr = load(plan["transcript"])
    ws = [w for s in tr["segments"] for w in s["words"]]
    fixes = plan.get("fix", {})
    for w in ws:
        for a, b in fixes.items():
            if norm(w["w"]) == norm(a):
                w["w"] = re.sub(re.escape(a), b, w["w"], flags=re.I)
    return ws


def find_time(ws, phrase, t0, t1):
    """start time of `phrase` (first 1-2 tokens) spoken inside [t0, t1]; None if not found."""
    toks = [norm(x) for x in str(phrase).replace("*", "").split() if norm(x)]
    if not toks:
        return None
    for i, w in enumerate(ws):
        if w["s"] < t0 - 0.3 or w["s"] > t1:
            continue
        if norm(w["w"]) == toks[0] or (len(toks[0]) > 4 and norm(w["w"]).startswith(toks[0][:5])):
            if len(toks) == 1 or (i + 1 < len(ws) and norm(ws[i + 1]["w"]) == toks[1]):
                return w["s"]
    for i, w in enumerate(ws):   # second pass: first token only
        if t0 - 0.3 <= w["s"] <= t1 and norm(w["w"]) == toks[0]:
            return w["s"]
    return None


def icon_svg(name):
    p = os.path.join(ICONS, name + ".svg")
    if not os.path.exists(p):
        print(f"   ! icon '{name}' not found in assets/icons (lucide names, e.g. message-square, folder, code)", file=sys.stderr)
        return ""
    s = open(p, encoding="utf-8").read()
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    head = re.match(r"\s*<svg[^>]*>", s, flags=re.S).group(0)        # strip size/class only on the root tag
    s = s.replace(head, re.sub(r'\s(class|width|height)="[^"]*"', "", head), 1)
    return re.sub(r"\s+", " ", s).strip()


def lead(x):
    """graphics land just before the word (0.05-0.15 s early reads as "in sync")."""
    return max(0.0, x - 0.08)


# ----------------------------------------------------------------- spec building
def build_spec(plan, b, ws):
    t, dur = float(b["t"]), float(b["dur"])
    T = b["type"]
    spec = {k: v for k, v in b.items() if k not in ("id", "t", "sfx", "note")}
    st = style_of(plan)
    spec["theme"] = b.get("theme", plan.get("theme", st.get("theme", "white")))
    vars_ = dict(st.get("vars", {})); vars_.update(plan.get("vars", {})); vars_.update(b.get("vars", {}))
    if vars_:
        spec["vars"] = vars_
    fonts = list(st.get("fonts", [])) + list(plan.get("fonts", []))
    if fonts:   # files are copied to hf/assets/fonts/extra by cmd_render
        spec["fonts"] = [dict(f, src="assets/fonts/extra/" + os.path.basename(f["src"])) for f in fonts]
    spec["dur"] = dur
    spec["alpha"] = is_alpha(b)
    logo = b.get("logo", plan.get("logo", "spark"))
    if isinstance(logo, dict) and logo.get("svg"):
        spec["logo_svg"] = re.sub(r"<\?xml.*?\?>|<!--.*?-->", "", open(logo["svg"], encoding="utf-8").read(), flags=re.S)
        spec["logo"] = "custom"
    elif isinstance(logo, dict) and logo.get("img"):
        spec["logo_img"] = "assets/logo" + os.path.splitext(logo["img"])[1]
        spec["logo"] = "custom"
    elif T in ("kinetic", "title", "prompt") and "logo" not in b:
        spec["logo"] = plan.get("logo_on", {}).get(T, "none") if isinstance(plan.get("logo_on"), dict) else "none"
    rel = lambda a: max(0.03, round(lead(a) - t, 3))
    t_end = t + dur

    def auto(item, key="text", prev=None):
        if item.get("state_at") is not None:
            item["state_at"] = round(float(item["state_at"]) - t, 3)
        if item.get("at") is not None:
            item["at"] = round(float(item["at"]) - t, 3)
            return item["at"]
        ph = item.get("say") or item.get(key) or ""
        a = find_time(ws, ph, prev if prev is not None else t, t_end)
        if a is not None:
            item["at"] = rel(a)
        return item.get("at")

    if T == "kinetic" or (T == "split" and b.get("panel") == "kinetic"):
        if b.get("text"):
            toks = b["text"].split()
            out, j, prev = [], 0, t - 0.3
            cands = [w for w in ws if t - 0.4 <= w["s"] <= t_end]
            for k, tok in enumerate(toks):
                acc = tok.startswith("*") and tok.endswith("*")
                br = tok == "/"
                if br:
                    if out: out[-1]["br"] = True
                    continue
                clean = tok.strip("*")
                hit = None
                for q in range(j, min(j + 6, len(cands))):
                    if norm(cands[q]["w"]) == norm(clean):
                        hit = q; break
                if hit is not None:
                    at_ = rel(cands[hit]["s"]); j = hit + 1
                else:
                    at_ = None
                out.append({"w": clean, "acc": acc, "at": at_})
            # fill unmatched times by interpolation
            known = [i for i, o in enumerate(out) if o["at"] is not None]
            for i, o in enumerate(out):
                if o["at"] is None:
                    before = [k for k in known if k < i]; after = [k for k in known if k > i]
                    if before and after:
                        a, c = before[-1], after[0]; o["at"] = out[a]["at"] + (out[c]["at"] - out[a]["at"]) * (i - a) / (c - a)
                    elif before:
                        o["at"] = out[before[-1]]["at"] + 0.18 * (i - before[-1])
                    elif after:
                        o["at"] = max(0.05, out[after[0]]["at"] - 0.18 * (after[0] - i))
                    else:
                        o["at"] = 0.1 + 0.18 * i
            spec["words"] = out
        else:
            accs = {norm(x) for x in plan.get("captions", {}).get("acc_words", [])}
            spec["words"] = [{"w": w["w"], "at": rel(w["s"]), "acc": norm(w["w"]) in accs} for w in ws if t - 0.05 <= w["s"] < t_end - 0.2]
        spec.pop("text", None)
    for key in ("items", "nodes"):
        if key in spec:
            items = [dict(x) for x in spec[key]]
            prev = t
            for it in items:
                a = auto(it, "label" if "label" in it else "text", prev)
                if a is not None:
                    prev = t + a + 0.2
            spec[key] = items
    if T == "compare":
        prev = t
        for side in ("left", "right"):
            if side in spec:
                C = dict(spec[side]); its = [dict(x) for x in C.get("items", [])]
                if C.get("at") is not None: C["at"] = round(float(C["at"]) - t, 3)
                for it in its:
                    a = auto(it, "text", prev)
                    if a is not None: prev = t + a + 0.2
                C["items"] = its; spec[side] = C
        if b.get("winner_at") is not None: spec["winner_at"] = round(float(b["winner_at"]) - t, 3)
    if T == "checklist" and spec.get("tag"):
        tg = dict(spec["tag"]); auto(tg, "text"); spec["tag"] = tg
    for k in ("t0", "t1", "at", "active_at", "label_at", "land", "state_at", "chip_at", "underline_at"):
        if b.get(k) is not None:
            spec[k] = round(float(b[k]) - t, 3)
    if T == "prompt" and b.get("t0") is None:
        spec["t0"] = 0.6
    # inline every icon the spec names
    names = set()
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("icon", "lock") and isinstance(v, str): names.add(v)
                walk(v)
        elif isinstance(o, list):
            for v in o:
                if isinstance(v, str) and T == "title": names.add(v)
                walk(v)
    walk(spec)
    if T == "agenda": names.add(spec.get("lock", "lock"))
    if T == "namecard": names.add(spec.get("icon", "user"))
    spec["icons"] = {n: icon_svg(n) for n in names if n}
    return spec


# ----------------------------------------------------------------- render
def hf_command(dst, dur, alpha, draft):
    cfg = config().get("hyperframes", {})
    pkg = cfg.get("package", "hyperframes@latest")
    cmd = [need("npx"), "-y", pkg, "render", ".", "--fps", str(FPS), "--quality", "draft" if draft else "standard",
           "--quiet", "--end", str(dur), "-o", dst]
    if cfg.get("workers"):
        cmd += ["--workers", str(cfg["workers"])]
    if alpha:
        cmd += ["--format", "mov"]
    return cmd


def render_broll(plan, b, dst):
    """b-roll / screen recording as a full-screen clip: cover-crop to 1920x1080, optional speed and slow push-in."""
    src = b["file"]; d = float(b["dur"]); start = float(b.get("start", 0)); sp = float(b.get("speed", 1.0))
    z0, z1 = (b.get("zoom") or [1.0, 1.0 if b.get("still") else 1.06])
    fx = b.get("focus", {"x": 0.5, "y": 0.5})
    is_img = src.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
    pre = ["-loop", "1", "-t", f"{d + 0.5:.3f}"] if is_img else ["-ss", f"{start:.3f}"]
    vf = (f"setpts=PTS/{sp}," if sp != 1 and not is_img else "") +          f"scale=1920:1080:force_original_aspect_ratio={'decrease' if b.get('fit') == 'contain' else 'increase'}," +          ("pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=black," if b.get("fit") == "contain" else "crop=1920:1080,") +          f"fps={FPS},scale=3840:2160:flags=bicubic,zoompan=z='{z0}+({z1}-{z0})*min(1,on/{max(1, int(d * FPS))})':" +          f"x='(iw-iw/zoom)*{fx['x']}':y='(ih-ih/zoom)*{fx['y']}':d=1:s=1920x1080:fps={FPS},format=yuv420p"
    subprocess.run([need("ffmpeg"), "-v", "error", "-y"] + pre + ["-i", src, "-t", f"{d + 0.5:.3f}", "-an", "-vf", vf,
                    "-c:v", "libx264", "-crf", "14", "-preset", "veryfast", "-r", str(FPS), dst], check=True)


def remotion_dir(work):
    rd = os.path.join(work, "remotion")
    if not os.path.exists(os.path.join(rd, "package.json")):
        shutil.copytree(REMOTION_TEMPLATE, rd, dirs_exist_ok=True, ignore=shutil.ignore_patterns("node_modules", "out"))
    if not os.path.exists(os.path.join(rd, "node_modules")):
        print("installing Remotion for this project (first time only) ...", flush=True)
        subprocess.run([need("npm"), "install", "--no-audit", "--no-fund"], cwd=rd, check=True)
    return rd


def render_remotion(plan, b, spec, dst, draft):
    """a Remotion composition (templates/remotion/src) with the beat's props; alpha=true -> ProRes 4444 with transparency."""
    rd = remotion_dir(plan_paths(plan))
    props = dict(b.get("props") or {k: v for k, v in b.items() if k not in ("id", "t", "dur", "type", "sfx", "note", "composition", "alpha")})
    props.setdefault("theme", spec["theme"])
    if spec.get("vars"): props.setdefault("vars", spec["vars"])
    props["durationInSeconds"] = float(b["dur"]); props["fps"] = FPS
    pp = os.path.join(rd, "props_" + b["id"] + ".json"); json.dump(props, open(pp, "w", encoding="utf-8"))
    cmd = [need("npx"), "remotion", "render", "src/index.ts", b.get("composition", "AnimatedChart" if b["type"] == "chart" else "KineticTitle"), dst, f"--props={pp}"]
    cmd += ["--codec=prores", "--prores-profile=4444", "--pixel-format=yuva444p10le", "--image-format=png"] if b.get("alpha") else ["--codec=h264", "--crf=" + ("28" if draft else "16")]
    return subprocess.run(cmd, cwd=rd).returncode


def cmd_render(plan, draft=False, only=None, force=False):
    work = plan_paths(plan); ws = words_of(plan)
    hf = os.path.join(work, "hf"); clips = os.path.join(work, "clips"); os.makedirs(clips, exist_ok=True)
    if not os.path.exists(os.path.join(hf, "index.html")) or force:
        shutil.copytree(TPL, hf, dirs_exist_ok=True)
    logo = plan.get("logo")
    if isinstance(logo, dict) and logo.get("img"):
        shutil.copy(logo["img"], os.path.join(hf, "assets", "logo" + os.path.splitext(logo["img"])[1]))
    st = style_of(plan)
    for f in list(st.get("fonts", [])) + list(plan.get("fonts", [])):
        src = f["src"] if os.path.isabs(f["src"]) else os.path.join(SKILL, f["src"])
        os.makedirs(os.path.join(hf, "assets", "fonts", "extra"), exist_ok=True)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(hf, "assets", "fonts", "extra", os.path.basename(src)))
        else:
            print("   ! font file not found:", src, file=sys.stderr)
    shutil.copy(os.path.join(TPL, "index.html"), os.path.join(hf, "index.html"))   # always the current template
    tpl_text = open(os.path.join(hf, "index.html"), encoding="utf-8").read()
    results = []
    for b in plan["beats"]:
        if b["type"] in ("punch", "pip", "behind"):
            continue
        if only and b["id"] not in only:
            continue
        spec = build_spec(plan, b, ws)
        alpha = is_alpha(b)
        ext = "mov" if alpha else "mp4"
        dst = os.path.join(clips, f"{b['id']}.{ext}")
        h = hashlib.sha1((json.dumps(spec, sort_keys=True) + tpl_text + str(draft)).encode()).hexdigest()[:12]
        stamp = dst + ".hash"
        json.dump(spec, open(os.path.join(clips, b["id"] + ".spec.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        if not force and os.path.exists(dst) and os.path.exists(stamp) and open(stamp).read() == h:
            print("   =", b["id"], "unchanged"); results.append(dst); continue
        print(">>", b["id"], b["type"], f"{spec['dur']}s", ext, flush=True)
        if b["type"] == "broll":
            render_broll(plan, b, dst); rc = 0
        elif b["type"] in ("remotion", "chart"):
            rc = render_remotion(plan, b, spec, dst, draft)
        else:
            open(os.path.join(hf, "assets", "spec.js"), "w", encoding="utf-8").write("window.__SPEC = " + json.dumps(spec, ensure_ascii=False) + ";\n")
            rc = subprocess.run(hf_command(dst, spec["dur"], alpha, draft), cwd=hf).returncode
        if rc or not os.path.exists(dst):
            print("!! render failed:", b["id"], file=sys.stderr); continue
        open(stamp, "w").write(h); results.append(dst)
    return results


# ----------------------------------------------------------------- captions (ASS, burned by FFmpeg or rendered to an alpha mov)
def ass_time(x):
    x = max(0, x); h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def caption_groups(plan, ws):
    cfg = caption_cfg(plan)
    if not cfg.get("on", True):
        return []
    blocked = [(float(b["t"]), float(b["t"]) + float(b["dur"])) for b in plan["beats"] if hides_captions(b, plan)]
    blocked += [tuple(x) for x in cfg.get("skip", [])]
    ok = lambda w: not any(a - 0.05 <= w["s"] < c for a, c in blocked)
    maxw, maxc = cfg.get("max_words", 4), cfg.get("max_chars", 26)
    groups, cur = [], []
    for i, w in enumerate(ws):
        if not ok(w):
            if cur: groups.append(cur); cur = []
            continue
        gap = w["s"] - cur[-1]["e"] if cur else 0
        if cur and (len(cur) >= maxw or gap > 0.3 or len(" ".join(x["w"] for x in cur + [w])) > maxc):
            groups.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.?!,]$", w["w"]):
            groups.append(cur); cur = []
    if cur: groups.append(cur)
    merged = []   # a lone trailing word joins the group before it
    for g in groups:
        if merged and len(g) == 1 and len(merged[-1]) <= maxw and g[0]["s"] - merged[-1][-1]["e"] < 0.3                 and len(" ".join(x["w"] for x in merged[-1] + g)) <= maxc + 4:
            merged[-1] = merged[-1] + g
        else:
            merged.append(g)
    return merged


def ass_color(c, default="&H00FFFFFF"):
    """'#RRGGBB' -> ASS '&H00BBGGRR' (ASS colours are blue-green-red)."""
    if not c:
        return default
    if c.startswith("&H"):
        return c
    c = c.lstrip("#")
    return f"&H00{c[4:6]}{c[2:4]}{c[0:2]}".upper()


def caption_cfg(plan):
    st = style_of(plan).get("captions", {})
    cfg = dict(st); cfg.update(plan.get("captions", {}))
    return cfg


def cmd_captions(plan, mov=False):
    """ASS subtitles from the transcript, shown only while the speaker is visible.
    mode: reveal (words appear one by one as spoken, default) | highlight (whole group shown, the spoken word lights up)
          | static (plain lines). Style from the style profile's "captions", overridden by plan "captions"."""
    work = plan_paths(plan); ws = words_of(plan)
    cfg = caption_cfg(plan)
    theme = plan.get("theme", style_of(plan).get("theme", "white"))
    acc = ass_color(cfg.get("accent"), THEMES.get(theme, "&H005777D9")).replace("&H00", "&H") + "&"
    ink = ass_color(cfg.get("color"), "&H00FFFFFF")
    accs = {norm(x) for x in cfg.get("acc_words", [])}
    size = cfg.get("size", 72); margin = cfg.get("margin_v", 105); font = cfg.get("font", "Inter SemiBold")
    outline = cfg.get("outline", 4.5); mode = cfg.get("mode", "reveal"); upper = cfg.get("uppercase", False)
    shadow = cfg.get("shadow", 3 if mode == "pop" else 0)
    if mode == "pop" and "font" not in cfg:
        font = "Montserrat Thin ExtraBold"          # the family name inside assets/fonts/montserrat-latin-800-normal.ttf
    cw, ch = (int(x) for x in str(cfg.get("canvas", plan.get("canvas", "1920x1080"))).lower().split("x"))   # the video's own size
    side = 200 if cw > ch else 70
    box = cfg.get("box")      # e.g. "#000000" -> opaque box behind the words
    bstyle, back = (3, ass_color(box).replace("&H00", "&H40")) if box else (1, "&H00000000")
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {cw}
PlayResY: {ch}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{font},{size},{ink},{ink},&H90000000,{back},{-1 if cfg.get("bold") else 0},0,0,0,100,100,-0.5,0,{bstyle},{outline},{shadow},2,{side},{side},{margin},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    groups = caption_groups(plan, ws)
    clean = lambda w: (w["w"].upper() if upper else w["w"]).replace("{", "").replace("}", "")
    for gi, g in enumerate(groups):
        st = g[0]["s"] - 0.06
        nxt = groups[gi + 1][0]["s"] - 0.06 if gi + 1 < len(groups) else g[-1]["e"] + 0.5
        en = min(nxt, g[-1]["e"] + 0.45)
        cut = [float(x["t"]) for x in plan["beats"] if hides_captions(x, plan) and float(x["t"]) > st]
        if cut: en = min(en, min(cut) - 0.02)          # never run into a graphic that hides captions
        if en <= st:
            continue
        if mode == "highlight":
            for k, w in enumerate(g):
                a = st if k == 0 else w["s"] - 0.03
                b_ = en if k == len(g) - 1 else g[k + 1]["s"] - 0.03
                if b_ <= a: continue
                txt = " ".join((f"{{\\1c{acc}}}{clean(x)}{{\\1c{ink}&}}" if j == k or norm(x["w"]) in accs else clean(x)) for j, x in enumerate(g))
                lines.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b_)},Cap,,0,0,0,,{txt}")
            continue
        parts = []
        for w in g:
            a = int(max(0, (w["s"] - st)) * 1000); b_ = a + 200
            col = f"\\1c{acc}" if norm(w["w"]) in accs else ""
            if mode == "static":
                parts.append(f"{{{col}}}{clean(w)}" if col else clean(w))
            elif mode == "pop":          # shorts style: each word pops in on its syllable (70 -> 112 -> 100 %), key words bigger
                big = 115 if col else 100
                parts.append(f"{{\\1a&HFF&\\3a&HFF&\\4a&HFF&\\fscx70\\fscy70{col}\\t({a},{a + 40},\\1a&H00&\\3a&H00&\\4a&H60&)"
                             f"\\t({a},{a + 90},\\fscx{big + 12}\\fscy{big + 12})\\t({a + 90},{a + 170},\\fscx{big}\\fscy{big})}}{clean(w)}")
            else:
                parts.append(f"{{\\1a&HFF&\\3a&HFF&\\blur10{col}\\t({a},{b_},\\1a&H00&\\3a&H50&\\blur5)}}{clean(w)}")
        lines.append(f"Dialogue: 0,{ass_time(st)},{ass_time(en)},Cap,,0,0,0,,{{\\fad(0,120)}}" + " ".join(parts))
    path = os.path.join(work, "captions.ass")
    open(path, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")
    fd = os.path.join(work, "fonts"); os.makedirs(fd, exist_ok=True)
    for d, _, fs in os.walk(FONTS):
        for f in fs:
            if f.lower().endswith((".ttf", ".otf")): shutil.copy(os.path.join(d, f), fd)
    print(f"captions: {len(groups)} groups ({mode}, font {font}) -> {path}")
    if mov:
        dur = probe_dur(plan["source"])
        out = os.path.join(work, "captions.mov")
        subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black@0.0:s={cw}x{ch}:r={FPS}:d={dur},format=rgba",
                        "-vf", "subtitles=captions.ass:fontsdir=fonts:alpha=1", "-c:v", "prores_ks", "-profile:v", "4444",
                        "-pix_fmt", "yuva444p10le", out], cwd=work, check=True)
        print("captions alpha ->", out)
    return path


# ----------------------------------------------------------------- assemble (FFmpeg path)
def probe_dur(p):
    r = subprocess.run([need("ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True)
    return float(r.stdout.strip())


def frame_at(t):
    """first output frame at or after time t (the frame on which something starting at t appears)."""
    return int(math.ceil(t * FPS - 1e-3))


def clip_skip(t):
    """frames of a clip that are already over when it first shows: a beat that starts between two frames began
    on the frame before, so its animation is one frame in (keeps every graphic in step with the voice and SFX)."""
    return frame_at(t) - int(t * FPS + 1e-6)


def blend_frames(plan):
    return int(plan.get("transition", 12))     # length of the dissolve between scenes (0.4 s at 30 fps); 0 = hard cuts


MORPH = 14                                     # frames for "face card grows to full screen"


def jumpcut_punches(plan):
    """hide the jump cuts of the rough cut: every other piece between two joins is framed a little tighter
    (alternating 1.0 / 1.08), so a join reads as a deliberate cut to a closer shot instead of a jump.
    plan "jumpcuts": the rough cut's cuts.json, or a list of join times (seconds on the edit's timeline).
    "jumpcut_zoom" sets the tighter framing (default 1.08). Joins inside a planned punch are left alone."""
    j = plan.get("jumpcuts")
    if not j:
        return []
    if isinstance(j, str):
        if not os.path.exists(j):
            print(f"! jumpcuts file not found: {j}"); return []
        keep, t, joins = load(j).get("keep", []), 0.0, []
        for a, b in keep[:-1]:
            t += float(b) - float(a); joins.append(round(t, 3))
    else:
        joins = sorted(float(x) for x in j)
    if not joins:
        return []
    z = float(plan.get("jumpcut_zoom", 1.08))
    ends = [0.0] + joins + [1e9]
    real = [(float(b["t"]), float(b["t"]) + float(b["dur"])) for b in plan["beats"] if b["type"] == "punch"]
    out, tight = [], False
    for a, e in zip(ends[:-1], ends[1:]):
        if a > 0 and e - a >= 0.8:                         # a very short piece keeps the framing it follows
            tight = not tight
        if not tight or any(ra <= a < re_ for ra, re_ in real):
            continue
        e = min([e, 1e5] + [ra for ra, _ in real if a < ra < e])      # stop where a planned punch takes over
        if e - a >= 0.3:
            out.append({"type": "punch", "t": a, "dur": e - a, "zoom": z, "mode": "cut", "_auto": True})
    return out


def camera_cfg(plan):
    """the living camera on the speaker footage (knowledge/editing-cuts.md "The camera never stands still"):
    "gimbal" (default) = slow push in / out + a gentle hand-held float (x, y, a hint of roll), "push" = only the slow
    push, "off" = locked off. "camera_strength" 0.5-1.5 scales it. Faceless videos default to "off"."""
    mode = plan.get("camera", "off" if plan.get("faceless") else "gimbal")
    return mode, max(0.0, min(1.5, float(plan.get("camera_strength", 1.0))))


def camera_terms(plan):
    """(zoom to add, x offset, y offset in output px, roll in radians) as zoompan / rotate expressions of time."""
    mode, k = camera_cfg(plan)
    if mode == "off" or k == 0:
        return None
    z = f"{0.03 * k:.4f}+{0.035 * k:.4f}*(0.5-0.5*cos(2*PI*it/17))"        # overscan + a 17 s breathe in and out
    if mode == "push":
        return z, "0", "0", None
    dx = f"{10 * k:.2f}*(0.6*sin(2*PI*it/7.3+1.1)+0.4*sin(2*PI*it/3.1+0.4))"   # two slow sines = a smooth, unrepeating float
    dy = f"{7 * k:.2f}*(0.6*sin(2*PI*it/6.1+2.0)+0.4*sin(2*PI*it/2.7+0.9))"
    roll = f"{0.0025 * k:.5f}*sin(2*PI*t/9.7+0.7)"
    return z, dx, dy, roll


def zoom_expr(plan):
    """sum of punch-ins as one zoompan z(it) expression; `mode` cut = jump-cut zoom, push = slow ease.
    A punch holds its final zoom while the next scene blends in (no snap back under the dissolve), and two
    punches that touch are joined with a short ease instead of a jump."""
    P = sorted([b for b in plan["beats"] if b["type"] == "punch"] + jumpcut_punches(plan), key=lambda b: float(b["t"]))
    edge = lambda t: (frame_at(t) - 0.5) / FPS           # between frames, so no frame can land on the wrong side
    hold = (max(blend_frames(plan), MORPH) + 4) / FPS
    terms, prev = [], None
    for i, b in enumerate(P):
        a, d, z = float(b["t"]), float(b["dur"]), float(b.get("zoom", 1.12))
        e = a + d
        stop = e if b.get("_auto") else e + hold          # a jump-cut framing ends exactly on the next join
        if i + 1 < len(P): stop = min(stop, float(P[i + 1]["t"]))
        A, B = edge(a), edge(stop)
        cut = b.get("mode", "push") == "cut"
        if cut:
            terms.append(f"{z - 1:.4f}*between(it,{A:.4f},{B:.4f})")
        else:  # smoothstep ease from 1 -> z over the beat, then hold
            u = f"clip((it-{a:.3f})/{d:.3f},0,1)"
            terms.append(f"{z - 1:.4f}*between(it,{A:.4f},{B:.4f})*({u}*{u}*(3-2*{u}))")
        if prev and a - prev[0] < 0.05 and not b.get("_auto"):
            jump, T = prev[1] - (z - 1 if cut else 0.0), (MORPH / FPS if cut else 0.6)
            v = f"clip((it-{A:.4f})/{T:.3f},0,1)"
            terms.append(f"({jump:.4f})*between(it,{A:.4f},{A + T:.4f})*(1-{v}*{v}*(3-2*{v}))")
        prev = (e, z - 1)
    return "1+" + "+".join(terms) if terms else None


BT709 = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv"]


def speaker_file(plan):
    """the speaker footage, colour graded when the plan has "grade" (graphics never pass through this).
    grade = {"curves": "...", "balance": "colorbalance options", "lift": {"cx","cy","rx","ry","curves"}}
    lift = a soft ellipse over the head that gets an extra curve (keep it neutral above ~0.75 or the wall glows)."""
    g = plan.get("grade")
    if not g:
        return plan["source"]
    work = plan_paths(plan); out = os.path.join(work, "speaker_graded.mp4")
    key = hashlib.sha1((json.dumps(g, sort_keys=True) + plan["source"] + str(os.path.getmtime(plan["source"])) + str(FPS)).encode()).hexdigest()[:12]
    if os.path.exists(out) and os.path.exists(out + ".hash") and open(out + ".hash").read() == key:
        return out
    chain = f"[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps={FPS},format=gbrp"
    if g.get("curves"): chain += f",curves=master='{g['curves']}'"
    if g.get("balance"): chain += f",colorbalance={g['balance']}"
    cmd = [need("ffmpeg"), "-v", "error", "-y", "-i", plan["source"]]
    if g.get("lift"):
        import numpy as np
        from PIL import Image, ImageFilter
        L = g["lift"]; y, x = np.mgrid[0:1080, 0:1920]
        r = np.sqrt(((x - L["cx"]) / L["rx"]) ** 2 + ((y - L["cy"]) / L["ry"]) ** 2)
        m = np.clip(1 - (r - 0.55) / 0.9, 0, 1); m = m * m * (3 - 2 * m)
        mask = os.path.join(work, "face_mask.png")
        Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(30)).save(mask)
        cmd += ["-loop", "1", "-framerate", str(FPS), "-i", mask]
        chain += f",split[a][b];[b]curves=master='{L['curves']}'[l];[1:v]format=gray,format=gbrp[m];[a][l][m]maskedmerge=planes=7"
    chain += ",scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]"
    n = int(round(probe_dur(plan["source"]) * FPS))
    print("grading the speaker footage ...", flush=True)
    subprocess.run(cmd + ["-filter_complex", chain, "-map", "[v]", "-an", "-frames:v", str(n), "-c:v", "libx264", "-crf", "12",
                          "-preset", "fast", "-g", str(FPS), "-r", str(FPS)] + BT709 + [out], check=True)
    open(out + ".hash", "w").write(key)
    return out


def scene_list(plan, beats):
    """full-screen and split beats as exact frame ranges [f0, f1). Tiny gaps between two scenes (rounding, < 0.5 s)
    are closed, so the raw footage can never flash between them. next_scene = another scene follows directly."""
    sc = sorted([b for b in beats if is_full(b) or b["type"] in ("split", "pip")], key=lambda b: float(b["t"]))
    out = []
    for i, b in enumerate(sc):
        f0, fe = frame_at(float(b["t"])), frame_at(float(b["t"]) + float(b["dur"]))
        fn = frame_at(float(sc[i + 1]["t"])) if i + 1 < len(sc) else None
        follows = fn is not None and fn - fe <= FPS // 2
        out.append({"b": b, "f0": f0, "f1": fn if follows else fe, "next_scene": follows})
    return out


def card_crop(b, face):
    H = b.get("hole", {"x": 110, "y": 160, "w": 840, "h": 760}); zf = float(b.get("face_zoom", 1.25))
    ch = f"ih/{zf}"; cw = f"ih/{zf}*{H['w']}/{H['h']}"
    return H, f"crop='{cw}':'{ch}':'(iw-{cw})*{face['x']}':'(ih-{ch})*{face['y']}',scale={H['w']}:{H['h']}"


def read_yuv(path, f0, n):
    import numpy as np
    raw = subprocess.run([need("ffmpeg"), "-v", "error", "-ss", f"{max(0, f0 - 0.25) / FPS:.5f}", "-i", path, "-frames:v", str(n),
                          "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"], capture_output=True, check=True).stdout
    size = 1920 * 1080 * 3 // 2
    return [np.frombuffer(raw[i * size:(i + 1) * size], np.uint8) for i in range(len(raw) // size)]


def make_morph(base, comp, comp_f0, f1, H, face, zf, out):
    """split -> full face: the face card grows smoothly to full screen over MORPH frames (works on the YUV planes,
    so colours are untouched; the mouth keeps moving because every frame is live footage)."""
    import numpy as np
    from PIL import Image
    live, back = read_yuv(base, f1, MORPH), read_yuv(comp, f1 - comp_f0, MORPH)
    n = min(len(live), len(back))
    ch = 1080 / zf; cw = ch * H["w"] / H["h"]; x0, y0 = (1920 - cw) * face["x"], (1080 - ch) * face["y"]
    sx0, sy0 = H["w"] / cw, H["h"] / ch
    yy, xx = np.mgrid[0:1080, 0:1920]
    enc = subprocess.Popen([need("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", "1920x1080", "-r", str(FPS),
                            "-i", "-", "-c:v", "libx264", "-crf", "8", "-preset", "fast"] + BT709 + [out], stdin=subprocess.PIPE)
    for k in range(n):
        u = (k + 1) / (n + 1); p = u * u * u * (u * (6 * u - 15) + 10)
        mix = lambda a, b: a + (b - a) * p
        dx, dy, dw, dh = mix(H["x"], 0), mix(H["y"], 0), mix(H["w"], 1920), mix(H["h"], 1080)
        sx, sy, u0, v0, r = mix(sx0, 1), mix(sy0, 1), mix(x0, 0), mix(y0, 0), mix(30, 0)
        qx = np.abs(xx + 0.5 - (dx + dw / 2)) - (dw / 2 - r); qy = np.abs(yy + 0.5 - (dy + dh / 2)) - (dh / 2 - r)
        sd = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
        m = np.clip(0.5 - sd, 0, 1).astype(np.float32)
        planes, off = [], 0
        for w, h, div in ((1920, 1080, 1), (960, 540, 2), (960, 540, 2)):
            src = Image.fromarray(live[k][off:off + w * h].reshape(h, w)); bg = back[k][off:off + w * h].reshape(h, w).astype(np.float32)
            fg = np.asarray(src.transform((w, h), Image.Transform.AFFINE, (1 / sx, 0, (u0 - dx / sx) / div, 0, 1 / sy, (v0 - dy / sy) / div),
                                          Image.Resampling.BICUBIC)).astype(np.float32)
            mk = m if div == 1 else m.reshape(540, 2, 960, 2).mean((1, 3))
            planes.append(np.clip(bg * (1 - mk) + fg * mk + 0.5, 0, 255).astype(np.uint8).tobytes()); off += w * h
        enc.stdin.write(b"".join(planes))
    enc.stdin.close()
    if enc.wait(): sys.exit("!! morph encode failed")
    return n


def sfx_events(plan):
    work = plan_paths(plan)
    ev = []
    gv = float(plan.get("sfx_volume", 1.0))
    _st = style_of(plan); avoid = set(_st.get("_avoid_sounds", [])); smap = dict(_st.get("sound", {}).get("sfx_map", {})); smap.update(_st.get("sfx_map", {})); smap.update(plan.get("sfx_map", {}))   # e.g. {"whoosh": "whoosh_big"}
    if plan.get("sfx") is False:
        return []
    for b in plan["beats"]:
        if b["type"] == "punch": continue
        t = float(b["t"])
        specp = os.path.join(work, "clips", b["id"] + ".spec.json")
        spec = load(specp) if os.path.exists(specp) else {}
        rules = b.get("sfx", SFX_DEFAULTS.get(b["type"], []))
        for r in rules:
            extra = {}
            if isinstance(r, dict):          # {"id", "at", "vol", "trim": [start, dur], "dur", "loop"}
                name, off, vol = r["id"], r.get("at", 0.0), r.get("vol", 0.4)
                extra = {k: r[k] for k in ("trim", "dur", "loop") if k in r}
            else:
                name, off, vol = r[0], r[1], (r[2] if len(r) > 2 else 0.4)
            name = smap.get(name, name)
            if name in avoid:                # the user said never use this sound
                continue
            times = []
            if isinstance(off, (int, float)):
                times = [t + off]
            elif off == "land":
                times = [t + float(spec.get("land", 1.1))]
            elif off == "@items":
                its = spec.get("items") or spec.get("nodes") or []
                for side in ("left", "right"):
                    its = its + (spec.get(side, {}).get("items", []) if isinstance(spec.get(side), dict) else [])
                times = [t + float(i["at"]) for i in its if i.get("at") is not None]
            elif off == "@checks":
                times = [t + float(i["at"]) + 0.35 for i in spec.get("items", []) if i.get("state") == "check" and i.get("at") is not None]
            elif off == "@acc":
                times = [t + float(w["at"]) for w in spec.get("words", []) if w.get("acc")][:2]
            elif off == "winner" and spec.get("winner"):
                times = [t + float(spec.get("winner_at", spec["dur"] - 1.2))]
            elif off == "tag" and spec.get("tag"):
                times = [t + float(spec["tag"].get("at", spec["dur"] - 1.6)) + 0.2]
            elif off == "typing":
                ev.append({"name": "typing", "t": t + float(spec.get("t0", 0.6)), "vol": vol * gv,
                           "dur": max(0.3, float(spec.get("t1", spec.get("t0", 0.6) + 1.5)) - float(spec.get("t0", 0.6)))})
                continue
            elif off == "statland":
                times = [t + float(spec.get("at", 0.1)) + float(spec.get("count_dur", 1.1))]
            for x in times:
                ev.append(dict(extra, name=name, t=x, vol=vol * gv))
    return sorted(ev, key=lambda e: e["t"])


def speaker_vf(plan, face):
    """filters after the 1920x1080 speaker frame: punch-ins, jump-cut framing and the living camera in one zoompan."""
    z, cam = zoom_expr(plan), camera_terms(plan)
    if not z and not cam:
        return "format=yuv420p"
    zz = (z or "1") + (f"+{cam[0]}" if cam else "")
    zz = f"min({zz},{float(plan.get('max_zoom', 1.25)):.3f})"        # framing floor: never closer than this (tight vertical footage: 1.06)
    dx, dy, roll = (cam[1], cam[2], cam[3]) if cam else ("0", "0", None)
    vf = "scale=3840:2160:flags=bicubic"
    if roll:
        vf += f",rotate=a='{roll}':c=black"
    vf += (f",zoompan=z='{zz}':x='clip((iw-iw/zoom)*{face['x']}+2*({dx})/zoom,0,iw-iw/zoom)'"
           f":y='clip((ih-ih/zoom)*{face['y']}+2*({dy})/zoom,0,ih-ih/zoom)':d=1:s=1920x1080:fps={FPS}")
    return vf + ",format=yuv420p"


def behind_layers(plan, spk, tmp):
    """render every "behind" beat (topic word behind the speaker) from the speaker footage: [(file, first frame)]."""
    out = []
    for b in plan["beats"]:
        if b["type"] != "behind":
            continue
        import behind as behind_mod
        face = b.get("face", plan.get("face", {"x": 0.5, "y": 0.4}))
        acc = str(style_of(plan).get("captions", {}).get("accent", ""))
        color = b.get("color") or (acc if acc.startswith("#") else "#FFFFFF")
        f0 = frame_at(float(b["t"]))
        args = [f0, float(b["dur"]), b.get("text", ""), face, color, b.get("font"), float(b.get("width", 0.56)), float(b.get("y", 0.30)), b.get("mask", "auto")]
        key = hashlib.sha1((json.dumps(args) + spk + str(os.path.getmtime(spk)) + str(FPS)).encode()).hexdigest()[:12]
        f = os.path.join(tmp, f"behind_{b['id']}_{key}.mp4")
        if not os.path.exists(f):
            behind_mod.render(spk, f, f0 / FPS, float(b["dur"]), args[2], face, color, args[5], args[6], args[7], args[8], FPS)
        out.append((f, f0))
    return out


def cmd_assemble(plan, draft=False, preview=None, captions=True, force=False):
    """Frame-exact assembly. Every scene starts on a whole frame, holds its last frame until the next scene has fully
    blended in, and the next scene dissolves over it, so the raw footage underneath never flashes through."""
    work = plan_paths(plan)
    if not draft and not preview and not force:           # the Director (scripts/pipeline.py) guards the final export
        import pipeline
        for w in {work, os.path.dirname(os.path.abspath(plan["_path"]))}:
            left = pipeline.gate_problems(w)
            if left:
                sys.exit(f"EXPORT BLOCKED by the Director ({w}): still open: {', '.join(left)}. "
                         f"Finish them (python scripts/pipeline.py next {w}) or render a --draft. --force overrides.")
    src = plan["source"]
    D = probe_dur(src)
    face = plan.get("face", {"x": 0.5, "y": 0.4})
    X = blend_frames(plan)
    clips = os.path.join(work, "clips"); tmp = os.path.join(work, "assemble"); os.makedirs(tmp, exist_ok=True)
    clip = lambda b: os.path.join(clips, f"{b['id']}.{'mov' if is_alpha(b) else 'mp4'}")
    beats = []
    for b in plan["beats"]:
        if b["type"] == "punch": continue
        if b["type"] == "pip":
            beats.append(b); continue
        if b["type"] == "behind":           # baked into the speaker footage (behind_layers)
            continue
        if not os.path.exists(clip(b)):
            print("   ! missing clip, skipped:", b["id"], file=sys.stderr); continue
        beats.append(b)
    near = ["-c:v", "libx264", "-crf", "10", "-preset", "veryfast", "-g", str(FPS), "-pix_fmt", "yuv420p", "-r", str(FPS)] + BT709

    # a. speaker layer: graded (if asked), topic words behind the speaker, then the camera (zooms + living camera)
    spk = speaker_file(plan)
    behind_segs = behind_layers(plan, spk, tmp)
    vf = speaker_vf(plan, face)
    base = os.path.join(tmp, "speaker.mp4")
    key = hashlib.sha1((vf + spk + str(os.path.getmtime(spk)) + json.dumps(behind_segs)).encode()).hexdigest()[:12]
    if not (os.path.exists(base) and os.path.exists(base + ".hash") and open(base + ".hash").read() == key):
        print("moving the camera on the speaker footage ...", flush=True)
        ins, fc, last = ["-i", spk], [f"[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps={FPS},setsar=1[s0]"], "s0"
        for i, (f, f0) in enumerate(behind_segs, 1):
            ins += ["-i", f]
            fc += [f"[{i}:v]fps={FPS},setsar=1,setpts=PTS-STARTPTS+{f0}/({FPS}*TB)[bh{i}]", f"[{last}][bh{i}]overlay=0:0:eof_action=pass[s{i}]"]
            last = f"s{i}"
        fc.append(f"[{last}]{vf}[v]")
        subprocess.run([need("ffmpeg"), "-v", "error", "-y"] + ins + ["-an", "-filter_complex", ";".join(fc), "-map", "[v]"] + near + [base], check=True)
        open(base + ".hash", "w").write(key)

    # b. split scenes: live face card + panel, flattened so the whole scene can dissolve as one
    scenes = scene_list(plan, beats)
    layers = []                                                   # (file, first frame, frames, fade in?, fade out at, frames to skip)
    for i, sc in enumerate(scenes):
        bt, f0, f1 = sc["b"], sc["f0"], sc["f1"]
        path, extra, skip = clip(bt), X + 2, clip_skip(float(bt["t"]))
        if bt["type"] == "split":
            H, crop = card_crop(bt, face); n = f1 - f0 + max(X, MORPH) + 4
            path = os.path.join(tmp, f"split_{bt['id']}.mp4")
            subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-ss", f"{max(0, f0 - 0.25) / FPS:.5f}", "-i", base, "-i", clip(bt), "-filter_complex",
                            f"[0:v]setpts=N/({FPS}*TB),{crop},pad=1920:1080:{H['x']}:{H['y']}[c];"
                            f"[1:v]fps={FPS},trim=start_frame={clip_skip(float(bt['t']))},setpts=N/({FPS}*TB),tpad=stop_mode=clone:stop={n}[m];[c][m]overlay=0:0:shortest=1,format=yuv420p[v]",
                            "-map", "[v]", "-frames:v", str(n)] + near + [path], check=True)
            skip = 0                                              # already applied inside the flattened scene
        elif bt["type"] == "pip":                                 # screen recording / b-roll full frame + live face card in a corner
            n = f1 - f0 + X + 4
            card = bt.get("card", {"x": 1420, "y": 600, "w": 420, "h": 400})
            _, crop = card_crop(dict(bt, hole=card, face_zoom=bt.get("face_zoom", 1.6)), face)
            bs = float(bt.get("start", 0)); bw = int(bt.get("border", 6))
            path = os.path.join(tmp, f"pip_{bt['id']}.mp4")
            subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-ss", f"{max(0, f0 - 0.25) / FPS:.5f}", "-i", base, "-ss", f"{bs:.3f}", "-i", bt["file"],
                            "-filter_complex",
                            f"[1:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps={FPS},setpts=N/({FPS}*TB),tpad=stop_mode=clone:stop={n}[bg];"
                            f"[0:v]setpts=N/({FPS}*TB),{crop},pad=iw+{2 * bw}:ih+{2 * bw}:{bw}:{bw}:color=white[c];"
                            f"[bg][c]overlay={card['x'] - bw}:{card['y'] - bw}:shortest=1,format=yuv420p[v]",
                            "-map", "[v]", "-frames:v", str(n)] + near + [path], check=True)
            skip = 0
        if X == 0:
            layers.append((path, f0, f1 - f0, False, None, skip))
        elif sc["next_scene"]:
            layers.append((path, f0, f1 - f0 + extra, f0 > 0, None, skip))
        elif bt["type"] == "split":                               # split -> full face: the card grows to full screen
            layers.append((path, f0, f1 - f0, f0 > 0, None, skip))
            mp = os.path.join(tmp, f"morph_{bt['id']}.mp4")
            n = make_morph(base, path, f0, f1, H, face, float(bt.get("face_zoom", 1.25)), mp)
            layers.append((mp, f1, n, False, None, 0))
        else:                                                     # graphic -> full face: dissolve out
            layers.append((path, f0, f1 - f0 + X, f0 > 0, f1 - f0, skip))
    for bt in sorted([b for b in beats if not is_full(b) and b["type"] not in ("split", "pip")], key=lambda b: float(b["t"])):
        f0 = frame_at(float(bt["t"])); layers.append((clip(bt), f0, frame_at(float(bt["t"]) + float(bt["dur"])) - f0, None, None, clip_skip(float(bt["t"]))))

    # c. stack the layers
    voice = src
    v = plan.get("voice")
    if v in ("energy", "energetic", "natural", "podcast", "punchy"):            # polish the voice now (scripts/audio.py), pitch kept
        import audio as audio_mod
        preset = "energetic" if v == "energy" else v
        voice = os.path.join(work, f"voice_{preset}.wav")
        if not os.path.exists(voice) or os.path.getmtime(voice) < os.path.getmtime(src):
            audio_mod.enhance(src, voice, preset, float(plan.get("lufs", -14)))
    elif v and os.path.exists(str(v)):                                # an already enhanced voice file
        voice = v
    inputs, fc, last = ["-i", base, "-i", voice], ["[0:v]setpts=N/(%d*TB),format=yuv420p[v0]" % FPS], "v0"
    n_in = 2
    for path, f0, n, fade_in, out_at, skip in layers:
        inputs += ["-i", path]
        ch = f"[{n_in}:v]fps={FPS},trim=start_frame={skip},setpts=N/({FPS}*TB)"
        if fade_in is not None:                                   # scenes: hold the last frame, then cut to the exact length
            ch += f",tpad=stop_mode=clone:stop={n},trim=end_frame={n}"
            if fade_in or out_at is not None: ch += ",format=yuva420p"
            if fade_in: ch += f",fade=t=in:s=0:n={X}:alpha=1"
            if out_at is not None: ch += f",fade=t=out:s={out_at}:n={X}:alpha=1"
        else:
            ch += f",trim=end_frame={n}"
        fc.append(ch + f",setpts=PTS+{f0}/({FPS}*TB)[g{n_in}]")
        fc.append(f"[{last}][g{n_in}]overlay=0:0:eof_action=pass[o{n_in}]")
        last = f"o{n_in}"; n_in += 1
    for k, o in enumerate(plan.get("overlays", [])):      # the user's own logo / image / clip placed on top (edit-plan.md)
        f = o["file"]; img = f.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".svg"))
        t0 = float(o.get("t", 0)); od = float(o.get("dur", max(0.1, D - t0))); fd = float(o.get("fade", 0.3))
        inputs += (["-loop", "1", "-framerate", str(FPS)] if img else []) + (["-ss", str(o.get("start", 0))] if not img else []) + ["-i", f]
        m = int(o.get("margin", 48))
        x, y = {"top-left": (m, m), "top-right": (f"W-w-{m}", m), "bottom-left": (m, f"H-h-{m}"),
                "bottom-right": (f"W-w-{m}", f"H-h-{m}"), "center": ("(W-w)/2", "(H-h)/2"),
                "top": ("(W-w)/2", m), "bottom": ("(W-w)/2", f"H-h-{m}")}.get(o.get("pos", "top-right"), (m, m))
        x, y = o.get("x", x), o.get("y", y)
        ch = (f"[{n_in}:v]fps={FPS},trim=duration={od:.3f},setpts=PTS-STARTPTS,scale={int(o.get('w', 180))}:-2,format=yuva420p,"
              f"colorchannelmixer=aa={float(o.get('opacity', 1)):.2f}")
        if fd > 0:
            ch += f",fade=t=in:st=0:d={fd}:alpha=1,fade=t=out:st={max(0, od - fd):.3f}:d={fd}:alpha=1"
        fc.append(ch + f",setpts=PTS+{t0:.3f}/TB[u{k}]")
        fc.append(f"[{last}][u{k}]overlay=x={x}:y={y}:eof_action=pass[uo{k}]"); last = f"uo{k}"; n_in += 1
    if captions and os.path.exists(os.path.join(work, "captions.ass")) and caption_cfg(plan).get("on", True):
        fc.append(f"[{last}]subtitles=captions.ass:fontsdir=fonts[vc]"); last = "vc"
    fc.append(f"[{last}]format=yuv420p[vout]")
    # audio: voice + placed sound effects
    ev = sfx_events(plan)
    a_labels = ["[1:a]aresample=48000,aformat=channel_layouts=stereo[voice0]"]
    mus = plan.get("music")
    if mus:     # background music bed, ducked under the voice (sidechain) - see knowledge/sound-design.md
        inputs += ["-stream_loop", "-1", "-i", mus["file"]]
        ratio = max(2, min(20, float(mus.get("duck_db", 10))))
        a_labels += ["[voice0]asplit=2[voice][vsc]",
                     f"[{n_in}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{D:.3f},volume={float(mus.get('db', -20))}dB,"
                     f"afade=t=in:d=1.5,afade=t=out:st={max(0, D - 2.5):.3f}:d=2.5[mus0]",
                     f"[mus0][vsc]sidechaincompress=threshold=0.02:ratio={ratio}:attack=40:release=450:makeup=1[mus]"]
        mix = ["[voice]", "[mus]"]; n_in += 1
    else:
        a_labels[0] = a_labels[0].replace("[voice0]", "[voice]")
        mix = ["[voice]"]
    for k, e in enumerate(ev):
        inputs += ["-i", sfxlib.path_of(e["name"])]
        ms = int(e["t"] * 1000)
        cut = ""
        if e.get("trim"):
            a0 = float(e["trim"][0]); e.setdefault("dur", float(e["trim"][1]))
            cut = f",atrim={a0:.3f},asetpts=PTS-STARTPTS"
        if e.get("dur"):
            cut += (",aloop=loop=-1:size=2e9" if e.get("loop") else "") + f",atrim=0:{e['dur']:.2f},afade=t=out:st={max(0, e['dur'] - 0.15):.2f}:d=0.15"
        a_labels.append(f"[{n_in}:a]aresample=48000,aformat=channel_layouts=stereo{cut},volume={e['vol']:.3f},adelay={ms}|{ms}[x{k}]")
        mix.append(f"[x{k}]"); n_in += 1
    a_labels.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:dropout_transition=0,alimiter=limit=0.95:level=disabled[aout]")
    graph = ";\n".join(fc + a_labels)
    gp = os.path.join(work, "assemble.ffgraph"); open(gp, "w", encoding="utf-8").write(graph)
    out = plan.get("output") or os.path.join(work, "final.mp4")
    if not captions:          # clean version for scripts/reframe.py (it burns its own vertical captions)
        out = os.path.join(work, "final_nocaptions.mp4")
    if draft or preview:
        out = os.path.join(work, "preview.mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    cmd = [need("ffmpeg"), "-v", "error", "-y"] + inputs + filter_script_args(gp) + ["-map", "[vout]", "-map", "[aout]",
           "-c:v", "libx264", "-preset", "veryfast" if draft else "medium", "-crf", "22" if draft else "17", "-r", str(FPS)] + BT709 + [
           "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-frames:v", str(int((float(preview) if preview else D) * FPS + 1e-6)), out]
    print(f"assembling {len(beats)} graphics, {len(ev)} sound effects, {X}-frame blends -> {out}", flush=True)
    r = subprocess.run(cmd, cwd=work)
    if r.returncode:
        sys.exit("!! ffmpeg failed; graph in " + gp)
    grow = [(f, f + n) for p, f, n, *_ in layers if os.path.basename(p).startswith("morph_")]   # real motion, not a flash
    bad = [x for x in flash_frames(out) if not any(a <= round(x[0] * FPS) <= b for a, b in grow)]
    print("flash check:", "clean" if not bad else f"!! stray frames at {len(bad)} places (time, frames): {bad}")
    return out


def flash_frames(path, maxlen=6, thr=12, detour=8):
    """stray pictures of 1-6 frames between two scenes: always an assembly mistake. Run on every finished video.
    A dissolve also changes fast, but it moves straight from A to B. A flash X is a detour:
    |A-X| + |X-B| is clearly more than |A-B|. Returns [(time, frames), ...], one entry per place."""
    import numpy as np
    W, H = 160, 90
    raw = subprocess.run([need("ffmpeg"), "-v", "error", "-i", path, "-vf", f"scale={W}:{H}", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
    F = np.frombuffer(raw, np.uint8); F = F[:len(F) // (W * H * 3) * (W * H * 3)].reshape(-1, W * H * 3)
    d = lambda i, j: float(np.abs(F[i].astype(np.int16) - F[j]).mean())
    cuts = [i for i in range(1, len(F)) if d(i, i - 1) > thr]
    found = []
    for k, a in enumerate(cuts):
        for c in cuts[k + 1:]:
            if c - a > maxlen: break
            mid = (a + c - 1) // 2
            if d(a - 1, mid) + d(mid, c) - d(a - 1, c) > detour:
                if found and a <= found[-1][1]: found[-1][1] = max(found[-1][1], c)
                else: found.append([a, c])
    return [(round(a / FPS, 3), c - a) for a, c in found]


# ----------------------------------------------------------------- DaVinci manifest
def cmd_manifest(plan):
    """NLE hand-off (DaVinci Resolve, Premiere, Final Cut via an importer): everything is baked into plain clips
    so the timeline needs no scripted keyframes, alpha-hole composites or clip volumes:
      V2  full-frame graphics (mp4), zoom shots (punch_*.mp4, raw footage already zoomed), split shots (*_full.mp4, face inside)
      V3  transparent overlays (pill / lowerline / namecard .mov, ProRes 4444)
      V4  captions.mov (ProRes 4444, whole length)
      A2  sfx_stem.wav (every sound effect pre-mixed, whole length, starts at frame 0)
    then writes WORK/resolve_manifest.json with the record frame of every clip (track, start, end)."""
    work = plan_paths(plan); clips = os.path.join(work, "clips"); rs = os.path.join(work, "resolve"); os.makedirs(rs, exist_ok=True)
    src, D = plan["source"], probe_dur(plan["source"])
    face = plan.get("face", {"x": 0.5, "y": 0.4})
    enc = ["-c:v", "libx264", "-crf", "16", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS)]
    items = []
    for b in plan["beats"]:
        t, d = float(b["t"]), float(b["dur"])
        if b["type"] == "punch":
            z = float(b.get("zoom", 1.12))
            ze = f"{z:.4f}" if b.get("mode", "push") == "cut" else f"1+{z - 1:.4f}*(clip(it/{d:.3f},0,1)*clip(it/{d:.3f},0,1)*(3-2*clip(it/{d:.3f},0,1)))"
            out = os.path.join(rs, f"punch_{b['id']}.mp4")
            subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", src, "-t", f"{d:.3f}", "-an", "-vf",
                            f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps={FPS},scale=3840:2160:flags=bicubic,"
                            f"zoompan=z='{ze}':x='(iw-iw/zoom)*{face['x']}':y='(ih-ih/zoom)*{face['y']}':d=1:s=1920x1080:fps={FPS}"] + enc + [out], check=True)
            items.append({"id": b["id"], "kind": "punch", "file": out, "t": t, "dur": d, "track": 2, "alpha": False})
            continue
        if b["type"] == "behind":            # the word behind the speaker, baked on the speaker frames
            out = os.path.join(rs, f"behind_{b['id']}.mp4")
            import behind as behind_mod
            behind_mod.render(src, out, t, d, b.get("text", ""), b.get("face", face), b.get("color", "#FFFFFF"), b.get("font"),
                              float(b.get("width", 0.56)), float(b.get("y", 0.30)), b.get("mask", "auto"), FPS)
            items.append({"id": b["id"], "kind": "behind", "file": out, "t": t, "dur": d, "track": 2, "alpha": False})
            continue
        ext = "mov" if is_alpha(b) else "mp4"
        f = os.path.join(clips, f"{b['id']}.{ext}")
        if b["type"] == "split":   # face under the hole, baked
            H = b.get("hole", {"x": 110, "y": 160, "w": 840, "h": 760}); zf = float(b.get("face_zoom", 1.25))
            out = os.path.join(rs, f"{b['id']}_full.mp4")
            subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", src, "-i", f, "-t", f"{d:.3f}", "-an", "-filter_complex",
                            f"[0:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps={FPS},"
                            f"crop='ih/{zf}*{H['w']}/{H['h']}':'ih/{zf}':'(iw-ih/{zf}*{H['w']}/{H['h']})*{face['x']}':'(ih-ih/{zf})*{face['y']}',scale={H['w']}:{H['h']},"
                            f"pad=1920:1080:{H['x']}:{H['y']}[f];[f][1:v]overlay=0:0[v]", "-map", "[v]"] + enc + [out], check=True)
            items.append({"id": b["id"], "kind": "split", "file": out, "t": t, "dur": d, "track": 2, "alpha": False})
            continue
        items.append({"id": b["id"], "kind": b["type"], "file": f, "t": t, "dur": d, "track": 3 if is_alpha(b) else 2, "alpha": is_alpha(b)})
    # sound-effect stem, whole length, so it drops on A2 at frame 0 
    ev = sfx_events(plan); stem = os.path.join(rs, "sfx_stem.wav")
    ins, fl, mix = ["-f", "lavfi", "-t", f"{D:.3f}", "-i", "anullsrc=r=48000:cl=stereo"], [], ["[0:a]"]
    for k, e in enumerate(ev):
        ins += ["-i", sfxlib.path_of(e["name"])]; ms = int(e["t"] * 1000)
        trim = f",atrim=0:{e['dur']:.2f}" if e.get("dur") else ""
        fl.append(f"[{k + 1}:a]aresample=48000,aformat=channel_layouts=stereo{trim},volume={e['vol']:.3f},adelay={ms}|{ms}[x{k}]"); mix.append(f"[x{k}]")
    fl.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first[a]")
    subprocess.run([need("ffmpeg"), "-v", "error", "-y"] + ins + ["-filter_complex", ";".join(fl), "-map", "[a]", "-c:a", "pcm_s16le", stem], check=True)
    cap = os.path.join(work, "captions.mov")
    if plan.get("captions", {}).get("on", True) and not os.path.exists(cap):
        cmd_captions(plan, mov=True)
    fr = lambda x: int(round(x * FPS))
    rows = [{"id": i["id"], "file": i["file"], "track_index": i["track"], "media_type": 1, "record_frame": fr(i["t"]),
             "start_frame": 0, "end_frame": fr(i["dur"]) - 1, "alpha": i["alpha"], "kind": i["kind"]} for i in items]
    if os.path.exists(cap):
        rows.append({"id": "captions", "file": cap, "track_index": 4, "media_type": 1, "record_frame": 0, "start_frame": 0, "end_frame": fr(D) - 1, "alpha": True, "kind": "captions"})
    rows.append({"id": "sfx", "file": stem, "track_index": 2, "media_type": 2, "record_frame": 0, "start_frame": 0, "end_frame": fr(D) - 1, "alpha": False, "kind": "sfx_stem"})
    m = {"source": src, "fps": FPS, "duration": D, "rows": rows}
    p = os.path.join(work, "resolve_manifest.json"); json.dump(m, open(p, "w"), indent=1)
    print("manifest ->", p, f"({len(rows)} clips; V2 {sum(r['track_index'] == 2 and r['media_type'] == 1 for r in rows)}, V3 {sum(r['track_index'] == 3 for r in rows)})")


def cmd_stills(plan):
    work = plan_paths(plan); out = os.path.join(work, "stills"); os.makedirs(out, exist_ok=True)
    final = plan.get("output") or os.path.join(work, "final.mp4")
    if not os.path.exists(final): final = os.path.join(work, "preview.mp4")
    for b in plan["beats"]:
        t = float(b["t"]) + float(b["dur"]) * 0.8
        subprocess.run([need("ffmpeg"), "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", final, "-frames:v", "1", "-vf", "scale=960:-1",
                        os.path.join(out, f"{b['id']}_{b['type']}.jpg")])
    print("stills ->", out)


# ----------------------------------------------------------------- plan check (pacing rules)
KNOWN = FULL | ALPHA | {"punch", "pip", "behind"}


def cmd_check(plan):
    """Pacing / coverage report. Targets come from the style profile's "pacing" (defaults below);
    knowledge/pacing-and-face-time.md explains them. Fix every '!!' line before rendering."""
    D = probe_dur(plan["source"])
    pace = {"face_max": 0.30, "side_min": 0.10, "graphics_min": 0.40, "max_still": 3.0, "max_bare": 8.0,
            "max_run": 5, "max_run_s": 25.0, "hook_s": 3.0}
    faceless = bool(plan.get("faceless"))
    if faceless:     # voice-only video: no speaker to show, graphics carry everything (knowledge/voice-only-videos.md)
        pace.update({"graphics_min": 0.70, "max_still": 2.5, "bare_max": 2.0})
    pace.update(style_of(plan).get("pacing", {})); pace.update(plan.get("pacing", {}))
    beats = plan["beats"]; bad = 0
    if not plan.get("voice"):   # the voice pass is part of every edit (knowledge/sound-design.md "Voice delivery")
        print("!! no \"voice\" decision: run audio.py report; if it shows uneven levels or dragging sentences fix them "
              "(enhance / roughcut.py pace) and set \"voice\" to the file, otherwise set \"voice\": \"original\" or \"natural\""); bad += 1
    for b in beats:
        if b.get("type") not in KNOWN:
            print(f"!! {b.get('id')}: unknown type '{b.get('type')}'"); bad += 1
        if float(b["t"]) < 0 or float(b["t"]) + float(b["dur"]) > D + 0.05:
            print(f"!! {b['id']}: outside the video (0-{D:.1f}s)"); bad += 1
        if b["type"] in ("broll", "pip") and not os.path.exists(str(b.get("file", ""))):
            print(f"!! {b['id']}: file not found: {b.get('file')}"); bad += 1
    full = sorted([(float(b["t"]), float(b["t"]) + float(b["dur"]), b["type"], b["id"]) for b in beats if is_full(b)], key=lambda x: x[0])
    cover = sum(e - s_ for s_, e, _, _ in full)
    side = sum(float(b["dur"]) for b in beats if b["type"] in ("split", "pip"))
    face = D - cover - side
    if faceless:
        over = sorted([(float(b["t"]), float(b["t"]) + float(b["dur"])) for b in beats if b["type"] in ALPHA | FULL | {"pip"}])
        bare, t0 = [], 0.0
        for s_, e in over + [(D, D)]:
            if s_ - t0 > pace["bare_max"]:
                bare.append((t0, s_))
            t0 = max(t0, e)
        print(f"length {D:.1f}s | faceless | full graphics {cover / D:.0%} | background only {sum(e - s_ for s_, e in bare) / D:.0%} (in gaps > {pace['bare_max']}s)")
        for b in beats:
            if b["type"] in ("split", "namecard", "punch", "behind"):
                print(f"!! {b['id']}: '{b['type']}' needs a speaker on camera; faceless videos use full-screen graphics, kinetic text, b-roll, pill / lowerline"); bad += 1
        for s_, e in bare[:10]:
            print(f"!! {e - s_:.1f}s of empty background at {s_:.1f}s: add kinetic text, a card, b-roll or a pill"); bad += 1
        if cover / D < pace["graphics_min"]: print(f"!! full graphics {cover / D:.0%} < {pace['graphics_min']:.0%}"); bad += 1
    elif face / D > pace["face_max"]: print(f"!! full face {face / D:.0%} > {pace['face_max']:.0%}: cover more talk with graphics or split"); bad += 1
    if not faceless and cover / D < pace["graphics_min"]: print(f"!! full graphics {cover / D:.0%} < {pace['graphics_min']:.0%}"); bad += 1
    if not faceless and side / D < pace["side_min"]: print(f"!  face + graphic only {side / D:.0%}: use split for personal / opinion lines")
    for i in range(len(full) - 1):
        if full[i + 1][0] < full[i][1] - 0.01: print("!! overlap:", full[i][3], full[i + 1][3]); bad += 1
    types = [x[2] for x in full]
    for i in range(len(types) - 2):
        if types[i] == types[i + 1] == types[i + 2]: print("!! same type 3x in a row:", types[i], "at", full[i][3]); bad += 1
    # visual change: every beat start/end, punch, item landing, word of kinetic text
    ws = words_of(plan); ev = {0.0, D}
    for b in beats:
        t = float(b["t"]); ev.update([t, t + float(b["dur"])])
        if b["type"] in ("punch", "behind"): continue
        try:
            spec = build_spec(plan, b, ws)
        except Exception:
            continue
        for key in ("items", "nodes"):
            ev.update(t + float(i["at"]) for i in spec.get(key, []) if i.get("at") is not None)
        ev.update(t + float(w["at"]) for w in spec.get("words", []) if w.get("acc"))
    ev = sorted(ev); gaps = sorted(((b_ - a_, a_) for a_, b_ in zip(ev, ev[1:])), reverse=True)
    long = [g for g in gaps if g[0] > pace["max_still"]]
    print(f"visual changes: {len(ev)} ({len(ev) / D * 60:.0f}/min, one every {D / max(1, len(ev)):.1f}s on average)")
    for g, a_ in long[:8]:
        print(f"!  {g:.1f}s without a visual change at {a_:.1f}s: add a punch, item, overlay or cut")
    # face rhythm: runs of graphics without seeing the speaker
    face_spans, t = [], 0.0
    for s_, e, _, _ in full:
        if s_ - t > 0.6: face_spans.append((t, s_))
        t = max(t, e)
    run, run_s, start = 0, 0.0, None
    for s_, e, ty, bid in ([] if faceless else full):
        if start is not None and any(a_ >= start - 0.01 and a_ < s_ for a_, _ in face_spans):
            run, run_s, start = 0, 0.0, None
        run += 1; run_s += e - s_; start = s_ if start is None else start
        if run > pace["max_run"] or run_s > pace["max_run_s"]:
            print(f"!  {run} graphics / {run_s:.0f}s in a row without the speaker (ending {bid}): show the face (split or full) soon"); run, run_s, start = 0, 0.0, None
    if not any(float(b["t"]) < pace["hook_s"] for b in beats):
        print(f"!! nothing happens in the first {pace['hook_s']:.0f}s: open with a hook graphic, kinetic line or punch-in"); bad += 1
    for b in beats:
        for it in b.get("items", []) or []:
            if isinstance(it, dict) and it.get("say") is None and it.get("at") is None and not (it.get("text") or it.get("label")):
                print(f"!  {b['id']}: an item has no say/at/text")
    print("plan check:", "OK" if not bad else f"{bad} problem(s) - fix the '!!' lines")
    return bad


def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    flag = lambda f: f in a
    opt = lambda f, d=None: a[a.index(f) + 1] if f in a else d
    if a[0] == "flash":
        return print(flash_frames(a[1]) or "clean")
    plan = load(a[1]); plan["_path"] = a[1]
    ov = prefs_mod.load_prefs().get("overrides", {})       # the user's saved settings fill what the plan leaves out
    for k in ("sfx_volume", "transition", "fps", "lufs", "logo", "theme", "jumpcuts", "jumpcut_zoom", "camera", "camera_strength", "max_zoom"):
        if k in ov:
            plan.setdefault(k, ov[k])
    if "voice_preset" in ov:
        plan.setdefault("voice", ov["voice_preset"])
    if isinstance(plan.get("music"), dict) and isinstance(ov.get("music"), dict):
        plan["music"] = {**ov["music"], **plan["music"]}
    global FPS
    FPS = int(plan.get("fps", 30))
    if a[0] in ("check", "stats"):
        return sys.exit(1 if cmd_check(plan) else 0)
    if a[0] in ("render", "all"):
        cmd_render(plan, flag("--draft"), set(opt("--only").split(",")) if opt("--only") else None, flag("--force"))
    if a[0] in ("captions", "all"):
        cmd_captions(plan, flag("--mov"))
    if a[0] in ("assemble", "all"):
        cmd_assemble(plan, flag("--draft"), opt("--preview"), not flag("--no-captions"), flag("--force"))
    if a[0] == "manifest":
        cmd_manifest(plan)
    if a[0] == "stills":
        cmd_stills(plan)


if __name__ == "__main__":
    main()
