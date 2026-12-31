## Ce qu'est Lieu-dit

Lieu-dit raconte l'histoire invisible des lieux de Paris : qui a vécu derrière une façade, comment s'appelait une rue, ce que commémore une plaque, ce que cache un monument protégé. Chaque histoire est écrite à partir de données publiques, et seulement d'elles. Un "lieu-dit" est un lieu qui porte un nom ; c'est aussi ce que le lieu dit.

<!-- districts-covered -->

<h2 id="method">Comment les histoires sont écrites</h2>

- Chaque histoire est rédigée par un modèle d'intelligence artificielle, à partir des faits listés sous elle, et uniquement de ces faits.
- Chaque phrase cite les faits sur lesquels elle repose. Un contrôle automatique, puis un second passage du modèle, vérifient chaque phrase contre ses faits. Une histoire qui échoue trois fois n'est pas publiée.
- Les histoires des lieux de mémoire (déportations, exécutions, victimes de guerre ou d'attentats) passent par un troisième passage du modèle, qui vérifie la retenue de leur ton. Une personne relit, avant leur publication, les histoires sur lesquelles le modèle a un doute.
- Des erreurs restent possibles. Les faits affichés sous chaque histoire font foi, et le lien "Signaler une erreur" de chaque page permet de les corriger.

## Sources

<!-- sources-table -->

Les noms des arrondissements viennent du jeu de données [Arrondissements de Paris](https://opendata.paris.fr/explore/dataset/arrondissements/) de la Ville de Paris, sous ODbL 1.0. Aucun texte de Wikipédia n'est utilisé.

## Licences

- Le code du site et les histoires sont dans le domaine public, sous [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/deed.fr).
- Les lieux et les faits sont publiés sous [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/), parce qu'ils dérivent de bases de la Ville de Paris publiées sous cette licence.
- Les fonds de carte de l'IGN sont sous Licence Ouverte 2.0.
- Les photos des monuments viennent de [Wikimedia Commons](https://commons.wikimedia.org/). Chacune garde sa licence, écrite sous elle avec le nom de son auteur. Ce sont des copies réduites, ni recadrées ni retouchées.

Le code est sur [GitHub](https://github.com/cheubes/lieudit.heubes.io), et les données publiées sont dans le dossier [data/published](https://github.com/cheubes/lieudit.heubes.io/tree/main/data/published).

<h2 id="privacy">Vie privée</h2>

- Pas de cookie, pas de publicité, pas de compte, aucun suivi.
- Votre position, quand vous utilisez "Autour de moi", reste sur votre appareil : ses coordonnées ne sont jamais envoyées ni enregistrées. Pour afficher ce qui vous entoure, le site demande toutefois à GitHub, qui l'héberge, les lieux du carré d'environ 800 m sur 600 m où vous vous trouvez et des huit carrés voisins, et la carte, centrée sur vous, demande ses fonds à l'IGN. Ces demandes laissent deviner la zone où vous êtes.
- Quand vous quittez la carte, son centre, son zoom et ses réglages sont gardés sur votre appareil, jusqu'à la fermeture de l'onglet, pour la retrouver au retour. Si la carte est centrée sur vous, c'est le lieu ouvert qui est gardé, jamais votre position.
- Les fonds de carte et la recherche d'adresse viennent de la Géoplateforme de l'IGN (`data.geopf.fr`), qui reçoit la zone de carte affichée et le texte tapé dans la recherche.

<!-- measurement -->

### Mesure d'audience

Le site compte ses visites, sans cookie et sans rien enregistrer sur votre appareil, pour deux raisons seulement : savoir quels lieux sont lus, afin de choisir les histoires à relire en premier, et savoir comment les lecteurs arrivent, par un moteur de recherche, "Autour de moi" ou la recherche d'adresse.

- Ce qui est compté : les pages vues, par leur chemin seul ; le site d'où vous venez ; le pays ; la largeur de l'écran ; et ces actions : lancer "Autour de moi", choisir une adresse dans la recherche, sans son texte, changer de carte historique, en disant laquelle, cliquer sur "Signaler une erreur", afficher la page hors ligne.
- Ce qui ne l'est jamais : votre position, le texte que vous tapez, un identifiant qui vous suivrait d'une visite ou d'un site à l'autre.
- Le service est [GoatCounter](https://www.goatcounter.com/), dont les serveurs sont dans l'Union européenne. Le site lui envoie lui-même ces informations, sans charger de script du service. GoatCounter reçoit aussi votre adresse IP et le nom de votre navigateur, qui lui servent à compter les visites et à trouver le pays, sans les conserver.
- Les données sont effacées au bout de 25 mois.

<!-- measurement-control -->

<!-- /measurement -->

## Signaler une erreur ou demander un retrait

Chaque page de lieu a un lien "Signaler une erreur", qui ouvre un [formulaire sur GitHub](https://github.com/cheubes/lieudit.heubes.io/issues/new?template=story-error.yml) déjà rempli avec le lieu concerné. Un lieu peut être retiré à tout moment, pour toute raison : une erreur, la vie privée, la demande d'une personne concernée. Une photo peut l'être aussi, sans le lieu. Le retrait prend effet à la publication suivante.

## Mentions légales

Voir les [mentions légales](/legal/).

## Crédits

- Polices : Fraunces et Public Sans, sous SIL Open Font License 1.1.
- Icônes : Lucide, sous licence ISC.
- Carte : MapLibre GL JS, sous licence BSD-3-Clause.
