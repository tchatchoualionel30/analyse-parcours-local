const all='Ensemble', state={commune:all,secteur:all,canal:all,semaine:all};
const listings=Object.fromEntries(D.listings.map(x=>[x.listing_id,x]));
const rows=D.tunnel.map(x=>({...listings[x.listing_id],...x}));
const matching=(r,key)=>state[key]===all||r[key]===state[key];
function split(a){
 const m=a.filter(r=>r.device==='Mobile'),d=a.filter(r=>r.device==='Ordinateur');
 const mv=sum(m,'vues'),dv=sum(d,'vues'),mc=sum(m,'contacts'),dc=sum(d,'contacts');
 const delta=mv&&dv?100*(mc/mv-dc/dv):null;
 return {mv,dv,mc,dc,delta,label:Math.min(mv,dv)<50?'Volume faible':fmt(delta,1)+' pt'};
}
function wilson(x,n){
 if(n<50)return 'Volume faible';
 const z=1.96,p=x/n,q=z*z/n,h=z*Math.sqrt((p*(1-p)+q/4)/n),b=p+q/2;
 return pct(b-h,1+q)+' – '+pct(b+h,1+q)
}
function witness(){Object.assign(state,{commune:'Sèvres',secteur:'Plomberie',canal:all,semaine:all});go(1)}
function map(points){
 const labels=['end','end','end','end','end','end','end','start','end','end','start','end'];
 return '<figure><svg viewBox="0 0 540 325" role="img" aria-label="Centres communaux géolocalisés"><defs><pattern id="dots" width="12" height="12" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#c6d9d4"/></pattern></defs><rect width="540" height="325" fill="#f3f8f6" rx="12"/><rect width="540" height="325" fill="url(#dots)"/>'+
 points.map((p,i)=>{
 let [lon,lat]=p.centre.coordinates,x=155+(lon-2.18)*1800,y=28+(48.932-lat)*1420;
 let sign=lon>2.26?1:-1,dy=p.nom==='Bagneux'?8:p.nom==='Montrouge'?-6:0;
 let fill=p.vues<50?'#99a8ac':p.taux>=.05?'#007262':'#bd592b';
 let label=p.vues<50?'n<50':pct(p.contacts,p.vues);
 return '<g style="cursor:pointer" onclick="set(\'commune\',\''+p.nom+'\')"><title>'+p.nom+' — '+p.contacts+' / '+p.vues+'</title><circle cx="'+x+'" cy="'+y+'" r="'+(5+Math.sqrt(p.vues)/10)+'" stroke="white" stroke-width="2" fill="'+fill+'"/><text x="'+(x+sign*14)+'" y="'+(y+4+dy)+'" font-size="12" font-weight="550" text-anchor="'+(sign===1?'start':'end')+'" fill="#214044">'+p.nom+' '+label+'</text></g>'
 }).join('')+'</svg><figcaption class="small">Cliquer sur un point pour filtrer. En vert dès 5 %, en orange sous 5 %. Moins de 50 vues en gris. Centres issus de l’API Géo.</figcaption></figure>'
}
function draw(){
 const common=r=>matching(listings[r.listing_id],'commune')&&matching(listings[r.listing_id],'secteur')&&matching(r,'semaine');
 const a=rows.filter(r=>common(r)&&(state.canal===all||r.acquisition===state.canal));
 const crm=D.formulaires.filter(common), rejs=D.rejets.filter(r=>common(r)&&(state.canal===all||r.acquisition===state.canal));
 const views=sum(a,'vues'),eng=sum(a,'contacts'),imp=sum(a,'impressions'),rec=sum(crm,'recus'),val=sum(crm,'valides'),s=split(a);
 const bypass=state.canal!==all;
 exported=a;
 $('filters').innerHTML=select('commune','Commune',[all,...uniq(rows,'commune')])+select('secteur','Activité',[all,...uniq(rows,'secteur')])+select('canal','Acquisition',[all,...uniq(rows,'acquisition')])+select('semaine','Semaine du',[all,...uniq(rows,'semaine')])+'<div class="grow">'+btn('Tout afficher',"Object.keys(state).forEach(k=>state[k]=all);render()")+' '+btn('Voir le cas de Sèvres','witness()','primary')+'</div>';
 const summary=kpis(['Engagement',views>=50?pct(eng,views):'N/D',views>=50?'Après consultation':'Moins de 50 vues'],['Impressions',fmt(imp),'Affichages de fiches'],['Vues de fiches',fmt(views),'Couples fiche et session'],['Contacts engagés',fmt(eng),'Au moins un clic après la vue'],['Devis validés',bypass?'N/D':fmt(val),bypass?'Canal absent du CRM':fmt(rec)+' reçus, '+pct(val,rec)+' valides']);
 const segments=uniq(a,'commune').flatMap(c=>uniq(a,'secteur').map(t=>({commune:c,secteur:t,...split(a.filter(r=>r.commune===c&&r.secteur===t))}))).filter(r=>r.mv+r.dv).sort((a,b)=>(a.delta??100)-(b.delta??100));
 const eligible=segments.filter(r=>Math.min(r.mv,r.dv)>=50);
 if(page===0){
 const points=D.geo.filter(p=>state.commune===all||state.commune===p.nom).map(p=>{let b=a.filter(r=>r.commune===p.nom),v=sum(b,'vues'),c=sum(b,'contacts');return {...p,vues:v,contacts:c,taux:c/v}});
 $('view').innerHTML=summary+grid(box('Engagement par commune','Taux de contact après consultation, sur le périmètre sélectionné.',map(points)),box('Où comparer les appareils ?','Les plus grands écarts défavorables au mobile apparaissent en premier. Minimum de 50 vues par appareil.',table(['Commune','Activité','Vues','Écart'],eligible.slice(0,6).map(x=>[btn(x.commune,"state.commune='"+x.commune+"';state.secteur='"+x.secteur+"';go(1)",'link'),x.secteur,fmt(x.mv+x.dv),tag(x.label,x.delta<0?'alert':'ok')]))+'<div class="tools">'+btn('Comparer les appareils','go(1)','primary')+btn('Exporter les segments',"download('tunnel',exported)")+'</div>'));
 }else if(page===1){
 let chart=(name,n,d,color)=>bar(name,n,Math.max(d*.12,n),d>=50?pct(n,d):'N/D',color)+'<p class="small">'+fmt(n)+' contacts sur '+fmt(d)+' vues. Intervalle à 95 % : '+wilson(n,d)+'.</p>';
 $('view').innerHTML=summary+notice('<b>Mobile moins ordinateur : '+s.label+'.</b> Vérifier le détail par activité avant de lancer un test.',btn('Préparer le test','go(2)','primary'))+grid(box('Même sélection, deux appareils','Les barres sont graduées de 0 à 12 %. Les intervalles de Wilson sont indicatifs.',chart('Mobile',s.mc,s.mv,'#007262')+chart('Ordinateur',s.dc,s.dv,'#365493')),box('Acquisition','Part des vues suivies d’un contact.',table(['Canal','Vues','Clics uniques','Taux'],uniq(a,'acquisition').map(c=>{let b=a.filter(r=>r.acquisition===c),v=sum(b,'vues'),n=sum(b,'contacts');return[c,v,n,v>=50?pct(n,v):'Volume faible']}))))+box('Comparaisons à commune et activité identiques','Les numérateurs comptent les couples ayant cliqué.',table(['Commune','Activité','Mobile','Ordinateur','Écart'],segments.map(x=>[x.commune,x.secteur,x.mc+' / '+x.mv,x.dc+' / '+x.dv,x.label])));
 }else if(page===2){
 $('view').innerHTML=notice('<b>'+state.commune+' / '+state.secteur+'</b> — '+s.label+'. '+(Math.min(s.mv,s.dv)<50?'Élargir la période avant de tester.':s.delta>=0?'Le mobile ne présente pas de retard sur ce périmètre.':'Tester la visibilité du bouton sur mobile.'))+grid(box('Expérience proposée','Responsable produit mobile avec l’équipe mesure.','<ol><li>Contrôler la chronologie des clics et le fonctionnement du bouton.</li><li>Répartir aléatoirement les sessions mobiles en deux groupes stables à parts égales. Comparer le bouton actuel à un bouton fixe.</li><li>Prévoir quatre semaines complètes. Dimensionner le trafic avant ouverture et ne pas conclure si le volume est insuffisant.</li><li>Retenir la variante si le gain atteint 1 point, que son intervalle à 95 % exclut zéro et que les formulaires valides ne reculent pas. Ajouter une clé de variante au CRM avant le test.</li></ol>'),box('Anomalies à vérifier','Les clics sans vue préalable sont exclus du calcul. Les transmettre à l’équipe mesure.',table(['Fiche','Session','Motif'],rejs.map(r=>[r.listing_id,r.session_id,r.motif]))));
 }else{
 $('view').innerHTML=grid(box('Du trafic aux contacts','Périmètre fictif de huit semaines.','<h3>Visibilité et engagement</h3><p>Une impression est un affichage. Plusieurs vues de la même fiche dans une session valent une vue. Un clic sur le site, le bouton d’appel ou le devis après la première vue suffit à engager ce couple.</p><h3>Limites</h3><p>Un clic d’appel ne mesure pas une conversation. Les sessions peuvent concerner plusieurs fiches, ce qui limite l’interprétation des intervalles. Aucun lien causal ne découle de cet écart.</p>'),box('Formulaires et filtres','Les données de géographie sont les seules données publiques.','<h3>CRM indépendant</h3><p>La validation porte sur les formulaires reçus, au grain fiche et semaine. Tout filtre par acquisition rend le résultat indisponible.</p><h3>Seuil de lecture</h3><p>Moins de 50 vues rendent un taux trop instable pour le classement. Le seuil de 5 % sert à lire la carte et ne constitue pas un objectif commercial.</p>'));
 }
}
