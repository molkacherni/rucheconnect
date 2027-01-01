# Démonstration RucheConnect

Déroulé d'environ 10 minutes, à trois. La durée exacte est à confirmer avec l'enseignant. La répartition ci-dessous est une proposition : chacun doit aussi savoir répondre sur les autres parties.

**Principe :** rester en mode `sql` du début à la fin. Changer de mode prend environ une minute et arrête des services. Kafka et l'entraînement se montrent donc avec les notebooks déjà exécutés (`*_execute.ipynb`).

## Avant de passer (15 minutes avant)

- [ ] Fermer les programmes inutiles, démarrer la VM.
- [ ] `bash ~/bigdata2-vm/bd2.sh sql`, attendre une minute, puis `bash ~/bigdata2-vm/bd2.sh ready`.
- [ ] Ouvrir Power BI avec `rucheconnect/tableau_de_bord_final.pbix`. Il fonctionne même si la VM est arrêtée.
- [ ] Ouvrir dans VS Code les notebooks exécutés des phases 1, 2 et 3.
- [ ] Ouvrir deux terminaux sur la VM :
  ```bash
  docker exec -it bd2-trino trino
  ```
  ```bash
  docker exec -it bd2-postgres psql -h 127.0.0.1 -U bd2_reader -d serving
  ```
- [ ] Garder le dossier `captures` ouvert : c'est le plan de secours.

## Déroulé

| Temps | Qui | Montrer | Dire |
|---|---|---|---|
| 1 min | Molka | Schéma du README | 240 ruches, 24 ruchers. On prévoit la variation de poids et on détecte les événements. Les données sont fictives. |
| 2 min | Sarra | Trino : requêtes 1 et 2 | Bronze conserve, silver nettoie, gold répond. Chaque ligne écartée a un motif. |
| 2 min | Ala | Notebook 2 exécuté, parties 3 et 4 | Deux arrêts du flux : ni perte, ni doublon ajouté. Le rejeu donne la même table. |
| 2 min | Molka | Notebook 3 exécuté, partie 6 | 5,35 g d'erreur contre 8,31 g pour la meilleure règle simple, sur des dates jamais vues. |
| 2 min | Sarra | Power BI, les trois pages, puis requête 3 | Réel, prévu et écart. Le compte lecteur ne peut pas créer de table. |
| 1 min | Ala | Note de synthèse | Deux limites et une amélioration. |

### Requête 1 : les tables (Trino)
```sql
SHOW TABLES FROM polaris.ruche;
```

### Requête 2 : les rejets expliqués (Trino)
```sql
SELECT motif_rejet, count(*) AS lignes
FROM polaris.ruche.silver_rejets
GROUP BY motif_rejet ORDER BY lignes DESC;
```
Attendu : 5 262, 3 242 et 2 127, soit 10 631 rejets (9 819 dans l'historique et 812 dans le flux).

### Requête 3 : la lecture seule (psql)
```sql
SELECT count(*) FROM ruche_reel_prevu;
CREATE TABLE interdit (i int);
```
Attendu : 8064, puis `permission denied for schema public`.

### Dans Power BI
1. **Vue d'ensemble :** montrer 8 h (les butineuses sortent, le poids baisse), puis 14 h (le nectar arrive).
2. **Réel et prévu :** choisir `11 Siliana`, puis réduire la période à trois jours.
3. **Alertes :** choisir `vol`. Il y a quatre vols, tous la nuit.

## Questions probables

**Pourquoi trois couches ?** Si une règle de nettoyage est fausse, on recalcule silver et gold depuis bronze, sans redemander les fichiers.

**Pourquoi Iceberg plutôt que de simples fichiers Parquet ?** Iceberg garde une photo de la table à chaque écriture. Dans la phase 1, on a ajouté 1 000 lignes par erreur, puis on est revenu à l'état précédent.

**À quoi sert Polaris ?** C'est le catalogue : il sait où se trouve chaque table. Spark et Trino lisent donc les mêmes tables.

**Comment évitez-vous les doublons dans le flux ?** Le checkpoint retient la position lue dans Kafka. Le couple `partition`, `offset` identifie chaque message. Ensuite, `MERGE` n'ajoute une mesure dans silver que si elle n'y est pas déjà.

**Pourquoi `ruche_id` comme clé Kafka ?** Une même clé va toujours dans la même partition : les mesures d'une ruche restent dans l'ordre.

**Pourquoi ne pas mélanger les dates au hasard pour tester le modèle ?** Le modèle verrait le futur pendant l'entraînement, et l'erreur serait trop flatteuse.

**Votre règle de comparaison n'est-elle pas trop faible ?** Celle du cahier l'est (30,15 g), car elle mélange l'hiver et le printemps. On compare donc aussi à la moyenne des 14 jours précédents (8,31 g).

**Le modèle est-il toujours meilleur ?** Non. La nuit, la règle simple fait un peu mieux : environ 4 g contre 5 g. Le modèle gagne surtout quand il pleut : 6 g contre 72 g.

**Peut-il prévoir deux semaines à l'avance ?** Non. Il utilise la mesure de l'heure précédente, donc il prévoit une heure à l'avance.

**Pourquoi 80 alertes de récolte ?** L'apiculteur récolte tout un rucher, soit 10 ruches. 8 récoltes donnent 80 alertes.

**Pourquoi Databricks pour le modèle ?** Dans cette version, Spark Connect ne permet pas d'utiliser MLlib depuis le notebook Windows.

**Pourquoi PostgreSQL entre Trino et Power BI ?** Power BI lit de petites tables déjà prêtes, avec un compte qui ne peut rien modifier.

## En cas de panne

| Problème | Solution |
|---|---|
| La VM ou Trino ne répond pas | Montrer les captures `phase1_trino_comptages.png` et `N3_trino_tables.png`, et continuer |
| psql ne se connecte pas | Montrer `N4_lecture_seule.png` |
| Power BI ne s'ouvre pas | Montrer les trois captures `phase4_page…` |

Faire au moins une répétition complète, avec un chronomètre.
