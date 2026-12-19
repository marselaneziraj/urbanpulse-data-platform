let
    Source = PostgreSQL.Database("localhost:5432", "urban"),
    ServiceDaily = Source{[Schema="analytics",Item="service_daily"]}[Data]
in
    ServiceDaily
