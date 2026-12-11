from lieudit_pipeline.sources.opendatasoft import OpendatasoftAdapter, paris_source

PLAQUES = OpendatasoftAdapter(
    source=paris_source(
        "paris-plaques",
        "Plaques commémoratives",
        "Commemorative plaques",
        "plaques_commemoratives",
    ),
    dataset="plaques_commemoratives",
    format="geojson",
    identifier="index_plaque",
    fields=(
        "titre",
        "retranscription",
        "adresse",
        "ardt",
        "personnalite",
        "periode_1",
        "periode_2",
        "objet_1",
        "objet_2",
        "geo_point_2d",
    ),
)
