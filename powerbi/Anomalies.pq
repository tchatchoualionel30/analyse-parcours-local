let
    Source = Csv.Document(File.Contents(Dossier & "/exports/rejets.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Donnees = Table.TransformColumnTypes(Entetes, {{"listing_id", type text}, {"semaine", type date}, {"session_id", type text}, {"device", type text}, {"event_type", type text}, {"motif", type text}}, "en-US")
in Donnees
