let
    Source = Csv.Document(File.Contents(Dossier & "/exports/semaines.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Donnees = Table.TransformColumnTypes(Entetes, {{"semaine", type date}}, "en-US")
in Donnees
