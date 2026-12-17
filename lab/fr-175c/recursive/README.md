# Soup → SpykOrbe : laboratoire de distillation supervisée

Prototype hôte NumPy, séparé du firmware et du SNN sensoriel. Base : branche
`lab/fr-175c`, commit `49408ef97fe06bad648ddc70a40a46021003a02a`.
Le MLP historique possède 25 600 paramètres et un contexte de seulement 8 octets.
Cette expérience recrée sa topologie avec des poids neufs. Elle ne réutilise pas les
poids du firmware, ne prédit pas des intentions générales et ne valide pas un dialogue libre.

## Pourquoi Soup

Soup 0.78.0, source [2705fe9](https://github.com/MakazhanAlpamys/Soup/tree/2705fe9fe936f18e70c959cd613a2a86da012556) :
- Le moteur `distill` cible des modèles Transformers causaux, pas ce MLP NumPy/SNN.
  La quantification 4/8 bits et le streaming de couches ne constituent pas une
  solution validée pour ce chemin de distillation.
- Le pipeline [data](https://github.com/MakazhanAlpamys/Soup/blob/2705fe9fe936f18e70c959cd613a2a86da012556/docs/data.md)
  permet de produire du texte avec un grand modèle local, de filtrer et de dédupliquer.
  L'étudiant apprend ensuite les réponses textuelles (hard labels), pas les logits.
- Le suivi [#580](https://github.com/MakazhanAlpamys/Soup/issues/580) améliore la
  distillation native de Soup ; il ne valide pas une intégration SNN.

## Exécution

Installer Soup séparément selon sa documentation, avec le modèle professeur et
les droits de données appropriés. Exemple de génération de candidats documenté
par Soup (ajuster le modèle et les prompts ; non exécuté dans ce banc) :

```sh
soup data best-of-n --provider ollama --model qwen2.5:7b \
  --prompts prompts.jsonl --n 8 --judge ollama://llama3.1 -o teacher.jsonl
soup data clean teacher.jsonl -o teacher_clean.jsonl
```

Un humain ou un vérificateur indépendant doit contrôler les réponses, la licence,
les familles de prompts, les hallucinations et les doublons sémantiques.
Le format accepté par l'importeur est ChatML textuel à un seul tour ou Alpaca.
Les appels d'outils ne sont pas assimilés à du texte.

Créer un fichier JSONL de décisions avec une ligne par exemple accepté.
`source_sha256` est le SHA-256 du fichier exact, `line` son numéro physique
(à partir de 1), puis `family`, `domain`, `reviewer`. Exemple schématique :

```json
{"source_sha256":"REMPLACER_PAR_SHA256_DU_FICHIER","line":1,"family":"salutation-01","domain":"conversation","reviewer":"identifiant-relecteur"}
```

```sh
python import_soup.py --source teacher_clean.jsonl --review review.jsonl --out r1.jsonl
python loop.py --anchor anchor.jsonl --dev dev.jsonl --test test.jsonl \
  --teacher r1.jsonl --teacher r2.jsonl --epochs 2 --seed 7 \
  --report report.json --weights candidate.npz
OPENBLAS_NUM_THREADS=1 python -m unittest -v
```

Les fichiers d'ancrage et de validation ont le schéma :
`family, domain, prompt, response, provenance` (chaînes non vides).
Les familles et prompts normalisés ne doivent pas traverser les séparations.
Le nom du relecteur n'est pas une preuve d'identité ; la vérification sémantique
et la qualité des exemples restent externes.

## Boucle et contrôles

1. Entraîner la référence sur les seuls exemples d'ancrage.
2. Entraîner une copie du parent sur l'ancrage et les lots admis, plus le nouveau lot.
3. Exiger un gain moyen inter-domaines de 0,01 bit/octet. Refuser une dégradation
   supérieure à 0,03 bit/octet ou 1 point de top-1, par rapport au parent ET à la référence.
4. Interrompre au premier rejet. Garder les poids du parent sans modification.
5. Mesurer une seule fois référence et candidat sur le test indépendant. Ne pas
   exporter de candidat si ce dernier contrôle échoue. Aucun fichier existant écrasé.

Budget : 8 lots maximum, 5 époques par entraînement, 10 000 lignes par fichier,
2 millions d'octets-cibles pour les ensembles combinés. Rapport avec empreintes,
mesures par domaine et causes de rejet. L'export NPZ optionnel est un checkpoint hôte
FP32 (102 400 octets de poids), pas un format de déploiement matériel.
Le parent sert de point de départ à chaque tour ; les lots du professeur sont
fournis à l'avance. Ce n'est pas une génération récursive autonome de données.

## Preuves et limites

19 tests unittest passés (Python 3.12.16, NumPy 2.3.5, CPU, 1 thread OpenBLAS).
Expérience synthétique : 20 lignes d'ancrage, 20 dev, 20 test, deux lots de 80 ;
toutes les réponses artificielles valent « oui ». Graine 7, deux époques.
Le bit/octet sur 80 cibles du test passe de 7,6491 à 4,8091 et le top-1 de 50 %
à 100 %. Cela démontre le circuit d'apprentissage et le contrôle, pas une capacité
conversationnelle ni un bénéfice établi du professeur. Des suffixes sont similaires.

Prochaines preuves requises : corpus français réel avec familles désambiguïsées,
comparaison à temps/étapes égales avec ancrage seul, trois graines, texte généré
librement et vérifié, budget RAM/énergie, puis export Q8 et validation matériel.
Ne pas réutiliser le test final pour régler les seuils.

Sources : [Self-Instruct](https://arxiv.org/abs/2212.10560),
[STaR](https://arxiv.org/abs/2203.14465),
[ReST-EM](https://arxiv.org/abs/2312.06585),
[model collapse](https://www.nature.com/articles/s41586-024-07566-y),
[accumulation de données réelles et synthétiques](https://arxiv.org/abs/2404.01413).
