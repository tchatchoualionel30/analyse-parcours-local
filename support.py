"""Entrées / sorties, contrat des CSV et construction du site autonome."""
from pathlib import Path
import csv
import json
import os
import unittest

ROOT = Path(__file__).resolve().parent


def setup():
    os.chdir(ROOT)
    for folder in ('data', 'exports', 'docs'):
        Path(folder).mkdir(exist_ok=True)


def save(path, rows):
    """Les clés du premier enregistrement donnent le contrat du fichier."""
    rows = list(rows)
    with open(path, 'w', newline='', encoding='utf-8-sig') as file:
        if rows:
            writer = csv.DictWriter(file, fieldnames=rows[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)


def read(path):
    with open(path, newline='', encoding='utf-8-sig') as file:
        return list(csv.DictReader(file))


def report(data, title, caption, colors, tabs):
    html = Path('web/base.html').read_text('utf-8')
    for key, value in {
        'TITLE': title, 'CAPTION': caption,
        'DARK': colors[0], 'ACCENT': colors[1], 'PALE': colors[2],
        'TABS': json.dumps(tabs, ensure_ascii=False),
        'SCRIPT': Path('web/app.js').read_text('utf-8'),
        'DATA': json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    }.items():
        html = html.replace('@@' + key + '@@', value)
    Path('index.html').write_text(html, encoding='utf-8')


def tests():
    suite = unittest.defaultTestLoader.discover('tests')
    with open('docs/tests.txt', 'w', encoding='utf-8') as file:
        result = unittest.TextTestRunner(stream=file, verbosity=2).run(suite)
    print(Path('docs/tests.txt').read_text('utf-8'))
    if not result.wasSuccessful() or result.testsRun == 0:
        raise SystemExit(1)
