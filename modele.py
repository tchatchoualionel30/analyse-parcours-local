"""Modèle tabulaire portable. Le paramètre Dossier désigne le dépôt extrait."""
import json
from pathlib import Path


def build(name, files, joins, measures):
    target = Path("powerbi")
    target.mkdir(exist_ok=True)
    types = dict(string='type text', int64='Int64.Type', double='type number', dateTime='type date')
    tables = []
    for table, (source, schema) in files.items():
        fields = [(x.split(':')[0], x.split(':')[1] if ':' in x else 'string')
                  for x in schema.split()]
        transform = ', '.join('{"'+col+'", '+types[ty]+'}' for col, ty in fields)
        script = [
            'let',
            f'    Source = Csv.Document(File.Contents(Dossier & "/{source}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
            '    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
            '    Donnees = Table.TransformColumnTypes(Entetes, {' + transform + '}, "en-US")',
            'in Donnees'
        ]
        (target / (table+'.pq')).write_text('\n'.join(script)+'\n', encoding='utf-8')
        tables.append(dict(name=table,
                           columns=[dict(name=k, sourceColumn=k, dataType=t) for k, t in fields],
                           partitions=[dict(name=table, mode='import', source=dict(type='m', expression=script))]))
    relations = [dict(name=f'Relation{i}',fromTable=a,fromColumn=k,toTable=b,toColumn=h,
                      crossFilteringBehavior='oneDirection') for i,(a,k,b,h) in enumerate(joins)]
    expr = dict(name='Dossier', kind='m', expression='"C:/demo" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]')
    tables[0]['measures'] = [dict(name=k, expression=e, formatString=f) for k,e,f in measures]
    payload = dict(name=name,compatibilityLevel=1600,model=dict(culture='fr-FR', tables=tables, relationships=relations, expressions=[expr]))
    (target/'model.bim').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (target/'mesures.dax').write_text('\n\n'.join(f'{k} = {e}' for k,e,_ in measures)+'\n',encoding='utf-8')
