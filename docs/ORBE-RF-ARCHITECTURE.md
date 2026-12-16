# ORBE-RF — Rapport de recherche et architecture proposée

**Date : 16 décembre 2026 — Statut : proposition expérimentale, non validée sur matériel.**

## 1. Résumé exécutif

ORBE-RF vise à étendre le moteur neuronal impulsionnel de Muse-Spyke-Orbe à la perception radio, à la prédiction de qualité de liaison et au contrôle RF contraint. Le choix optimal n'est pas nécessairement un SNN : il doit résulter de comparaisons à budget égal. Le moteur existant, ses poids INT2/4/8/16 et ses états flottants constituent la référence, non une preuve de performance RF.

## 2. Architecture générale

```mermaid
flowchart TD
 Q[Quansheng BK4819] --> E[Encodeur RF]
 H[Heltec SX1262] --> E
 T[Coupleur et détecteurs RF externes] --> E
 E --> R[Réservoir LIF ALIF ou ESN]
 R --> P[Prédicteurs analogiques]
 P --> M[Arbitre MPC multiobjectif]
 M --> G[Protection déterministe indépendante]
 G --> A[Configurations RF validées]
 A --> Q
 A --> H
 A --> T
```

Le M5Stick Plus2 assure l'interface et éventuellement l'audio Bluetooth Classic. Le Heltec ESP32-S3 assure le calcul et LoRa ; il ne possède pas Bluetooth Classic. Le Quansheng assure la perception VHF/UHF. La révision matérielle doit être identifiée avant tout portage.

## 3. Sélection des modèles

| Tâche | Candidat | Référence obligatoire | Justification |
|---|---|---|---|
| ROS statique | MLP 8–32 unités | Table calibrée, recherche exhaustive | Faible coût, pas de mémoire nécessaire |
| ROS dynamique | ESN 32–128 unités + MPC | Kalman, MPC physique | Mémoire et apprentissage de sortie |
| Prédistorsion | PI-SNN fréquentiel, GRU, TCN | Memory polynomial, GMP | Non-linéarités et effets mémoire |
| LoRa | GRU 16–32 ou ESN | ADR, seuils | Historique RSSI/SNR/PER |
| Squelch | LIF/ALIF sparse | EWMA, hystérésis | Détection événementielle |
| Croissance | LSM ou ESN évolutif | Réservoir fixe | Adaptation de capacité |
| Fusion distribuée | Agrégation locale, GNN si utile | Fusion pondérée | Liens intermittents |

Toutes les tailles sont des hypothèses initiales. Une ANN est une catégorie générale ; RNN et SNN ne sont pas mutuellement exclusifs : un RSNN est récurrent et impulsionnel.

## 4. Réservoir impulsionnel

```mermaid
flowchart LR
 I[Mesures normalisées] --> F[LIF rapides]
 I --> S[ALIF lents]
 F <--> S
 F --> O[Lecture analogique]
 S --> O
 O --> L[Erreur supervisée]
 L --> W[Mise à jour LMS ou RLS]
 W --> O
```

LIF : v(t+1) = alpha*v(t) + W*s(t) + I(t) - theta*s(t).
ALIF : a(t+1) = rho*a(t) + s(t), theta(t) = theta0 + beta*a(t).
La sortie peut utiliser les potentiels, les traces filtrées ou les taux de décharge. Tester séparément chaque représentation. Un réservoir fixe avec LMS normalisé est le premier candidat ; RLS demande une matrice de covariance de taille quadratique en nombre de caractéristiques. STDP seule ne garantit pas la minimisation du ROS. Entraîner hors ligne par gradients de substitution ou e-prop seulement si le bénéfice est démontré.

## 5. Adaptation d'impédance

```mermaid
flowchart LR
 TX[Émetteur] --> C[Coupleur directionnel]
 C --> LC[Tuner LC commutable]
 LC --> Z[Charge ou antenne]
 C --> D[Détecteurs direct et réfléchi]
 D --> ADC[ADC calibré]
 ADC --> N[Prédicteur ESN ou ALIF]
 N --> MPC[MPC contraint]
 MPC --> SAFE[Interverrouillage]
 SAFE --> LC
```

Gamma = sqrt(P_reflechie/P_directe). ROS = (1+Gamma)/(1-Gamma). Ces formules supposent une mesure calibrée et une puissance directe non nulle. Le module de Gamma ne détermine pas à lui seul l'impédance complexe ; une mesure de phase ou des observations de plusieurs configurations sont nécessaires.

| ROS | Fraction réfléchie | Puissance acceptée pour 5 W |
|---|---:|---:|
| 1,2 | 0,83 % | 4,959 W |
| 1,5 | 4 % | 4,800 W |
| 2 | 11,11 % | 4,444 W |
| 3 | 25 % | 3,750 W |
| 5 | 44,44 % | 2,778 W |

Ces chiffres sont théoriques, hors pertes du tuner. Un bon ROS ne prouve pas une bonne efficacité de rayonnement. Tester le MLP statique avant le réservoir dynamique. Le MPC doit sélectionner uniquement des états LC caractérisés, avec pénalité de commutation et délai de stabilisation.

## 6. Harmoniques et prédistorsion

```mermaid
flowchart LR
 X[Signal IQ] --> P[Prédistorteur]
 P --> PA[Amplificateur]
 PA --> Y[Sortie RF]
 Y --> FB[Retour IQ calibré]
 FB --> ERR[Erreur EVM ACPR NMSE]
 ERR --> P
```

La DPD exige une chaîne IQ accessible, une bande passante suffisante et un retour calibré. Cette capacité n'est pas démontrée sur le Quansheng ni le SX1262. Une sélection de profils PA validés et de filtres externes est une expérience différente. Les harmoniques éloignées nécessitent une mesure spectrale adaptée et généralement un filtrage physique ; la DPD de bande de base ne garantit pas leur suppression.

Comparer Memory Polynomial, GMP, GRU, TCN et PI-SNN à puissance fondamentale égale. Mesurer H2/H3 en dBc, ACPR, EVM, rendement et température. Ne pas modifier les profils PA sans banc protégé.

## 7. LoRa adaptatif

```mermaid
flowchart LR
 R[RSSI SNR PER batterie] --> H[Historique temporel]
 H --> N[GRU ou ESN]
 N --> B[Bandit contextuel contraint]
 B --> C[Configurations autorisées]
 C --> R
```

Prédire la probabilité de réception et le coût énergétique par paquet. Comparer à ADR et à une règle déterministe. Pour une bande passante de 125 kHz, la durée de symbole vaut 2^SF/BW : 1,024 ms à SF7 et 32,768 ms à SF12. Le temps de paquet dépend aussi des autres paramètres. Respecter les limites de puissance, de fréquence et de temps d'occupation applicables.

## 8. Quantification et croissance

| Population | Connexions (degré 5) | INT2 | INT4 | INT8 | INT16 |
|---:|---:|---:|---:|---:|---:|
| 100 | 500 | 1725 o | 1850 o | 2100 o | 2600 o |
| 200 | 1000 | 3450 o | 3700 o | 4200 o | 5200 o |
| 400 | 2000 | 6900 o | 7400 o | 8400 o | 10400 o |

Hypothèses : indices 16 bits, trois états INT16 par neurone, poids réellement empaquetés. Hors pile, buffers, alignement, coefficients de lecture, échelles et firmware. Une topologie implicite peut économiser les indices. Q15/Q31 sont des candidats pour les états ; le moteur actuel utilise des états flottants.

```mermaid
flowchart TD
 A[Population initiale 32 ou 64] --> B[Mesure erreur RAM latence énergie]
 B --> C{Amélioration hors échantillon suffisante}
 C -->|Oui| D[Accepter nouvelle population ou précision]
 C -->|Non| E[Conserver ou réduire]
 D --> B
 E --> B
```

Tester croissance 32/64/100/200/400, INT2/4/8/16, topologies ring, banded, small-world, gaussian, orthogonal et low-rank. Le rayon spectral seul ne décrit pas la stabilité d'un SNN. Comparer à budget mémoire et temps de calcul identiques. Mesurer le coût réel du dépaquetage INT2.

## 9. Optimisation multiobjectif

J = w1*|Gamma|² + w2*H + w3*E + w4*T + w5*S, avec termes normalisés : harmoniques, énergie, température et commutations. Maintenir une contrainte de puissance utile et de conformité spectrale. Une protection matérielle indépendante a priorité sur le modèle. Utiliser une frontière de Pareto plutôt qu'une somme arbitraire seule.

## 10. Distribution

```mermaid
flowchart TD
 Q[Quansheng micro LIF] --> O[ORBE fusion]
 H[Heltec ESN ou GRU] --> O
 M[M5Stick interface] --> O
 S[PC SDR PI-SNN] --> O
 O --> G[Arbitre déterministe]
```

Échanger des caractéristiques horodatées, des prédictions et leur incertitude, pas chaque spike. Prévoir pertes de messages, versions de protocole, délais, fonctionnement local et retour à un état sûr. Une GNN n'est justifiée que si elle surpasse une fusion pondérée simple.

## 11. Plan expérimental

| Phase | Travail | Critère de passage |
|---|---|---|
| P0 | Audit révision, firmware, interfaces, mémoire | Inventaire vérifié |
| P1 | Acquisition RX passive | Mesures reproductibles |
| P2 | Simulation ROS et LoRa | Baselines et données séparées |
| P3 | Comparaison MLP/GRU/ESN/LIF/ALIF | Résultats sur données inédites |
| P4 | Quantification et croissance | Pareto mémoire/latence/erreur |
| P5 | Portage embarqué | RAM maximale et énergie mesurées |
| P6 | Banc RF charge fictive | Protection et conformité vérifiées |
| P7 | Distribution | Tolérance aux pertes et délais |

Utiliser au moins 20 graines pour les expériences stochastiques confirmatoires ; séparer les antennes, conditions et sessions entre entraînement et test. Rapporter intervalles de confiance, résultats négatifs et ablations. Mesurer ROS médian/P95, PER, SINAD, NMSE, énergie, latence P99, RAM et Flash. Ne pas traiter les estimations de conception comme des résultats.

## 12. Références et pistes

- [PI-SNN pour linéarisation RF, IEEE 2023](https://doi.org/10.1109/ACCESS.2023.3275434)
- [Adaptation d'impédance par deep learning](https://doi.org/10.3390/s21206766)
- [Egzumer](https://github.com/egzumer/uv-k5-firmware-custom)
- [F4HWN V3](https://github.com/armel/uv-k1-k5v3-firmware-custom)
- [RadioLib](https://github.com/jgromes/RadioLib)
- [scikit-rf](https://github.com/scikit-rf/scikit-rf)
- [ReservoirPy](https://github.com/reservoirpy/reservoirpy)
- [snnTorch](https://github.com/jeshraghian/snntorch)
- [CMSIS-NN](https://github.com/ARM-software/CMSIS-NN)
- [Recherche arXiv](https://arxiv.org/search/?query=spiking+neural+network+radio+frequency&searchtype=all)

Bibliographie de départ issue de l'étude précédente, non réauditée intégralement lors de la rédaction. La nouveauté de la combinaison reste à établir.

## 13. Red team et gouvernance

Risques : surapprentissage, instabilité de commande, économies mémoire sans économies d'énergie, confusion ROS/rayonnement, harmoniques non observables, saturation RAM et contraintes réglementaires. Le SNN peut perdre face à une table calibrée ou un MLP.

**ACCEPT :** simulation, réception passive et benchmarks.
**REVISE :** contrôle actif avant instrumentation et validation indépendante.
Utiliser une charge fictive et des atténuateurs adaptés. Ne jamais connecter un VNA directement à un émetteur actif. Ne pas commuter un tuner sous puissance sauf conception explicitement prévue.

**Conclusion :** commencer par ESN et LIF/ALIF sparse, lecture analogique LMS, quantification mixte, puis ajouter MPC et croissance seulement si les résultats le justifient. Aucun gain matériel ni supériorité scientifique n'est démontré à ce stade. Ce rapport ne modifie aucun firmware.
