"""Build either SQLite or an empty MySQL 8 schema and run the same SQL in both."""
from pathlib import Path
import argparse
import csv
from getpass import getpass
from hashlib import sha256
import io
import itertools
import json
import os
import sqlite3
import zipfile
from contextlib import closing

ROOT = Path(__file__).resolve().parent
DB = ROOT/'work/claims.db'
META = json.loads((ROOT/'data/manifest.json').read_text(encoding='utf-8'))
TABLES = ['beneficiaries','providers','diagnoses','claims','claim_diagnoses']
QUERIES = sorted((ROOT/'sql').glob('[0-9][0-9]_*.sql'))[1:]


def query_text(path):
    lines = path.read_text(encoding='utf-8').splitlines()
    return '\n'.join(s for s in lines if not s.lstrip().startswith('--')).strip().removesuffix(';')


def connect_mysql():
    import mysql.connector
    return mysql.connector.connect(
        host=os.getenv('MYSQL_HOST','127.0.0.1'), port=int(os.getenv('MYSQL_PORT','3306')),
        user=os.environ.get('MYSQL_USER') or input('MySQL user > '),
        password=getpass('MySQL password > '), database=os.getenv('MYSQL_DATABASE','claims_lab'),
        use_pure=True, connection_timeout=30)


def load_table(cur, archive, table, mysql):
    # Read in table order so every referenced row already exists.
    payload=archive.read(table+'.csv')
    if sha256(payload).hexdigest()!=META['rows_sha256'][table]:
        raise ValueError('Unexpected CSV content in '+table)
    reader=csv.reader(io.TextIOWrapper(io.BytesIO(payload),encoding='utf-8',newline=''))
    header=next(reader)
    token='%s' if mysql else '?'
    stmt='INSERT INTO '+table+' VALUES ('+', '.join([token]*len(header))+')'
    count=0
    while batch:=list(itertools.islice(reader,4000)):
        cur.executemany(stmt,batch)
        count+=len(batch)
    if count!=META['rows'][table]:
        raise ValueError('Unexpected row count for '+table)
    print(f'Loaded {table} ({count:,})',flush=True)


def setup(db,mysql=False):
    with closing(db.cursor()) as cur:
        if mysql:
            cur.execute('SHOW TABLES')
            if cur.fetchall():
                raise ValueError('Use an empty MySQL schema. This loader never drops tables.')
        else:
            cur.execute('PRAGMA foreign_keys = ON')
            cur.execute('PRAGMA cache_size = -98304')
        schema=query_text(ROOT/'sql/00_schema.sql')
        if mysql:
            schema=schema.replace('CREATE VIEW','CREATE SQL SECURITY INVOKER VIEW')
        for statement in schema.split(';'):
            if statement.strip():
                cur.execute(statement)
        with zipfile.ZipFile(ROOT/'data/cms_2009.zip') as z:
            for table in TABLES:
                load_table(cur,z,table,mysql)
        db.commit()
        cur.execute('SELECT COUNT(*),SUM(paid_cents) FROM claim_facts')
        n,cents=cur.fetchone()
        if (int(n),int(cents)) != (META['rows']['claims'],META['paid_cents']):
            raise ValueError('The first-diagnosis join changed the source counts or total.')
        print('Claim count and net payment reconciled.')


def export(db,folder):
    folder.mkdir(parents=True,exist_ok=True)
    for path in QUERIES:
        with closing(db.cursor()) as cur:
            cur.execute(query_text(path))
            with (folder/(path.stem+'.csv')).open('w',newline='',encoding='utf-8') as handle:
                writer=csv.writer(handle,lineterminator='\n')
                writer.writerow([col[0] for col in cur.description])
                while rows:=cur.fetchmany(5000):
                    writer.writerows(rows)
        print('Exported',path.stem,flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mysql',action='store_true',help='Use an empty MySQL 8 schema named claims_lab.')
    parser.add_argument('--refresh',action='store_true',help='Run the analyses against an existing project database.')
    args=parser.parse_args()
    if not args.refresh and not (ROOT/'data/cms_2009.zip').is_file():
        parser.error('Run python prepare.py first to build the CMS extract. See README.md.')
    DB.parent.mkdir(exist_ok=True)
    if args.mysql:
        with closing(connect_mysql()) as db:
            if not args.refresh:
                setup(db,True)
            export(db,ROOT/'work/mysql_results')
        return
    if not args.refresh and DB.exists():
        parser.error('Database exists. Run python build.py --refresh to recalculate the queries.')
    if args.refresh and not DB.exists():
        parser.error('Run python build.py first.')
    if not args.refresh:
        pending=DB.with_suffix('.building')
        if pending.exists():
            parser.error('Partial build detected. Move work/claims.building aside before retrying.')
        with closing(sqlite3.connect(pending)) as db:
            setup(db)
        pending.rename(DB)
    with closing(sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)) as db:
        export(db,ROOT/'results')
        from dashboard import generate
        generate(db)
    from make_powerbi import generate_powerbi
    generate_powerbi()
    print('Ready. Open docs/index.html or the Power BI project in powerbi/.')


if __name__=='__main__':
    main()
