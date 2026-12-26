"""Build editable PBIP sources. Embed 96 aggregate rows so the file has no local path dependency."""
from pathlib import Path
import csv
import json

ROOT=Path(__file__).resolve().parent
BASE='https://developer.microsoft.com/json-schemas/fabric/'
REPORT='item/report/definition/'
P=ROOT/'powerbi'
M=P/'Claims.SemanticModel'
R=P/'Claims.Report'
PAGE='b801c7166213e49a83fb'
COLUMNS=['Month','Setting','Age band','Rows in group','Cents','Negative rows','Zero rows']
MEASURES={
    'Net payments':('DIVIDE(SUM(Claims[Cents]), 100)','$#,0.00;($#,0.00);$0.00'),
    'Claim count':('SUM(Claims[Rows in group])','#,0'),
    'Mean payment':('DIVIDE([Net payments], [Claim count])','$#,0.00;($#,0.00);$0.00'),
    'Zero payments':('SUM(Claims[Zero rows])','#,0'),
    'Negative payments':('SUM(Claims[Negative rows])','#,0'),
    'Zero or negative share':('DIVIDE([Zero payments] + [Negative payments], [Claim count])','0.0%')
}

def write(path, data, schema=None):
    path.parent.mkdir(exist_ok=True,parents=True)
    if schema:
        data={'$schema':BASE+schema+'/schema.json',**data}
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')


def m_source():
    with (ROOT/'results/11_age_mix.csv').open(encoding='utf-8') as handle:
        data=list(csv.reader(handle))[1:]
    rows=['{'+', '.join([json.dumps(x) for x in row[:3]]+row[3:])+'}' for row in data]
    cols='{'+', '.join(map(json.dumps,COLUMNS))+'}'
    types=['{'+json.dumps(n)+', '+('type text' if i<3 else 'Int64.Type')+'}' for i,n in enumerate(COLUMNS)]
    return ('let\n    Raw = #table('+cols+', {\n        '+',\n        '.join(rows)
            +'\n    }),\n    Typed = Table.TransformColumnTypes(Raw, {'+', '.join(types)+'})\nin\n    Typed')


def field(name):
    key='Measure' if name in MEASURES else 'Column'
    return {key:{'Expression':{'SourceRef':{'Entity':'Claims'}},'Property':name}}


def visual(idx,kind,title,rect,roles,sort=None):
    x,y,w,h=rect
    key=f'{idx:020x}'
    state={}
    for role,cols in roles.items():
        state[role]={'projections':[dict(field=field(n),queryRef='Claims.'+n,nativeQueryRef=n) for n in cols]}
    q={'queryState':state}
    if sort:
        q['sortDefinition']={'sort':[{'field':field(sort),'direction':'Ascending'}]}
    def literal(s):
        return {'expr':{'Literal':{'Value':s}}}
    props={'text':literal("'"+title+"'"),'show':literal('true'),'fontSize':literal('13D'),
           'bold':literal('true')}
    v={'visualType':kind,'query':q,'drillFilterOtherVisuals':True,
       'visualContainerObjects':{'title':[{'properties':props}]}}
    write(R/'definition/pages'/PAGE/'visuals'/key/'visual.json',
          dict(name=key,position=dict(x=x,y=y,width=w,height=h,z=idx*1000,tabOrder=idx),visual=v),
          REPORT+'visualContainer/2.1.0')


def generate_powerbi():
    write(P/'Claims.pbip',{'version':'1.0','artifacts':[{'report':{'path':R.name}}],
                            'settings':{'enableAutoRecovery':True}},'pbip/pbipProperties/1.0.0')
    write(M/'definition.pbism',{'version':'1.0','settings':{}},'item/semanticModel/definitionProperties/1.0.0')
    source=m_source()
    (P/'Aggregate.pq').write_text(source+'\n',encoding='utf-8')
    (P/'Measures.dax').write_text('\n\n'.join(k+' = '+v[0] for k,v in MEASURES.items())+'\n',encoding='utf-8')
    cols=[dict(name=c,dataType='string' if i<3 else 'int64',sourceColumn=c,
               summarizeBy='none' if i<3 else 'sum',isHidden=i>=3) for i,c in enumerate(COLUMNS)]
    table={'name':'Claims','columns':cols,
           'measures':[dict(name=n,expression=e,formatString=f) for n,(e,f) in MEASURES.items()],
           'partitions':[dict(name='Claims',mode='import',source=dict(type='m',expression=source.splitlines()))]}
    write(M/'model.bim',dict(name='Claims',compatibilityLevel=1600,model=dict(culture='en-US',
          defaultPowerBIDataSourceVersion='powerBI_V3',sourceQueryCulture='en-US',tables=[table],
          annotations=[dict(name='PBI_QueryOrder',value='["Claims"]')])))
    write(R/'definition.pbir',dict(version='4.0',datasetReference={'byPath':{'path':'../'+M.name}}),
          'item/report/definitionProperties/2.0.0')
    d=R/'definition'
    write(d/'version.json',dict(version='2.0.0'),REPORT+'versionMetadata/1.0.0')
    write(d/'report.json',dict(themeCollection={}),REPORT+'report/2.1.0')
    write(d/'pages/pages.json',dict(pageOrder=[PAGE],activePageName=PAGE),REPORT+'pagesMetadata/1.0.0')
    write(d/'pages'/PAGE/'page.json',dict(name=PAGE,displayName='2009 synthetic Medicare claims',
          displayOption='FitToPage',width=1280,height=800),REPORT+'page/2.0.0')
    for i,n in enumerate(('Net payments','Claim count','Mean payment','Zero or negative share')):
        visual(i+1,'card',n,(16+316*i,12,300,118),{'Values':[n]})
    visual(5,'slicer','Care setting',(16,146,216,143),{'Values':['Setting']})
    visual(6,'slicer','Age in 2009',(16,304,216,186),{'Values':['Age band']})
    visual(7,'columnChart','Net payments by start month  |  CMS synthetic sample 1',
           (246,146,1018,344),{'Category':['Month'],'Series':['Setting'],'Y':['Net payments']},'Month')
    visual(8,'clusteredBarChart','Claims by age and setting',
           (16,507,575,272),{'Category':['Age band'],'Series':['Setting'],'Y':['Claim count']})
    visual(9,'tableEx','Payments and nonpositive claims',
           (610,507,654,272),{'Values':['Setting','Claim count','Net payments','Mean payment','Zero payments','Negative payments']})
    print('Generated Power BI project from 11_age_mix.csv.')

if __name__=='__main__':
    generate_powerbi()
