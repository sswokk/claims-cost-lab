"""Rebuild the 2009 teaching extract from the original CMS DE-SynPUF Sample 1 archives.
Use pandas for the initial preparation step. The subsequent SQLite build runs offline.
"""
import argparse
from hashlib import sha256
from pathlib import Path
import json
import urllib.request
import zipfile
import pandas as pd

ROOT = Path(__file__).resolve().parent
BASE = 'https://www.cms.gov/research-statistics-data-and-systems/downloadable-public-use-files/synpufs/downloads/'
SOURCES = {
    'de1_0_2009_beneficiary_summary_file_sample_1.zip':'dff1853368d8279cd60efabd067ad518decd5f200475134e0b4d0408880bb379',
    'de1_0_2008_to_2010_inpatient_claims_sample_1.zip':'ac25124184d22863aff538607097d2d0c880d19f7d58f882f9d31129c492d893',
    'de1_0_2008_to_2010_outpatient_claims_sample_1.zip':'7c94a94c8c676511d0bbea2dae3e6511980bdb8e44003285a0619a7ef38f9495'
}
DX = [f'ICD9_DGNS_CD_{i}' for i in range(1,11)]
FIELDS = ['CLM_ID','DESYNPUF_ID','PRVDR_NUM','CLM_FROM_DT','CLM_THRU_DT','CLM_PMT_AMT','SEGMENT']

def fetch(folder, name):
    dest = folder/name
    if not dest.exists():
        print('Downloading',name,flush=True)
        with urllib.request.urlopen(BASE+name, timeout=150) as response:
            payload=response.read()
        if sha256(payload).hexdigest()!=SOURCES[name]:
            raise ValueError(f'Unexpected download for {name}. Check the CMS release.')
        dest.write_bytes(payload)
    if sha256(dest.read_bytes()).hexdigest()!=SOURCES[name]:
        raise ValueError(f'Archive mismatch for {name}.')
    return dest

def clean_claims(path,setting):
    counts=dict(source=0,missing_start=0,other_year=0,kept=0)
    parts=[]
    for raw in pd.read_csv(path, usecols=FIELDS+DX, keep_default_na=False, dtype=str, chunksize=50000):
        year=raw.CLM_FROM_DT.str[:4]
        counts['source']+=len(raw)
        counts['missing_start']+=int((year=='').sum())
        counts['other_year']+=int((~year.isin(['2009',''])).sum())
        part=raw.loc[year=='2009',FIELDS+DX].copy()
        counts['kept']+=len(part)
        parts.append(part)
    f=pd.concat(parts,ignore_index=True)
    assert f.SEGMENT.eq('1').all() and f.CLM_ID.is_unique
    assert not f[FIELDS].eq('').any().any()
    assert f.CLM_PMT_AMT.str.fullmatch(r'-?[0-9]+[.][0-9]{2}').all()
    paid=f.CLM_PMT_AMT.str.replace('.','',regex=False).astype('int64')
    start=pd.to_datetime(f.CLM_FROM_DT,format='%Y%m%d')
    end=pd.to_datetime(f.CLM_THRU_DT,format='%Y%m%d')
    assert (end>=start).all()
    c=pd.DataFrame(dict(claim_id=f.CLM_ID, member_id=f.DESYNPUF_ID, provider_id=f.PRVDR_NUM,
                        care_type=setting,start_date=start.dt.strftime('%Y-%m-%d'),
                        end_date=end.dt.strftime('%Y-%m-%d'),paid_cents=paid))
    # Store position as part of the key. An identical code may appear twice.
    rows=[]
    for i,col in enumerate(DX,1):
        valid=f[col].ne('')
        rows.append(pd.DataFrame(dict(claim_id=f.loc[valid,'CLM_ID'],slot=i,
                                      dx_code=f.loc[valid,col])))
    return c,pd.concat(rows,ignore_index=True),counts

def prepare(folder):
    folder.mkdir(parents=True,exist_ok=True)
    bene,ip,op=[fetch(folder,n) for n in SOURCES]
    b=pd.read_csv(bene,dtype=str,keep_default_na=False,usecols=['DESYNPUF_ID','BENE_BIRTH_DT'])
    assert b.DESYNPUF_ID.is_unique and b.BENE_BIRTH_DT.str.len().eq(8).all()
    age=2009-b.BENE_BIRTH_DT.str[:4].astype(int)
    members=pd.DataFrame(dict(member_id=b.DESYNPUF_ID,age_band=pd.cut(
        age,bins=[-1,64,74,84,130],labels=['Under 65','65-74','75-84','85+'])))
    assert members.age_band.notna().all()
    a,dx_a,ia=clean_claims(ip,'Inpatient')
    o,dx_o,oa=clean_claims(op,'Outpatient')
    c=pd.concat([a,o],ignore_index=True).sort_values('claim_id')
    assert c.claim_id.is_unique and c.member_id.isin(members.member_id).all()
    dx=pd.concat([dx_a,dx_o],ignore_index=True).sort_values(['claim_id','slot'])
    tables={'beneficiaries':members.sort_values('member_id'),
            'providers':c[['provider_id']].drop_duplicates().sort_values('provider_id'),
            'diagnoses':dx[['dx_code']].drop_duplicates().sort_values('dx_code'),
            'claims':c,'claim_diagnoses':dx}
    out=ROOT/'data'
    meta=dict(year=2009,source_files={BASE+k:v for k,v in SOURCES.items()},flow={'Inpatient':ia,'Outpatient':oa},
              rows={k:len(d) for k,d in tables.items()},paid_cents=int(c.paid_cents.sum()),
              negative=int((c.paid_cents<0).sum()),zero=int((c.paid_cents==0).sum()),
              no_claims=len(members)-c.member_id.nunique(),missing_primary=len(c)-int((dx.slot==1).sum()),
              rows_sha256={})
    with zipfile.ZipFile(out/'cms_2009.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for key,d in tables.items():
            payload=d.to_csv(index=False,lineterminator='\n').encode('utf-8')
            meta['rows_sha256'][key]=sha256(payload).hexdigest()
            z.writestr(key+'.csv',payload)
    (out/'manifest.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(meta,indent=2))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw',type=Path,default=ROOT/'raw')
    prepare(parser.parse_args().raw)
