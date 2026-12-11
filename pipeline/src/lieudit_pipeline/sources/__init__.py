from lieudit_pipeline.sources.base import Adapter
from lieudit_pipeline.sources.merimee import MERIMEE
from lieudit_pipeline.sources.paris_districts import DISTRICTS
from lieudit_pipeline.sources.paris_plaques import PLAQUES
from lieudit_pipeline.sources.paris_streets import CURRENT_STREETS, FORMER_STREETS
from lieudit_pipeline.sources.wikidata import WIKIDATA

ADAPTERS: dict[str, Adapter] = {
    adapter.source.id: adapter
    for adapter in (MERIMEE, PLAQUES, CURRENT_STREETS, FORMER_STREETS, DISTRICTS, WIKIDATA)
}
