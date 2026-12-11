from lieudit_pipeline.sources.opendatasoft import OpendatasoftAdapter, paris_source

DISTRICTS = OpendatasoftAdapter(
    source=paris_source(
        "paris-districts",
        "Arrondissements de Paris",
        "Districts of Paris",
        "arrondissements",
    ),
    dataset="arrondissements",
    format="geojson",
    identifier="c_ar",
    fields=("l_ar", "geometry"),
)
