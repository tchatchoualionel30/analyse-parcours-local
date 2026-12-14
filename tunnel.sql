CREATE UNIQUE INDEX fiches_id ON listings(listing_id);
CREATE UNIQUE INDEX leads_id ON crm_leads(lead_id);
CREATE INDEX chrono ON events(listing_id,session_id,ts);

-- Un seul couple fiche-session, attributs constants dans le générateur.
-- La semaine est celle du premier événement, même pour les revisites.
CREATE TABLE sessions AS
SELECT listing_id, session_id,
       date(min(ts), '-6 days', 'weekday 1') semaine,
       min(device) device, min(acquisition) acquisition,
       sum(event_type='impression') impressions,
       min(CASE WHEN event_type='vue' THEN ts END) premiere_vue,
       max(CASE WHEN event_type IN ('appel','site','devis') THEN ts END) dernier_cta
FROM events GROUP BY listing_id,session_id;

CREATE TABLE rejets AS
SELECT e.*, s.semaine, CASE WHEN s.premiere_vue IS NULL THEN 'Vue absente' ELSE 'Clic antérieur à la vue' END motif
FROM events e JOIN sessions s USING(listing_id,session_id)
WHERE e.event_type IN ('appel','site','devis') AND (s.premiere_vue IS NULL OR e.ts<=s.premiere_vue)
ORDER BY e.session_id;

CREATE TABLE tunnel AS
SELECT listing_id,semaine,device,acquisition, sum(impressions) impressions,
       count(premiere_vue) vues,
       sum(coalesce(dernier_cta>premiere_vue,0)) contacts
FROM sessions GROUP BY listing_id,semaine,device,acquisition;
CREATE UNIQUE INDEX grain_tunnel ON tunnel(listing_id,semaine,device,acquisition);

-- Le CRM n'est jamais relié au canal ni à l'appareil.
CREATE TABLE formulaires AS
SELECT listing_id,date(ts,'-6 days','weekday 1') semaine,count(*) recus,sum(cast(valide AS integer)) valides
FROM crm_leads GROUP BY listing_id,semaine;
CREATE UNIQUE INDEX grain_crm ON formulaires(listing_id,semaine);

CREATE TABLE mart AS
WITH web AS (
 SELECT listing_id,semaine,sum(impressions) impressions,sum(vues) vues,sum(contacts) contacts
 FROM tunnel GROUP BY listing_id,semaine
)
SELECT web.*,coalesce(recus,0) recus,coalesce(valides,0) valides
FROM web LEFT JOIN formulaires USING(listing_id,semaine);
CREATE UNIQUE INDEX grain_mart ON mart(listing_id,semaine);
CREATE TABLE semaines AS SELECT DISTINCT semaine FROM mart ORDER BY semaine;
CREATE TABLE cohortes AS
SELECT commune,secteur,device,sum(vues) vues,sum(contacts) contacts,
       1.0*sum(contacts)/nullif(sum(vues),0) taux
FROM tunnel JOIN listings USING(listing_id) GROUP BY commune,secteur,device;
