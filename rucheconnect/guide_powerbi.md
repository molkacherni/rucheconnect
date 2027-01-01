# Guide Power BI : tableau de bord RucheConnect

Ce guide construit le tableau de bord de la phase 4 en trois pages. Power BI est ici en anglais : les noms des menus sont donc donnés en anglais.

## 1. Avant de commencer

- La VM est en mode `sql` (`bash ~/bigdata2-vm/bd2.sh ready`).
- Le notebook `phase4_rucheconnect.ipynb` a été exécuté en entier, et tous ses contrôles affichent `OK`.
- Le compte lecteur et son mot de passe sont dans le tableau d'accès du TP1. Ne les écrivez jamais dans ce dépôt.

## 2. Se connecter

1. Ouvrir Power BI Desktop, puis **Blank report**.
2. **Home > Get data > More…**, chercher `PostgreSQL database`, puis **Connect**.
3. Server : `192.168.56.10:5432`. Database : `serving`. Mode : **Import**. Puis **OK**.
4. Choisir l'onglet **Database** à gauche, et saisir le compte **lecteur** (pas le compte administrateur).
5. Si Power BI signale une connexion non chiffrée, accepter : la VM est locale.
6. Cocher ces cinq tables, puis **Load** :

| Table | Contenu | Lignes |
|---|---|---|
| `ruche_ruchers` | les ruchers et leur zone climatique | 24 |
| `ruche_gold_heure` | variation de poids réelle, par rucher et par heure | 105 408 |
| `ruche_previsions` | prévisions du modèle | 8 064 |
| `ruche_reel_prevu` | réel, prévu et écart côte à côte | 8 064 |
| `ruche_alertes` | vols, essaimages, colonies faibles et récoltes | 113 |

Ne cochez pas les tables `gold_demande_…` : elles viennent du cours.

## 3. Préparer le modèle

**Renommer les tables.** Power BI peut les appeler `public ruche_ruchers`, etc. Dans le panneau **Data**, double-cliquer sur chaque nom et retirer `public `. Les formules ci-dessous utilisent les noms courts.

**Vérifier les relations.** Ouvrir **Model view** (icône à gauche). `ruche_ruchers` doit être reliée aux quatre autres tables par `rucher_id`, avec `1` côté `ruche_ruchers` et `*` de l'autre côté. S'il manque un lien, faire glisser `rucher_id` de `ruche_ruchers` vers l'autre table. S'il existe un lien direct entre deux autres tables, le supprimer.

**Créer les mesures.** Revenir dans **Report view**, puis pour chaque ligne : clic droit sur la table `ruche_reel_prevu` > **New measure**, coller la formule, valider avec Entrée.

```dax
Nombre de ruchers = COUNTROWS(ruche_ruchers)
```
```dax
Mesures valides = SUM(ruche_gold_heure[nb_mesures])
```
```dax
Variation moyenne (g) = AVERAGE(ruche_gold_heure[variation_moyenne_g])
```
```dax
Réel (g) = AVERAGE(ruche_reel_prevu[reel_g])
```
```dax
Prévu (g) = AVERAGE(ruche_reel_prevu[prevu_g])
```
```dax
Écart (g) = AVERAGE(ruche_reel_prevu[ecart_g])
```
```dax
Erreur moyenne (g) = AVERAGE(ruche_reel_prevu[ecart_absolu_g])
```
```dax
Alertes = COUNTROWS(ruche_alertes)
```
```dax
Alertes à traiter = CALCULATE(COUNTROWS(ruche_alertes), ruche_alertes[type_alerte] <> "recolte")
```

L'écart est le réel moins le prévu : il peut être négatif. L'erreur moyenne ignore le signe : c'est elle qui mesure la qualité du modèle. Une récolte est une perte de poids voulue par l'apiculteur, elle ne compte donc pas comme alerte à traiter.

Pour régler les décimales : cliquer sur la mesure, puis **Measure tools > Decimal places** (2 pour l'erreur moyenne, 1 pour les autres valeurs en grammes).

## 4. Page 1 : Vue d'ensemble

Double-cliquer sur l'onglet `Page 1` et l'appeler `Vue d'ensemble`.

**Indicateurs clés.** Ajouter quatre visuels **Card**, un par mesure. Sans aucun filtre, ils doivent afficher :

| Carte | Valeur attendue |
|---|---|
| Nombre de ruchers | 24 |
| Mesures valides | 1 011 812 |
| Erreur moyenne (g) | 5.35 |
| Alertes à traiter | 33 |

Si une carte affiche `1M` : **Format visual**, chercher **Display units**, choisir **None**.

**Carte thermique rucher × heure.**

1. Ajouter un visuel **Matrix**.
2. Rows : `ruche_ruchers[rucher]`. Columns : `ruche_gold_heure[heure_jour]`. Values : `Variation moyenne (g)`.
3. **Format visual > Cell elements** : activer **Background color**, puis cliquer sur **fx**.
4. Format style : **Gradient**. Cocher **Add a middle color**. Minimum : orange. Center : **Custom**, valeur `0`, blanc. Maximum : bleu. Puis **OK**.
5. Désactiver **Row subtotals** et **Column subtotals**.

À lire : les ruches perdent un peu de poids la nuit et vers 8 h, quand les butineuses sortent (environ −10 g). Elles en gagnent l'après-midi, avec un maximum vers 14 h (environ +54 g).

## 5. Page 2 : Réel et prévu

Nouvelle page (**+** en bas), nommée `Réel et prévu`.

1. **Filtre rucher** : visuel **Slicer** avec `ruche_ruchers[rucher]`. Dans **Format visual > Slicer settings**, choisir le style **Dropdown** et activer **Single select**.
2. **Filtre dates** : deuxième **Slicer** avec `ruche_reel_prevu[jour]`. Si Power BI affiche année, trimestre et mois, cliquer sur la flèche à côté de `jour` et choisir `jour` au lieu de **Date Hierarchy**.
3. **Les deux courbes** : visuel **Line chart**. X-axis : `ruche_reel_prevu[heure]` (choisir `heure`, pas **Date Hierarchy**). Y-axis : `Réel (g)` et `Prévu (g)`.
4. **L'écart** : sous les courbes, visuel **Clustered column chart**. X-axis : `ruche_reel_prevu[heure]`. Y-axis : `Écart (g)`.
5. **Carte** : `Erreur moyenne (g)`.

Contrôle : avec le rucher `11 Siliana` et toutes les dates, l'erreur moyenne est de **6.28**. Avec toutes les dates, les courbes vont du 19 avril au 2 mai 2026 ; choisir trois ou quatre jours les rend plus lisibles.

Huit heures n'ont pas de valeur réelle. Elles ne comptent pas dans l'erreur moyenne.

## 6. Page 3 : Alertes

Nouvelle page, nommée `Alertes`.

1. **Barres** : visuel **Clustered bar chart**. Y-axis : `ruche_alertes[type_alerte]`. X-axis : `Alertes`.
2. **Filtre** : **Slicer** avec `ruche_alertes[type_alerte]`.
3. **Liste** : visuel **Table** avec `ruche_id`, `ruche_ruchers[rucher]`, `heure` (pas **Date Hierarchy**), `type_alerte`, `perte_kg` et `periode`. Pour `perte_kg`, cliquer sur la flèche du champ et choisir **Don't summarize**.

| Type | Nombre attendu |
|---|---|
| recolte | 80 |
| essaimage | 20 |
| colonie_faible | 9 |
| vol | 4 |

Les quatre vols ont lieu la nuit, entre 2 h et 4 h : deux à Gafsa, un à Siliana, un à Zaghouan.

## 7. Enregistrer et rendre

1. **File > Save as** : `rucheconnect/tableau_de_bord_rucheconnect.pbix`.
2. Faire une capture de chaque page (`Windows + Maj + S`) dans le dossier `captures` :
   - `phase4_page1_vue_ensemble.png`
   - `phase4_page2_reel_prevu.png`
   - `phase4_page3_alertes.png`
3. Ajouter `N4_lecture_seule.png`, la capture du refus `permission denied` (partie 4 du notebook).

Les données sont copiées dans le fichier `.pbix` : le tableau de bord s'ouvre donc même si la VM est arrêtée. La VM ne sert que pour **Refresh**.

## En cas de problème

| Message ou symptôme | Solution |
|---|---|
| Connexion impossible ou délai dépassé | Vérifier que la VM tourne et qu'elle est en mode `sql`. |
| Mot de passe refusé | **File > Options and settings > Data source settings**, choisir la source, **Edit Permissions**, puis corriger le compte. |
| Les tables `ruche_…` n'apparaissent pas | Exécuter d'abord le notebook de la phase 4. |
| Une formule est en erreur | Vérifier que les tables ont été renommées sans `public`. |
| La même valeur partout dans la carte thermique | Une relation manque : revoir la partie 3. |
| La courbe n'a qu'un seul point | L'axe utilise **Date Hierarchy** : choisir `heure`. |
