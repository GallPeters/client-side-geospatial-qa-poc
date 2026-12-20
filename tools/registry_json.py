#!/usr/bin/env python3
"""Write layer-registry.json - a compact copy of layer-registry.yaml that the browser parses ~20x faster than YAML.

layer-registry.yaml stays the single source of truth. Re-run this after editing it by hand
(tools/discover_registry.py runs it automatically). Requires PyYAML:  pip install pyyaml

Usage:  python3 tools/registry_json.py [--src layer-registry.yaml] [--out layer-registry.json]
"""
import argparse, hashlib, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def convert(src: Path, out: Path) -> None:
    import yaml  # imported here so discover_registry.py can skip this step when PyYAML is missing
    text = src.read_text(encoding='utf-8')
    data = yaml.safe_load(text)
    if not isinstance(data, dict) or not isinstance(data.get('providers'), list):
        raise SystemExit(f'{src}: not a layer registry (missing providers)')
    # the app compares this with nothing at runtime; it documents which YAML revision the JSON was built from
    data['source_sha256'] = hashlib.sha256(text.encode('utf-8')).hexdigest()
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':'), default=str), encoding='utf-8')
    print(f'wrote {out} ({out.stat().st_size // 1024} KB) from {src.name}', file=sys.stderr)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=str(ROOT / 'layer-registry.yaml'))
    ap.add_argument('--out', default=str(ROOT / 'layer-registry.json'))
    a = ap.parse_args()
    convert(Path(a.src), Path(a.out))
