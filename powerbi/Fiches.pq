let
    Source = Csv.Document(File.Contents(Dossier & "/data/listings.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Entetes = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Donnees = Table.TransformColumnTypes(Entetes, {{"listing_id", type text}, {"code_insee", type text}, {"commune", type text}, {"secteur", type text}, {"formule", type text}, {"completude", Int64.Type}}, "en-US")
in Donnees
