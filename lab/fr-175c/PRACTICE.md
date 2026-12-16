# Apprendre sans perdre une réponse protégée

16 décembre 2026. Banc Linux, sans changement du firmware. Depuis lab/fr-175c, fournir ../frrows selon train.py et les prérequis de doubt.py. Utiliser OPENBLAS_NUM_THREADS=1. Exécuter python practice.py, python rotations.py et python hot.py. Pour suggérer un mot, ajouter au moins deux mots à practice.py. Ce programme reconstruit le modèle à chaque lancement. Le corpus et les règles dérivées restent locaux.

## Apprentissage

Le prédicteur initial choisit le mot le plus fréquent après le dernier mot, avec repli sur la fréquence globale. Le candidat observe les deux derniers mots et propose une correction si elle gagne sur au moins deux occurrences du mot proposé et dépasse le compte initial. Il exploite le mot suivant réellement observé. Il ignore la ponctuation et les nombres, y compris les limites de phrases. Chaque récit redémarre le contexte.

Les 70 premiers récits fournissent les fréquences. Sur les 20 suivants, deux confirmations sont nécessaires et toute régression individuelle élimine la règle. Les 10 derniers servent de dernier verrou avant admission. Ils ont déjà servi aux études précédentes. Ce verrou participe au choix du modèle et ne constitue donc pas une mesure indépendante du modèle admis.

- 297 propositions, 270 insuffisamment étayées, 13 régressions et 14 règles conservées. Les 292 octets JSON excluent le dictionnaire initial.
- Sur 1 860 prédictions, la base réussit 270 fois. Le candidat libre réussit 321 fois mais perd sept réponses justes. Le candidat protégé réussit 289 fois, avec 19 gains et aucune perte observée.
- Dix rotations de dix récits avec réentraînement et contrôles recouvrants donnent neuf admissions. Le départ 40 donne 26 gains et une perte. Le banc restaure la base. Les colonnes de rotations.log sont le départ, le volume, les deux scores, les gains, les pertes et la décision.
- La sérialisation des règles est vérifiée dans un répertoire temporaire. Une régression injectée teste le retour à la base. Aucun apprentissage continu en production. Ce modèle lexical expérimental est séparé du classifieur d’intentions et du MLP par octet.

## Cache

Le simulateur rejoue les indices actifs du routeur Q8. Il choisit le nombre de lignes fixes parmi sept tailles sur les commandes d’apprentissage. Les 64 lignes les plus fréquentes correspondent exactement aux indices 512 à 575 du contexte de langue dense. Leur plage suffit pour les identifier. Les 64 autres places suivent une politique d’éviction de la ligne la moins récemment utilisée. Le cache représente 768 octets de coefficients hors gestion.

À froid sur 24 commandes, le trafic logique passe de 6 444 à 6 060 octets, soit 5,96 % de moins. À ordre inversé, les deux politiques lisent 6 036 octets. L’anticipation ne gagne aucun octet supplémentaire sur les traces testées. Les lignes sont communes à toutes les commandes du test. Aucune mesure de latence ou d’énergie sur carte. Privilégier la conservation à la demande sur le banc. Évaluer ensuite les coûts par page et la mise en RAM intégrale de 6 532 octets.

## Limites

Des récits ne suffisent pas pour qualifier le français conversationnel. La règle stricte sacrifie des gains et ne garantit rien sur une entrée future. Il reste à qualifier des dialogues nouveaux, l’intervention de l’utilisateur, puis le déploiement matériel.
