"""Build a local report with direct access to split sources and posed working copies."""
import json
import sys
from pathlib import Path

from part_exports import records


def catalogue(folder):
    grouped = {}
    for row in records(folder/'individual/catalogue.csv'):
        key = row['ID']
        item = grouped.setdefault(key, dict(name=row['Source'], region=row['Region'], parts=[]))
        item['parts'].append({k: row[k] for k in ('part', 'file', 'faces', 'span_mm', 'closed')})
    return grouped


def cases(folder):
    raw = {r['case']: r for r in records(folder/'shape-levels.csv') if r['percent'] == '100'}
    guarded = folder/'guarded'
    events = records(guarded/'guard-rays.csv')
    items = {}
    for row in records(guarded/'guard-fixed.csv'):
        if row['screen'] != 'True':
            continue
        key = row['case']
        hits = [r for r in events if r['case'] == key]
        items[key] = dict(summary=row, original=raw[key],
                          rays=sorted(hits, key=lambda x: -float(x['delta_mm'])))
    return items


def publish(folder):
    payload = dict(sources=catalogue(folder), cases=cases(folder))
    source = Path(__file__).with_name('shape_report.html').read_text(encoding='utf-8')
    encoded = json.dumps(payload, separators=(',', ':')).replace('</', '<\\/')
    (folder/'index.html').write_text(source.replace('PAYLOAD', encoded), encoding='utf-8')


if __name__ == '__main__':
    publish(Path(sys.argv[1]))
