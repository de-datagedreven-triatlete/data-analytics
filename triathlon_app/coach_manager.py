import json
import os
import pandas as pd
from datetime import date, datetime
from pathlib import Path

DATABRICKS_VOLUME_PAD = "/Volumes/workspace/default/triathlon_data/coach_settings.json"
if DATABRICKS_VOLUME_PAD and os.path.exists(os.path.dirname(DATABRICKS_VOLUME_PAD)):
    SETTINGS_FILE = DATABRICKS_VOLUME_PAD
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    SETTINGS_FILE = os.path.join(BASE_DIR, "coach_settings.json")

DOEL_OPTIES = [
    "Geen wedstrijd / Algemene conditie",
    "Sprint",
    "Olympische Afstand",
    "Halve Triatlon (70.3)",
    "Hele Triatlon",
]

DAGEN_NL = ["Ma", "Di", "Wo", "Do", "Vr", "Za", "Zo"]
SPORT_VOORKEUR_OPTIES = ["Vrij (AI Coach)", "Zwemmen", "Hardlopen", "Fietsen"]

DEFAULT_SETTINGS = {
    "doel": {
        "type": "Geen wedstrijd / Algemene conditie",
        "naam": "",
        "datum": None,
        "parcours": {
            "hoogtemeters": 0,
            "klimaat": "Gematigd",
        },
    },
    "beschikbaarheid": {
        "Ma": 60,
        "Di": 60,
        "Wo": 0,
        "Do": 60,
        "Vr": 0,
        "Za": 120,
        "Zo": 90,
    },
    "vaste_sport": {
        "Ma": "Vrij (AI Coach)",
        "Di": "Vrij (AI Coach)",
        "Wo": "Vrij (AI Coach)",
        "Do": "Vrij (AI Coach)",
        "Vr": "Vrij (AI Coach)",
        "Za": "Vrij (AI Coach)",
        "Zo": "Vrij (AI Coach)",
    },
}


def laad_coach_instellingen() -> dict:
    """Laadt de opgeslagen doelwedstrijd, weekbeschikbaarheid en vaste clubdagen."""
    if not os.path.exists(SETTINGS_FILE):
        return json.loads(json.dumps(DEFAULT_SETTINGS))
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        merged = json.loads(json.dumps(DEFAULT_SETTINGS))
        merged["doel"].update(data.get("doel", {}))
        merged["beschikbaarheid"].update(data.get("beschikbaarheid", {}))
        merged["vaste_sport"].update(data.get("vaste_sport", {}))
        return merged
    except Exception:
        return json.loads(json.dumps(DEFAULT_SETTINGS))


def sla_coach_instellingen_op(instellingen: dict) -> None:
    """Slaat doelwedstrijd, weekbeschikbaarheid en vaste clubdagen op."""
    Path(SETTINGS_FILE).parent.mkdir(parents=True, exist_ok=True)
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(instellingen, f, indent=2, ensure_ascii=False)


def get_beschikbaarheid_vandaag(instellingen: dict) -> tuple[str, int]:
    """Geeft (dag_naam, minuten) terug voor vandaag op basis van de weekbeschikbaarheid."""
    dag_index = datetime.now().weekday()
    dag_naam = DAGEN_NL[dag_index]
    minuten = int(instellingen.get("beschikbaarheid", {}).get(dag_naam, 60))
    return dag_naam, minuten


def bepaal_macrocyclus(doel: dict) -> dict:
    """Bepaalt de trainingsfase (Basis, Opbouw, Piek, Taper) op basis van de wedstrijddatum."""
    doel_type = doel.get("type", "Geen wedstrijd / Algemene conditie")
    datum_str = doel.get("datum")
    if doel_type == "Geen wedstrijd / Algemene conditie" or not datum_str:
        return {
            "fase": "Algemene Opbouw",
            "weken_tot_doel": None,
            "dagen_tot_doel": None,
            "budget_factor": 1.0,
            "beschrijving": "Geen specifieke A-wedstrijd ingesteld. De coach richt zich op duurzame conditieopbouw volgens het 3:1-ritme.",
        }
    try:
        wedstrijd_datum = datetime.strptime(datum_str, "%Y-%m-%d").date()
    except ValueError:
        return {
            "fase": "Algemene Opbouw",
            "weken_tot_doel": None,
            "dagen_tot_doel": None,
            "budget_factor": 1.0,
            "beschrijving": "Ongeldige wedstrijddatum. De coach werkt met algemene opbouw.",
        }
    dagen_tot_doel = (wedstrijd_datum - date.today()).days
    weken_tot_doel = max(0, (dagen_tot_doel + 6) // 7)
    if dagen_tot_doel < 0:
        return {
            "fase": "Herstel na wedstrijd",
            "weken_tot_doel": 0,
            "dagen_tot_doel": dagen_tot_doel,
            "budget_factor": 0.60,
            "beschrijving": "Je ingestelde wedstrijddatum ligt in het verleden. Stel een nieuw doel in of neem eerst rustig herstel.",
        }
    elif weken_tot_doel <= 2:
        return {
            "fase": "Taperfase",
            "weken_tot_doel": weken_tot_doel,
            "dagen_tot_doel": dagen_tot_doel,
            "budget_factor": 0.60,
            "beschrijving": f"Nog {dagen_tot_doel} dagen tot je {doel_type}. Volume gaat flink omlaag (~60%), met korte scherpe prikkels om je Vorm (TSB) fris naar +5 tot +25 te brengen.",
        }
    elif weken_tot_doel <= 5:
        return {
            "fase": "Piekfase",
            "weken_tot_doel": weken_tot_doel,
            "dagen_tot_doel": dagen_tot_doel,
            "budget_factor": 1.0,
            "beschrijving": f"Nog {weken_tot_doel} weken tot je {doel_type}. Focus op wedstrijdspecifieke intensiteit (Omslagpunt & VO2max) terwijl het volume stabiliseert.",
        }
    elif weken_tot_doel <= 12:
        return {
            "fase": "Opbouwfase",
            "weken_tot_doel": weken_tot_doel,
            "dagen_tot_doel": dagen_tot_doel,
            "budget_factor": 1.05,
            "beschrijving": f"Nog {weken_tot_doel} weken tot je {doel_type}. Progressieve opbouw van volume, kracht en omslagpunt (FTP, drempeltempo, CSS).",
        }
    else:
        return {
            "fase": "Basisfase",
            "weken_tot_doel": weken_tot_doel,
            "dagen_tot_doel": dagen_tot_doel,
            "budget_factor": 1.0,
            "beschrijving": f"Nog {weken_tot_doel} weken tot je {doel_type}. Focus op een brede aerobe motor (Zone 2), techniek en belastbaarheid.",
        }


def genereer_weekschema(instellingen: dict, df_all, macrocyclus: dict, is_herstelweek: bool = False) -> dict:
    """Genereert een 7-daags triatlon weekschema (Ma t/m Zo)."""
    beschikbaarheid = instellingen.get("beschikbaarheid", {})
    vaste_sport = instellingen.get("vaste_sport", {})
    doel_type = instellingen.get("doel", {}).get("type", "Geen wedstrijd / Algemene conditie")
    fase = macrocyclus.get("fase", "Algemene Opbouw")

    if doel_type in ["Halve Triatlon (70.3)", "Hele Triatlon"]:
        doel_ratio = {"Fietsen": 0.50, "Hardlopen": 0.30, "Zwemmen": 0.20}
    else:
        doel_ratio = {"Fietsen": 0.45, "Hardlopen": 0.30, "Zwemmen": 0.25}

    historie_min = {"Fietsen": 0.0, "Hardlopen": 0.0, "Zwemmen": 0.0}
    if df_all is not None and not df_all.empty:
        grens_14d = pd.Timestamp.now().normalize() - pd.Timedelta(days=14)
        df_14d = df_all[(df_all["datum"] >= grens_14d) & (df_all["sport_nl"].isin(historie_min.keys()))]
        for sport, groep in df_14d.groupby("sport_nl"):
            historie_min[sport] = float(groep["tijd_uren"].sum() * 60.0)

    schema = {}
    geplande_min = {"Fietsen": 0.0, "Hardlopen": 0.0, "Zwemmen": 0.0}
    vrije_dagen = []
    for dag in DAGEN_NL:
        minuten = int(beschikbaarheid.get(dag, 0))
        vast = vaste_sport.get(dag, "Vrij (AI Coach)")
        if minuten <= 0:
            schema[dag] = {
                "minuten": 0,
                "sport": "Rustdag",
                "is_vast": False,
                "categorie": "Rustdag (Geen training)",
                "is_rustdag": True,
                "reden": "Geplande rustdag (00:00 beschikbaarheid).",
            }
        elif vast != "Vrij (AI Coach)":
            schema[dag] = {
                "minuten": minuten,
                "sport": vast,
                "is_vast": True,
                "categorie": "Uithoudingsvermogen",
                "is_rustdag": False,
                "reden": f"Vaste verenigingsdag ({vast}).",
            }
            geplande_min[vast] += minuten
        else:
            schema[dag] = {"minuten": minuten, "sport": None, "is_vast": False, "is_rustdag": False}
            vrije_dagen.append((dag, minuten))

    vrije_dagen_gesorteerd = sorted(vrije_dagen, key=lambda x: x[1], reverse=True)
    for dag, minuten in vrije_dagen_gesorteerd:
        dag_idx = DAGEN_NL.index(dag)
        vorige_sport = schema[DAGEN_NL[dag_idx - 1]].get("sport") if dag_idx > 0 else None
        volgende_sport = schema[DAGEN_NL[dag_idx + 1]].get("sport") if dag_idx < 6 else None
        totaal_min = sum(historie_min.values()) + sum(geplande_min.values()) + 1.0
        scores = {}
        for s in ["Fietsen", "Hardlopen", "Zwemmen"]:
            huidig_aandeel = (historie_min[s] + geplande_min[s]) / totaal_min
            tekort = doel_ratio[s] - huidig_aandeel
            if s == "Fietsen" and minuten >= 90:
                tekort += 0.20
            if s == "Hardlopen" and (vorige_sport == "Hardlopen" or volgende_sport == "Hardlopen"):
                tekort -= 0.25
            if s == "Zwemmen" and minuten >= 105:
                tekort -= 0.15
            scores[s] = tekort
        gekozen_sport = max(scores, key=scores.get)
        geplande_min[gekozen_sport] += minuten
        schema[dag].update({
            "sport": gekozen_sport,
            "categorie": "Uithoudingsvermogen",
            "reden": f"Door de AI Coach gekozen voor optimale balans richting {doel_type}.",
        })

    max_intensief = 0 if is_herstelweek else (1 if fase in ["Taperfase", "Basisfase"] else 2)
    intensief_gepland = 0
    vorige_was_intensief = False
    voorkeur_intensief = {
        "Basisfase": "Kracht",
        "Opbouwfase": "Omslagpunt",
        "Piekfase": "VO2max",
        "Taperfase": "Omslagpunt",
        "Algemene Opbouw": "Omslagpunt",
    }.get(fase, "Omslagpunt")

    for dag in DAGEN_NL:
        info = schema[dag]
        if info["is_rustdag"]:
            vorige_was_intensief = False
            continue
        if intensief_gepland < max_intensief and not vorige_was_intensief and 45 <= info["minuten"] <= 95:
            cat = voorkeur_intensief
            if cat == "Kracht" and info["sport"] != "Fietsen":
                cat = "Omslagpunt"
            info["categorie"] = cat
            info["reden"] += f" Focus op {cat} passend bij de {fase.lower()}."
            intensief_gepland += 1
            vorige_was_intensief = True
        else:
            info["categorie"] = "Uithoudingsvermogen"
            vorige_was_intensief = False

    return schema