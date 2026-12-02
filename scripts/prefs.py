"""The user's own preferences: learned from their feedback and their references, kept on THEIR machine only.

File: user/preferences.json (git-ignored, created on first use). Learned style profiles: user/styles/<name>.json.
Priority when editing:  user/preferences.json  >  the style learned from the user's references  >  built-in baseline
(styles/*.json, knowledge/, sfx/). The baseline only fills what the user's preferences and styles do not say.

usage:
  python scripts/prefs.py show                                   # everything saved, rules first (read it before every edit)
  python scripts/prefs.py rule "TEXT" [--category captions] [--must] [--from feedback|praise|reference] [--example "0:42 stat"]
        # a behaviour to repeat or avoid. Same rule again = counted again (stronger). --must = never break it
  python scripts/prefs.py set KEY VALUE                          # a concrete setting the engine applies by itself, e.g.
        #   captions.font "Hind Siliguri"   captions.mode highlight   vars.--acc "#FF5A1F"   pacing.face_max 0.2
        #   voice_preset natural   music.db -24   sfx_volume 0.7   transition 4   theme dark
  python scripts/prefs.py unset KEY
  python scripts/prefs.py like "WHAT" [--type stat]             # something the user liked: do more of it
  python scripts/prefs.py dislike "WHAT" [--type wave]          # something the user did not like: do less / avoid
  python scripts/prefs.py avoid-sound ID | allow-sound ID         # never use / use again a sound id
  python scripts/prefs.py default-style NAME                     # the style to start from (usually one learned from references)
  python scripts/prefs.py history PROJECT "NOTES"                # one line per finished video: what was made, what was said
  python scripts/prefs.py remove RULE_ID                         # the user changed their mind

Agents: save AUTOMATICALLY (no need to ask) whenever the user praises, likes, rejects or corrects something,
then tell them in one short line what you saved. Write rules as general, reusable instructions
("captions: max 3 words per line"), not as one-off fixes ("move b07 left").
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, arg  # noqa: E402

USER_DIR = os.path.join(ROOT, "user")
PREFS = os.path.join(USER_DIR, "preferences.json")
USER_STYLES = os.path.join(USER_DIR, "styles")
EMPTY = {"version": 1, "default_style": None, "overrides": {}, "rules": [], "likes": [], "dislikes": [],
         "avoid_sounds": [], "history": []}


def today():
    return datetime.date.today().isoformat()


def load_prefs():
    if not os.path.exists(PREFS):
        return json.loads(json.dumps(EMPTY))
    with open(PREFS, encoding="utf-8") as f:
        p = json.load(f)
    for k, v in EMPTY.items():
        p.setdefault(k, json.loads(json.dumps(v)))
    return p


def save_prefs(p):
    os.makedirs(USER_STYLES, exist_ok=True)
    with open(PREFS, "w", encoding="utf-8") as f:
        json.dump(p, f, indent=1, ensure_ascii=False)


def deep_merge(base, over):
    """over wins; dicts merge key by key."""
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def parse_value(v):
    try:
        return json.loads(v)
    except (ValueError, TypeError):
        return v


def set_key(d, key, value):
    parts = key.split(".") if not key.startswith("vars.") else ["vars", key[5:]]
    for p in parts[:-1]:
        d = d.setdefault(p, {})
    d[parts[-1]] = value


def unset_key(d, key):
    parts = key.split(".") if not key.startswith("vars.") else ["vars", key[5:]]
    for p in parts[:-1]:
        d = d.get(p, {})
    d.pop(parts[-1], None)


def find_style(name):
    """user/styles first (the user's own), then the built-in styles/."""
    if not name:
        return None
    if os.path.exists(str(name)):
        return name
    for d in (USER_STYLES, os.path.join(ROOT, "styles")):
        p = os.path.join(d, f"{name}.json")
        if os.path.exists(p):
            return p
    return None


def show(p):
    if not any(p[k] for k in ("default_style", "overrides", "rules", "likes", "dislikes", "avoid_sounds")):
        print("No saved preferences yet: use the user's references, then the built-in baseline.")
        return
    print(f"default style: {p['default_style'] or '(none - pick from references or baseline)'}")
    rules = sorted(p["rules"], key=lambda r: (not r.get("must"), -r.get("count", 1)))
    if rules:
        print("\nRULES (follow all; MUST = never break):")
        for r in rules:
            print(f"  [{r['id']}] {'MUST ' if r.get('must') else ''}({r.get('category', 'general')}, x{r.get('count', 1)}) {r['text']}")
    if p["overrides"]:
        print("\nSETTINGS the engine applies automatically:\n  " + json.dumps(p["overrides"], ensure_ascii=False))
    if p["likes"]:
        print("\nLIKED (do more of this):")
        for x in p["likes"][-15:]:
            print(f"  + {x['what']}" + (f" [{x['type']}]" if x.get("type") else ""))
    if p["dislikes"]:
        print("\nDISLIKED (avoid):")
        for x in p["dislikes"][-15:]:
            print(f"  - {x['what']}" + (f" [{x['type']}]" if x.get("type") else ""))
    if p["avoid_sounds"]:
        print("\nnever use these sounds: " + ", ".join(p["avoid_sounds"]))
    if p["history"]:
        print(f"\n{len(p['history'])} finished video(s); last: {p['history'][-1]}")


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    p = load_prefs()
    cmd = a[0]
    if cmd == "show":
        return show(p)
    if cmd == "rule" and len(a) > 1:
        text = a[1].strip()
        old = next((r for r in p["rules"] if r["text"].lower() == text.lower()), None)
        if old:
            old["count"] = old.get("count", 1) + 1; old["last"] = today()
            old["must"] = old.get("must") or "--must" in a
            print(f"rule {old['id']} confirmed again (x{old['count']})")
        else:
            rid = "r%03d" % (max([int(r["id"][1:]) for r in p["rules"]] or [0]) + 1)
            p["rules"].append({"id": rid, "text": text, "category": arg(a, "--category", "general"), "must": "--must" in a,
                               "from": arg(a, "--from", "feedback"), "example": arg(a, "--example"), "count": 1,
                               "added": today(), "last": today()})
            print(f"saved rule {rid}: {text}")
    elif cmd == "set" and len(a) > 2:
        set_key(p["overrides"], a[1], parse_value(a[2])); print(f"set {a[1]} = {a[2]}")
    elif cmd == "unset" and len(a) > 1:
        unset_key(p["overrides"], a[1]); print(f"removed {a[1]}")
    elif cmd in ("like", "dislike") and len(a) > 1:
        p[cmd + "s"].append({"what": a[1], "type": arg(a, "--type"), "date": today()}); print(f"saved {cmd}: {a[1]}")
    elif cmd == "avoid-sound" and len(a) > 1:
        if a[1] not in p["avoid_sounds"]:
            p["avoid_sounds"].append(a[1])
        print(f"will not use sound {a[1]}")
    elif cmd == "allow-sound" and len(a) > 1:
        p["avoid_sounds"] = [x for x in p["avoid_sounds"] if x != a[1]]; print(f"sound {a[1]} allowed again")
    elif cmd == "default-style" and len(a) > 1:
        if not find_style(a[1]):
            sys.exit(f"no style '{a[1]}' in user/styles/ or styles/")
        p["default_style"] = a[1]; print(f"default style: {a[1]}")
    elif cmd == "history" and len(a) > 2:
        p["history"].append({"date": today(), "project": a[1], "notes": a[2]}); print("saved")
    elif cmd == "remove" and len(a) > 1:
        p["rules"] = [r for r in p["rules"] if r["id"] != a[1]]; print(f"removed {a[1]}")
    else:
        sys.exit(__doc__)
    save_prefs(p)


if __name__ == "__main__":
    main()
