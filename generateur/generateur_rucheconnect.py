"""Générateur de données RucheConnect (données FICTIVES, graine fixe).

Usage :  python generateur/generateur_rucheconnect.py   (numpy et pandas : voir requirements.txt)
Produit, dans generateur/donnees_generees/ :
          depot   -> fichiers de la phase 1 (à copier sur la VM)
          flux    -> événements JSON de la phase 2 (Kafka)
          verite  -> corrigé : comptages attendus et vrais événements
"""
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

GRAINE = 42
DEBUT = pd.Timestamp("2025-11-01")
JOURS_HISTORIQUE = 169          # 1er novembre 2025 -> 18 avril 2026
JOURS_FLUX = 14                 # 19 avril -> 2 mai 2026 (saison d'essaimage)
RUCHES_PAR_RUCHER = 10
# Dossier séparé : il est effacé à chaque lancement, il ne doit jamais contenir les notebooks
SORTIE = Path(__file__).resolve().parent / "donnees_generees"

# Taux de défauts (part des lignes)
TX_DOUBLON, TX_RUCHE_NULLE, TX_POIDS, TX_TEMP = 0.01, 0.005, 0.003, 0.002
TX_MAINTENANCE = 0.03           # information métier, PAS une erreur
FICHIERS_DATE_FR = [37, 88, 140]  # numéros des jours au format JJ/MM/AAAA

RUCHERS = [  # gouvernorat, zone climatique (simplifiée)
    ("Tunis", "littoral"), ("Ariana", "littoral"), ("Ben Arous", "littoral"),
    ("Manouba", "littoral"), ("Nabeul", "littoral"), ("Zaghouan", "interieur"),
    ("Bizerte", "littoral"), ("Béja", "interieur"), ("Jendouba", "interieur"),
    ("Le Kef", "interieur"), ("Siliana", "interieur"), ("Sousse", "littoral"),
    ("Monastir", "littoral"), ("Mahdia", "littoral"), ("Sfax", "littoral"),
    ("Kairouan", "interieur"), ("Kasserine", "interieur"), ("Sidi Bouzid", "interieur"),
    ("Gabès", "sud"), ("Médenine", "sud"), ("Tataouine", "sud"),
    ("Gafsa", "sud"), ("Tozeur", "sud"), ("Kébili", "sud"),
]


def bosse(h, centre, largeur):
    return np.exp(-(((h - centre) / largeur) ** 2) / 2)


def main():
    rng = np.random.default_rng(GRAINE)
    if SORTIE.exists():
        shutil.rmtree(SORTIE)
    for d in ("depot/mesures", "depot/ruchers", "depot/ruches", "depot/meteo", "flux", "verite"):
        (SORTIE / d).mkdir(parents=True)

    n_jours = JOURS_HISTORIQUE + JOURS_FLUX
    n_heures, n_hist = n_jours * 24, JOURS_HISTORIQUE * 24
    heures = pd.date_range(DEBUT, periods=n_heures, freq="h")
    h = heures.hour.to_numpy()
    jour_annee = heures.dayofyear.to_numpy()
    jour = np.arange(n_heures) / 24

    # ---- Référentiels
    ruchers = pd.DataFrame(RUCHERS, columns=["gouvernorat", "zone_climat"])
    ruchers.insert(0, "rucher_id", range(1, len(ruchers) + 1))
    ruches = pd.DataFrame([(f"RUC-{r:02d}-{i + 1:02d}", r) for r in ruchers.rucher_id
                           for i in range(RUCHES_PAR_RUCHER)], columns=["ruche_id", "rucher_id"])
    n_r = len(ruches)

    # ---- Météo : température et épisodes de pluie, par rucher
    decal = {"littoral": 0.0, "interieur": -1.0, "sud": 3.0}
    ampl = {"littoral": 3.5, "interieur": 6.0, "sud": 6.5}
    p_pluie = {"littoral": 0.012, "interieur": 0.012, "sud": 0.004}
    alea = np.zeros(n_jours)
    for j in range(1, n_jours):
        alea[j] = 0.75 * alea[j - 1] + rng.normal(0, 1.6)
    saison = 18.5 + 7.5 * np.cos(2 * np.pi * (jour_annee - 210) / 365)
    temp = np.empty((len(ruchers), n_heures))
    pluie = np.zeros((len(ruchers), n_heures))
    for k, zone in enumerate(ruchers.zone_climat):
        for d in np.flatnonzero(rng.random(n_heures) < p_pluie[zone]):
            duree = int(rng.integers(2, 11))
            pluie[k, d:d + duree] = rng.gamma(1.5, 1.2, len(pluie[k, d:d + duree])) + 0.1
        temp[k] = (saison + decal[zone] + ampl[zone] * np.cos(2 * np.pi * (h - 15) / 24)
                   + np.repeat(alea, 24) - 2 * (pluie[k] > 0) + rng.normal(0, 0.5, n_heures))
    temp, pluie = temp.round(1), pluie.round(1)
    meteo = pd.DataFrame({
        "rucher_id": np.repeat(ruchers.rucher_id.to_numpy(), n_heures),
        "heure": np.tile(heures.strftime("%Y-%m-%d %H:%M:%S"), len(ruchers)),
        "temperature_c": temp.ravel(), "pluie_mm": pluie.ravel(),
    })

    # ---- Miellée (abondance de fleurs) : faible en hiver, forte au printemps
    miellee = 0.15 + 0.85 / (1 + np.exp(-(jour - 122) / 9))
    nuit = ((h >= 20) | (h < 6)).astype(float)

    # ---- Poids (kg) et température interne, matrice ruche x heure
    var = np.empty((n_r, n_heures))
    t_int = np.empty((n_r, n_heures))
    for i, r in enumerate(ruches.rucher_id):
        force = rng.uniform(0.75, 1.25)
        sortie = np.clip((temp[r - 1] - 10) / 8, 0, 1) * np.where(pluie[r - 1] > 0, 0.05, 1.0)
        g = miellee * force * (sortie * (160 * bosse(h, 14, 2.5) - 55 * bosse(h, 8.5, 1.0)) - 8 * nuit) - 3
        var[i] = g * rng.normal(1, 0.12, n_heures) / 1000
        t_int[i] = 34.8 + 0.03 * (temp[r - 1] - 18) + rng.normal(0, 0.35, n_heures)
    var[:, 0] = rng.uniform(26, 38, n_r)

    maintenance = rng.random((n_r, n_heures)) < TX_MAINTENANCE
    evenements = []

    # Récoltes : tout le rucher, à 10 h, notées « maintenance »
    ordre_ruchers = rng.permutation(len(ruchers))
    for q, k in enumerate(ordre_ruchers[:8]):
        j0 = int(rng.integers(JOURS_HISTORIQUE - 14, JOURS_HISTORIQUE - 2)) if q < 4 \
            else int(rng.integers(JOURS_HISTORIQUE + 2, n_jours - 2))
        d = j0 * 24 + 10
        idx = np.flatnonzero(ruches.rucher_id.to_numpy() == k + 1)
        var[idx, d] -= rng.uniform(7, 12, len(idx))
        maintenance[idx, d] = True
        evenements.append((f"rucher {k + 1}", "recolte", "historique" if q < 4 else "flux", d, d))

    # Événements d'une ruche, hors ruchers récoltés ; une ruche touchée au plus une fois
    libres = rng.permutation(np.flatnonzero(~np.isin(ruches.rucher_id.to_numpy() - 1, ordre_ruchers[:8])))
    plan = [("historique", "essaimage", 6), ("historique", "colonie_faible", 3),
            ("flux", "essaimage", 14), ("flux", "vol", 4), ("flux", "colonie_faible", 6)]
    pos, vols = 0, []
    for periode, genre, nombre in plan:
        for _ in range(nombre):
            i = libres[pos]; pos += 1
            if periode == "historique":     # essaims en fin d'hiver / printemps
                j0 = int(rng.integers(135, JOURS_HISTORIQUE - 3))
            else:
                j0 = int(rng.integers(JOURS_HISTORIQUE + 1, n_jours - 3))
            if genre == "essaimage":
                d = f = j0 * 24 + int(rng.integers(10, 16))
                var[i, d] -= rng.uniform(1.6, 3.0)
                maintenance[i, d - 1:d + 2] = False
            elif genre == "vol":
                d, f = j0 * 24 + int(rng.integers(0, 5)), n_heures - 1
                maintenance[i, d:] = False
                vols.append((i, d))
            else:
                d = j0 * 24 + int(rng.integers(0, 24))
                f = min(n_heures - 1, d + int(rng.integers(48, 97)))
                t_int[i, d:f + 1] -= rng.uniform(6, 9)
            evenements.append((ruches.ruche_id[i], genre, periode, d, f))

    poids = np.cumsum(var, axis=1) + rng.normal(0, 0.010, (n_r, n_heures))
    poids += np.where(maintenance, rng.uniform(0.4, 2.0, (n_r, n_heures)), 0)  # balance perturbée
    for i, d in vols:
        poids[i, d:] = 0.0
        t_int[i, d:] = temp[ruches.rucher_id[i] - 1, d:]
    poids, t_int = poids.round(3), t_int.round(1)
    assert poids.min() >= 0 and poids.max() < 150, "un poids normal dépasse le seuil de rejet"

    # ---- Une ligne par ruche et par heure
    n = n_r * n_heures
    df = pd.DataFrame({
        "mesure_id": [f"M{i:08d}" for i in range(1, n + 1)],
        "ruche_id": np.tile(ruches.ruche_id.to_numpy(), n_heures),
        "rucher_id": np.tile(ruches.rucher_id.to_numpy(), n_heures),
        "ts": np.repeat(heures.to_numpy(), n_r),
        "poids_kg": poids.T.ravel(),
        "temp_interne_c": t_int.T.ravel(),
        "statut": np.where(maintenance.T.ravel(), "maintenance", "normal"),
    })
    df["heure_mesure"] = df.ts.dt.strftime("%Y-%m-%d %H:%M:%S")

    # ---- Défauts : une ligne défectueuse a un seul défaut
    u = rng.random(n)
    s1, s2 = TX_RUCHE_NULLE, TX_RUCHE_NULLE + TX_POIDS
    s3 = s2 + TX_TEMP
    m_nul, m_poids, m_temp = u < s1, (u >= s1) & (u < s2), (u >= s2) & (u < s3)
    m_dbl = (u >= s3) & (u < s3 + TX_DOUBLON)
    df.loc[m_nul, "ruche_id"] = None
    k = int(m_poids.sum())
    df.loc[m_poids, "poids_kg"] = np.where(rng.random(k) < 0.5, -rng.uniform(0.5, 40, k),
                                           rng.uniform(500, 999, k)).round(3)
    df.loc[m_temp, "temp_interne_c"] = rng.choice([-99.0, 85.0], int(m_temp.sum()))
    df["defaut"] = np.select([m_nul, m_poids, m_temp],
                             ["ruche_manquante", "poids_invalide", "temperature_invalide"], "")

    cols = ["mesure_id", "ruche_id", "rucher_id", "heure_mesure", "poids_kg", "temp_interne_c", "statut"]
    est_hist = (df.ts < heures[n_hist]).to_numpy()

    # ---- Historique : un CSV par jour
    hist = pd.concat([df[est_hist], df[est_hist & m_dbl]], ignore_index=True)
    lignes_fr = 0
    for j, (date, bloc) in enumerate(hist.groupby(hist.ts.dt.normalize()), start=1):
        bloc = bloc.sample(frac=1, random_state=GRAINE + j)
        if j in FICHIERS_DATE_FR:
            bloc = bloc.assign(heure_mesure=bloc.ts.dt.strftime("%d/%m/%Y %H:%M:%S"))
            lignes_fr += len(bloc)
        bloc[cols].to_csv(SORTIE / f"depot/mesures/mesures_{date:%Y-%m-%d}.csv", index=False, lineterminator="\n")
    ruchers.to_csv(SORTIE / "depot/ruchers/ruchers.csv", index=False, lineterminator="\n")
    ruches.to_csv(SORTIE / "depot/ruches/ruches.csv", index=False, lineterminator="\n")
    meteo.to_csv(SORTIE / "depot/meteo/meteo_horaire.csv", index=False, lineterminator="\n")

    # ---- Flux : ordre d'arrivée, avec doublons et 2 % de messages en retard (1 à 3 h)
    fl = pd.concat([df[~est_hist], df[~est_hist & m_dbl]], ignore_index=True)
    retard = np.where(rng.random(len(fl)) < 0.02, rng.uniform(1, 3, len(fl)), rng.uniform(0, 0.05, len(fl)))
    fl = fl.assign(arrivee=fl.ts + pd.to_timedelta(retard, unit="h")).sort_values(["arrivee", "mesure_id"], kind="stable")
    with open(SORTIE / "flux/mesures_flux.jsonl", "w", encoding="utf-8", newline="\n") as s:
        for ligne in fl[cols].astype(object).where(fl[cols].notna(), None).to_dict("records"):
            s.write(json.dumps(ligne, ensure_ascii=False) + "\n")

    # ---- Corrigé
    ev = pd.DataFrame(evenements, columns=["cible", "type", "periode", "debut", "fin"])
    ev["debut"], ev["fin"] = heures[ev.debut], heures[ev.fin]
    ev.sort_values(["debut", "cible"]).to_csv(SORTIE / "verite/evenements.csv", index=False, lineterminator="\n")

    def bilan(masque, total):
        d = df[masque]
        rejets = d.defaut[d.defaut != ""].value_counts().sort_index()
        return {"lignes_bronze": int(total), "doublons": int(total - len(d)),
                "rejets": {c: int(v) for c, v in rejets.items()},
                "lignes_silver": int(len(d) - rejets.sum()),
                "dont_maintenance_dans_silver": int(((d.defaut == "") & (d.statut == "maintenance")).sum())}

    attendu = {"historique": bilan(est_hist, len(hist)), "flux": bilan(~est_hist, len(fl)),
               "lignes_date_jj_mm_aaaa": lignes_fr,
               "lignes_gold_historique": len(ruchers) * n_hist, "lignes_meteo": len(meteo)}
    (SORTIE / "verite/bilan_attendu.json").write_text(
        json.dumps(attendu, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(attendu, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
