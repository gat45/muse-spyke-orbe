# Prévoir une régression avant de corriger un mot

Banc Linux du 16 décembre 2026. Aucune action sur le firmware. La référence est le mot le plus fréquent après le dernier mot. Le candidat emploie les deux derniers mots. Une perte signifie que le candidat aurait remplacé un mot juste par un mot faux. Un gain signifie l'inverse. Les deux peuvent se tromper.

## Données et exécution

Utiliser Python, NumPy et GCC avec le dossier lab/fr-175c comme répertoire courant. Reprendre ../frrows et le protocole de practice.py. Respecter les conditions de https://huggingface.co/datasets/iproskurina/TinyStories-French . Télécharger les neuf réponses brutes suivantes dans un dossier séparé. Remplacer N par 100, 200, …, 900 et nommer chaque fichier par sa valeur N sans extension.

https://datasets-server.huggingface.co/rows?dataset=iproskurina%2FTinyStories-French&config=default&split=train&offset=N&length=100

Fixer OPENBLAS_NUM_THREADS à 1. Lancer python anticipate.py DOSSIER puis python retry.py DOSSIER. Les empreintes des réponses sont dans auditfr.sha256 et retry.sha256. Une modification côté service impose de requalifier les données. Les scripts contrôlent aussi les indices, les troncatures et les doublons exacts. La proximité entre récits synthétiques reste possible. Les textes et les poids appris ne sont pas publiés. Le banc reconstruit les modèles en mémoire à chaque essai.

## Cycle 1 — prévoir séparément les gains et les pertes

Les récits 0–69 produisent 297 propositions. Les récits 70–89 fournissent les résultats passés par proposition, dont 13 ayant produit une perte. Les récits 90–99 restent hors apprentissage. Deux régressions logistiques apprennent sur 100–299. Les récits 300–399 servent au réglage, les récits 400–699 au contrôle.

Le réseau C de sense.c est réinitialisé à chaque récit. Il reçoit l'erreur précédente de la référence, les deux fréquences conditionnelles et la répétition du contexte. Les entrées sont construites avant de lire la cible. Un test change la suite après un préfixe identique et vérifie que le vecteur ne change pas. Les 11 taux de décharge varient. Les quatre prévisions du moteur sont liées aux mêmes entrées et peuvent exploiter le SNN en interne. Ajouter les 11 taux mesure seulement leur apport supplémentaire.

Les 5 584 occasions de correction donnent les résultats suivants.

| Pertes déjà observées | Nouvelles pertes si remplacement | Taux |
|---|---:|---:|
| Aucune | 179 / 4 876 | 3,67 % |
| Une | 33 / 369 | 8,94 % |
| Deux ou plus | 57 / 339 | 16,81 % |

Le nombre d'essais antérieurs est un facteur de confusion. Avec ce volume déjà fourni, ajouter les pertes passées réduit le score de Brier de 0,04557 à 0,04457. Un score plus bas est préférable. L'écart apparié sur 1 000 rééchantillonnages de récits entiers donne un intervalle empirique à 95 % de −0,001545 à −0,000511. Les mêmes règles reviennent entre récits. Cet intervalle ne mesure pas la généralisation à de nouvelles règles. À trois expositions, aucun cas avec perte passée ne permet de comparaison. À quatre expositions, les effectifs restent faibles.

| Entrées cumulées | AUC de perte | Brier de perte |
|---|---:|---:|
| Fréquences directes | 0,6219 | 0,04558 |
| Historique des contrôles | 0,6900 | 0,04457 |
| Position, récence, répétitions et contexte amont | 0,7360 | 0,04426 |
| Quatre prévisions | 0,7341 | 0,04429 |
| Onze taux supplémentaires | 0,7316 | 0,04435 |

L'AUC mesure le classement du risque. Elle ne donne pas une proportion de bonnes réponses. Les intervalles Brier des deux ajouts contexte puis taux neuronaux, chacun face à sa référence immédiate, incluent zéro. Le réglage sur les deux cibles choisit les quatre prévisions avec le contexte. Un seuil de 0,02 sans perte pendant le réglage produit encore sept pertes sur 557 essais de remplacement. Le système refuse alors les 708 occasions des 13 règles historiques, y compris 92 gains possibles. Un seuil seul ne suffit pas.

## Cycle 2 — réexaminer les règles

Les résultats précédents deviennent des données de travail. Sur les récits 70–699, le banc réexamine les 87 règles ayant déjà perdu une réponse. Il vérifie cinq questions avant chaque proposition.

1. Quel mot précédait les deux derniers mots ?
2. À quelle position du récit arrive la proposition ?
3. Les deux réponses possibles sont-elles déjà apparues ?
4. Quelle réponse a suivi ce contexte dans le même récit ?
5. La position et la présence antérieure des réponses changent-elles ensemble le résultat ?

Il faut des gains dans au moins trois récits et deux blocs de cent, sans perte observée dans la condition. Ces seuils sont expérimentaux. Les 143 conditions obtenues incluent cinq conditions relatives aux 13 règles initiales. Le contrôle final utilise uniquement les récits 700–999.

Sur les 771 occasions des 13 règles, le remplacement systématique gagnerait 103 mots et en perdrait 102. Les conditions déclenchent 24 alternatives, avec 16 gains potentiels, une perte et sept doubles erreurs. Le filtre laisse passer 87 gains et évite 101 pertes. Le récit 968 contredit la proposition après « alors qu’ ». La mémoire et son interaction avec la position votent ensemble mais partagent le même signal. Cette convergence ne vaut pas deux preuves indépendantes.

Sur les autres règles, 975 propositions donnent 287 gains potentiels et 31 pertes. La promotion automatique est refusée. Le mode consultatif conserve le premier mot et présente une alternative motivée. L'invariant de conservation est contrôlé sur les 7 700 occasions. Il ne rend pas le premier mot correct. Les résultats concernent le mot suivant dans des histoires, sans validation conversationnelle ou matérielle.

## Sources communautaires confrontées au banc

- https://arxiv.org/abs/1910.04851 — apprendre à prédire l'échec. Les cibles binaires du banc diffèrent de ConfidNet.
- https://github.com/online-ml/river/blob/main/river/evaluate/progressive_validation.py (blob 291bce62ee7e9272493776e8dd5d94eb66b49350) et https://github.com/online-ml/river/issues/1914 — prédire avant le retour, suivre les erreurs par séquence.
- https://github.com/jeshraghian/snntorch/blob/master/snntorch/utils.py (blob 39f2fe236481b6692a4dee64a3b21631f4b2c910) et https://github.com/jeshraghian/snntorch/issues/492 — distinguer la réinitialisation du réseau et la remise à zéro après décharge.
- https://github.com/cleanlab/cleanlab/blob/master/cleanlab/filter.py (blob 63f4c9cd73f13f7647e172416020b220a753a9b1) et https://github.com/cleanlab/cleanlab/issues/568 — séparer les observations de contrôle et vérifier les scores par cible.
- https://github.com/gat45/muse-spyke-orbe/issues/2 — vigilance sur les interruptions et les états résiduels.

Les tickets décrivent des pistes ou des anomalies signalées. Les mesures proviennent du banc local. Aucun de ces projets externes n'est requis à l'exécution.
