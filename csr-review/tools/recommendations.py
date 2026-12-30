"""Prints Claude's recommendation (include, or exclude with the criterion not met) for every design read, and writes csr-review/reading/RECOMMENDATIONS.csv."""
import sys, json, csv, collections, os, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import reading as R, fulltext_eligibility as F
res = F.results(); rows = []; cites = F.per_year()
for f in sorted(R.OUT.glob('*.json')):
    if f.name == 'AUTHOR-READING.json': continue
    s = json.loads(f.read_text())
    if s['kind'] != 'design': continue
    k, sure, why = F.recommend(s, res); rows.append({'id': s['id'], 'recommendation': F.DECISIONS[k], 'sure': 'yes' if sure else 'look', 'IoT setting': 'yes' if F.label(s['id'], res) == 'IoT' else 'no', 'citations per year': cites.get(s['id'], ''), 'why': why, 'setting': s['facts'].get('setting', ''), 'title': s['title']})
with open(R.OUT / 'RECOMMENDATIONS.csv', 'w', encoding='utf-8-sig', newline='') as g: w = csv.DictWriter(g, rows[0].keys()); w.writeheader(); w.writerows(rows)
print(len(rows), collections.Counter((r['recommendation'], r['sure'], r['IoT setting']) for r in rows))
for r in rows:
    if (r['recommendation'], r['sure']) == ('Include', 'look') or r['recommendation'] == 'Exclude': print(r['recommendation'], r['id'], r['title'][:75], '|', r['why'][:200])
