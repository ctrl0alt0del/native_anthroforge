"""Local-only slice comparison of neutral reconstructions on the same base."""
import csv
import json
import sys
from pathlib import Path

from preset_detail import reconstructed
from preset_geometry import PRIMARY
from preset_study import read_case, search
from review import HERE, LABELS, encode


def table(folder, name, column):
    with (folder/('preset-'+name+'.csv')).open() as stream:
        return {(r['case'], r.get(column)): r for r in csv.DictReader(stream)}


def records(folder):
    rows = table(folder, 'results', 'method')
    rows.update(table(folder, 'geometry', 'method'))
    details = table(folder, 'detail', 'signal')
    rows.update({k: row for k, row in details.items() if k[1] == 'residual'})
    return rows


def result(fit, h, row, label):
    c = fit['b']+fit['direction']*h[:, None]
    return dict(top=encode(c), p95=float(row['p95']), label=label)


def model(row):
    index = int(row['index'])
    suffix = ' #'+str(index) if index > 0 else ''
    return row['model'].replace('_', ' ').title()+suffix


def variants(key, fit, rows):
    winners, _, bank = search(fit)
    proposals = {}
    for method, item in winners.items():
        row = rows[key, method]
        if (item.mode, item.index) != (row['model'], int(row['index'])):
            raise ValueError('Rerun study with the current bank')
        proposals[method] = result(fit, item.height, row, model(row))
    row = rows[key, None]
    winner = next(r for r in bank if r.mode == row['model'] and r.index == int(row['index']))
    proposals['geometry'] = result(fit, winner.height, row, model(row))
    restored = reconstructed(fit['thickness'], winners['32'].height)
    proposals['residual'] = result(fit, restored, rows[key, 'residual'], model(rows[key, '32']))
    return proposals


def assemble(root, folder):
    rows = records(folder)
    data = {}
    for key in PRIMARY:
        fit, (p, g) = read_case(root, key)
        code = key.split('FMA')[1]
        label = 'Sartorius' if code == '22354' else LABELS[code]
        data[key] = dict(name=label, target=encode(p), faces=encode(g), base=encode(fit['b']),
                         triangles=encode(fit['f']), variants=variants(key, fit, rows))
    return json.dumps(data, separators=(',', ':'))


def viewer(root, folder):
    html = (HERE/'preset_view.html').read_text(encoding='utf-8')
    js = [(HERE/file).read_text(encoding='utf-8') for file in ('slice.js', 'preset_view.js')]
    page = html.replace('LOGIC', '\n'.join(js)).replace('PAYLOAD', assemble(root, folder))
    (folder/'compare.html').write_text(page, encoding='utf-8')


if __name__ == '__main__':
    viewer(*map(Path, sys.argv[1:]))
