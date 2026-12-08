"""Berekeningen voor de analyses van trainingen en wedstrijden.
Deze module bevat alleen berekeningen en geen grafieken. Alle functies gaan uit
van het vaste DataFrame-formaat dat `utils.inlezen.schoon_fit_data` oplevert
(kolommen `tijd`, `hartslag`, `hoogte`, `afstand_m`, `snelheid_kmh`, `cadans`, ...).
Standaardwaarden komen uit `triathlon_app.config.ANALYSE`.
"""
from __future__ import annotations

import logging
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import savgol_filter

from triathlon_app.config import ANALYSE, ATLEET
from utils.inlezen import (
    bereken_verstreken_tijd,
    laad_master_dataset,
    lees_fit_bestand,
    lees_herstelgegevens,
    lees_sessiegegevens,
    maak_tijdraster,
    schoon_fit_data,
)

logger = logging.getLogger(__name__)


def gladstrijken_savgol(waarden, venster: int, polyorder: int) -> np.ndarray:
    """Strijkt een reeks glad met een Savitzky-Golay-filter."""
    reeks = pd.Series(np.asarray(waarden, dtype=float)).interpolate().ffill().bfill()
    lengte = len(reeks)
    venster = int(venster) + (1 if int(venster) % 2 == 0 else 0)
    langste_oneven = lengte if lengte % 2 == 1 else lengte - 1
    venster = min(venster, langste_oneven)
    if venster <= polyorder or reeks.isna().any():
        return reeks.to_numpy()
    return savgol_filter(reeks.to_numpy(), window_length=venster, polyorder=polyorder)


def bereken_helling(
    df: pd.DataFrame,
    min_pct: float = ANALYSE.helling_min_pct,
    max_pct: float = ANALYSE.helling_max_pct,
) -> pd.Series:
    """Berekent de helling (%) tussen twee opeenvolgende metingen."""
    hoogteverschil = df["hoogte"].diff()
    afstandsverschil = df["afstand_m"].diff().where(lambda s: s > 0)
    return (hoogteverschil / afstandsverschil * 100.0).clip(min_pct, max_pct)


def bereken_beweegtijden(df: pd.DataFrame) -> dict:
    """Berekent de verstreken tijd en de bewogen tijd (in seconden)."""
    verstreken_s = (df["tijd"].iloc[-1] - df["tijd"].iloc[0]).total_seconds()
    tijdverschil_s = df["tijd"].diff().dt.total_seconds().fillna(0)
    bewogen_s = tijdverschil_s[~df["is_stil"] & df["hartslag"].notna()].sum()
    return {"verstreken_s": verstreken_s, "bewogen_s": float(bewogen_s)}


def markeer_pauzes(df: pd.DataFrame, drempel_kmh: float, min_duur_s: float) -> pd.DataFrame:
    """Markeert metingen waarin de atleet stilstaat en aaneengesloten rustpauzes."""
    df = df.copy()
    df["is_stil"] = df["snelheid_kmh"] < drempel_kmh
    df["pauze_groep"] = (df["is_stil"] != df["is_stil"].shift()).cumsum()
    per_groep = df.groupby("pauze_groep")["tijd"]
    df["pauze_duur_s"] = (per_groep.transform("max") - per_groep.transform("min")).dt.total_seconds()
    df["is_pauze"] = df["is_stil"] & (df["pauze_duur_s"] >= min_duur_s)
    return df


def bereken_vam(
    df: pd.DataFrame,
    venster_s: int = ANALYSE.vam_venster_s,
    min_helling_pct: float = ANALYSE.vam_min_helling_pct,
) -> pd.DataFrame:
    """Berekent de VAM (Velocità Ascensionale Media, in m/u) over een rollend tijdvenster."""
    df = df.sort_values("tijd").reset_index(drop=True)
    df["tijdverschil_s"] = df["tijd"].diff().dt.total_seconds()
    df["stijging_m"] = df["hoogte"].diff().clip(lower=0).fillna(0)
    df["totale_stijging_m"] = df["stijging_m"].cumsum()
    df["helling_pct"] = bereken_helling(df)

    op_tijd = df.set_index("tijd")
    venster = f"{int(venster_s)}s"
    stijging_venster = op_tijd["stijging_m"].rolling(venster).sum()
    tijd_venster = op_tijd["tijdverschil_s"].rolling(venster).sum()
    helling_venster = op_tijd["helling_pct"].rolling(venster).mean()

    vam = (stijging_venster / tijd_venster.where(tijd_venster > 0) * 3600.0).fillna(0.0)
    df["vam"] = vam.clip(0, ANALYSE.vam_max).to_numpy()
    df["helling_venster_pct"] = helling_venster.to_numpy()
    df["vam_klim"] = df["vam"].where(df["helling_venster_pct"] >= min_helling_pct)

    actief = df["tijdverschil_s"].clip(upper=ANALYSE.actieve_tijd_max_gat_s).fillna(0)
    df["actieve_minuten"] = actief.cumsum() / 60.0
    df["afstand_km"] = df["afstand_m"] / 1000.0
    return df


def maak_hartslagreeks_voor_weergave(
    df: pd.DataFrame,
    venster: int = ANALYSE.hrr_hartslag_glad,
    max_bevroren: int = ANALYSE.hrr_max_bevroren,
) -> pd.Series:
    """Maakt een nette hartslagreeks voor in een grafiek."""
    hartslag = df["hartslag"].copy()
    hartslag[df["is_stil"]] = np.nan
    gelijk_aan_vorige = df["hartslag"] == df["hartslag"].shift(1)
    reeks_lengte = gelijk_aan_vorige.groupby((~gelijk_aan_vorige).cumsum()).cumsum()
    hartslag[reeks_lengte > max_bevroren] = np.nan
    return hartslag.rolling(window=venster, min_periods=10).mean()


def bereken_herstelhartslag(
    df: pd.DataFrame,
    min_pauze_s: float = ANALYSE.hrr_min_pauze_s,
    min_daling_bpm: float = ANALYSE.hrr_min_daling_bpm,
    venster_s: float = ANALYSE.hrr_venster_s,
) -> pd.DataFrame:
    """Berekent per rustpauze de herstelhartslag (HRR)."""
    pauzes = []
    for _, groep in df[df["is_stil"]].groupby("pauze_groep"):
        duur_s = (groep["tijd"].iloc[-1] - groep["tijd"].iloc[0]).total_seconds()
        if duur_s < min_pauze_s:
            continue
        start_tijd = groep["tijd"].iloc[0]
        hartslag_start = groep["hartslag"].iloc[0]
        eerste_venster = groep[groep["tijd"] <= start_tijd + pd.Timedelta(seconds=venster_s)]
        if not eerste_venster.empty and duur_s >= venster_s:
            herstel = hartslag_start - eerste_venster["hartslag"].iloc[-1]
        else:
            herstel = hartslag_start - groep["hartslag"].min()
        if herstel >= min_daling_bpm:
            pauzes.append(
                {
                    "start_tijd": start_tijd,
                    "start_minuut": groep["verstreken_minuten"].iloc[0],
                    "duur_min": duur_s / 60.0,
                    "hartslag_start": hartslag_start,
                    "herstel_bpm": herstel,
                }
            )
    return pd.DataFrame(
        pauzes, columns=["start_tijd", "start_minuut", "duur_min", "hartslag_start", "herstel_bpm"]
    )


def bereken_beweegratio(
    raster: pd.DataFrame,
    drempel_kmh: float = ANALYSE.pauze_snelheid_kmh,
    min_pauze_s: float = ANALYSE.pauze_min_duur_s,
    venster: int = ANALYSE.savgol_venster_s,
    polyorder: int = ANALYSE.savgol_polyorder,
) -> tuple[pd.DataFrame, dict]:
    """Berekent welk deel van de tijd de atleet in beweging was."""
    df = markeer_pauzes(raster, drempel_kmh, min_pauze_s)
    df["snelheid_glad_kmh"] = np.clip(gladstrijken_savgol(df["snelheid_kmh"], venster, polyorder), 0, None)
    df.loc[df["is_pauze"], "snelheid_glad_kmh"] = 0.0
    totaal_s = (df["tijd"].max() - df["tijd"].min()).total_seconds()
    stilstand_s = float(df["is_pauze"].sum())
    beweging_s = totaal_s - stilstand_s
    resultaat = {
        "totale_tijd_s": totaal_s,
        "stilstand_s": stilstand_s,
        "beweging_s": beweging_s,
        "beweegratio_pct": beweging_s / totaal_s * 100.0 if totaal_s > 0 else 0.0,
    }
    return df, resultaat


def bereken_cardiac_drift(
    raster: pd.DataFrame,
    drempel_kmh: float = ANALYSE.pauze_snelheid_kmh,
    min_pauze_s: float = ANALYSE.pauze_min_duur_s,
    venster: int = ANALYSE.savgol_venster_s,
    polyorder: int = ANALYSE.savgol_polyorder,
    hoogtecorrectie_factor: float = ANALYSE.hoogtecorrectie_factor,
) -> tuple[pd.DataFrame, dict]:
    """Berekent de cardiac drift: het oplopen van de hartslag bij gelijke inspanning."""
    df = markeer_pauzes(raster, drempel_kmh, min_pauze_s)
    actief = df[~df["is_pauze"]].reset_index(drop=True)
    actief["actieve_minuten"] = np.arange(len(actief)) / 60.0
    if "afstand_m" in actief.columns:
        actief["afstand_km"] = actief["afstand_m"] / 1000.0
    actief["snelheid_glad_kmh"] = np.clip(gladstrijken_savgol(actief["snelheid_kmh"], venster, polyorder), 0, None)
    actief["hartslag_glad"] = gladstrijken_savgol(actief["hartslag"], venster, polyorder)
    actief["hoogte_glad"] = gladstrijken_savgol(actief["hoogte"], venster, polyorder)

    stijging_m_per_s = actief["hoogte"].diff().clip(lower=0).fillna(0)
    actief["gecorrigeerde_snelheid_kmh"] = actief["snelheid_kmh"] + stijging_m_per_s * 3.6 * hoogtecorrectie_factor

    midden = len(actief) // 2
    helften = (actief.iloc[:midden], actief.iloc[midden:])
    gem_hartslag = [helft["hartslag"].mean() for helft in helften]
    gem_snelheid = [helft["gecorrigeerde_snelheid_kmh"].mean() for helft in helften]
    ef = [hr / snelheid if snelheid > 0 else 0.0 for hr, snelheid in zip(gem_hartslag, gem_snelheid)]
    drift_pct = (ef[1] - ef[0]) / ef[0] * 100.0 if ef[0] > 0 else 0.0

    resultaat = {
        "gem_hartslag_helft1": gem_hartslag[0],
        "gem_hartslag_helft2": gem_hartslag[1],
        "ef_helft1": ef[0],
        "ef_helft2": ef[1],
        "drift_pct": drift_pct,
    }
    return actief, resultaat


def haversine_afstand(breedte1, lengte1, breedte2, lengte2):
    """Berekent de afstand (m) over het aardoppervlak tussen twee punten (haversine-formule)."""
    straal_aarde_m = 6_371_000
    phi1, phi2 = np.radians(breedte1), np.radians(breedte2)
    delta_phi = np.radians(breedte2 - breedte1)
    delta_lambda = np.radians(lengte2 - lengte1)
    a = np.sin(delta_phi / 2.0) ** 2 + np.cos(phi1) * np.cos(phi2) * np.sin(delta_lambda / 2.0) ** 2
    return straal_aarde_m * 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))


def bereken_3d_afstand(
    df: pd.DataFrame,
    hoogte_venster: int = ANALYSE.hoogte_3d_glad_venster,
    max_stap_m: float = ANALYSE.gps_max_stap_m,
) -> pd.DataFrame:
    """Berekent de afgelegde afstand op een vlakke kaart (2D) en over het echte terrein (3D)."""
    if df["breedtegraad"].isna().all() or df["lengtegraad"].isna().all():
        raise ValueError("De data bevat geen GPS-posities; 2D- en 3D-afstand zijn niet te berekenen.")
    df = df.sort_values("tijd").reset_index(drop=True)
    hoogte = df["hoogte"].interpolate().ffill().bfill()
    if hoogte_venster > 1:
        hoogte = hoogte.rolling(window=hoogte_venster, center=True, min_periods=1).mean()
    df["hoogte_glad"] = hoogte
    stap_2d = haversine_afstand(
        df["breedtegraad"].shift(1), df["lengtegraad"].shift(1), df["breedtegraad"], df["lengtegraad"]
    ).fillna(0)
    stap_2d = stap_2d.where(stap_2d < max_stap_m, 0.0)
    hoogteverschil = hoogte.diff().fillna(0)
    stap_3d = np.sqrt(stap_2d**2 + hoogteverschil**2)
    df["stap_2d_m"] = stap_2d
    df["stap_3d_m"] = stap_3d
    df["afstand_2d_km"] = stap_2d.cumsum() / 1000.0
    df["afstand_3d_km"] = stap_3d.cumsum() / 1000.0
    df["extra_m"] = stap_3d - stap_2d
    df["cumulatief_extra_m"] = df["extra_m"].cumsum()
    return df


def detecteer_triatlonfasen(
    df: pd.DataFrame,
    fiets_snelheid_kmh: float = ANALYSE.fiets_snelheid_kmh,
    wissel_snelheid_kmh: float = ANALYSE.wissel_snelheid_kmh,
    t2_zoekvenster_min: float = ANALYSE.t2_zoekvenster_min,
    run2_snelheid_kmh: float = ANALYSE.run2_snelheid_kmh,
    reserve_min: float = ANALYSE.wisselduur_reserve_min,
) -> dict:
    """Bepaalt de fases van een run-bike-run op basis van de snelheid."""
    snelheid = df["snelheid_kmh"]
    minuten = df["verstreken_minuten"]
    fiets = df[snelheid > fiets_snelheid_kmh]
    if fiets.empty:
        raise ValueError(f"Geen fietsfase gevonden: de snelheid komt nergens boven {fiets_snelheid_kmh} km/u.")
    fiets_start = fiets["verstreken_minuten"].min()
    fiets_eind = fiets["verstreken_minuten"].max()

    stil_voor_fiets = df[(minuten < fiets_start) & (snelheid < wissel_snelheid_kmh)]
    if stil_voor_fiets.empty:
        t1_start = fiets_start - reserve_min
    else:
        blok = (stil_voor_fiets.index.to_series().diff() != 1).cumsum()
        laatste_blok = stil_voor_fiets[blok == blok.iloc[-1]]
        t1_start = laatste_blok["verstreken_minuten"].min()

    stops_na_fiets = df[
        (minuten >= fiets_eind) & (minuten <= fiets_eind + t2_zoekvenster_min) & (snelheid < wissel_snelheid_kmh)
    ]
    t2_eind = fiets_eind + reserve_min
    if not stops_na_fiets.empty:
        laatste_stop = stops_na_fiets["verstreken_minuten"].max()
        run2 = df[(minuten >= laatste_stop) & (snelheid > run2_snelheid_kmh)]
        if not run2.empty:
            t2_eind = run2["verstreken_minuten"].min()

    totaal = minuten.max()
    return {
        "t1_start": t1_start,
        "fiets_start": fiets_start,
        "fiets_eind": fiets_eind,
        "t2_eind": t2_eind,
        "totaal": totaal,
        "fases": [
            {"naam": "RUN 1", "start": 0.0, "eind": t1_start},
            {"naam": "T1", "start": t1_start, "eind": fiets_start},
            {"naam": "BIKE", "start": fiets_start, "eind": fiets_eind},
            {"naam": "T2", "start": fiets_eind, "eind": t2_eind},
            {"naam": "RUN 2", "start": t2_eind, "eind": totaal},
        ],
    }


def selecteer_runs_voor_vergelijking(
    df: pd.DataFrame, fiets_start: float, fiets_eind: float
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Selecteert de metingen van run 1 en run 2 voor een eerlijke vergelijking."""
    df = df.copy()
    venster, minimum = ANALYSE.run_glad_venster, ANALYSE.run_glad_min_metingen
    df["snelheid_glad_kmh"] = df["snelheid_kmh"].rolling(window=venster, min_periods=minimum).mean()
    df["hartslag_glad"] = df["hartslag"].rolling(window=venster, min_periods=minimum).mean()
    in_bereik = (
        df["snelheid_glad_kmh"].between(ANALYSE.run_snelheid_min_kmh, ANALYSE.run_snelheid_max_kmh)
        & (df["hartslag_glad"] > ANALYSE.run_hartslag_min)
    )
    kolommen = ["snelheid_glad_kmh", "hartslag_glad"]
    run1 = df[(df["verstreken_minuten"] < fiets_start) & in_bereik].dropna(subset=kolommen)
    run2 = df[(df["verstreken_minuten"] > fiets_eind) & in_bereik].dropna(subset=kolommen)
    return run1, run2


def analyseer_helling_cadans(
    df: pd.DataFrame, min_helling_pct: float = ANALYSE.klim_min_helling_pct
) -> tuple[pd.DataFrame, dict]:
    """Onderzoekt hoe de cadans (stappen per minuut) verandert met de helling."""
    werk = df.copy()
    werk["helling_pct"] = bereken_helling(werk)
    geldige_cadans = werk["cadans"].between(ANALYSE.cadans_min_spm, ANALYSE.cadans_max_spm, inclusive="neither")
    klim = werk[(werk["helling_pct"] >= min_helling_pct) & geldige_cadans].dropna(subset=["helling_pct", "cadans"])
    if len(klim) < 2:
        raise ValueError("Te weinig klimpunten met een geldige cadans voor een regressie.")
    coefficient, intercept = np.polyfit(klim["helling_pct"], klim["cadans"], 1)
    resultaat = {
        "hellingscoefficient": coefficient,
        "intercept": intercept,
        "verandering_per_10_pct": coefficient * 10,
        "gemiddelde_cadans": klim["cadans"].mean(),
        "max_helling_pct": klim["helling_pct"].max(),
        "aantal_punten": len(klim),
    }
    return klim, resultaat


def bereken_hoogtemeters(df: pd.DataFrame) -> dict:
    """Telt de stijging en daling (m) op uit de hoogtemetingen."""
    verschil = df["hoogte"].diff()
    return {"stijging_m": float(verschil[verschil > 0].sum()), "daling_m": float(-verschil[verschil < 0].sum())}


def bereken_hellingsklassen(
    df: pd.DataFrame,
    onder_pct: int = ANALYSE.klasse_min_pct,
    boven_pct: int = ANALYSE.klasse_max_pct,
    breedte_pct: int = ANALYSE.klasse_breedte_pct,
    min_aantal: int = ANALYSE.klasse_min_aantal,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Berekent de gemiddelde hartslag per hellingsklasse."""
    werk = df.copy()
    werk["helling_pct"] = bereken_helling(werk)
    klassen = pd.cut(werk["helling_pct"], bins=np.arange(onder_pct, boven_pct, breedte_pct))
    statistiek = (
        werk.groupby(klassen, observed=True)["hartslag"]
        .agg(gemiddelde="mean", standaarddeviatie="std", aantal="count")
        .reset_index(names="klasse")
    )
    statistiek["midden"] = statistiek["klasse"].apply(lambda interval: interval.mid)
    statistiek = statistiek[statistiek["aantal"] >= min_aantal].dropna(subset=["gemiddelde"]).reset_index(drop=True)
    return werk, statistiek


def bereken_klimcadans(df: pd.DataFrame, min_helling_pct: float = ANALYSE.baseline_klim_helling_pct) -> float:
    """Berekent de gemiddelde cadans (stappen per minuut) op stukken steiler dan `min_helling_pct`."""
    cadans = df["cadans"].replace(0, np.nan)
    helling = bereken_helling(df)
    return float(cadans[helling >= min_helling_pct].mean())


def bereken_klimcadans_per_bestand(
    fit_map: str | Path,
    van_datum: str | None = None,
    tot_datum: str | None = None,
    naamfilter: str | None = None,
    cadans_factor: float = ANALYSE.wandel_cadans_factor,
    min_helling_pct: float = ANALYSE.baseline_klim_helling_pct,
) -> pd.DataFrame:
    """Berekent de klimcadans voor elk .fit-bestand in een map."""
    resultaten = []
    fit_paden = sorted(Path(fit_map).glob("*.fit"))
    if naamfilter:
        fit_paden = [p for p in fit_paden if naamfilter in p.name]
    for pad in fit_paden:
        datum = pad.name.split("_")[0]
        try:
            df = schoon_fit_data(lees_fit_bestand(pad), cadans_factor=cadans_factor)
            klimcadans = bereken_klimcadans(df, min_helling_pct)
        except Exception as fout:
            logger.warning("Overgeslagen: %s (%s)", pad.name, fout)
            continue
        in_baseline = (van_datum <= datum <= tot_datum) if (van_datum and tot_datum) else True
        resultaten.append(
            {
                "bestand": pad.name,
                "datum": datum,
                "klimcadans_spm": klimcadans,
                "in_baseline": in_baseline,
            }
        )
    return pd.DataFrame(resultaten, columns=["bestand", "datum", "klimcadans_spm", "in_baseline"])


def bereken_baseline(samenvatting: pd.DataFrame, kolom: str = "klimcadans_spm") -> float:
    """Berekent de baseline: het gemiddelde van de bestanden met `in_baseline` is waar."""
    baseline = samenvatting.loc[samenvatting["in_baseline"], kolom]
    if baseline.empty:
        raise ValueError("Geen enkel bestand valt binnen de baseline-periode.")
    return float(baseline.mean())


def maak_terreinprofiel(df: pd.DataFrame, rooster_m: float = ANALYSE.terrein_rooster_m) -> pd.DataFrame:
    """Zet hoogte en cadans om naar een regelmatig afstandsraster."""
    werk = df.dropna(subset=["afstand_m"]).sort_values("tijd")
    afstand_km = np.maximum.accumulate(werk["afstand_m"].to_numpy()) / 1000.0
    hoogte = werk["hoogte"].interpolate().ffill().bfill().to_numpy()
    cadans = werk["cadans"].replace(0, np.nan).interpolate().ffill().bfill().to_numpy()
    raster_km = np.arange(afstand_km[0], afstand_km[-1], rooster_m / 1000.0)
    if len(raster_km) < 2:
        raise ValueError("De afgelegde afstand is te kort voor een terreinprofiel.")
    profiel = pd.DataFrame(
        {
            "afstand_km": raster_km,
            "hoogte": np.interp(raster_km, afstand_km, hoogte),
            "cadans": np.interp(raster_km, afstand_km, cadans),
        }
    )
    profiel["helling_pct"] = np.gradient(profiel["hoogte"]) / np.gradient(profiel["afstand_km"] * 1000.0) * 100.0
    return profiel


def filter_terrein(
    profiel: pd.DataFrame, terrein: str = "klim", grens_pct: float = ANALYSE.terrein_grens_pct
) -> pd.DataFrame:
    """Selecteert het terreintype uit een terreinprofiel."""
    if terrein == "klim":
        masker = profiel["helling_pct"] >= grens_pct
    elif terrein == "afdaling":
        masker = profiel["helling_pct"] <= -grens_pct
    elif terrein == "vlak":
        masker = profiel["helling_pct"].between(-grens_pct, grens_pct)
    else:
        raise ValueError("Onbekend terreintype; kies 'klim', 'afdaling' of 'vlak'.")
    return profiel[masker].copy()


def bereken_cadanstrend(
    gefilterd: pd.DataFrame,
    venster: int = ANALYSE.cadanstrend_venster,
    polyorder: int = ANALYSE.cadanstrend_polyorder,
) -> pd.DataFrame:
    """Voegt de kolom `cadans_glad` toe."""
    gefilterd = gefilterd.copy()
    gefilterd["cadans_glad"] = (
        gladstrijken_savgol(gefilterd["cadans"], venster, polyorder) if len(gefilterd) > 1 else gefilterd["cadans"]
    )
    return gefilterd


def bereken_steilste_segment(
    df: pd.DataFrame,
    doel_afstand_m: float = 500.0,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """Zoekt automatisch het steilste segment van een bepaalde lengte in een beklimming."""
    werk = df.copy()
    werk["helling_pct"] = bereken_helling(werk)
    werk["afstand_km"] = werk["afstand_m"] / 1000.0

    piek_idx = werk["hoogte"].idxmax()
    df_klim = werk.loc[:piek_idx].copy()
    df_rest = werk.loc[piek_idx:].copy()

    beste_segment = df_klim.iloc[:0]
    max_stijging = -1
    for i in range(len(df_klim)):
        start_afst = df_klim["afstand_m"].iloc[i]
        eind_afst_doel = start_afst + doel_afstand_m
        sub_df = df_klim[(df_klim["afstand_m"] >= start_afst) & (df_klim["afstand_m"] <= eind_afst_doel)]
        if not sub_df.empty:
            stijging = sub_df["hoogte"].iloc[-1] - sub_df["hoogte"].iloc[0]
            if stijging > max_stijging:
                max_stijging = stijging
                beste_segment = sub_df

    def bereken_stats(sub_df):
        if len(sub_df) < 2:
            return {"duur_min": 0.0, "vam": 0, "hartslag": 0, "gem_helling_pct": 0.0}
        duur_s = (sub_df["tijd"].iloc[-1] - sub_df["tijd"].iloc[0]).total_seconds()
        stijging = sub_df["hoogte"].iloc[-1] - sub_df["hoogte"].iloc[0]
        gem_helling = sub_df.loc[sub_df["helling_pct"] > 0, "helling_pct"].mean()
        return {
            "duur_min": duur_s / 60.0 if duur_s > 0 else 1.0,
            "vam": int(stijging / (duur_s / 3600.0)) if duur_s > 0 else 0,
            "hartslag": int(sub_df["hartslag"].mean()) if sub_df["hartslag"].notna().any() else 0,
            "gem_helling_pct": gem_helling if pd.notna(gem_helling) else 0.0,
        }

    statistieken = {
        "klim": bereken_stats(df_klim),
        "segment": bereken_stats(beste_segment),
    }
    return df_klim, df_rest, beste_segment, statistieken


def bereken_daal_vermoeidheid(df, window_minuten=10, max_minuten=160):
    """Berekent VDM, hellingspercentage, hartslag en cadans voor de afdaling."""
    if "hoogte" not in df.columns or "tijd" not in df.columns:
        raise KeyError("Geen kolom 'hoogte' of 'tijd' gevonden in de data.")
    df = df.copy()
    if "hoogte_diff" not in df.columns:
        df["hoogte_diff"] = df["hoogte"].diff()
    if "time_diff_sec" not in df.columns:
        df["time_diff_sec"] = df["tijd"].diff().dt.total_seconds()
    if "afstand_m" in df.columns and "afstand_diff" not in df.columns:
        df["afstand_diff"] = df["afstand_m"].diff()

    if "verstreken_minuten" in df.columns:
        df["elapsed_min"] = df["verstreken_minuten"]
    else:
        df["elapsed_min"] = (df["tijd"] - df["tijd"].iloc[0]).dt.total_seconds() / 60.0

    df_dalen = df[
        (df["elapsed_min"] > 3.0)
        & (df["elapsed_min"] <= max_minuten)
        & (df["hoogte_diff"] < 0)
        & (df["time_diff_sec"] > 0)
    ].copy()

    window_size = window_minuten * 60
    df_dalen["vdm_instant"] = (abs(df_dalen["hoogte_diff"]) / df_dalen["time_diff_sec"]) * 3600
    df_dalen["vdm_rolling"] = df_dalen["vdm_instant"].rolling(window=window_size, min_periods=60).mean()

    if "afstand_diff" in df_dalen.columns:
        df_dalen["helling_pct"] = (abs(df_dalen["hoogte_diff"]) / df_dalen["afstand_diff"].replace(0, np.nan)) * 100
        df_dalen["helling_glad"] = df_dalen["helling_pct"].rolling(window=window_size, min_periods=60).mean()
    else:
        df_dalen["helling_glad"] = np.nan

    if "hartslag" in df_dalen.columns:
        df_dalen["hartslag_glad"] = df_dalen["hartslag"].rolling(window=60, min_periods=1).mean()
    if "cadans" in df_dalen.columns:
        df_dalen["cadans_glad"] = df_dalen["cadans"].rolling(window=60, min_periods=1).mean()

    n_points = len(df_dalen["vdm_rolling"].dropna())
    if n_points > 100:
        chunk = int(n_points * 0.2)
        vdm_start = df_dalen["vdm_rolling"].dropna().iloc[:chunk].mean()
        vdm_einde = df_dalen["vdm_rolling"].dropna().iloc[-chunk:].mean()
        decay_perc = ((vdm_start - vdm_einde) / vdm_start) * 100 if vdm_start > 0 else 0
    else:
        vdm_start, vdm_einde, decay_perc = 0, 0, 0

    statistieken = {
        "max_vdm": df_dalen["vdm_rolling"].max() if not df_dalen["vdm_rolling"].empty else 0,
        "vdm_start": vdm_start,
        "vdm_einde": vdm_einde,
        "decay_percentage": decay_perc,
        "gem_vdm": df_dalen["vdm_rolling"].mean() if not df_dalen["vdm_rolling"].empty else 0,
    }
    return df_dalen, statistieken


def verzamel_master_statistieken(
    fit_map: str | Path,
    herstel_bestand: Path | None = None,
    naamfilter: str | None = None,
    start_datum: str | date | datetime | None = None,
    eind_datum: str | date | datetime | None = None,
) -> tuple[pd.DataFrame, dict]:
    """Aggregeert exacte Garmin-metrieken en fysiologische parameters over een reeks FIT-bestanden."""
    fit_pad = Path(fit_map)
    master_df = laad_master_dataset(
        fit_map=fit_pad,
        herstel_bestand=herstel_bestand,
        naamfilter=naamfilter,
        start_datum=start_datum,
        eind_datum=eind_datum,
    )
    etappe_data = []
    for etappe_nr, df_etappe in master_df.groupby("etappe_nr"):
        bestandsnaam = df_etappe["bron_bestand"].iloc[0]
        pad = fit_pad / bestandsnaam

        sessie = lees_sessiegegevens(pad)
        eigen_meters = bereken_hoogtemeters(df_etappe)

        stijging = sessie.get("total_ascent", eigen_meters["stijging_m"])
        daling = sessie.get("total_descent", eigen_meters["daling_m"])
        afstand_km = (
            sessie.get("total_distance", df_etappe["afstand_m"].max()) / 1000.0
            if "afstand_m" in df_etappe.columns
            else 0.0
        )
        garmin_kcal = sessie.get("total_calories", np.nan)
        if "total_timer_time" in sessie:
            duur_min = sessie["total_timer_time"] / 60.0
        else:
            duur_min = df_etappe["verstreken_minuten"].iloc[-1] if "verstreken_minuten" in df_etappe.columns else 0.0

        df_vam = bereken_vam(df_etappe)
        gem_vam_klim = df_vam["vam_klim"].dropna().mean() if "vam_klim" in df_vam.columns else np.nan
        klim_hr = (
            df_vam.loc[df_vam["vam_klim"].notna(), "hartslag"].mean()
            if ("vam_klim" in df_vam.columns and "hartslag" in df_etappe.columns)
            else np.nan
        )
        efficiency_index = gem_vam_klim / klim_hr if (pd.notna(klim_hr) and klim_hr > 0) else np.nan
        klim_cadans = bereken_klimcadans(df_etappe, min_helling_pct=5.0) if "cadans" in df_etappe.columns else np.nan

        drift_pct = np.nan
        try:
            raster = maak_tijdraster(df_etappe, max_gat_s=ANALYSE.max_gat_s)
            _, drift_res = bereken_cardiac_drift(raster)
            drift_pct = drift_res["drift_pct"]
        except Exception:
            pass

        if pd.isna(drift_pct) and "hartslag" in df_etappe.columns and df_etappe["hartslag"].notna().sum() > 20:
            actief_df = df_etappe[df_etappe["snelheid_kmh"] > 0.5].dropna(subset=["hartslag", "snelheid_kmh"])
            if len(actief_df) > 20:
                midden = len(actief_df) // 2
                hr_h1 = actief_df["hartslag"].iloc[:midden].mean()
                hr_h2 = actief_df["hartslag"].iloc[midden:].mean()
                spd_h1 = actief_df["snelheid_kmh"].iloc[:midden].mean()
                spd_h2 = actief_df["snelheid_kmh"].iloc[midden:].mean()
                ef1 = hr_h1 / spd_h1 if spd_h1 > 0 else 0
                ef2 = hr_h2 / spd_h2 if spd_h2 > 0 else 0
                if ef1 > 0:
                    drift_pct = ((ef2 - ef1) / ef1) * 100.0

        etappe_data.append(
            {
                "etappe": etappe_nr,
                "duur_min": duur_min,
                "afstand_km": afstand_km,
                "stijging_m": stijging,
                "daling_m": daling,
                "garmin_kcal": garmin_kcal,
                "gem_hr": df_etappe["hartslag"].mean() if "hartslag" in df_etappe.columns else np.nan,
                "klim_hr": klim_hr,
                "gem_vam_klim": gem_vam_klim,
                "efficiency_index": efficiency_index,
                "klim_cadans": klim_cadans,
                "cardiac_drift_pct": drift_pct,
                "hrv_rmssd": df_etappe["hrv_rmssd"].iloc[0] if "hrv_rmssd" in df_etappe.columns else np.nan,
                "readiness_score": (
                    df_etappe["readiness_score"].iloc[0] if "readiness_score" in df_etappe.columns else np.nan
                ),
            }
        )

    df_master = pd.DataFrame(etappe_data).sort_values("etappe").reset_index(drop=True)
    totaal_stats = {
        "totale_duur_uur": df_master["duur_min"].sum() / 60.0,
        "totale_afstand_km": df_master["afstand_km"].sum(),
        "totale_stijging_m": df_master["stijging_m"].sum(),
        "totale_daling_m": df_master["daling_m"].sum(),
        "gem_hr_tocht": df_master["gem_hr"].dropna().mean() if df_master["gem_hr"].notna().any() else np.nan,
        "gem_efficiency_index": (
            df_master["efficiency_index"].dropna().mean() if df_master["efficiency_index"].notna().any() else np.nan
        ),
    }
    return df_master, totaal_stats


def bereken_energie_en_glycogeen(
    df_master: pd.DataFrame,
    gewicht_kg: float = ATLEET.gewicht_kg,
    leeftijd: int = ATLEET.leeftijd,
) -> pd.DataFrame:
    """Schat het totale calorieverbruik (kcal) en glycogeenverbruik (gram koolhydraten)."""
    df = df_master.copy()
    if "garmin_kcal" in df.columns and df["garmin_kcal"].notna().any():
        df["energie_kcal"] = df["garmin_kcal"]
    else:
        def keytel_kcal(row):
            hr = row["gem_hr"]
            duur = row["duur_min"]
            if pd.isna(hr) or hr <= 0 or pd.isna(duur):
                return 0.0
            kcal_per_min = (-20.4022 + (0.4472 * hr) - (0.1263 * gewicht_kg) + (0.074 * leeftijd)) / 4.184
            return max(0.0, kcal_per_min * duur)

        df["energie_kcal"] = df.apply(keytel_kcal, axis=1)

    df["carbs_percentage"] = df["gem_hr"].apply(
        lambda hr: min(0.80, max(0.35, 0.35 + (hr - 100) * 0.008)) if pd.notna(hr) and hr > 0 else 0.45
    )
    df["glycogeen_verbruik_g"] = (df["energie_kcal"] * df["carbs_percentage"]) / 4.0
    return df


def bereken_hartslagzones_verdeling(
    master_df: pd.DataFrame,
    zones: dict[str, tuple[float, float]] | None = None,
) -> pd.DataFrame:
    """Berekent hoeveel tijd (en percentage) er in elke hartslagzone is doorgebracht."""
    if zones is None:
        zones = ATLEET.hr_zones
    if "hartslag" not in master_df.columns or master_df["hartslag"].isna().all():
        raise KeyError("De kolom 'hartslag' ontbreekt of bevat geen data in master_df.")
    hr_series = master_df["hartslag"].dropna()
    totaal_metingen = len(hr_series)
    zone_data = []
    for zone_naam, (min_hr, max_hr) in zones.items():
        aantal = ((hr_series >= min_hr) & (hr_series < max_hr)).sum()
        pct = (aantal / totaal_metingen * 100.0) if totaal_metingen > 0 else 0.0
        zone_data.append({"zone": zone_naam, "aantal_metingen": aantal, "percentage": pct})
    return pd.DataFrame(zone_data)


def bereken_zwem_techniekverval(
    df_banen: pd.DataFrame,
    venster_banen: int = 4,
    zwemstijl: str | None = "freestyle",
    min_swolf: float = 30.0,
    max_swolf: float = 65.0,
) -> tuple[pd.DataFrame, dict]:
    """Berekent SWOLF, tempo (/100m), slaglengte en techniekverval (Helft 1 vs. Helft 2)."""
    df = df_banen.copy()
    if zwemstijl is not None:
        df = df[df["zwemstijl"].str.lower() == zwemstijl.lower()].copy()

    df["swolf"] = df["tijd_s"] + df["slagen"]
    df["tempo_sec_100m"] = (df["tijd_s"] / df["baanlengte_m"]) * 100.0
    df["slaglengte_m"] = df["baanlengte_m"] / df["slagen"]

    df = df[df["swolf"].between(min_swolf, max_swolf)].reset_index(drop=True)
    if len(df) < 4:
        raise ValueError(f"Te weinig geldige banen over na filteren op zwemstijl='{zwemstijl}'.")

    df["baan_nr"] = np.arange(1, len(df) + 1)
    df["afstand_m"] = df["baan_nr"] * df["baanlengte_m"]
    df["swolf_glad"] = df["swolf"].rolling(window=venster_banen, min_periods=1).mean()
    df["slagen_glad"] = df["slagen"].rolling(window=venster_banen, min_periods=1).mean()

    midden = len(df) // 2
    helft1 = df.iloc[:midden]
    helft2 = df.iloc[midden:]

    swolf_h1 = float(helft1["swolf"].mean())
    swolf_h2 = float(helft2["swolf"].mean())
    drift_pct = ((swolf_h2 - swolf_h1) / swolf_h1) * 100.0 if swolf_h1 > 0 else 0.0

    statistieken = {
        "aantal_banen": len(df),
        "afstand_m": float(df["afstand_m"].iloc[-1]),
        "gem_tempo_sec_100m": float(df["tempo_sec_100m"].mean()),
        "gem_slagen": float(df["slagen"].mean()),
        "gem_slaglengte_m": float(df["slaglengte_m"].mean()),
        "gem_swolf": float(df["swolf"].mean()),
        "swolf_helft1": swolf_h1,
        "swolf_helft2": swolf_h2,
        "slagen_helft1": float(helft1["slagen"].mean()),
        "slagen_helft2": float(helft2["slagen"].mean()),
        "swolf_drift_pct": drift_pct,
    }
    return df, statistieken


def bereken_trailrun_analyse(
    pad: str | Path,
    cadans_factor: float = ANALYSE.wandel_cadans_factor,
    min_pauze_s: float = ANALYSE.pauze_min_duur_s,
    grens_km: float = 13.0,
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Volledige trailrun-analyse vanuit een .fit-bestand."""
    sessie = lees_sessiegegevens(pad)
    df_schoon = schoon_fit_data(lees_fit_bestand(pad), cadans_factor=cadans_factor)
    raster = maak_tijdraster(df_schoon, max_gat_s=ANALYSE.max_gat_s)
    actief, drift_res = bereken_cardiac_drift(raster, min_pauze_s=min_pauze_s)

    if "afstand_m" not in actief.columns or actief["afstand_m"].isna().all():
        raise ValueError(f"Geen afstandsdata gevonden in {pad}.")

    actief["afstand_km"] = actief["afstand_m"] / 1000.0
    actief["km_nr"] = np.floor(actief["afstand_km"]).astype(int) + 1

    km_rijen = []
    for km_nr, groep in actief.groupby("km_nr"):
        afst_km = (groep["afstand_m"].max() - groep["afstand_m"].min()) / 1000.0
        duur_s = float(len(groep))
        if afst_km < 0.25 and km_nr > 1:
            continue
        tempo_min_km = (duur_s / 60.0) / afst_km if afst_km > 0 else np.nan
        gecorr_snelheid = float(groep["gecorrigeerde_snelheid_kmh"].mean())
        gecorr_tempo = 60.0 / gecorr_snelheid if gecorr_snelheid > 0 else np.nan
        stijging_km = float(groep["hoogte"].diff().clip(lower=0).sum())
        cadans_km = float(groep["cadans"].replace(0, np.nan).mean()) if "cadans" in groep.columns else np.nan

        km_rijen.append(
            {
                "km": int(km_nr),
                "duur_s": duur_s,
                "afstand_km": afst_km,
                "tempo_min_km": tempo_min_km,
                "gecorr_tempo_min_km": gecorr_tempo,
                "hartslag": float(groep["hartslag"].mean()),
                "cadans": cadans_km,
                "hoogte_m": float(groep["hoogte_glad"].mean()),
                "stijging_m": stijging_km,
            }
        )
    df_km = pd.DataFrame(km_rijen)

    eigen_hm = bereken_hoogtemeters(df_schoon)
    tot_afstand_km = float(sessie.get("total_distance", actief["afstand_m"].max())) / 1000.0
    verstreken_s = float((df_schoon["tijd"].max() - df_schoon["tijd"].min()).total_seconds())
    actieve_s = float(sessie.get("total_timer_time", len(actief)))
    pauze_s = max(0.0, verstreken_s - actieve_s)
    gem_tempo = (actieve_s / 60.0) / tot_afstand_km if tot_afstand_km > 0 else np.nan

    midden = len(actief) // 2
    h1, h2 = actief.iloc[:midden], actief.iloc[midden:]
    afst_h1 = (h1["afstand_m"].max() - h1["afstand_m"].min()) / 1000.0
    afst_h2 = (h2["afstand_m"].max() - h2["afstand_m"].min()) / 1000.0
    tempo_h1 = (len(h1) / 60.0) / afst_h1 if afst_h1 > 0 else np.nan
    tempo_h2 = (len(h2) / 60.0) / afst_h2 if afst_h2 > 0 else np.nan

    deel_tot_grens = actief[actief["afstand_km"] <= grens_km]
    deel_na_grens = actief[actief["afstand_km"] > grens_km]

    afst_tot_grens = (
        (deel_tot_grens["afstand_m"].max() - deel_tot_grens["afstand_m"].min()) / 1000.0
        if len(deel_tot_grens) > 10
        else np.nan
    )
    tempo_tot_grens = (
        (len(deel_tot_grens) / 60.0) / afst_tot_grens
        if pd.notna(afst_tot_grens) and afst_tot_grens > 0
        else np.nan
    )
    hr_tot_grens = float(deel_tot_grens["hartslag"].mean()) if not deel_tot_grens.empty else np.nan

    afst_na_grens = (
        (deel_na_grens["afstand_m"].max() - deel_na_grens["afstand_m"].min()) / 1000.0
        if len(deel_na_grens) > 30
        else np.nan
    )
    tempo_na_grens = (
        (len(deel_na_grens) / 60.0) / afst_na_grens
        if pd.notna(afst_na_grens) and afst_na_grens > 0.2
        else np.nan
    )
    hr_na_grens = float(deel_na_grens["hartslag"].mean()) if pd.notna(tempo_na_grens) else np.nan

    stats = {
        "afstand_km": tot_afstand_km,
        "verstreken_s": verstreken_s,
        "actieve_s": actieve_s,
        "pauze_s": pauze_s,
        "beweegratio_pct": (actieve_s / verstreken_s * 100.0) if verstreken_s > 0 else 100.0,
        "gem_tempo_min_km": gem_tempo,
        "tempo_helft1": tempo_h1,
        "tempo_helft2": tempo_h2,
        "gem_hartslag": float(actief["hartslag"].mean()),
        "max_hartslag": float(sessie.get("max_heart_rate", actief["hartslag"].max())),
        "gem_hartslag_helft1": drift_res["gem_hartslag_helft1"],
        "gem_hartslag_helft2": drift_res["gem_hartslag_helft2"],
        "ef_helft1": drift_res["ef_helft1"],
        "ef_helft2": drift_res["ef_helft2"],
        "drift_pct": drift_res["drift_pct"],
        "stijging_m": float(sessie.get("total_ascent", eigen_hm["stijging_m"])),
        "daling_m": float(sessie.get("total_descent", eigen_hm["daling_m"])),
        "gem_cadans": float(actief["cadans"].replace(0, np.nan).mean()) if "cadans" in actief.columns else np.nan,
        "grens_km": grens_km,
        "tempo_tot_grens": tempo_tot_grens,
        "hr_tot_grens": hr_tot_grens,
        "tempo_na_grens": tempo_na_grens,
        "hr_na_grens": hr_na_grens,
    }
    return actief, df_km, stats