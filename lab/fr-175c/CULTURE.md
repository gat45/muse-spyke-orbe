# Parler d’une idée de trois façons

16 décembre 2026. Banc Linux, sans flash. Le mode culturel est facultatif. Depuis lab/fr-175c, utiliser Python et NumPy, puis lancer python review.py --culture soutenu "un facteur de confusion". Les choix sont familier, courant et soutenu. La commande ordinaire du routeur reste inchangée. Aucun appel réseau.

## Ressources locales originales

- culture.tsv regroupe dix notions de philosophie, onze de sciences et statistiques, six figures de style et cinq notions de chanson. Chaque entrée propose trois formulations, une question et un rapprochement. Les formulations illustrent un registre. Elles ne constituent pas toutes des définitions complètes ou des synonymes stricts.
- chanson.tsv contient un texte original en deux couplets, un pont et un refrain répété. Le titre proposé est « Le jardin de la gare ». Les liens associent la chanson au doute, à la causalité et aux figures de style. Aucun enregistrement ni mélodie.
- repertoire.tsv relie trois titres ou noms exacts à une notice BnF, une question originale et une piste de lecture. Les angles proposés sont des interprétations. « La Mer » seul est traité comme un titre dans ce mode.
- Le moteur ajuste un index lexical TF-IDF sur des mots et trigrammes de caractères. Une matrice Q8 de 49 440 octets sert au classement. Le dictionnaire, les textes, la copie flottante de contrôle et les buffers sont exclus. L’index est reconstruit localement. Les poids internes du SNN et du MLP restent inchangés.

## Vérification

Lancer python culture_test.py. Les 96 restitutions par nom exact vérifient le raccordement des registres. Les 64 premières questions sont un banc de développement. Les indices ont été corrigés après trois confusions, dont énergie et puissance. Les scores avant correction restent dans initial_culture.log. Après ajustement, 27 réponses directes et 24 indirectes sont correctes. Treize sont suspendues. Le titre seul classe 2 demandes indirectes sur 32 en premier, contre 29 avec les fiches avant abstention. Aucun changement de premier choix imputable à Q8 sur ces 64 demandes.

Une série supplémentaire de 16 questions rédigées localement donne 13 réponses justes et trois demandes de précision. Ces questions ont été revues pendant le développement. Aucun test utilisateur indépendant. Les sondes ambiguës sur moyenne et médiane, corrélation et causalité, renvoient plusieurs notions. Les filtres de demandes courtes restent heuristiques. Les cinq sondes hors sujet demandent une précision. Les anciens journaux hors réseau de review_test.py et apprentice_test.py ont été reproduits.

## Repères consultés

- https://plato.stanford.edu/entries/abduction/ et https://plato.stanford.edu/entries/descartes-epistemology/
- https://plato.stanford.edu/entries/ethics-virtue/ et https://plato.stanford.edu/entries/consequentialism/
- https://plato.stanford.edu/entries/rationalism-empiricism/
- https://www.statcan.gc.ca/fr/afc/litteratie-donnees/catalogue/892000062021002
- https://www.insee.fr/fr/metadonnees/definition/c1970 et https://www.insee.fr/fr/metadonnees/definition/c1376
- https://www.cea.fr/comprendre/Pages/energies/essentiel-sur-energies.aspx
- https://jcgm.bipm.org/vim/fr/2.26.html et https://jcgm.bipm.org/vim/fr/2.17.html
- https://www.alloprof.qc.ca/fr/eleves/bv/francais/les-figures-de-style-secondaire-3-f1349s3
- https://www.alloprof.qc.ca/fr/eleves/bv/francais/les-registres-ou-niveaux-de-langue-f1002
- https://editions.bnf.fr/cent-ans-de-chanson-francaise-souvenirs-souvenirs et les notices de repertoire.tsv.
