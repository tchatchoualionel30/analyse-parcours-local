let
    Source = Csv.Document(File.Contents(Dossier & "/exports/formulaires.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Donnees = Table.TransformColumnTypes(Entetes, {{"listing_id", type text}, {"semaine", type date}, {"recus", Int64.Type}, {"valides", Int64.Type}}, "en-US")
in Donnees
