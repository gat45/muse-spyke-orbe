# SpykOrbe français — banc PC et feuille de route 1.75C
16 décembre 2026 · Laboratoire isolé du firmware Muse. Cible Waveshare ESP32-S3-Touch-AMOLED-1.75C. Aucun flash nécessaire. La cible historique 2.06 reste inchangée.

## Résultats reproduits sur Linux x86-64
Les 100 récits distincts sont les premiers exemples de TinyStories-French. Les 90 premiers servent à apprendre. Les 10 derniers servent à explorer. Ils ont déjà servi pour le tokenizer. Ils ne constituent plus une évaluation indépendante. Aucun dialogue évalué.

- bpe.log : 10 558 octets de test donnent 4 711, 3 633 et 3 112 unités avec 512, 1 024 et 2 048 entrées. BPE expérimental séparé du modèle.
- train.log : prédire un octet à partir des 8 précédents. MLP de 25 600 paramètres, plongement 12, couche tanh 64, sortie 256, Adam, 5 époques, graines 0 à 2. 77 106 exemples et 10 478 cibles de test. Bigramme lissé à 0,01. Les 8 premiers octets de chaque récit sont exclus des cibles.
- Les moyennes donnent la même importance aux trois graines. La perte en bits par octet doit diminuer. La précision top-1 doit augmenter.

| Variante | Bits/octet | Top-1 |
|---|---:|---:|
| Bigramme | 3,324 | non relevé |
| FP32 | 2,558 | 47,88 % |
| Q8 simulé | 2,560 | 47,84 % |
| Q4 simulé | 2,856 | 41,99 % |
| Q2 simulé | 7,832 | 2,57 % |

Arrondi symétrique par tenseur puis calcul flottant. Q2 utilise trois niveaux. Le résultat défavorable concerne cette méthode uniquement. Les trois exports Q8 sont relus et comparés coefficient par coefficient. Ordre E,W,V, chaque tenseur commence par une échelle FP32 little-endian suivie des coefficients signés int8 en ordre C. Les tailles des fichiers ne mesurent pas la RAM. Aucun pic cible mesuré.
- wiki/ : prototype C de recherche, décodeur d'extrait et tests synthétiques sur hôte. Le harnais d'extrait attend l'identifiant 13031273. Pas de deuxième requête intégrée. Limite de copie 4096 octets, arrêt du transport à vérifier.
- rom.log : ROM S3 détectée sur image vide de 16 Mio, en-tête invalide attendu. L'image de 32 Mio est refusée par cette version. Aucune application Xtensa lancée.

## Rejouer
Depuis ce dossier, Python 3.12.16 et NumPy 2.3.5. Garder les assertions actives. Les journaux versionnés servent de référence. Les différences de BLAS peuvent modifier les empreintes des modèles.
1. Vérifier les conditions du [corpus](https://huggingface.co/datasets/iproskurina/TinyStories-French). Enregistrer la [réponse JSON brute](https://datasets-server.huggingface.co/first-rows?dataset=iproskurina%2FTinyStories-French&config=default&split=train) dans frrows. Le service peut changer. En cas de divergence SHA256, créer une nouvelle référence séparée.
2. Exécuter `OPENBLAS_NUM_THREADS=1 python train.py`, puis `python bpe.py`. Comparer les journaux. Les poids sont régénérés localement. Ne pas redistribuer sans revue des droits.
3. Dans wiki, exécuter `python check.py` avec GCC, UBSan et libcjson.so.1. Ces tests fonctionnent hors ligne.
4. Avec [QEMU Espressif](https://github.com/espressif/esp-toolchain-docs/blob/main/qemu/README.md) esp-develop-9.2.2-20260417 dans PATH et libslirp, exécuter `bash rom.sh`. Le script teste les signatures du diagnostic connu avec des fichiers temporaires. Revoir les attentes si la version change.

## Programme de travail et critères de décision
Les lignes suivantes sont planifiées. Les références ci-dessus sont les seuls résultats de ce banc. Aucun besoin de GPU pour les petits essais. Pour les entraînements lourds, mesurer d'abord le coût d'une époque. Pas de GPU CUDA confirmé ici.

| Étape | Expérience possible sur PC | Preuve exigée avant adoption |
|---|---|---|
| 1. Données | Vérifier les licences, dédupliquer par origine, créer dialogues français, ordres, refus et questions sur les capteurs. Isoler les locuteurs et familles de formulations. | Manifeste des droits et empreintes, aucun doublon entre lots, test final gelé hors sélection. |
| 2. Langue | Comparer octets et BPE sur accents, apostrophes, nombres et mots inconnus. Comparer bigramme, MLP, GRU puis Transformer compact à embeddings partagés. Tester GQA, PLE et partage de couches séparément. | Mêmes textes et budget de calcul documenté. Trois graines minimum. Bits/octet, exactitude par intention, cohérence en français évaluée à l'aveugle et erreurs factuelles. |
| 3. SNN | Rejouer gestes, silences, bruit, réveils et absences de données. Comparer persistance, régression, SNN seul, langage seul puis couplage. Tester 100, 200 et 300 cellules. | Évaluer avant mise à jour. Mesurer erreur par horizon, neurones inactifs, stabilité et décisions. Permuter ou couper les spikes pour tester la causalité du rendu à 11 faces. |
| 4. Adaptation | Comparer sortie fixe, correction normalisée, RLS et e-prop sur séquences A/B/A. Isoler le prédicteur lexical. | Gain sur exemples futurs et oubli sur A. Restaurer un état antérieur et reproduire les sorties. Refuser les états incomplets ou non finis. |
| 5. Agent | Simuler outils, autorisations, recherche explicitement demandée, cache daté, indisponibilité, réponses erronées, 429 et sources contradictoires. | Vérifier traces, sources et abstention. Aucun appel réseau hors mode autorisé. Les documents ne déclenchent aucune action. |
| 6. Voix FR | Entraîner un détecteur de mots sur enregistrements autorisés. Tester bruits et accents sur locuteurs séparés. Évaluer ASR libre et synthèse séparément si poids et ressources disponibles. | Faux réveils/heure, rappel, taux d'erreur de mots, temps réel, intelligibilité humaine. Les fichiers audio ne valident pas les micros. |
| 7. Quantification | Tester échelles par canal et groupe, quantification à l'entraînement, export C et noyaux entiers. Comparer Q8 au FP32 avant Q4 puis Q2. | Vecteurs de référence, écart des logits et de perte, débordements, top-1. Publier les régressions et mesurer RAM de travail séparément. |
| 8. Intégration | Simuler horloge, IMU, écran rond 466×466, boutons, batterie, audio, BLE et reconnexion. Tester sauvegarde interrompue et mémoire bornée. | Rejeu déterministe, délais p50/p95/p99 hôte, vérification des 11 faces, intégrité après redémarrage, pas de fuite sur cycles répétés. |
| 9. Xtensa | Installer ESP-IDF 6.0.3 et compilateur. Compiler un banc minimal distinct avec partitions de laboratoire 16 Mio. Comparer les sorties C hôte et QEMU. Compiler séparément la cible 32 Mio. | ELF, carte mémoire, journaux série et tests identiques. Ne jamais flasher le partitionnement laboratoire sur le produit. |
| 10. Comparatif | Si les poids et le moteur sont disponibles, comparer notre modèle et Qwen3.5-0.8B avec et sans le même SNN et les mêmes outils. | Mêmes entrées et tâches. Taux de réussite, fidélité des réponses, temps au premier résultat, mémoire maximale. Distinguer vitesse PC et appareil. |

## Validation réservée au matériel
Mesurer le minimum libre et le plus grand bloc SRAM interne, DMA et PSRAM pendant appairage, HTTPS, voix, rendu et reconnexion. Ne pas additionner des catégories qui se recouvrent. Relever énergie par réponse, autonomie, température, pertes audio, latence BLE réelle, reprise iOS en arrière-plan et cadence d'affichage. Vérifier la régression contre le firmware d'origine sauvegardé. Aucun résultat QEMU ne remplace ces mesures.
