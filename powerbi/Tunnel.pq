let
    Source = Csv.Document(File.Contents(Dossier & "/exports/tunnel.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Donnees = Table.TransformColumnTypes(Entetes, {{"listing_id", type text}, {"semaine", type date}, {"device", type text}, {"acquisition", type text}, {"impressions", Int64.Type}, {"vues", Int64.Type}, {"contacts", Int64.Type}}, "en-US")
in Donnees
