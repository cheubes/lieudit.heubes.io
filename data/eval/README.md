# Evaluation set

The fixed set of places against which every prompt or model change is measured. Its contract is "Evaluation set" in [writing-and-verification.md](../../specs/writing-and-verification.md).

| File | Content |
|---|---|
| `places.jsonl` | 50 places, with their facts as they were on the day they were chosen |
| `annotations.jsonl` | What a good story of each place uses and avoids, written by Claude Code (ADR-0039) |
| `control.jsonl` | 12 stories of the pilot with one planted error each |
| `results/`, `reports/` | The result of each version, and its comparison with the previous one |
| `reviews/` | The verdicts and interest scores of the maintainer on the stories of a version |

## License

The places and the facts, here and in `control.jsonl`, derive from datasets of the Ville de Paris under the [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), so they are under the same license. Other sources: the Base Mérimée of the Ministère de la Culture (Licence Ouverte 2.0) and Wikidata (CC0 1.0). Each fact names its source record. The annotations, the results and the reviews are under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).
