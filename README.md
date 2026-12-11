# VoltCare AI Predict

VoltCare AI Predict estime le risque de panne d’une borne de recharge électrique dans les **30 prochaines minutes** à partir de fenêtres de **5 minutes de télémétrie**. Le modèle a été entraîné et évalué sur des données générées par le simulateur VoltCare.

## Structure du dépôt

| Fichier | Contenu |
|---|---|
| `notebooks/01_exploration_telemetrie.ipynb` | Lecture des captures JSONL et visualisation des mesures du simulateur. |
| `notebooks/02_entrainement_evaluation.ipynb` | Préparation du jeu de données pilote V1, avec un horizon de 15 secondes. |
| `notebooks/03_entrainement_v2.ipynb` | Entraînement, comparaison des modèles, test indépendant et export du modèle retenu. |
| `requirements.txt` | Dépendances Python du projet. |

## Reproduire l’entraînement V2

1. Ouvrir `notebooks/03_entrainement_v2.ipynb` dans Google Colab.
2. Placer les fichiers suivants dans `Mon Drive/VoltCare AI Predict/data/V2/`.

   - `fenetres_v2.csv`
   - `fenetres_v2.csv.manifest.json`
   - `fenetres_test_v2.csv`
   - `fenetres_test_tension.csv`

3. Autoriser l’accès à Google Drive et adapter le chemin de la première cellule si nécessaire.
4. Exécuter les cellules dans l’ordre. La dernière cellule sauvegarde `voltcare_v2_pondere_tension.joblib` dans Drive et vérifie que le modèle rechargé reproduit les mêmes scores.

Les notebooks 01 et 02 utilisent les captures JSONL du dossier `Mon Drive/VoltCare AI Predict/data/raw/`. Les jeux de données complets et le modèle exporté sont conservés dans Drive. Le dossier `data/sample/` est facultatif et réservé aux petits fichiers d’exemple.

## Données et modèle

Le jeu de développement contient **93 880 fenêtres issues de 22 simulations**, avec **55 pannes distinctes** représentées. Les simulations sont réparties entre entraînement, validation et premier test. Toutes les fenêtres d’une même exécution restent dans le même groupe.

Le modèle retenu est une **régression logistique pondérée à 16 variables**. Il utilise notamment la température, le courant et la tension, ainsi qu’un indicateur propre à chaque borne qui compare la tension maximale au repos à son historique. Il renvoie un **score de risque sur 100**. Une alerte est déclenchée si ce score est **strictement supérieur à 70**.

## Résultats du test indépendant

Le modèle a anticipé **47 pannes sur 60 (78,3 %)** sur **20 simulations inédites**. Une panne est comptée comme anticipée si au moins une alerte est déclenchée dans les 30 minutes qui la précèdent.

| Type de panne | Pannes anticipées | Pannes observées |
|---|---:|---:|
| Panne matérielle | 15 | 15 |
| Surchauffe | 13 | 13 |
| Panne d’alimentation | 6 | 19 |
| Anomalie de tension | 13 | 13 |
| **Total** | **47** | **60** |

Le test compte **51 fausses alertes sur 88 592 fenêtres négatives (0,058 %)**. Le rappel de **78,3 %** est calculé par panne distincte. Le taux de fausses alertes est calculé par fenêtre. Les résultats portent sur des données simulées, et la détection des pannes d’alimentation reste la principale limite du modèle.

## Intégration prévue

L’endpoint **FastAPI `POST /predict`** est à implémenter. Il chargera le modèle exporté, recevra les 16 variables d’une fenêtre et renverra le score de risque à Salesforce. Le calcul de l’écart de tension au repos devra suivre la même méthode qu’à l’entraînement.
