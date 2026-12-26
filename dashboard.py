"""Embed aggregate results, the SQL library and an in-memory SQLite practice lab."""
from pathlib import Path
import base64
import csv
import json
import sqlite3

ROOT=Path(__file__).resolve().parent
TITLES=['Monthly payments','Top providers','Care setting mix','Repeat claimants','Monthly change',
        'First diagnosis','High payments','Cumulative totals','Members without claims',
        'Duplicate check','Age and setting','Join audit']


def generate(db):
    queries=[]
    for path,label in zip(sorted((ROOT/'sql').glob('[0-9][0-9]_*.sql'))[1:],TITLES,strict=True):
        with (ROOT/'results'/(path.stem+'.csv')).open(encoding='utf-8') as handle:
            rows=list(csv.reader(handle))
        preview=rows[1:13]
        if path.stem.startswith('07'):
            for r in preview:
                r[0]='…'+r[0][-5:]
        queries.append(dict(title=label,sql=path.read_text(encoding='utf-8'),header=rows[0],
                            preview=preview,size=len(rows)-1))
    with (ROOT/'results/11_age_mix.csv').open(encoding='utf-8') as handle:
        cube=[[m,s,a,int(n),int(c),int(neg),int(z)] for m,s,a,n,c,neg,z in list(csv.reader(handle))[1:]]
    meta=json.loads((ROOT/'data/manifest.json').read_text(encoding='utf-8'))
    payload={'queries':queries,'cube':cube,'meta':meta}
    assert len(cube)==96 and sum(r[4] for r in cube)==meta['paid_cents']
    assert db.execute('SELECT COUNT(*) FROM claims').fetchone()[0]==meta['rows']['claims']
    html=(ROOT/'dashboard_template.html').read_text(encoding='utf-8')
    for name,body in {'PAYLOAD':json.dumps(payload,ensure_ascii=True,separators=(',',':')),
                      'ENGINE':json.dumps((ROOT/'vendor/sql-wasm.js').read_text(encoding='utf-8')),
                      'WASM':json.dumps(base64.b64encode((ROOT/'vendor/sql-wasm.wasm').read_bytes()).decode()),
                      'LICENSE':json.dumps((ROOT/'vendor/LICENSE').read_text(encoding='utf-8'))}.items():
        assert html.count('__'+name+'__')==1
        html=html.replace('__'+name+'__',body.replace('<',r'\u003c'))
    (ROOT/'docs').mkdir(exist_ok=True)
    (ROOT/'docs'/'index.html').write_text(html, encoding='utf-8')


if __name__=='__main__':
    from contextlib import closing
    with closing(sqlite3.connect((ROOT/'work/claims.db').as_uri()+'?mode=ro',uri=True)) as db:
        generate(db)
