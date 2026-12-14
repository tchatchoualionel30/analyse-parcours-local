"""Génération locale de parcours et mesure de l'engagement."""
from datetime import datetime, timedelta
from pathlib import Path
import json
import random
import sqlite3

from support import read, save, report, setup, tests
from modele import build
from rapport import generate as generate_pbip

START = datetime(2026, 9, 7, 9)
CALLS = ('appel', 'site', 'devis')


def generate():
    rng = random.Random(42)
    geo = json.loads(Path('data/communes.json').read_text('utf-8'))
    listings, events, leads = [], [], []
    for i in range(200):
        city = geo[i % 12]
        industry = ('Plomberie', 'Coiffure', 'Garage', 'Restaurant')[i // 12 % 4]
        listings.append(dict(listing_id=f'F{i+1:03}', code_insee=city['code'], commune=city['nom'],
                             secteur=industry, formule=rng.choice(['Base','Plus']),
                             completude=rng.randint(55,100)))
    save('data/listings.csv', listings)
    witness = [r for r in listings if r['commune']=='Sèvres' and r['secteur']=='Plomberie']

    def journey(listing, session, ts, device, engaged, seen=True):
        channel = rng.choice(['Recherche', 'Direct', 'Partenaire'])
        def event(kind, seconds):
            stamp = (ts+timedelta(seconds=seconds)).isoformat()
            events.append(dict(session_id=session, listing_id=listing, ts=stamp,
                               device=device, acquisition=channel, event_type=kind))
        event('impression', 0)
        if seen:
            event('vue', 4)
            if rng.random()<.05:
                event('vue', 5)
        if engaged:
            kind = rng.choice(CALLS)
            event(kind, 25)
            if rng.random()<.08:
                event(kind, 30)
            if kind=='devis' and rng.random()<.83:
                leads.append(dict(lead_id=f'D{len(leads)+1:04}', listing_id=listing,
                                  ts=(ts+timedelta(seconds=90)).isoformat(),
                                  type='devis', valide=int(rng.random()<.79)))

    for device, n, clicks in [('Mobile',500,15),('Ordinateur',400,20)]:
        chosen = set(rng.sample(range(n), clicks))
        for i in range(n):
            t = START+timedelta(days=i%56, seconds=rng.randrange(38000))
            journey(witness[(i//8)%len(witness)]['listing_id'], f'T{device[0]}{i}', t, device, i in chosen)
    for i,r in enumerate(listings):
        if r in witness:
            continue
        for w in range(8):
            for j in range(rng.randrange(9,18)):
                t = START + timedelta(days=7*w+rng.randrange(7), seconds=rng.randrange(40000))
                mobile = rng.random()<.59
                p = (.043 if mobile else .048) + (.012 if r['completude']>80 else 0)
                view = rng.random()<.77
                journey(r['listing_id'], f'J{i}-{w}-{j}', t,
                        'Mobile' if mobile else 'Ordinateur', view and rng.random()<p, view)
    for idx in (1,2):
        journey(listings[idx]['listing_id'],'PARTAGE',START,'Mobile',False)
    for idx,kind in enumerate(('appel','devis','site')):
        base=dict(session_id=f'INC-{idx}',listing_id=listings[idx]['listing_id'],
                  device='Mobile',acquisition='Direct')
        events.append(dict(**base,ts=START.isoformat(),event_type=kind))
        if idx:
            events.append(dict(**base,ts=(START+timedelta(minutes=1)).isoformat(),event_type='vue'))
    rng.shuffle(events)  # l'ordre d'arrivée n'est pas l'ordre de navigation
    save('data/events.csv',events)
    save('data/crm_leads.csv',leads)
    return geo


def compute():
    con = sqlite3.connect(':memory:')
    con.row_factory = sqlite3.Row
    for table in ('events','listings','crm_leads'):
        rows = read('data/'+table+'.csv')
        cols = list(rows[0])
        con.execute(f"CREATE TABLE {table} ({','.join(col+' TEXT' for col in cols)})")
        con.executemany(f"INSERT INTO {table} VALUES ({','.join('?'*len(cols))})",
                        (tuple(x.values()) for x in rows))
    con.executescript(Path('tunnel.sql').read_text('utf-8'))
    def query(view):
        return [dict(r) for r in con.execute('SELECT * FROM '+view)]
    result={name:query(name) for name in ('tunnel','rejets','mart','formulaires','cohortes','semaines')}
    con.close()
    return result


def semantic():
    build('Parcours', {
        'Tunnel': ('exports/tunnel.csv','listing_id semaine:dateTime device acquisition impressions:int64 vues:int64 contacts:int64'),
        'Fiches': ('data/listings.csv','listing_id code_insee commune secteur formule completude:int64'),
        'Semaines': ('exports/semaines.csv','semaine:dateTime'),
        'Anomalies': ('exports/rejets.csv','listing_id semaine:dateTime session_id device event_type motif'),
        'Formulaires': ('exports/formulaires.csv','listing_id semaine:dateTime recus:int64 valides:int64')
    }, [(fact,key,dim,key) for fact in ('Tunnel','Formulaires','Anomalies') for dim,key in
        [('Fiches','listing_id'),('Semaines','semaine')]], [
        ('Total impressions','SUM(Tunnel[impressions])','#,0'),
        ('Total vues','SUM(Tunnel[vues])','#,0'),
        ('Engagés','SUM(Tunnel[contacts])','#,0'),
        ('Taux de contact','IF([Total vues]>=50,DIVIDE([Engagés],[Total vues]))','0.0%'),
        ('Clics écartés','COUNTROWS(Anomalies) + 0','#,0'),
        ('Formulaires validés','IF(NOT(ISFILTERED(Tunnel[device]) || ISFILTERED(Tunnel[acquisition])), SUM(Formulaires[valides]))','#,0'),
        ('Taux de validation','DIVIDE([Formulaires validés],SUM(Formulaires[recus]))','0.0%')
    ])
    filters=[('Fiches.commune','Commune'),('Fiches.secteur','Activité')]
    generate_pbip('Parcours',[
        ('Réseau','Visibilité et contacts locaux',
         'Trafic simulé de huit semaines. Les taux sont masqués sous 50 vues. Choisir Sèvres et Plomberie pour retrouver le cas témoin.',
         filters,['Total impressions','Total vues','Engagés','Taux de contact','Formulaires validés'],[
             (24,222,602,255,'clusteredColumnChart','Taux de contact par commune',['Fiches.commune','Taux de contact']),
             (644,222,612,255,'clusteredColumnChart','Volumes par activité',['Fiches.secteur','Total vues','Engagés']),
             (24,492,1232,207,'tableEx','Trafic et formulaires reçus',['Fiches.commune','Fiches.secteur','Total vues','Engagés','Taux de contact','Formulaires validés','Taux de validation'])]),
        ('Appareils','Comparer mobile et ordinateur',
         'À Sèvres, en plomberie, les couples fiche-session engagés représentent 15 vues sur 500 sur mobile et 20 sur 400 sur ordinateur.',
         filters,['Total impressions','Total vues','Engagés','Taux de contact'],[
             (24,222,602,255,'clusteredColumnChart','Contact par appareil',['Tunnel.device','Taux de contact']),
             (644,222,612,255,'clusteredColumnChart','Contact par acquisition',['Tunnel.acquisition','Taux de contact']),
             (24,492,1232,207,'tableEx','Détail à périmètre identique',['Fiches.commune','Fiches.secteur','Tunnel.device','Total vues','Engagés','Taux de contact'])]),
        ('Qualité et test','Contrôler la mesure avant le test',
         'Le clic doit suivre une vue de la même fiche dans la même session. Le CRM ne distingue ni appareil ni acquisition.',
         filters,['Clics écartés','Formulaires validés','Taux de validation'],[
             (24,225,1232,195,'tableEx','Clics à examiner avec l’équipe mesure',['Anomalies.session_id','Anomalies.listing_id','Anomalies.device','Anomalies.event_type','Anomalies.motif']),
             (24,439,1232,70,'text','Une impression compte chaque affichage. Les vues et les contacts engagés comptent des couples distincts. Un clic sur le bouton d’appel ne prouve aucune conversation.',['18px']),
             (24,516,1232,82,'text','Proposition pour l’équipe produit. Tester un bouton fixe sur la moitié des sessions mobiles pendant quatre semaines, après vérification de la puissance statistique.',['18px']),
             (24,606,1232,83,'text','Exiger un gain de 1 point, un intervalle à 95 % excluant zéro et une validation des formulaires stable. Prévoir une clé de variante dans le CRM avant le test.',['18px'])])
    ],'#113D48')


def main():
    setup()
    geo = generate()
    out = compute()
    for name,rows in out.items():
        save('exports/'+name+'.csv', rows)
    semantic()
    report(dict(geo=geo, listings=read('data/listings.csv'), **{k:out[k] for k in ('tunnel','formulaires','rejets')}),
           'Du clic à la prise de contact','Performance locale  /  7 septembre au 1er novembre 2026',
           ('#113d48','#007262','#ccf2df'),['Vue réseau','Écart par appareil','Test produit','Règles de calcul'])
    tests()


if __name__ == '__main__':
    main()
