from lieudit_pipeline.sources.opendatasoft import OpendatasoftAdapter, paris_source

CURRENT_STREETS = OpendatasoftAdapter(
    source=paris_source(
        "paris-streets",
        "Dénominations des voies actuelles",
        "Current street names",
        "denominations-emprises-voies-actuelles",
    ),
    dataset="denominations-emprises-voies-actuelles",
    format="geojson",
    identifier="id",
    fields=(
        "typo_min",
        "orig",
        "historique",
        "ouverture",
        "observation",
        "date_arret",
        "longueur",
        "largeur",
        "geometry",
    ),
)

FORMER_STREETS = OpendatasoftAdapter(
    source=paris_source(
        "paris-streets-former",
        "Dénominations caduques des voies",
        "Former street names",
        "denominations-des-voies-caduques",
    ),
    dataset="denominations-des-voies-caduques",
    format="csv",
    identifier="id",
    fields=("typo_min", "historique", "date_voie_ancienne"),
)
