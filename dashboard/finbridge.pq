// In Power BI Desktop create a blank query named FinBridgeQuality.
// Change server and database to match the local PostgreSQL deployment.
let
    Source = PostgreSQL.Database("localhost:5432", "finbridge"),
    Quality = Source{[Schema="finbridge",Item="quality_results"]}[Data],
    Current = Table.SelectRows(Quality, each [run_id] = "current")
in
    Current
