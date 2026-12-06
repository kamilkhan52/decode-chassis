import json, sys, pathlib, tempfile, hashlib
root = pathlib.Path(sys.argv[1]); sys.path.insert(0, str(root))
from search import evaluator as ev
ck = pathlib.Path(sys.argv[2])
seen = {}
for p in sorted((ck / "programs").glob("*.json")):
    code = json.loads(p.read_text())["code"]
    with tempfile.TemporaryDirectory() as t:
        f = pathlib.Path(t) / "c.py"; f.write_text(code)
        try:
            d = ev.validate(ev.load_design(str(f)))
        except Exception as e:
            continue
    key = json.dumps(d, sort_keys=True)
    if key in seen:
        seen[key]["programs"].append(p.stem); continue
    s = ev.score(d)
    seen[key] = dict(design=d, programs=[p.stem], v42=s["combined_score"], v42_error=s.get("error"))
print(json.dumps(list(seen.values()), indent=1))
