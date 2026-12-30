#!/usr/bin/env python3
"""Writes the manifest that the extraction pipeline needs for the full texts filed under csr-review/papers/ (one entry per paper that has a PDF and is not yet in an earlier manifest).

The pipeline names its audit report after the manifest's folder, so each batch gets a folder of its own: csr-review/extraction/<batch>/MANIFEST.json.
With a second argument the batch is divided into that many parts of about equal length (<batch>-A, -B, …), so that the parts can run side by side.
Usage: python3 csr-review/tools/make_manifest.py CSR-FULLTEXTS-1 3
       scripts/run_extraction.sh --jobs 5 --manifest csr-review/extraction/CSR-FULLTEXTS-1-A/MANIFEST.json
"""
import concurrent.futures as cf, hashlib, json, pathlib, re, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; PAPERS = ROOT / 'csr-review/papers'; EX = ROOT / 'csr-review/extraction'


def entry(d):
    pdf = d / f'{d.name}.pdf'; n = re.search(r'^Pages:\s+(\d+)', subprocess.run(['pdfinfo', str(pdf)], capture_output=True, text=True, timeout=60).stdout, re.M)
    return {'id': d.name, 'corpus': 'csr-review', 'group': 'csr', 'folder': f'../csr-review/papers/{d.name}', 'pdf': pdf.name, 'pages': int(n[1]) if n else 0, 'sha256': hashlib.sha256(pdf.read_bytes()).hexdigest()}


def main():
    if len(sys.argv) not in (2, 3): sys.exit(__doc__)
    k = int(sys.argv[2]) if len(sys.argv) == 3 else 1; names = [sys.argv[1] + (f'-{chr(65 + i)}' if k > 1 else '') for i in range(k)]
    if any((EX / n / 'MANIFEST.json').exists() for n in names): sys.exit('this batch exists; give the next batch another name')
    done = {p['id'] for m in EX.glob('*/MANIFEST.json') for p in json.loads(m.read_text())['papers']}
    D = [d for d in sorted(PAPERS.iterdir()) if d.is_dir() and (d / f'{d.name}.pdf').exists() and d.name not in done]
    with cf.ThreadPoolExecutor(8) as ex: L = list(ex.map(entry, D))
    parts = [[] for _ in names]
    for p in sorted(L, key=lambda p: -p['pages']): min(parts, key=lambda x: sum(q['pages'] for q in x)).append(p)
    for n, x in zip(names, parts):
        out = EX / n / 'MANIFEST.json'; out.parent.mkdir(parents=True, exist_ok=True); x.sort(key=lambda p: p['id']); out.write_text(json.dumps({'root': 'corpus', 'count': len(x), 'papers': x}, indent=1))
        print(n, len(x), 'papers,', sum(p['pages'] for p in x), 'pages; without a page count:', [p['id'] for p in x if not p['pages']])


if __name__ == '__main__': main()
