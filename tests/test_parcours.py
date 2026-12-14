from collections import Counter
import json
import unittest
from pathlib import Path
from run import compute
from support import read
from rapport import verify


class Parcours(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = compute()
        cls.events = read('data/events.csv')

    def test_population_et_grain(self):
        mart=self.out['mart']
        self.assertEqual(len(read('data/listings.csv')),200)
        self.assertEqual(len({(r['listing_id'],r['semaine']) for r in mart}),len(mart))
        self.assertEqual(len(mart),1600)
        self.assertEqual(len(self.out['semaines']),8)
        self.assertEqual(len({r['commune'] for r in self.out['cohortes']}),12)

    def test_temoin(self):
        observed={r['device']:(r['contacts'],r['vues']) for r in self.out['cohortes']
                  if r['commune']=='Sèvres' and r['secteur']=='Plomberie'}
        self.assertEqual(observed,{'Mobile':(15,500),'Ordinateur':(20,400)})

    def test_ordre_et_dedoublonnage(self):
        self.assertEqual(Counter(x['motif'] for x in self.out['rejets']),
                         {'Vue absente':1,'Clic antérieur à la vue':2})
        views=set()
        ctas=set()
        for e in sorted(self.events,key=lambda r:r['ts']):
            key=e['session_id'],e['listing_id']
            if e['event_type']=='vue':
                views.add(key)
            elif e['event_type'] in ('site','devis','appel') and key in views:
                ctas.add(key)
        self.assertEqual(sum(1 for s,f in views if s=='PARTAGE'),2)
        self.assertEqual(sum(r['vues'] for r in self.out['mart']),len(views))
        self.assertEqual(sum(r['contacts'] for r in self.out['mart']),len(ctas))

    def test_exports_du_modele(self):
        export=read('exports/tunnel.csv')
        self.assertEqual(sum(int(x['impressions']) for x in export),sum(e['event_type']=='impression' for e in self.events))
        for field in ('vues','contacts'):
            self.assertEqual(sum(int(x[field]) for x in export),sum(r[field] for r in self.out['mart']))
        self.assertEqual(sum(r['recus'] for r in self.out['mart']),len(read('data/crm_leads.csv')))
        model=json.loads(Path('powerbi/model.bim').read_text('utf-8'))['model']
        for table in model['tables']:
            columns={c['name'].casefold() for c in table.get('columns',[])}
            measures={m['name'].casefold() for m in table.get('measures',[])}
            self.assertFalse(columns & measures, 'Collision de noms dans '+table['name'])
        self.assertEqual(len(model['relationships']),6)
        verify('Parcours')
