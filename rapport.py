"""Construction locale PBIP / PBIR et contrôle de cohérence hors Power BI."""
import base64
import csv
import hashlib
import json
from pathlib import Path
import uuid
import zlib

BASE = 'https://developer.microsoft.com/json-schemas/fabric/'
ROOT = Path('powerbi')
SCHEMAS = {
    'pbip': 'pbip/pbipProperties/1.0.0',
    'pbir': 'item/report/definitionProperties/2.0.0',
    'pbism': 'item/semanticModel/definitionProperties/1.0.0',
    'platform': 'gitIntegration/platformProperties/2.0.0',
    'version': 'item/report/definition/versionMetadata/1.0.0',
    'report': 'item/report/definition/report/3.3.0',
    'pages': 'item/report/definition/pagesMetadata/1.1.0',
    'page': 'item/report/definition/page/2.1.0',
    'visual': 'item/report/definition/visualContainer/2.9.0',
}


def write(path, schema, **fields):
    path.parent.mkdir(parents=True,exist_ok=True)
    obj={'$schema': BASE+SCHEMAS[schema]+'/schema.json',**fields}
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def load(path):
    return json.loads(path.read_text('utf-8'))


def identifier(value):
    return hashlib.sha256(value.encode()).hexdigest()[:20]


def guid(name):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,name))


def lit(v):
    return dict(expr=dict(Literal=dict(Value=v)))


def color(code):
    return dict(solid=dict(color=lit("'"+code+"'")))


def pack(path):
    """Le projet s'actualise sans connexion ni chemin de poste."""
    stream=zlib.compressobj(9,zlib.DEFLATED,-15)
    payload=stream.compress(path.read_bytes())+stream.flush()
    if zlib.decompress(payload,-15)!=path.read_bytes():
        raise ValueError('Compression invalide')
    txt=base64.b64encode(payload).decode('ascii')
    return ','.join('"'+txt[i:i+10000]+'"' for i in range(0,len(txt),10000))


def generate(name, pages, ink):
    model_path=ROOT/(name+'.SemanticModel')
    report=ROOT/(name+'.Report')
    definition=report/'definition'
    write(ROOT/(name+'.pbip'),'pbip',version='1.0',
          artifacts=[dict(report=dict(path=report.name))],settings=dict(enableAutoRecovery=True))
    for folder,kind in [(model_path,'SemanticModel'),(report,'Report')]:
        write(folder/'.platform','platform',metadata=dict(type=kind,displayName=name),
              config=dict(version='2.0',logicalId=guid(name+kind)))
    write(model_path/'definition.pbism','pbism',version='1.0',settings={})
    write(report/'definition.pbir','pbir',version='4.0',
          datasetReference=dict(byPath=dict(path='../'+model_path.name)))
    write(definition/'version.json','version',version='2.0.0')
    write(definition/'report.json','report',themeCollection={},
          settings=dict(useStylableVisualContainerHeader=True,defaultDrillFilterOtherVisuals=True,
                        useEnhancedTooltips=True,exportDataMode='AllowSummarized'))
    data=load(ROOT/'model.bim')
    model=data['model']
    model.pop('expressions',None)
    model.update(sourceQueryCulture='fr-FR',defaultPowerBIDataSourceVersion='powerBI_V3')
    props={}
    for table in model['tables']:
        t=table['name']
        table['lineageTag']=guid(name+t)
        for field in table['columns']:
            field.update(summarizeBy='none',lineageTag=guid(name+t+field['name']))
            if field['dataType']=='dateTime':
                field['formatString']='dd/MM/yyyy'
            props[t+'.'+field['name']]=(t,field['name'],'Column')
        for field in table.get('measures',[]):
            field['lineageTag']=guid(name+t+field['name'])
            props[field['name']]=(t,field['name'],'Measure')
        script=table['partitions'][0]['source']['expression']
        path=Path(script[1].split('Dossier & "/')[1].split('"')[0])
        literal=pack(path)
        script[1]='    Source = Csv.Document(Binary.Decompress(Binary.FromText(Text.Combine({'+literal+'}), BinaryEncoding.Base64), Compression.Deflate), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),'
        # Une cellule vide est nulle avant conversion date/nombre.
        script.insert(3,'    Nulls = Table.ReplaceValue(Entetes, "", null, Replacer.ReplaceValue, Table.ColumnNames(Entetes)),')
        script[4]=script[4].replace('(Entetes,','(Nulls,')
    (model_path/'model.bim').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

    def projection(key,active=False):
        entity,field,kind=props[key]
        p=dict(field={kind:{'Expression':{'SourceRef':{'Entity':entity}},'Property':field}},
               queryRef=entity+'.'+field,nativeQueryRef=field)
        if active:
            p['active']=True
        return p

    def chart(kind,title,fields):
        background=[dict(properties=dict(show=lit('true'),color=color('#FFFFFF'),transparency=lit('0D')))]
        items=dict(background=background)
        if kind=='text':
            paragraphs=[dict(textRuns=[dict(value=title,textStyle=dict(fontFamily='Segoe UI',fontSize=fields[0],color=ink))],
                             horizontalTextAlignment='left')]
            return dict(visualType='textbox',
                        objects=dict(general=[dict(properties=dict(paragraphs=paragraphs))]),
                        visualContainerObjects=dict(background=[dict(properties=dict(show=lit('false')))]))
        if kind=='slicer':
            return dict(visualType=kind,query=dict(queryState={'Values':dict(projections=[projection(fields[0])])}),
                        visualContainerObjects=items,
                        objects=dict(data=[dict(properties=dict(mode=lit("'Dropdown'")))],
                                     header=[dict(properties=dict(show=lit('true'),text=lit("'"+title+"'")))]))
        if kind=='cardVisual':
            return dict(visualType=kind,query=dict(queryState={'Data':dict(projections=[projection(title)])}),
                        visualContainerObjects=items)
        items['title']=[dict(properties=dict(show=lit('true'),text=lit("'"+title.replace("'","''")+"'"),
                                              fontSize=lit('13D'),fontColor=color(ink)))]
        if kind=='tableEx':
            state={'Values':dict(projections=[projection(k) for k in fields])}
        else:
            state={'Category':dict(projections=[projection(fields[0],True)]),
                   'Y':dict(projections=[projection(k) for k in fields[1:]])}
        return dict(visualType=kind,query=dict(queryState=state),visualContainerObjects=items)

    page_ids=[]
    for i,(label,heading,tip,filters,cards,visuals) in enumerate(pages):
        pid=identifier(name+'page'+str(i))
        page_ids.append(pid)
        page_dir=definition/'pages'/pid
        write(page_dir/'page.json','page',name=pid,displayName=label,displayOption='FitToPage',
              width=1280,height=720,objects=dict(background=[dict(properties=dict(
                  color=color('#F2F5F7'),transparency=lit('0D')))]))
        objects=[(24,14,750,48,'text',heading,['25px']),
                 (24,65,1232,40,'text',tip,['15px'])]
        for j,(field,title) in enumerate(filters):
            objects.append((786+j*240,8,232,57,'slicer',title,[field]))
        if cards:
            width=1248//len(cards)
            objects.extend((24+j*width,112,width-16,95,'cardVisual',k,[]) for j,k in enumerate(cards))
        objects.extend(visuals)
        for j,(x,y,width,height,kind,title,fields) in enumerate(objects,1):
            vid=identifier(pid+'v'+str(j))
            write(page_dir/'visuals'/vid/'visual.json','visual',name=vid,
                  position=dict(x=x,y=y,width=width,height=height,z=j*100,tabOrder=j*100),
                  visual=chart(kind,title,fields))
    write(definition/'pages/pages.json','pages',pageOrder=page_ids,activePageName=page_ids[0])


def verify(name):
    """Valide les fichiers liés, références, grains et contenus des partitions."""
    project=load(ROOT/(name+'.pbip'))
    report=ROOT/project['artifacts'][0]['report']['path']
    model_path=report/load(report/'definition.pbir')['datasetReference']['byPath']['path']
    load(model_path/'definition.pbism')
    model=load(model_path/'model.bim')['model']
    properties=set()
    rows={}
    for t in model['tables']:
        entity=t['name']
        for field in t['columns']:
            properties.add(('Column',entity,field['name']))
        for field in t.get('measures',[]):
            properties.add(('Measure',entity,field['name']))
        source=t['partitions'][0]['source']['expression'][1]
        literal=source.split('Text.Combine({')[1].split('})')[0]
        blob=zlib.decompress(base64.b64decode(literal.replace('"','').replace(',','')),-15)
        script=(ROOT/(entity+'.pq')).read_text('utf-8')
        original=Path(script.split('Dossier & "/')[1].split('"')[0]).read_bytes()
        assert blob==original
        parsed=csv.DictReader(blob.decode('utf-8-sig').splitlines())
        assert all(c['sourceColumn'] in parsed.fieldnames for c in t['columns'])
        rows[entity]=list(parsed)
    for r in model['relationships']:
        keys=[x[r['toColumn']] for x in rows[r['toTable']]]
        assert len(keys)==len(set(keys))
        assert {x[r['fromColumn']] for x in rows[r['fromTable']]}.issubset(keys)
    definition=report/'definition'
    load(definition/'report.json')
    load(definition/'version.json')
    pages=load(definition/'pages/pages.json')
    assert pages['activePageName'] in pages['pageOrder']
    for pid in pages['pageOrder']:
        folder=definition/'pages'/pid
        page=load(folder/'page.json')
        assert page['name']==pid
        boxes=[]
        for path in folder.glob('visuals/*/visual.json'):
            vis=load(path)
            assert vis['name']==path.parent.name
            a=vis['position']
            x,y=a['x'],a['y']
            end=x+a['width'], y+a['height']
            assert x>=0 and y>=0 and end[0]<=page['width'] and end[1]<=page['height']
            for x1,y1,x2,y2 in boxes:
                assert x>=x2 or y>=y2 or end[0]<=x1 or end[1]<=y1
            boxes.append((x,y,*end))
            for q in vis['visual'].get('query',{}).get('queryState',{}).values():
                for p in q['projections']:
                    kind,ref=next(iter(p['field'].items()))
                    assert (kind,ref['Expression']['SourceRef']['Entity'],ref['Property']) in properties
        assert len(boxes)>=3

