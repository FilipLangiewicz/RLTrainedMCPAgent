"""Check the RL adapter of Gemma 4 E4B in Kaggle Models: the SHA-256 of each file must match manifest.json of its variation.

The job runs on another account than combainsidm, so it also shows that the other accounts can read the variations.
"""
import hashlib
import json
from pathlib import Path

found = sorted(p.parent for p in Path("/kaggle/input").rglob("manifest.json") if "/rl-v1/" in str(p))
print("variations", len(found), flush=True)
bad = 0
for folder in found:
    manifest = json.loads((folder / "manifest.json").read_text())
    for name, expected in manifest["sha256"].items():
        actual = hashlib.sha256((folder / name).read_bytes()).hexdigest()
        ok = actual == expected
        bad += not ok
        print(folder, name, "ok" if ok else f"DIFFERENT {actual}", flush=True)
    print(folder, "step", manifest["step"], "test", manifest["test_score"], flush=True)
Path("/kaggle/working/check.json").write_text(json.dumps({"variations": len(found), "different_files": bad}) + "\n")
print("RESULT", "ok" if found and bad == 0 and len(found) == 1 else "FAILED", flush=True)
