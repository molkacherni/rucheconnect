# RucheConnect 🐝

Projet fil rouge Big Data 2 : des capteurs mesurent chaque heure le **poids** et la **température** de 240 ruches (24 ruchers de 10). Le projet :

- **prévoit** la variation de poids par rucher et par heure ;
- **détecte** les essaimages, les vols, les récoltes et les colonies affaiblies.

> Les données sont **entièrement fictives, météo comprise**.

```
CSV et Kafka → Spark → Bronze → Silver → Gold → Databricks (prévision) → Trino et PostgreSQL → Power BI
```

## Avancement

| Phase | Contenu | État |
|---|---|---|
| 1 | Lakehouse bronze, silver, gold | ✅ Exécutée, contrôles OK, captures Trino et MinIO faites. Reste la capture `status` en mode `batch` |
| 2 | Flux Kafka, reprise, rejeu, alertes | ✅ Exécutée, contrôles OK |
| 3 | Prévision avec MLlib | ✅ Exécutée sur Databricks, contrôles OK, erreur moyenne 5,35 g (−36 %) |
| 4 | Publication et tableau de bord Power BI | ✅ Notebook exécuté, tableau de bord de trois pages, captures faites |
| – | Note de 2 pages et démonstration | 🟡 Note et déroulé écrits. Restent la relecture à trois et la répétition |

## Contenu du dépôt

| Chemin | Contenu |
|---|---|
| `rucheconnect/phase1_rucheconnect.ipynb` | Phase 1, à exécuter |
| `rucheconnect/phase2_rucheconnect.ipynb` | Phase 2, à exécuter |
| `rucheconnect/phase3_rucheconnect.ipynb` | Phase 3, à importer dans Databricks |
| `rucheconnect/phase4_rucheconnect.ipynb` | Phase 4, à exécuter |
| `rucheconnect/tableau_de_bord_final.pbix` | Tableau de bord Power BI, trois pages |
| `rucheconnect/guide_powerbi.md` | Construction du tableau de bord, étape par étape |
| `rucheconnect/*_execute.ipynb` | Mêmes notebooks **avec leurs résultats** |
| `rucheconnect/depot/` | Historique : 169 CSV de mesures (1er nov. 2025 au 18 avril 2026), ruchers, ruches, météo |
| `rucheconnect/flux/` | 81 464 messages JSON (19 avril au 2 mai 2026) |
| `rucheconnect/export/` | `gold_rucher_heure.csv`, l'entrée de la phase 3, et `previsions.csv`, sa sortie (8 064 lignes) |
| `rucheconnect/verite/` | Corrigé, **pour vérifier seulement** : aucune règle ne doit l'utiliser |
| `captures/` | Preuves : mémoire de la VM (N1), tables dans Polaris (N3), lecture seule (N4), comptages Trino, fichiers Iceberg dans MinIO, pages du tableau de bord |
| `note_rucheconnect.docx` et `.pdf` | Note de deux pages : choix, limites, améliorations |
| `demonstration.md` | Déroulé de la démonstration et questions probables |

## Installation

**Il faut :** Windows, Python 3.11, VirtualBox avec la VM du module (`192.168.56.10`), et environ 7 Go de mémoire libre avant de démarrer la VM.

### 1. Récupérer le projet
```powershell
git clone https://github.com/molkacherni/rucheconnect.git
cd rucheconnect
```

### 2. Installer Python (une seule fois)
```powershell
py -3.11 -m venv $HOME\venv-ruche
& $HOME\venv-ruche\Scripts\python -m pip install -r requirements.txt
```
Dans VS Code : ouvrir un notebook → **Select Kernel** → *Python Environments* → `venv-ruche`.

### 3. Copier les données sur la VM
Depuis **Windows**, pas depuis la VM :
```powershell
scp -r rucheconnect bigdata@192.168.56.10:/home/bigdata/bigdata2-vm/checkpoints/
```
Vérifier ensuite **dans la VM** (résultat attendu : `169`) :
```bash
ls ~/bigdata2-vm/checkpoints/rucheconnect/depot/mesures | wc -l
```

## Phase 1 : lakehouse

1. Dans la VM : `bash ~/bigdata2-vm/bd2.sh batch`, attendre une minute, puis `bash ~/bigdata2-vm/bd2.sh ready`.
2. Exécuter `phase1_rucheconnect.ipynb`, cellule par cellule. Chaque contrôle doit afficher `OK`.
3. Passer en mode `sql`, vérifier avec Trino (partie 5 du notebook), puis faire les captures de Trino et de MinIO.

| Poste | Lignes |
|---|---|
| **Bronze** | **983 116** |
| Doublons | 9 676 |
| Rejet : ruche manquante | 4 875 |
| Rejet : poids invalide | 2 983 |
| Rejet : température invalide | 1 961 |
| **Silver** | **963 621** |
| Gold (24 ruchers × 4 056 heures) | 97 344 |

**Pièges :**
- 17 447 dates sont au format `JJ/MM/AAAA` ;
- le statut `maintenance` reste dans silver, mais il est exclu de gold ;
- un poids de 0 n'est pas une erreur : c'est le signe d'un vol ;
- 32 variations restent vides dans gold : ne pas les remplacer par 0.

## Phase 2 : flux Kafka

1. Dans la VM : `bash ~/bigdata2-vm/bd2.sh streaming`, attendre une minute, puis `bash ~/bigdata2-vm/bd2.sh ready`.
2. Créer le topic (une seule fois) :
   ```bash
   docker exec bd2-kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --topic ruches.events --partitions 3 --replication-factor 1
   ```
3. Exécuter `phase2_rucheconnect.ipynb`, cellule par cellule.

| Contrôle | Résultat |
|---|---|
| Messages = silver + doublons + rejets | 81 464 = 79 828 + 824 + 812 |
| Après deux arrêts du flux | 81 464 lignes, ni perte ni doublon ajouté |
| Après rejeu complet du topic | contenu identique |
| Gold (24 ruchers × 4 392 heures) | 105 408 lignes, dont 40 variations vides |

| Alerte | Règle (mesures `normal` seulement) | Dans le flux |
|---|---|---|
| Vol | le poids passe sous 1 kg | 4 |
| Essaimage | perte de 1 à 4 kg | 14 |
| Colonie faible | moins de 31 °C, deux fois de suite | 6 |
| Récolte | perte de plus de 4 kg, sans tomber à 0 | 4 (40 alertes : 10 ruches par rucher) |

⚠️ Relancer la phase 1 remet silver et gold à l'historique seul. Il faut ensuite relancer les parties 5 à 7 de la phase 2.

## Phase 3 : prévision (Databricks, sans la VM)

1. Créer un compte **Databricks Free Edition**.
2. Dans **Catalog → workspace → default**, créer un volume `ruche` et y téléverser `rucheconnect/export/gold_rucher_heure.csv`.
3. Importer `phase3_rucheconnect.ipynb` et choisir le calcul **Serverless**, environnement **version 4 ou plus**.
4. Exécuter les cellules, puis télécharger `previsions.csv` (8 064 lignes) dans `rucheconnect/export/`.
5. Exporter le notebook avec ses résultats.

Erreur moyenne du 19 avril au 2 mai, obtenue sur Databricks (voir `phase3_rucheconnect_execute.ipynb`) :

| Méthode | Erreur moyenne |
|---|---|
| Règle du cahier (même rucher, heure et jour de semaine) | 30,15 g |
| La veille, même heure | 10,51 g |
| 14 derniers jours, même heure | 8,31 g |
| **Modèle GBT** | **5,35 g** |

## Phase 4 : Power BI

1. Dans la VM : `bash ~/bigdata2-vm/bd2.sh sql`, attendre une minute, puis `bash ~/bigdata2-vm/bd2.sh ready`.
2. Exécuter `phase4_rucheconnect.ipynb` (environ une minute). Il charge `previsions.csv` dans la table Iceberg `gold_previsions`, puis publie cinq tables dans PostgreSQL avec Trino.
3. Vérifier que le compte **en lecture seule** ne peut pas créer de table (partie 4 du notebook), et faire la capture.
4. Ouvrir `tableau_de_bord_final.pbix`, ou reconstruire le tableau de bord avec [le guide Power BI](rucheconnect/guide_powerbi.md).

| Table PostgreSQL | Lignes |
|---|---|
| `ruche_ruchers` | 24 |
| `ruche_gold_heure` | 105 408 |
| `ruche_previsions` | 8 064 |
| `ruche_reel_prevu` | 8 064, dont 8 sans valeur réelle |
| `ruche_alertes` | 113, dont 80 récoltes |

## Limites à citer

- Les données sont fictives : la détection parfaite des alertes ne serait pas atteinte avec de vrais capteurs.
- L'arrivée dans bronze est continue, mais silver, gold et les alertes sont recalculés en relançant les cellules.
- Le modèle prévoit **une heure à l'avance** et utilise la météo observée, pas une prévision météo.
- La nuit, la règle des 14 derniers jours fait un peu mieux que le modèle.

## En cas de problème

| Symptôme | Solution |
|---|---|
| Le notebook reste bloqué à la connexion | Vérifier le mode de la VM avec `bd2.sh ready` |
| `Connection timed out` | Fermer Docker Desktop et les gros programmes, puis vérifier que la VM n'est pas figée |
| `scp: stat local "rucheconnect"` | La commande a été lancée dans la VM : la lancer depuis Windows |
| `No module named 'pyspark'` | Choisir le kernel `venv-ruche` |

## Travailler en équipe

```bash
git pull                          # avant de commencer
git checkout -b phase4-powerbi    # une branche par tâche
git add <fichiers>
git commit -m "Description courte"
git push -u origin phase4-powerbi
```
Ouvrir ensuite une *pull request* sur GitHub. Ne jamais publier de mot de passe dans le dépôt.
