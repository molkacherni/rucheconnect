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
| 1 | Lakehouse bronze, silver, gold | ✅ Exécutée, contrôles OK, captures faites |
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
| `generateur/generateur_rucheconnect.py` | Générateur des données fictives, avec une graine fixe |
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

## Recréer les données (facultatif, exigence N2)

Les données sont déjà dans le dépôt. Pour prouver qu'elles sont reproductibles, les recréer puis les comparer (moins d'une minute, sans la VM) :
```powershell
& $HOME\venv-ruche\Scripts\python generateur\generateur_rucheconnect.py
git diff --no-index --stat --ignore-cr-at-eol rucheconnect/depot generateur/donnees_generees/depot
git diff --no-index --stat --ignore-cr-at-eol rucheconnect/flux generateur/donnees_generees/flux
git diff --no-index --stat --ignore-cr-at-eol rucheconnect/verite generateur/donnees_generees/verite
```
Résultat attendu : les trois comparaisons n'affichent **aucune différence**. La graine est `42`. Le dossier `generateur/donnees_generees/` est effacé à chaque lancement et n'est pas envoyé sur GitHub.

## Ordre des étapes

| Étape | Où | Mode de la VM | Entrée | Sortie |
|---|---|---|---|---|
| 0. Installation | Windows | – | ce dépôt | données copiées sur la VM |
| 1. Lakehouse | VS Code | `batch`, puis `sql` | `depot/` | tables bronze, silver et gold |
| 2. Flux Kafka | VS Code | `streaming` | `flux/` | tables à jour, `gold_alertes` |
| 2 bis. Export | VS Code | `streaming` ou `batch` | `gold_rucher_heure` | `gold_rucher_heure.csv` |
| 3. Prévision | Databricks | VM inutile | `gold_rucher_heure.csv` | `previsions.csv` |
| 4. Publication | VS Code | `sql` | `previsions.csv` | tables PostgreSQL |
| 5. Tableau de bord | Power BI | `sql` pour charger | tables PostgreSQL | `tableau_de_bord_final.pbix` |

**Changer de mode** se fait toujours de la même façon, dans le terminal de la VM :
```bash
ssh bigdata@192.168.56.10               # depuis Windows, pour ouvrir le terminal de la VM
bash ~/bigdata2-vm/bd2.sh <mode>        # batch, streaming ou sql
# attendre environ une minute
bash ~/bigdata2-vm/bd2.sh ready         # tout doit être [OK]
```
Les tables sont conservées : seuls les services actifs changent. Les mots de passe sont dans le tableau d'accès du TP1, jamais dans ce dépôt.

## Phase 1 : lakehouse

**But :** transformer les fichiers CSV en tables fiables.

1. Passer la VM en mode `batch`.
2. Ouvrir `phase1_rucheconnect.ipynb` dans VS Code et choisir le kernel `venv-ruche`.
3. Exécuter les cellules **une par une**. Chaque contrôle doit afficher `OK`.

   | Partie | Ce qu'elle fait |
   |---|---|
   | 0 | connexion à Spark et création du namespace `polaris.ruche` |
   | 1 | bronze : copie des fichiers, tout en texte, avec le fichier d'origine et la date d'ingestion |
   | 2 | silver : typage, suppression des doublons, rejets avec motif |
   | 3 | gold : variation de poids moyenne par rucher et par heure, avec la météo |
   | 4 | bilan, puis erreur simulée et retour en arrière avec Iceberg |
   | 5 | contrôle avec Trino et MinIO (étapes suivantes) |

4. Mémoire : lancer `bash ~/bigdata2-vm/bd2.sh status` et faire la capture (`N1_batch.png`).
5. Passer en mode `sql` et ouvrir Trino :
   ```bash
   docker exec -it bd2-trino trino
   ```
   ```sql
   SHOW TABLES FROM polaris.ruche;
   SELECT count(*) FROM polaris.ruche.bronze_mesures;
   ```
   Taper `quit` pour sortir. Captures : `N3_trino_tables.png` et `phase1_trino_comptages.png`.
6. Ouvrir MinIO (`http://192.168.56.10:9001`), aller dans le dossier de `silver_mesures` et faire la capture (`phase1_minio_silver.png`).

| Poste | Lignes |
|---|---|
| **Bronze** | **983 116** |
| Doublons | 9 676 |
| Rejet : ruche manquante | 4 875 |
| Rejet : poids invalide | 2 983 |
| Rejet : température invalide | 1 961 |
| **Silver** | **963 621** |
| Gold (24 ruchers × 4 056 heures) | 97 344 |

Ces nombres sont ceux de la fin de la phase 1. La phase 2 ajoute ensuite des lignes à silver et à gold.

**Pièges :**
- 17 447 dates sont au format `JJ/MM/AAAA` ;
- le statut `maintenance` reste dans silver, mais il est exclu de gold ;
- un poids de 0 n'est pas une erreur : c'est le signe d'un vol ;
- 32 variations restent vides dans gold : ne pas les remplacer par 0.

## Phase 2 : flux Kafka

**But :** recevoir les mesures en continu, sans perte ni doublon, et créer les alertes.

1. Passer la VM en mode `streaming`.
2. Créer le topic (une seule fois) :
   ```bash
   docker exec bd2-kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --create --topic ruches.events --partitions 3 --replication-factor 1
   ```
3. Ouvrir `phase2_rucheconnect.ipynb`, kernel `venv-ruche`, et exécuter les cellules **une par une, dans l'ordre**.

   | Partie | Ce qu'elle fait |
   |---|---|
   | 1 | producteur : envoie les messages dans Kafka, jour par jour |
   | 2 | flux vers bronze : le nombre de lignes augmente en direct (F6) |
   | 3 | deux arrêts et deux reprises : ni perte, ni doublon ajouté (F7) |
   | 4 | rejeu complet du topic : même contenu (F8) |
   | 5 | mise à jour de silver avec `MERGE` |
   | 6 | mise à jour de gold |
   | 7 | alertes, puis comparaison avec le corrigé |

4. Mémoire : lancer `bash ~/bigdata2-vm/bd2.sh status` et faire la capture (`N1_streaming.png`).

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

### Exporter gold pour la phase 3

Le fichier est déjà dans `rucheconnect/export/`. Pour le recréer, exécuter ce code dans une nouvelle cellule, à la fin du notebook de la phase 2 :
```python
from pyspark.sql import SparkSession, functions as F

spark = SparkSession.builder.remote("sc://192.168.56.10:15002").getOrCreate()
spark.conf.set("spark.sql.session.timeZone", "UTC")

gold = (spark.table("polaris.ruche.gold_rucher_heure")
        .withColumn("heure", F.date_format("heure", "yyyy-MM-dd HH:mm:ss"))
        .orderBy("rucher_id", "heure").toPandas())
assert len(gold) == 105408
gold.to_csv("export/gold_rucher_heure.csv", index=False)
```

## Phase 3 : prévision (Databricks, sans la VM)

**But :** prévoir la variation de poids de chaque rucher, et vérifier que le modèle fait mieux qu'une règle simple.

1. Créer un compte **Databricks Free Edition** et se connecter.
2. Créer le volume : **Catalog → workspace → default → Create → Volume**, nom `ruche`.
3. Ouvrir ce volume et y téléverser `rucheconnect/export/gold_rucher_heure.csv`.
4. Importer le notebook : **Workspace → Import**, puis choisir `phase3_rucheconnect.ipynb`.
5. Ouvrir le notebook et choisir le calcul **Serverless**. Dans le panneau **Environment**, à droite, choisir la **version 4 ou plus** et l'appliquer.
6. Exécuter toutes les cellules, dans l'ordre. Chaque contrôle doit afficher `OK`.

   | Partie | Ce qu'elle fait |
   |---|---|
   | 1 et 2 | charge les données et crée les variables (heure, météo, heure précédente, veille) |
   | 3 | sépare les dates : entraînement, validation (5 au 18 avril), test (19 avril au 2 mai) |
   | 4 | calcule l'erreur des trois règles simples |
   | 5 et 6 | choisit le réglage du modèle, puis mesure l'erreur finale |
   | 7 | écrit `previsions.csv` |

7. Dans le volume `ruche`, télécharger `previsions.csv` et le placer dans `rucheconnect/export/`.
8. Exporter le notebook avec ses résultats (**File → Export**) sous le nom `phase3_rucheconnect_execute.ipynb`.

Erreur moyenne du 19 avril au 2 mai :

| Méthode | Erreur moyenne |
|---|---|
| Règle du cahier (même rucher, heure et jour de semaine) | 30,15 g |
| La veille, même heure | 10,51 g |
| 14 derniers jours, même heure | 8,31 g |
| **Modèle GBT** | **5,35 g** |

## Phase 4 : publication et Power BI

**But :** montrer le réel, le prévu et l'écart dans un tableau de bord en lecture seule.

### Publier les données
1. Fermer les programmes inutiles : Trino se bloque si Windows manque de mémoire.
2. Passer la VM en mode `sql`.
3. Ouvrir `phase4_rucheconnect.ipynb` et cliquer sur **Run All** (environ une minute). Tous les contrôles doivent afficher `OK`.

   | Partie | Ce qu'elle fait |
   |---|---|
   | 1 | charge `previsions.csv` dans la table Iceberg `gold_previsions` |
   | 2 | publie cinq tables dans PostgreSQL avec Trino |
   | 3 | compare PostgreSQL et Iceberg |
   | 4 | explique le test du compte en lecture seule |

| Table PostgreSQL | Lignes |
|---|---|
| `ruche_ruchers` | 24 |
| `ruche_gold_heure` | 105 408 |
| `ruche_previsions` | 8 064 |
| `ruche_reel_prevu` | 8 064, dont 8 sans valeur réelle |
| `ruche_alertes` | 113, dont 80 récoltes |

### Prouver la lecture seule (N4)
4. Dans la VM, se connecter avec le compte lecteur :
   ```bash
   docker exec -it bd2-postgres psql -h 127.0.0.1 -U bd2_reader -d serving
   ```
   ```sql
   SELECT count(*) FROM ruche_reel_prevu;
   CREATE TABLE interdit (i int);
   ```
   Résultat attendu : `8064`, puis `permission denied for schema public`. Capture : `N4_lecture_seule.png`. Taper `\q` pour sortir.

### Ouvrir ou refaire le tableau de bord
5. Ouvrir `rucheconnect/tableau_de_bord_final.pbix` avec Power BI Desktop. Il contient déjà les données : la VM n'est utile que pour **Refresh**.
6. Pour le refaire depuis le début, suivre [le guide Power BI](rucheconnect/guide_powerbi.md).
7. Faire une capture de chaque page dans `captures/`.

| Page | Contenu | Valeurs attendues |
|---|---|---|
| Vue d'ensemble | indicateurs et carte thermique rucher × heure | 24 ruchers, 1 011 812 mesures, 5,35 g, 33 alertes à traiter |
| Réel et prévu | courbes, écart, filtres par rucher et par dates | 6,28 g pour `11 Siliana` |
| Alertes | nombre par type et liste | 80 récoltes, 20 essaimages, 9 colonies faibles, 4 vols |

## Livrables et démonstration

| Livrable demandé | Où le trouver |
|---|---|
| Notebooks exécutés des quatre phases | `rucheconnect/phase1…4_rucheconnect_execute.ipynb` |
| Bilan de qualité (phase 1) | notebook 1, partie 4, et tableau ci-dessus |
| Bilan du flux (phase 2) | notebook 2, parties 3 et 4, et tableau ci-dessus |
| Comparatif des erreurs (phase 3) | notebook 3, partie 6, et tableau ci-dessus |
| Tableau de bord et captures | `rucheconnect/tableau_de_bord_final.pbix` et `captures/` |
| Note de deux pages | [note_rucheconnect.pdf](note_rucheconnect.pdf) |

Le déroulé, les requêtes et les questions probables sont dans [demonstration.md](demonstration.md).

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
| Trino ne répond plus (`timed out`) | Libérer de la mémoire sous Windows, attendre, puis relancer le notebook de la phase 4 : il vide la table avant de la remplir, donc sans doublon |
| Power BI : **OK** reste gris avec un triangle à côté de **Server** | Retaper l'adresse à la main, sans espace |
| Databricks : erreur avec MLlib | Vérifier que l'environnement est en version 4 ou plus |

## Travailler en équipe

```bash
git pull                          # avant de commencer
git checkout -b ma-modification   # une branche par tâche
git add <fichiers>
git commit -m "Description courte"
git push -u origin ma-modification
```
Ouvrir ensuite une *pull request* sur GitHub. Ne jamais publier de mot de passe dans le dépôt.
