# Associations d’idées et erreurs de second niveau

16 décembre 2026. Synthèse ciblée et expérience Linux. Le catalogue regroupe les mécanismes par usage. Il ne prétend pas épuiser la littérature.

## Comment relier deux idées en français

| Famille | Méthodes et exemple de question | Application proposée |
|---|---|---|
| Proximité dans le texte | N-grammes, cooccurrence, information mutuelle, déclencheurs à distance. Quel mot change la probabilité du suivant ? | Garder les associations fréquentes et lisser les cas rares. |
| Forme | Sous-mots, racines, morphologie, graphie, phonétique. « Mangeait » et « manger » renvoient-ils à la même action ? | Partager une entrée lexicale sans perdre temps et accord. |
| Substitution | Synonymes, antonymes, hyperonymes et similarité distributionnelle. Quels mots peuvent occuper la même place ? | Identifier aussi les oppositions, souvent proches dans les représentations. |
| Composition | Dépendances syntaxiques, expressions figées, négation et portée. Que modifie « pas » ? | Tester les paires minimales avant de proposer une action. |
| Sens en contexte | Désambiguïsation, vecteurs contextualisés, apprentissage contrastif. Une souris informatique ou animale ? | Rechercher un exemple positif et un contre-exemple proche. |
| Scènes et rôles | Cadres sémantiques, agent, objet, destinataire. Qui donne quoi à qui ? | Séparer les rôles même quand les mots sont identiques. |
| Continuité | Chaînes lexicales, coréférence, grille d’entités et relations de discours. Qui désigne « elle » ? | Maintenir une trace par personnage et réinitialiser à la frontière pertinente. |
| Relations indirectes | Graphe typé, propagation d’activation, chemins et PageRank personnalisé. Quelles relations relient deux concepts ? | Conserver la provenance et ne pas compter deux chemins dépendants comme deux confirmations. |
| Analogie | Alignement de relations, transfert de structure, comparaison de cas. Quels rôles restent identiques après substitution ? | Vérifier les contraintes et rechercher le point où l’analogie échoue. |
| Mémoire épisodique | Cache sélectif, voisins proches, récupération d’exemples et de leurs résultats. Quand cette méthode échoue-t-elle ? | Stocker proposition, contexte, verdict et méthode concurrente, y compris les doubles erreurs. |
| Mémoire associative | Hopfield, poids rapides, liaison et superposition de vecteurs. Quel souvenir complète cet indice ? | Comparer les collisions et la taille avec une table de clés exacte. |
| Séquences | Traces à plusieurs durées, délais synaptiques, seuil adaptatif et décharges. Quel indice précède l’erreur ? | Faire réagir une petite population à la répétition et aux changements de contexte. |
| Raisonnement | Induction, déduction, abduction et contrefactuels. Le résultat tient-il si une prémisse change ? | Séparer les corrélations des causes. Faire vérifier le calcul par un outil indépendant. |
| Métacognition | Prédiction de perte, critique du choix, abstention et comparaison des alternatives. Quand la critique aggrave-t-elle la réponse ? | Journaliser les pertes causées par le correcteur lui-même. |

## Expérience effectuée

Le premier modèle choisit entre le mot de référence et le candidat selon le plus grand des deux scores appris. Le second prédit si le mot écarté aurait été juste. Il prédit aussi si le choix initial était juste. Lorsque les deux mots sont faux, les deux cibles valent zéro. Cette expérience vise les erreurs récupérables par changement de méthode. Elle ne mesure pas toutes les erreurs de langage.

Les exemples viennent du protocole [ANTICIPATE.md](ANTICIPATE.md). Les indices 100–299 entraînent le premier estimateur. Les exemples 300–499 alimentent la mémoire des choix, des succès et des échecs. Les récits 500–699 entraînent le second estimateur. Les récits 700–999 servent à sélectionner la variante au plus faible Brier de perte. Le test externe emploie les 22 chapitres des Malheurs de Sophie. Les histoires synthétiques avaient déjà servi aux études précédentes. Les livres ne sont pas des dialogues utilisateur.

La mémoire regroupe les résultats par paire ordonnée, mot gauche, mot droit et paire avec décision. Ce sont des comptes lissés. Les associations indirectes passent par un mot partagé. Le banc n'apprend pas la signification complète des mots. Les paramètres restent figés pendant le contrôle. Une remise à zéro sépare les chapitres.

### Résultats externes

Sur 2 060 occasions de choix, 236 choix initiaux sont justes, 40 sont récupérables et 1 784 ne contiennent aucune bonne option. Sur ces derniers cas, générer un candidat supplémentaire est prioritaire.

| Variante | AUC de l’erreur récupérable ↑ | Brier ↓ | Gains / pertes si inversion |
|---|---:|---:|---:|
| Scores seuls | 0,5855 | 0,020022 | 0 / 2 |
| Contexte | 0,6175 | 0,020040 | 1 / 2 |
| Mémoire par paire | 0,6390 | 0,021218 | 3 / 9 |
| Associations | 0,6622 | 0,021458 | 3 / 9 |
| Associations et 11 faces Muse | 0,6590 | 0,021381 | 3 / 9 |
| Associations et fuite continue | 0,6590 | 0,022304 | 3 / 10 |
| Associations et 4 cellules à impulsions | 0,6509 | 0,021538 | 4 / 10 |

La variante associative choisie sur les récits synthétiques place 15 erreurs récupérables parmi les 412 cas au risque estimé le plus élevé. Elle classe mieux que les scores seuls sur ce texte, mais dégrade le Brier. L’intervalle empirique de l’écart Brier face aux scores est positif. Ne pas inverser automatiquement les choix. L’ancien seuil 0,02 aurait encore introduit trois pertes en 390 propositions externes. Le contrôle complémentaire à huit entrées est exploratoire, effectué après lecture des résultats.

### Quand les impulsions peuvent aider

Les onze taux du moteur Muse ne démontrent pas ici de gain fiable face aux associations. Un deuxième chemin isolé emploie quatre cellules à fuite alimentées par les scores de perte et de gain, l’erreur précédente et la répétition du contexte. La fuite vaut 0,8 par occasion. Le seuil vaut 1,35. Après décharge, la cellule revient à zéro. Chaque impulsion alimente une trace de coefficient 0,65. L’horloge est celle des occasions de correction, sans rapport direct avec les millisecondes.

Ce petit réseau améliore le Brier face à la variante analogique à huit entrées (0,021538 contre 0,022591), mais reste derrière les scores seuls. Les intervalles par chapitre ne couvrent pas les différences entre livres. Il ne faut pas attribuer ce résultat aux onze faces du firmware.

Pour la lecture événementielle, une tête distincte apprend deux sorties linéaires sur les quatre décharges et leurs quatre traces. Elle cumule les traces directement dans l’espace des deux sorties. À chaque impulsion, elle lit uniquement les deux lignes correspondantes. Les deux modes concordent à 1e-10 près avant le biais sur toutes les observations. Les 1 284 décharges sur 8 240 possibilités demandent 5 136 consultations de coefficients contre 32 960 en calcul dense. Ce décompte exclut les biais, les états, la détection, les calculs des cellules et la mémoire associative. Il ne mesure ni les accès physiques à la RAM ni la consommation. Les deux modes de la tête isolée sont équivalents entre eux. La tête isolée ne remplace pas le classifieur normalisé du tableau.

### Reproduire

Reprendre les prérequis et les neuf fichiers de ANTICIPATE.md. Enregistrer sans conversion https://www.gutenberg.org/cache/epub/15058/pg15058.txt dans un fichier nommé 15058. Le programme contrôle son empreinte et les 22 chapitres. Dans lab/fr-175c, fixer OPENBLAS_NUM_THREADS à 1 et lancer python meta.py DOSSIER_DES_NEUF_FICHIERS CHEMIN_VERS_15058 . La copie source et les poids appris ne sont pas publiés. Le banc reconstruit tout en mémoire. Aucun changement de firmware.

### Travaux consultés

- Déclencheurs lexicaux https://aclanthology.org/W97-1014.pdf et cache sélectif https://aclanthology.org/2023.findings-emnlp.321/
- Voisins proches https://arxiv.org/abs/1911.00172 et représentations contrastives https://arxiv.org/abs/2104.08821
- Français et sens https://aclanthology.org/2022.textgraphs-1.8/ et relations dans les réseaux lexicaux https://aclanthology.org/L14-1672/
- Rôles https://aclanthology.org/Q15-1032.pdf et cohérence https://aclanthology.org/P11-2022.pdf
- Graphes https://arxiv.org/abs/2405.14831 et projet https://github.com/OSU-NLP-Group/HippoRAG
- Mémoire associative https://arxiv.org/abs/2008.02217 et représentations vectorielles symboliques https://arxiv.org/abs/2112.15424
- Analogie https://arxiv.org/abs/2406.13803 et estimation des échecs https://arxiv.org/abs/2403.02886
- Word2Spike https://arxiv.org/abs/2509.07361 et SpikeGPT https://arxiv.org/abs/2302.13939
- Délais synaptiques https://arxiv.org/abs/2306.17670

Ces références motivent les expériences et les extensions proposées. Leurs architectures complètes ne sont pas reproduites.
