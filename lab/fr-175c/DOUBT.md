# Doute, coopération et mémoire · 16 décembre 2026

Banc Linux uniquement. Depuis lab/fr-175c, reprendre les prérequis de fusion.py et son routeur de référence. Fixer OPENBLAS_NUM_THREADS à 1. Exécuter python doubt.py puis python review_test.py. La simulation réimporte fusion.py en répertoire temporaire, avec GCC et des liens symboliques. Le comparateur vérifie le routeur régénéré. Les journaux sont joints.

## Décision de l'agent

review.py prend une phrase et consulte les corrections du banc. Le résultat expose une proposition, une alternative, la marge brute, le motif et un avis éventuellement absent. Seul avis fait foi. Aucune action, aucune recherche et aucun apprentissage sur sa propre réponse. La correction passe par apprentice.py et reste annulable. L'ancien point d'entrée avis reste indépendant. La marge de 0,20 est un choix expérimental. Les deux sorties dérivent du même routeur. Leur accord ne fournit aucune preuve indépendante.

Sur les 24 formulations connues, le routeur brut donne 20 bonnes réponses et 4 erreurs. La revue donne 16 bonnes réponses, 1 erreur et 7 abstentions. Le premier essai accepte à tort 14 annulations sur 20. Une règle de prudence suspend les 20 après correction. Les cas « laisse tomber » et « ignore » ont ensuite nécessité un élargissement. Ces tests de régression utilisent des formulations connues. Tester séparément la dictée, les citations, la portée des négations et les homonymes. Une contradiction entre corrections successives reste à arbitrer par un humain.

## Réduction des lectures

La matrice de routage de 1 088 × 6 passe de 26 112 octets FP32 à 6 532 octets Q8 avec échelle. Aucune décision modifiée sur les 24 phrases. Les poids du modèle de langue, les activations et les corrections sont exclus. La revue conserve volontairement les deux représentations pour comparaison. Aucun gain global de RAM ne peut en être déduit.

Le banc lit les lignes actives de six octets dans un fichier temporaire, sans tampon Python. À ordre égal, le premier passage lit 15 324 octets sans cache, 6 444 avec 128 lignes et 3 594 avec une capacité de 1 088 lignes. Le second passage identique lit 0 octet dans ce dernier cas. Les 599 lignes utilisées restent présentes. Ce sont des lectures applicatives hors échelle, métadonnées et cache système. Comparer sur carte avec un chargement contigu unique de 6 532 octets avant de privilégier des lectures minuscules.

## Apprentissage des combinaisons

La tâche binaire synthétique vérifie si le canal demandé dominera au pas suivant. Les indices 0 à 4 désignent texte, langage, dernier mot, SNN et prédiction physique. La série 1 entraîne cinq têtes de régression. Le premier sélecteur apprend sur 11–14 et teste 21–25. Son seuil commun de 0,5 laisse 686 erreurs sur 832 positifs retenus. Le second apprend des seuils par tête sur 31–34. Il minimise la moyenne des erreurs par classe sur huit intervalles du score de base. Il conserve la base sous 80 exemples. Le contrôle utilise 41–45. Les signaux changent, les formulations de test et la dynamique simulée restent connues. Les instants sont corrélés.

Sur 5 360 cas, la base Q8 passe de 62,62 à 77,65 % de justesse équilibrée après réglage. La meilleure tête fixe atteint 77,99 %. La cascade atteint 78,31 %. Elle ajoute le langage 1 155 fois et le langage avec SNN 1 063 fois. Le dernier mot reste inutilisé. Elle corrige 98 erreurs de la base ajustée et crée 245 erreurs. La classe minoritaire gagne au détriment de la majorité. Conserver la base pour minimiser les erreurs totales dans cet essai. Aucun gain statistique établi.

La revue suspend 343 désaccords et 1 065 marges inférieures à 0,05. Les 3 952 cas retenus ont une justesse équilibrée de 84,47 % et 590 erreurs. Les abstentions ne sont jamais des réussites. Les paramètres actifs et le sélecteur représenteraient 282 octets compacts, hors entrées, calculs et métadonnées. Le banc calcule les têtes conditionnellement puis les vérifie par évaluation dense. Il prépare toutes les entrées en amont. Les 63,26 coefficients moyens par cas concernent uniquement les têtes. Aucun gain en latence mesuré.

## Suite

Journaliser les retours validés par contexte, comparer chaque nouvelle règle sur des demandes protégées, retirer la règle si elle dégrade un cas critique. Mesurer les coûts sur ESP32 avec écran et audio actifs. Ne retenir un préchargement spéculatif que si les lectures évitées dépassent les évictions inutiles.

## Travaux consultés

- https://arxiv.org/abs/1705.08500 — risque et couverture des décisions.
- https://arxiv.org/abs/2305.05176 — cascades conditionnelles et coût.
- https://arxiv.org/abs/2312.11514 — réutilisation des poids récemment chargés.
- https://arxiv.org/abs/2401.14361 — traces d’activation et résidence des experts.
- https://arxiv.org/abs/2310.01798 — limites de l’autocorrection sans retour externe.

Ces travaux orientent le protocole. Les chiffres ci-dessus proviennent uniquement du banc.
