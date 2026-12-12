# VoltCare — Modèle de prédiction des pannes et API FastAPI

## Entraînement et sauvegarde

Le modèle VoltCare est une **régression logistique pondérée**, entraînée dans Google Colab sur de la télémétrie générée par le simulateur. Différentes graines aléatoires font varier les sessions de recharge et les pannes. Chaque simulation est affectée en entier à l’entraînement, à la validation ou au test afin que ses fenêtres restent ensemble.

Sur un test indépendant de **20 simulations inédites**, le modèle retenu a anticipé **47 pannes sur 60 (78,3 %)** au seuil d’alerte du projet. La détection des pannes d’alimentation reste la principale limite, avec **6 épisodes anticipés sur 19**.

Le modèle exporté se trouve dans Google Drive sous le nom `voltcare_v2_pondere_tension.joblib`. Pour lancer l’API dans le dépôt `VoltCareAIPredict`, télécharger ce fichier et le placer sous `models/voltcare_v2.joblib`. Le fichier local est exclu de Git par `.gitignore`.

## Chargement dans FastAPI

Au démarrage, `main.py` charge le fichier `.joblib` une seule fois. Celui-ci contient la régression entraînée, la préparation des données, l’ordre des **16 variables d’entrée** et les paramètres de prédiction. Chaque appel à `POST /predict` réutilise le même pipeline.

## De la télémétrie au score

Dans le flux prévu, une borne telle que `BR-007` envoie une mesure toutes les cinq secondes. La passerelle regroupe ces données par fenêtres de **5 minutes**. Une fenêtre complète contient **60 mesures**. Ces mesures sont résumées par des indicateurs tels que la température moyenne, la tension maximale et le courant moyen.

La variable `ecart_tension_repos_v` compare la tension maximale de la fenêtre en cours, lorsque la borne est au repos, à la médiane des **12 dernières fenêtres au repos** de la même borne. Il faut au moins **6 fenêtres antérieures** pour établir cette référence. La variable vaut zéro pendant la charge ou lorsque l’historique est insuffisant.

Salesforce envoie les **16 variables déjà calculées** à l’API au format JSON. Le pipeline les transforme comme à l’entraînement, puis la régression combine ces valeurs avec les coefficients appris pour produire un **score sur 100**. Pour une fenêtre qui se termine à **14 h 05**, le score concerne la période de **14 h 05 à 14 h 35**. Les cinq minutes de télémétrie correspondent à l’historique observé. Les trente minutes suivantes constituent l’horizon de prédiction.

## Du score à l’alerte

L’API renvoie `alerte: true` lorsque le score est **strictement supérieur à 70**. À 70 exactement, l’alerte vaut `false`. Lors d’un test local, un score de **92,297082** a déclenché une alerte dans la réponse.

| Champ de réponse | Signification |
|---|---|
| `score_risque` | Score calculé sur 100 |
| `alerte` | Indique si le score dépasse le seuil |
| `seuil_alerte` | Seuil utilisé pour la décision, fixé à 70 |
| `horizon_minutes` | Durée couverte par la prédiction, soit 30 minutes |
| `version_modele` | Identifiant du modèle qui a produit le score |

L’API est testée en local. L’intégration de bout en bout reste à valider. Salesforce devra appeler l’API, enregistrer le score sur la borne concernée et appliquer les règles de création du ticket de maintenance.
