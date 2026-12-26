"""Run with python -m unittest discover -s tests -v from the project root."""
from contextlib import closing
from decimal import Decimal as D
import unittest
import sqlite3
import csv
import json
import zipfile
from hashlib import sha256

from build import ROOT,DB,META,QUERIES,query_text
from make_powerbi import m_source

def export(n):
    with (ROOT/'results'/(QUERIES[n-1].stem+'.csv')).open(encoding='utf-8') as handle:
        return list(csv.DictReader(handle))


class Reports(unittest.TestCase):
    def test_integrity(self):
        with zipfile.ZipFile(ROOT/'data/cms_2009.zip') as z:
            for t,digest in META['rows_sha256'].items():
                self.assertEqual(sha256(z.read(t+'.csv')).hexdigest(),digest)
        for stats in META['flow'].values():
            self.assertEqual(stats['source'],stats['missing_start']+stats['other_year']+stats['kept'])

    def test_cube_totals(self):
        rows=export(11)
        self.assertEqual(len({(r['service_month'],r['care_type'],r['age_band']) for r in rows}),96)
        self.assertEqual(sum(int(r['paid_cents']) for r in rows),33278260000)
        self.assertEqual(sum(int(r['claim_count']) for r in rows),347589)
        self.assertEqual(sum(int(r['zero_count']) for r in rows),12968)
        self.assertEqual(sum(int(r['negative_count']) for r in rows),1071)

    def test_mix(self):
        a,b=export(3)
        self.assertEqual((a['care_type'],a['claim_count'],D(a['pct_net'])),('Inpatient','25231',D('73.56')))
        self.assertEqual(D(a['net_usd'])+D(b['net_usd']),D('332782600'))

    def test_changes(self):
        last=None
        rows=export(5)
        self.assertEqual(len(rows),12)
        for i,r in enumerate(rows,1):
            self.assertEqual(r['service_month'],f'2009-{i:02}')
            if last is None:
                self.assertEqual(r['growth_pct'],'')
            else:
                change=D(r['net_usd'])-last
                self.assertEqual(change,D(r['delta_usd']))
                self.assertLessEqual(abs(change-D(r['volume_usd'])-D(r['mean_change_usd'])),D('0.01'))
            last=D(r['net_usd'])

    def test_running_totals(self):
        for r in export(3):
            years=[x for x in export(8) if x['care_type']==r['care_type']]
            self.assertEqual(len(years),12)
            self.assertEqual(D(years[-1]['cumulative_usd']),D(r['net_usd']))

    def test_top_ten(self):
        rows=export(2)
        self.assertEqual(len(rows),10)
        self.assertEqual(len(set(r['provider_id'] for r in rows)),10)
        amounts=[D(r['net_usd']) for r in rows]
        self.assertEqual(amounts,sorted(amounts, reverse=True))

    def test_first_diagnosis(self):
        rows=export(6)
        self.assertEqual(sum(int(r['claim_count']) for r in rows),347589)
        self.assertEqual(sum(D(r['net_usd']) for r in rows),D('332782600'))
        self.assertEqual(sum(int(r['claim_count']) for r in rows if r['primary_dx']=='Unknown'),20)

    def test_claimant_counts(self):
        rows=export(9)
        self.assertEqual(sum(int(r['roster_size']) for r in rows),114538)
        self.assertEqual(sum(int(r['without_included_claims']) for r in rows),40492)
        self.assertEqual(sum(int(r['members']) for r in export(4)),59893)

    def test_screen(self):
        rows=export(7)
        self.assertEqual(len(rows),15732)
        self.assertTrue(all(int(r['group_size'])>=30 and D(r['multiple'])>=3 and r['primary_dx']!='Unknown' for r in rows))
        self.assertEqual(export(10)[0]['candidate_groups'],'0')

    def test_join_audit(self):
        a,b,bad=export(12)
        self.assertEqual(a['row_count'],b['row_count'])
        self.assertEqual(D(a['net_usd']),D(b['net_usd']))
        self.assertGreater(D(bad['net_usd']),D(a['net_usd'])*6)

    def test_power_bi(self):
        p=ROOT/'powerbi'
        model=json.loads((p/'Claims.SemanticModel/model.bim').read_text(encoding='utf-8'))['model']['tables'][0]
        self.assertEqual(m_source(),'\n'.join(model['partitions'][0]['source']['expression']))
        names={x['name'] for x in model['columns']+model['measures']}
        visuals=list(p.rglob('visual.json'))
        self.assertEqual(len(visuals),9)
        for f in visuals:
            q=json.loads(f.read_text(encoding='utf-8'))['visual']['query']['queryState']
            for role in q.values():
                for item in role['projections']:
                    self.assertIn(item['nativeQueryRef'],names)

    def test_diagnostic_fixture(self):
        with closing(sqlite3.connect(':memory:')) as db, db:
            db.executescript(query_text(ROOT/'sql/00_schema.sql'))
            db.execute("INSERT INTO beneficiaries VALUES ('A','85+')")
            db.execute("INSERT INTO providers VALUES ('P')")
            db.executemany("INSERT INTO diagnoses VALUES (?)",[('001',),('002',)])
            db.executemany("INSERT INTO claims VALUES (?, 'A', 'P','Inpatient','2009-03-01','2009-03-02',10000)",[('X',),('Y',)])
            db.executemany("INSERT INTO claim_diagnoses VALUES ('X',?,?)",[(1,'001'),(2,'002')])
            self.assertEqual(db.execute("SELECT COUNT(*),SUM(paid_cents) FROM claim_facts").fetchone(),(2,20000))
            self.assertEqual(db.execute("SELECT primary_dx FROM claim_facts WHERE claim_id='Y'").fetchone()[0],'Unknown')


@unittest.skipUnless(DB.exists(),'Run python build.py to include full database checks')
class LiveSQL(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)
    @classmethod
    def tearDownClass(cls):
        cls.db.close()
    def test_references(self):
        self.assertIsNone(self.db.execute('PRAGMA foreign_key_check').fetchone())
        for table,n in META['rows'].items():
            self.assertEqual(self.db.execute('SELECT COUNT(*) FROM '+table).fetchone()[0],n)
    def test_dates_and_cash(self):
        self.assertEqual(self.db.execute('SELECT MIN(start_date),MAX(start_date),SUM(paid_cents) FROM claims').fetchone(),
                         ('2009-01-01','2009-12-31',33278260000))
    def test_sql_results(self):
        self.assertEqual(len(QUERIES),12)
        for path in QUERIES:
            with self.subTest(file=path.name):
                with (ROOT/'results'/(path.stem+'.csv')).open(encoding='utf-8') as f:
                    rows=list(csv.reader(f))
                cursor=self.db.execute(query_text(path))
                self.assertEqual([x[0] for x in cursor.description],rows[0])
                actual=[['' if c is None else str(c) for c in row] for row in cursor]
                self.assertEqual(actual,rows[1:])
