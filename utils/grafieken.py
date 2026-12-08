"""De grafieken van de analyses.
Elke functie tekent één grafiek op basis van gegevens die al zijn berekend met
`utils.berekeningen`, en geeft de matplotlib-figuur terug. Opslaan gaat met
`utils.visualisatie.exporteer_afbeelding`.
"""
from __future__ import annotations

import matplotlib.gridspec as gridspec
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd

from triathlon_app.config import KLEUREN
from utils.visualisatie import (
    formatteer_duur,
    formatteer_tijdas,
    maak_titel,
    pas_stijl_toe,
    teken_hoogteprofiel,
    voeg_statistiekenblok_toe,
)

_LEGENDA = dict(facecolor="#121212", edgecolor="#333333", labelcolor="white", fontsize=9)


def _format_min_km(min_per_km: float) -> str:
    m = int(min_per_km)
    s = int(round((min_per_km - m) * 60))
    if s == 60:
        m += 1
        s = 0
    return f"{m}:{s:02d}"


def teken_race_opbouw(
    df: pd.DataFrame,
    fases: list[dict],
    titel: str = "RACE OPBOUW: RUN - BIKE - RUN",
) -> plt.Figure:
    """Tekent hartslag en snelheid over de wedstrijd, met de fasen erin aangegeven."""
    pas_stijl_toe()
    fig, ax_hartslag = plt.subplots(figsize=(10, 6), dpi=300)

    heeft_hartslag = "hartslag" in df.columns and df["hartslag"].notna().any()
    max_hr = df["hartslag"].max() if heeft_hartslag else 180
    min_hr = df["hartslag"].min() if heeft_hartslag else 100

    for fase in fases:
        ax_hartslag.axvline(fase["start"], color="#333745", linestyle=":", linewidth=1.0)
        midden = (fase["start"] + fase["eind"]) / 2
        ax_hartslag.text(
            midden, max_hr + 5, fase["naam"], ha="center", va="bottom",
            fontweight="bold", color=KLEUREN["tekst"], fontsize=9,
        )
    if fases:
        ax_hartslag.axvline(fases[-1]["eind"], color="#333745", linestyle=":", linewidth=1.0)

    if heeft_hartslag:
        ax_hartslag.plot(df["verstreken_minuten"], df["hartslag"], color=KLEUREN["hardlopen"], linewidth=1.8, alpha=0.95)
        ax_hartslag.set_ylabel("Hartslag (bpm)", color=KLEUREN["hardlopen"], fontweight="bold", fontsize=11)
        ax_hartslag.tick_params(axis="y", labelcolor=KLEUREN["hardlopen"])
        ax_hartslag.set_ylim(min_hr - 8, max_hr + 16)

    ax_snelheid = ax_hartslag.twinx()
    if "snelheid_kmh" in df.columns:
        ax_snelheid.plot(df["verstreken_minuten"], df["snelheid_kmh"], color=KLEUREN["snelheid"], linewidth=1.1, alpha=0.65)
        ax_snelheid.set_ylabel("Snelheid (km/u)", color=KLEUREN["snelheid"], fontweight="bold", fontsize=11)
        ax_snelheid.tick_params(axis="y", labelcolor=KLEUREN["snelheid"])
        ax_snelheid.set_ylim(0, df["snelheid_kmh"].max() * 1.25 if df["snelheid_kmh"].notna().any() else 40)

    formatteer_tijdas(ax_hartslag)
    ax_hartslag.grid(True, axis="y", linestyle=":", alpha=0.12, color="#FFFFFF")
    ax_hartslag.spines["top"].set_visible(False)
    ax_snelheid.spines["top"].set_visible(False)
    ax_hartslag.set_title(titel, fontsize=13, fontweight="bold", pad=25, color=KLEUREN["tekst"])
    fig.tight_layout()
    return fig


def teken_run_vergelijking(
    run1: pd.DataFrame,
    run2: pd.DataFrame,
    titel: str = "VERGELIJKING: RUN 1 VERSUS RUN 2",
) -> plt.Figure:
    """Vergelijkt hartslag bij gelijke snelheid in run 1 (fris) en run 2 (vermoeid)."""
    pas_stijl_toe()
    fig, ax = plt.subplots(figsize=(9, 7), dpi=300)
    kleur1, kleur2 = KLEUREN["hardlopen"], KLEUREN["snelheid"]

    ax.scatter(run1["snelheid_kmh"], run1["hartslag"], color=kleur1, alpha=0.25, label="Run 1 (fris)", s=25)
    ax.scatter(run2["snelheid_kmh"], run2["hartslag"], color=kleur2, alpha=0.25, label="Run 2 (vermoeid)", s=25)

    for run, kleur, label in ((run1, kleur1, "Trend run 1"), (run2, kleur2, "Trend run 2")):
        if len(run) > 1:
            coefficienten = np.polyfit(run["snelheid_glad_kmh"], run["hartslag_glad"], 1)
            x = np.linspace(run["snelheid_glad_kmh"].min(), run["snelheid_glad_kmh"].max(), 100)
            ax.plot(x, np.poly1d(coefficienten)(x), color=kleur, linewidth=3.5, label=label)

    ax.set_xlabel("Snelheid (km/u)", fontsize=12, fontweight="bold", labelpad=10, color=KLEUREN["tekst"])
    ax.set_ylabel("Hartslag (bpm)", fontsize=12, fontweight="bold", labelpad=10, color=KLEUREN["tekst"])
    ax.set_title(titel, fontsize=15, fontweight="bold", pad=20, color=KLEUREN["tekst"])
    ax.legend(frameon=True, facecolor=KLEUREN["blok"], edgecolor="none", fontsize=10, loc="upper left")
    fig.tight_layout()
    return fig


def teken_vam_dashboard(
    df: pd.DataFrame,
    venster_s: int = 300,
    hoogte_glad_venster: int = 15,
    etappe_nr: int | None = None,
) -> plt.Figure:
    """Tekent klim-intensiteit (VAM) tegen hartslag, met het hoogteprofiel op de achtergrond."""
    pas_stijl_toe()
    fig, ax_vam = plt.subplots(figsize=(13.33, 7.5), dpi=300)
    x = df["actieve_minuten"]
    hoogte_glad = df["hoogte"].rolling(window=hoogte_glad_venster, center=True, min_periods=1).mean()
    teken_hoogteprofiel(ax_vam, x, hoogte_glad, ruimte_boven=0.4)

    ax_vam.plot(x, df["vam_klim"], color=KLEUREN["snelheid"], linewidth=2.2, label=f"VAM ({venster_s} s gem.)", zorder=3)
    ax_vam.set_ylabel("VAM (m/u)", color=KLEUREN["snelheid"], fontweight="bold")
    ax_vam.tick_params(axis="y", labelcolor=KLEUREN["snelheid"])

    geldige_vam = df["vam_klim"].dropna()
    max_vam = int(geldige_vam.max()) if not geldige_vam.empty else 0
    gem_vam = int(geldige_vam.mean()) if not geldige_vam.empty else 0
    if max_vam > 0:
        ax_vam.set_ylim(0, max_vam * 1.25)

    gem_hartslag_tekst = "n.v.t."
    if "hartslag" in df.columns and df["hartslag"].notna().any():
        ax_hartslag = ax_vam.twinx()
        ax_hartslag.spines["right"].set_position(("outward", 10))
        hartslag_glad = df["hartslag"].rolling(window=60, min_periods=1).mean()
        ax_hartslag.plot(x, hartslag_glad, color=KLEUREN["hardlopen"], linewidth=1.8, label="Hartslag (bpm)", zorder=4)
        ax_hartslag.set_ylabel("Hartslag (bpm)", color=KLEUREN["hardlopen"], fontweight="bold")
        ax_hartslag.tick_params(axis="y", labelcolor=KLEUREN["hardlopen"])
        ax_hartslag.set_ylim(int(hartslag_glad.min() - 15), int(hartslag_glad.max() + 15))
        gem_hartslag_tekst = f"{int(df['hartslag'].mean())} bpm"

    voeg_statistiekenblok_toe(
        ax_vam,
        [
            f"Totale stijging: +{int(df['totale_stijging_m'].iloc[-1])} m"
            if "totale_stijging_m" in df.columns
            else "Stijging: N/A",
            f"Gem. VAM: {gem_vam} m/u",
            f"Max. VAM: {max_vam} m/u",
            f"Gem. hartslag: {gem_hartslag_tekst}",
        ],
    )
    ax_vam.set_xlabel("Actieve tijd (minuten)", fontweight="bold", color=KLEUREN["tekst"])
    fig.suptitle(
        maak_titel("Klim-intensiteit (VAM) versus inspanning (hartslag)", etappe_nr),
        fontsize=14, fontweight="bold", y=0.96, color=KLEUREN["tekst"],
    )
    fig.tight_layout()
    return fig


def teken_cardiac_drift(
    actief: pd.DataFrame,
    resultaat: dict,
    etappe_nr: int | None = None,
    titel: str | None = None,
) -> plt.Figure:
    """Tekent snelheid en hartslag over de actieve tijd, met de efficiëntiefactor van beide helften."""
    pas_stijl_toe()
    fig = plt.figure(figsize=(14, 7), dpi=300)
    kolommen = fig.add_gridspec(1, 2, width_ratios=[3.2, 1], wspace=0.30)
    ax_snelheid = fig.add_subplot(kolommen[0])
    ax_hartslag = ax_snelheid.twinx()
    ax_ef = fig.add_subplot(kolommen[1])

    x = actief["actieve_minuten"]
    teken_hoogteprofiel(ax_snelheid, x, actief["hoogte_glad"], ruimte_boven=0.15)

    ax_snelheid.plot(x, actief["snelheid_glad_kmh"], color=KLEUREN["snelheid"], linewidth=1.8)
    ax_snelheid.set_xlabel("Actieve tijd (minuten)", color="white", fontsize=11, fontweight="bold", labelpad=8)
    ax_snelheid.set_ylabel("Snelheid (km/u)", color=KLEUREN["snelheid"], fontsize=11, fontweight="bold", labelpad=8)
    ax_snelheid.tick_params(axis="y", colors=KLEUREN["snelheid"])
    ax_snelheid.set_ylim(0, max(actief["snelheid_glad_kmh"].max() * 1.15, 5))
    ax_snelheid.grid(False)

    ax_hartslag.plot(x, actief["hartslag_glad"], color=KLEUREN["hardlopen"], linewidth=1.8)
    ax_hartslag.set_ylabel("Hartslag (bpm)", color=KLEUREN["hardlopen"], fontsize=11, fontweight="bold", labelpad=8)
    ax_hartslag.tick_params(axis="y", colors=KLEUREN["hardlopen"])
    ax_hartslag.set_ylim(actief["hartslag_glad"].min() * 0.85, actief["hartslag_glad"].max() * 1.10)
    ax_hartslag.grid(False)

    grafiek_titel = titel if titel is not None else maak_titel("Cardiac drift en hoogte-impact", etappe_nr)
    ax_snelheid.set_title(grafiek_titel, color="white", fontsize=13, fontweight="bold", pad=15)

    drift = resultaat["drift_pct"]
    stats_tekst = (
        f"Gem. hartslag (helft 1): {resultaat['gem_hartslag_helft1']:.0f} bpm\n"
        f"Gem. hartslag (helft 2): {resultaat['gem_hartslag_helft2']:.0f} bpm\n"
        f"Gecorrigeerde drift:    {drift:+.1f}%"
    )
    ax_snelheid.text(
        0.98, 0.04, stats_tekst,
        transform=ax_snelheid.transAxes,
        ha="right", va="bottom",
        fontsize=9.5, color=KLEUREN["tekst"], family="monospace",
        bbox=dict(boxstyle="round,pad=0.5", facecolor=KLEUREN["blok"], edgecolor=KLEUREN["blokrand"], alpha=0.9),
        zorder=10,
    )

    drift_kleur = KLEUREN["hardlopen"] if drift > 0 else KLEUREN["snelheid"]
    ef = [resultaat["ef_helft1"], resultaat["ef_helft2"]]
    staven = ax_ef.bar(["Helft 1", "Helft 2"], ef, color=[KLEUREN["snelheid"], drift_kleur], width=0.55)
    for staaf, waarde in zip(staven, ef):
        ax_ef.text(
            staaf.get_x() + staaf.get_width() / 2, waarde, f"{waarde:.1f}",
            ha="center", va="bottom", color="white", fontsize=10, fontweight="bold",
        )
    ax_ef.set_ylim(0, max(ef) * 1.25)
    ax_ef.set_ylabel("Hartslag per km/u", color="white", fontsize=10, fontweight="bold")
    ax_ef.set_title(f"Efficiëntiefactor\nDrift {drift:+.1f}%", color="white", fontsize=11, fontweight="bold", pad=12)
    ax_ef.grid(False)
    fig.subplots_adjust(left=0.07, right=0.93, wspace=0.30)
    return fig


def teken_master_slide1_overzicht(
    df_master: pd.DataFrame,
    totaal_stats: dict,
    df_zones: pd.DataFrame | None = None,
    titel: str = "MASTER ANALYSE: STUBAIER HÖHENWEG",
) -> plt.Figure:
    """Slide 1: Master Overzicht met tabel, hartslagzones-donut en hoogtemeters."""
    pas_stijl_toe()
    fig = plt.figure(figsize=(10.8, 10.8), dpi=300)
    gs = gridspec.GridSpec(2, 2, height_ratios=[1.0, 2.0], width_ratios=[1.10, 0.90], figure=fig, hspace=0.28, wspace=0.10)

    ax_tabel = fig.add_subplot(gs[0, 0])
    ax_donut = fig.add_subplot(gs[0, 1])
    ax_bars = fig.add_subplot(gs[1, :])

    ax_tabel.axis("off")
    stijging_str = f"{totaal_stats['totale_stijging_m']:,.0f}".replace(",", ".")
    daling_str = f"{totaal_stats['totale_daling_m']:,.0f}".replace(",", ".")
    tabel_data = [
        ["Totale Afstand", f"{totaal_stats['totale_afstand_km']:.1f} km"],
        ["Totale Actieve Tijd", f"{totaal_stats['totale_duur_uur']:.1f} uur"],
        ["Totale Stijging", f"+{stijging_str} m"],
        ["Totale Daling", f"-{daling_str} m"],
    ]
    tabel = ax_tabel.table(cellText=tabel_data, colLabels=["Metriek", "Waarde"], loc="center", cellLoc="left")
    tabel.auto_set_font_size(False)
    tabel.set_fontsize(8.5)
    tabel.scale(1.0, 1.35)
    for (row, _), cell in tabel.get_celld().items():
        cell.set_edgecolor(KLEUREN["blokrand"])
        cell.set_facecolor(KLEUREN["blok"])
        if row == 0:
            cell.set_text_props(color=KLEUREN["snelheid"], fontweight="bold")
        else:
            cell.set_text_props(color=KLEUREN["tekst"])

    if df_zones is not None and not df_zones.empty:
        verloop_kleuren = ["#80FAFF", "#00F5FF", "#00B8D4", "#007791", "#004052"]
        actieve_zones = df_zones[df_zones["percentage"] > 0.1].copy()
        percentages = actieve_zones["percentage"].tolist()
        kleuren_subset = [verloop_kleuren[i % len(verloop_kleuren)] for i in actieve_zones.index]
        wedges, _ = ax_donut.pie(
            percentages, startangle=90, colors=kleuren_subset,
            wedgeprops=dict(width=0.38, edgecolor=KLEUREN["achtergrond"], linewidth=2),
        )
        for i, wedge in enumerate(wedges):
            if percentages[i] < 1.5:
                continue
            theta = (wedge.theta1 + wedge.theta2) / 2.0
            r = 0.81
            x = r * np.cos(np.deg2rad(theta))
            y = r * np.sin(np.deg2rad(theta))
            rotation = theta - 90 if theta <= 180 else theta + 90
            zone_code = actieve_zones.iloc[i]["zone"].split(" ")[0]
            ax_donut.text(
                x, y, zone_code, ha="center", va="center", rotation=rotation, rotation_mode="anchor",
                color="#000000" if i < 2 else "#FFFFFF", fontweight="bold", fontsize=8,
            )
        legenda_labels = [f"{row['zone']} ({row['percentage']:.0f}%)" for _, row in actieve_zones.iterrows()]
        ax_donut.legend(
            wedges, legenda_labels, loc="center left", bbox_to_anchor=(0.90, 0.5),
            frameon=False, fontsize=8, labelcolor="white",
        )
        ax_donut.set_title("HARTSLAGZONES", color=KLEUREN["tekst"], fontweight="bold", fontsize=10, pad=10)
    else:
        ax_donut.axis("off")

    etappes = df_master["etappe"].to_numpy()
    x_indices = np.arange(len(etappes))
    breedte = 0.38
    ax_bars.bar(x_indices - breedte / 2, df_master["stijging_m"], width=breedte, color=KLEUREN["snelheid"], label="Stijging (m)", alpha=0.90)
    ax_bars.bar(x_indices + breedte / 2, df_master["daling_m"], width=breedte, color=KLEUREN["hardlopen"], label="Daling (m)", alpha=0.90)
    ax_bars.set_ylabel("Hoogtemeters (m)", color=KLEUREN["tekst"], fontweight="bold", fontsize=10)
    ax_bars.set_xlabel("Etappe", color=KLEUREN["tekst"], fontweight="bold", fontsize=10)
    ax_bars.set_xticks(x_indices)
    ax_bars.set_xticklabels([f"E{e}" for e in etappes])
    ax_bars.set_xlim(-0.6, len(etappes) - 0.4)
    ax_bars.legend(loc="upper right", **_LEGENDA)
    ax_bars.grid(True, linestyle=":", alpha=0.15)
    fig.suptitle(titel, fontsize=13, fontweight="bold", y=0.98, color=KLEUREN["tekst"])
    return fig


def teken_master_slide2_vermoeidheid_pacing(
    df_master: pd.DataFrame,
    titel: str = "KLIM EFFICIENCY VS. CARDIAC DRIFT",
) -> plt.Figure:
    """Slide 2: Pacing & Klimvermoeidheid (Efficiency Index vs. Cardiac Drift per etappe)."""
    pas_stijl_toe()
    fig, ax1 = plt.subplots(figsize=(10.8, 10.8), dpi=300)
    etappes = df_master["etappe"].to_numpy()
    x_indices = np.arange(len(etappes))

    ei_values = df_master["efficiency_index"].copy()
    if "stijging_m" in df_master.columns:
        ei_values[df_master["stijging_m"] < 300] = np.nan

    ax1.plot(x_indices, ei_values, color=KLEUREN["cadans"], marker="o", linewidth=3.0, markersize=8, zorder=4)
    ax1.set_ylabel("Klim Efficiency Index (VAM/HR)", color=KLEUREN["cadans"], fontweight="bold", fontsize=11)
    ax1.tick_params(axis="y", labelcolor=KLEUREN["cadans"])

    ax2 = ax1.twinx()
    ax2.axhline(0, color=KLEUREN["tekst"], linestyle="--", linewidth=1.0, alpha=0.5)
    if "cardiac_drift_pct" in df_master.columns and df_master["cardiac_drift_pct"].notna().any():
        ax2.plot(
            x_indices, df_master["cardiac_drift_pct"], color=KLEUREN["hardlopen"],
            marker="s", linestyle="--", linewidth=2.2, markersize=7, zorder=3,
        )
        ax2.set_ylabel("Cardiac Drift (%)", color=KLEUREN["hardlopen"], fontweight="bold", fontsize=11)
        ax2.tick_params(axis="y", labelcolor=KLEUREN["hardlopen"])

    ax1.set_xlabel("Etappe", fontweight="bold", color=KLEUREN["tekst"], fontsize=11)
    ax1.set_xticks(x_indices)
    ax1.set_xticklabels([f"E{e}" for e in etappes])
    ax1.grid(True, linestyle=":", alpha=0.15)
    fig.suptitle(titel, fontsize=13, fontweight="bold", y=0.98, color=KLEUREN["tekst"])
    fig.tight_layout()
    return fig


def teken_master_slide3_gezondheid_hrv(
    df_master: pd.DataFrame,
    titel: str = "HRV VS. KLIMCADANS",
) -> plt.Figure:
    """Slide 3: Impact van vermoeidheid op gezondheid & autonoom herstel."""
    pas_stijl_toe()
    fig, ax1 = plt.subplots(figsize=(10.8, 10.8), dpi=300)
    etappes = df_master["etappe"].to_numpy()
    x_indices = np.arange(len(etappes))

    if "hrv_rmssd" in df_master.columns and df_master["hrv_rmssd"].notna().any():
        ax1.plot(x_indices, df_master["hrv_rmssd"], color=KLEUREN["hardlopen"], marker="o", linewidth=3.0, markersize=8, zorder=4)
        ax1.set_ylabel("HRV (RMSSD in ms)", color=KLEUREN["hardlopen"], fontweight="bold", fontsize=11)
        ax1.tick_params(axis="y", labelcolor=KLEUREN["hardlopen"])

    if "klim_cadans" in df_master.columns and df_master["klim_cadans"].notna().any():
        cadans_values = df_master["klim_cadans"].copy()
        if "stijging_m" in df_master.columns:
            cadans_values[df_master["stijging_m"] < 300] = np.nan
        ax2 = ax1.twinx()
        ax2.plot(x_indices, cadans_values, color=KLEUREN["cadans"], marker="s", linestyle="--", linewidth=2.2, markersize=7, zorder=3)
        ax2.set_ylabel("Klimcadans (spm)", color=KLEUREN["cadans"], fontweight="bold", fontsize=11)
        ax2.tick_params(axis="y", labelcolor=KLEUREN["cadans"])

    ax1.set_xlabel("Etappe", fontweight="bold", color=KLEUREN["tekst"], fontsize=11)
    ax1.set_xticks(x_indices)
    ax1.set_xticklabels([f"E{e}" for e in etappes])
    ax1.grid(True, linestyle=":", alpha=0.15)
    fig.suptitle(titel, fontsize=13, fontweight="bold", y=0.98, color=KLEUREN["tekst"])
    fig.tight_layout()
    return fig


def teken_master_slide4_brandstof_glycogeen(
    df_master: pd.DataFrame,
    titel: str = "ENERGIE & GLYCOGEENVERBRUIK",
) -> plt.Figure:
    """Slide 4: Visualiseert het brandstofverbruik & glycogeen-uitputtingsmodel per etappe."""
    pas_stijl_toe()
    if "energie_kcal" not in df_master.columns or "glycogeen_verbruik_g" not in df_master.columns:
        raise KeyError("Voer eerst 'bereken_energie_en_glycogeen(df_master)' uit.")

    fig, ax1 = plt.subplots(figsize=(10.8, 10.8), dpi=300)
    etappes = df_master["etappe"].to_numpy()
    x_indices = np.arange(len(etappes))

    ax1.bar(x_indices, df_master["energie_kcal"], width=0.4, color=KLEUREN["hardlopen"], alpha=0.75)
    ax1.set_ylabel("Totaal Energieverbruik (kcal)", color=KLEUREN["hardlopen"], fontweight="bold", fontsize=11)
    ax1.tick_params(axis="y", labelcolor=KLEUREN["hardlopen"])

    ax2 = ax1.twinx()
    ax2.plot(x_indices, df_master["glycogeen_verbruik_g"], color=KLEUREN["snelheid"], marker="s", linestyle="--", linewidth=2.2, markersize=7)
    ax2.set_ylabel("Geschat Glycogeenverbruik (gram carbs)", color=KLEUREN["snelheid"], fontweight="bold", fontsize=11)
    ax2.tick_params(axis="y", labelcolor=KLEUREN["snelheid"])

    tot_kcal_str = f"{df_master['energie_kcal'].sum():,.0f}".replace(",", ".")
    tot_carbs_kg_str = f"{df_master['glycogeen_verbruik_g'].sum() / 1000.0:.2f}".replace(".", ",")
    ax1.annotate(
        f"Totale kcal: {tot_kcal_str}\nGlycogeen verbrand: {tot_carbs_kg_str} kg",
        xy=(0.03, 0.92), xycoords="axes fraction",
        fontsize=9.5, color=KLEUREN["tekst"], fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.5", facecolor=KLEUREN["blok"], alpha=0.9, edgecolor=KLEUREN["blokrand"]),
    )
    ax1.set_xlabel("Etappe", fontweight="bold", color=KLEUREN["tekst"], fontsize=11)
    ax1.set_xticks(x_indices)
    ax1.set_xticklabels([f"E{e}" for e in etappes])
    ax1.grid(True, linestyle=":", alpha=0.15)
    fig.suptitle(titel, fontsize=13, fontweight="bold", y=0.98, color=KLEUREN["tekst"])
    fig.tight_layout()
    return fig


def teken_yoy_hartslag(
    df_moving: pd.DataFrame,
    label_2025: str,
    label_2026: str,
    titel: str = "HARTSLAGANALYSE: VERGELIJKING",
) -> plt.Figure:
    """Tekent tijd in hartslagzones en gemiddeld hartslagverval per 25 km naast elkaar."""
    pas_stijl_toe()
    fig, (ax_zones, ax_verval) = plt.subplots(1, 2, figsize=(14, 6.5), dpi=300)
    kleuren_jaar = {label_2025: KLEUREN["snelheid"], label_2026: KLEUREN["hardlopen"]}

    zone_counts = (
        df_moving.groupby(["jaar", "hr_zone"], observed=False)["time_diff"].sum() / 60
    ).reset_index(name="minuten")
    zones = df_moving["hr_zone"].cat.categories.tolist()
    x_indices = np.arange(len(zones))
    breedte = 0.38

    z_2025 = zone_counts[zone_counts["jaar"] == label_2025]["minuten"].to_numpy()
    z_2026 = zone_counts[zone_counts["jaar"] == label_2026]["minuten"].to_numpy()
    tot_2025, tot_2026 = z_2025.sum(), z_2026.sum()

    rects1 = ax_zones.bar(x_indices - breedte / 2, z_2025, width=breedte, color=kleuren_jaar[label_2025], label=label_2025, alpha=0.9)
    rects2 = ax_zones.bar(x_indices + breedte / 2, z_2026, width=breedte, color=kleuren_jaar[label_2026], label=label_2026, alpha=0.9)

    for rects, tot in ((rects1, tot_2025), (rects2, tot_2026)):
        for rect in rects:
            h = rect.get_height()
            pct = (h / tot) * 100 if tot > 0 else 0
            if pct >= 1.0:
                ax_zones.text(
                    rect.get_x() + rect.get_width() / 2, h + 3, f"{pct:.0f}%",
                    ha="center", va="bottom", color=KLEUREN["tekst"], fontsize=8, fontweight="bold",
                )

    ax_zones.set_title("TIJD IN HARTSLAGZONES", color=KLEUREN["tekst"], fontweight="bold", fontsize=11, pad=12)
    ax_zones.set_ylabel("Tijd (minuten)", color=KLEUREN["tekst"], fontweight="bold", fontsize=10)
    ax_zones.set_xticks(x_indices)
    ax_zones.set_xticklabels(zones, rotation=20, ha="right", fontsize=9, color=KLEUREN["tekst"])
    ax_zones.set_ylim(0, max(max(z_2025), max(z_2026)) * 1.15)
    ax_zones.grid(True, linestyle=":", alpha=0.15)

    hr_splits = df_moving.groupby(["kwadrant", "jaar"], observed=False)["heart_rate"].mean().reset_index()
    for jaar, marker in ((label_2025, "o"), (label_2026, "s")):
        data_jaar = hr_splits[hr_splits["jaar"] == jaar]
        ax_verval.plot(data_jaar["kwadrant"], data_jaar["heart_rate"], color=kleuren_jaar[jaar], marker=marker, linewidth=2.2, markersize=7, zorder=3)

    ax_verval.set_title("HARTSLAGVERVAL PER 25 KM", color=KLEUREN["tekst"], fontweight="bold", fontsize=11, pad=12)
    ax_verval.set_ylabel("Gem. Hartslag (bpm)", color=KLEUREN["tekst"], fontweight="bold", fontsize=10)
    ax_verval.set_xlabel("Afstand", color=KLEUREN["tekst"], fontweight="bold", fontsize=10)
    ax_verval.grid(True, linestyle=":", alpha=0.15)

    handles, labels = ax_zones.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.92), ncol=2, frameon=False, fontsize=9.5, labelcolor="white")
    fig.suptitle(titel, fontsize=13, fontweight="bold", y=0.97, color=KLEUREN["tekst"])
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.14, top=0.81, wspace=0.25)
    return fig


def teken_yoy_snelheid_en_tijd(
    df_all: pd.DataFrame,
    df_moving: pd.DataFrame,
    label_2025: str,
    label_2026: str,
    titel: str = "PACING & TOTALE TIJD: VERGELIJKING",
) -> plt.Figure:
    """Tekent snelheidsverval per 25 km en beweegtijd vs. pauzetijd naast elkaar."""
    pas_stijl_toe()
    fig, (ax_snelheid, ax_tijd) = plt.subplots(1, 2, figsize=(14, 6.5), dpi=300)
    kleuren_jaar = {label_2025: KLEUREN["snelheid"], label_2026: KLEUREN["hardlopen"]}

    splits_dist = (
        df_moving.groupby(["kwadrant", "jaar"], observed=False)["distance_km"].max()
        - df_moving.groupby(["kwadrant", "jaar"], observed=False)["distance_km"].min()
    )
    splits_time = df_moving.groupby(["kwadrant", "jaar"], observed=False)["time_diff"].sum() / 3600
    speed_splits = (splits_dist / splits_time).reset_index(name="speed_kmh")

    for jaar, marker in ((label_2025, "o"), (label_2026, "s")):
        data_jaar = speed_splits[speed_splits["jaar"] == jaar]
        ax_snelheid.plot(data_jaar["kwadrant"], data_jaar["speed_kmh"], color=kleuren_jaar[jaar], marker=marker, linewidth=2.2, markersize=7, label=jaar, zorder=3)

    ax_snelheid.set_title("SNELHEIDSVERVAL PER 25 KM", color=KLEUREN["tekst"], fontweight="bold", fontsize=11, pad=12)
    ax_snelheid.set_ylabel("Snelheid (km/u)", color=KLEUREN["tekst"], fontweight="bold", fontsize=10)
    ax_snelheid.set_xlabel("Afstand", color=KLEUREN["tekst"], fontweight="bold", fontsize=10)
    ax_snelheid.grid(True, linestyle=":", alpha=0.15)

    time_stats = (df_all.groupby(["jaar", "is_moving"], observed=False)["time_diff"].sum() / 60).reset_index(name="minuten")
    jaren = [label_2025, label_2026]
    x_indices = np.arange(len(jaren))
    bewegen_min = [time_stats[(time_stats["jaar"] == j) & (time_stats["is_moving"] == True)]["minuten"].sum() for j in jaren]
    pauze_min = [time_stats[(time_stats["jaar"] == j) & (time_stats["is_moving"] == False)]["minuten"].sum() for j in jaren]

    ax_tijd.bar(x_indices, bewegen_min, width=0.45, color=KLEUREN["snelheid"], alpha=0.9)
    ax_tijd.bar(x_indices, pauze_min, bottom=bewegen_min, width=0.45, color=KLEUREN["hardlopen"], alpha=0.9)

    for i, (b, p) in enumerate(zip(bewegen_min, pauze_min)):
        tot = b + p
        pct_pauze = (p / tot) * 100 if tot > 0 else 0
        ax_tijd.text(x_indices[i], tot + 7, f"{tot:.0f}min", ha="center", va="bottom", color=KLEUREN["tekst"], fontweight="bold", fontsize=9.5)
        if p > 15:
            ax_tijd.text(x_indices[i], b + (p / 2), f"Pauze: {pct_pauze:.0f}%", ha="center", va="center", color="white", fontweight="bold", fontsize=8.5)

    ax_tijd.set_title("TOTALE TIJD: BEWEGEN VS. PAUZES", color=KLEUREN["tekst"], fontweight="bold", fontsize=11, pad=12)
    ax_tijd.set_ylabel("Tijd (minuten)", color=KLEUREN["tekst"], fontweight="bold", fontsize=10)
    ax_tijd.set_xticks(x_indices)
    ax_tijd.set_xticklabels([j[:4] for j in jaren], fontsize=9.5, color=KLEUREN["tekst"])
    ax_tijd.set_ylim(0, max(np.array(bewegen_min) + np.array(pauze_min)) * 1.15)
    ax_tijd.grid(True, axis="y", linestyle=":", alpha=0.15)

    handles, labels = ax_snelheid.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.92), ncol=2, frameon=False, fontsize=9.5, labelcolor="white")
    fig.suptitle(titel, fontsize=13, fontweight="bold", y=0.97, color=KLEUREN["tekst"])
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.11, top=0.81, wspace=0.25)
    return fig


def teken_zwem_vergelijking(
    df_s1: pd.DataFrame,
    stats_s1: dict,
    label_s1: str,
    df_s2: pd.DataFrame,
    stats_s2: dict,
    label_s2: str,
    titel: str = "ZWEMANALYSE: TECHNIEKVERVAL & SESSIE 1 VS. SESSIE 2",
) -> plt.Figure:
    """Vergelijkt twee zwemsessies op SWOLF-verloop over afstand (links) en Helft 1 vs. Helft 2 (rechts)."""
    pas_stijl_toe()
    fig = plt.figure(figsize=(14, 6.8), dpi=300)
    kolommen = fig.add_gridspec(1, 2, width_ratios=[2.2, 1.2], wspace=0.25)
    ax_trend = fig.add_subplot(kolommen[0])
    ax_helft = fig.add_subplot(kolommen[1])

    kleur_s1, kleur_s2 = KLEUREN["snelheid"], KLEUREN["hardlopen"]

    ax_trend.scatter(df_s1["afstand_m"], df_s1["swolf"], color=kleur_s1, alpha=0.22, s=18)
    ax_trend.plot(df_s1["afstand_m"], df_s1["swolf_glad"], color=kleur_s1, linewidth=2.4, label=label_s1, zorder=3)
    ax_trend.scatter(df_s2["afstand_m"], df_s2["swolf"], color=kleur_s2, alpha=0.22, s=18)
    ax_trend.plot(df_s2["afstand_m"], df_s2["swolf_glad"], color=kleur_s2, linewidth=2.4, label=label_s2, zorder=4)

    ax_trend.set_title("SWOLF-VERLOOP PER 100M (LAGER = EFFICIËNTER)", color=KLEUREN["tekst"], fontweight="bold", fontsize=11, pad=12)
    ax_trend.set_xlabel("Gezwommen afstand (m)", color=KLEUREN["tekst"], fontweight="bold", fontsize=10, labelpad=8)
    ax_trend.set_ylabel("SWOLF (sec + slagen per baan)", color=KLEUREN["tekst"], fontweight="bold", fontsize=10, labelpad=8)
    ax_trend.grid(True, linestyle=":", alpha=0.15)

    x_indices = np.arange(2)
    breedte = 0.34
    vals_s1 = [stats_s1["swolf_helft1"], stats_s1["swolf_helft2"]]
    vals_s2 = [stats_s2["swolf_helft1"], stats_s2["swolf_helft2"]]

    staven_1 = ax_helft.bar(x_indices - breedte / 2, vals_s1, width=breedte, color=kleur_s1, alpha=0.92)
    staven_2 = ax_helft.bar(x_indices + breedte / 2, vals_s2, width=breedte, color=kleur_s2, alpha=0.92)
    for staaf, waarde in zip(list(staven_1) + list(staven_2), vals_s1 + vals_s2):
        ax_helft.text(
            staaf.get_x() + staaf.get_width() / 2, waarde + 0.5, f"{waarde:.1f}",
            ha="center", va="bottom", color="white", fontsize=9.5, fontweight="bold",
        )

    ax_helft.set_title("TECHNIEKVERVAL: HELFT 1 VS. HELFT 2", color=KLEUREN["tekst"], fontweight="bold", fontsize=11, pad=12)
    ax_helft.set_xticks(x_indices)
    ax_helft.set_xticklabels(["Helft 1", "Helft 2"], fontsize=10, color=KLEUREN["tekst"], fontweight="bold")
    ax_helft.set_ylabel("Gem. SWOLF", color=KLEUREN["tekst"], fontweight="bold", fontsize=10)
    ax_helft.set_ylim(0, max(vals_s1 + vals_s2) * 1.25)
    ax_helft.grid(True, axis="y", linestyle=":", alpha=0.15)

    stats_tekst = (
        f"{label_s1}: gem. {stats_s1['gem_swolf']:.1f} SWOLF | drift {stats_s1['swolf_drift_pct']:+.1f}%\n"
        f"{label_s2}: gem. {stats_s2['gem_swolf']:.1f} SWOLF | drift {stats_s2['swolf_drift_pct']:+.1f}%"
    )
    ax_trend.text(
        0.98, 0.04, stats_tekst, transform=ax_trend.transAxes, ha="right", va="bottom",
        fontsize=9, color=KLEUREN["tekst"], family="monospace",
        bbox=dict(boxstyle="round,pad=0.5", facecolor=KLEUREN["blok"], edgecolor=KLEUREN["blokrand"], alpha=0.92),
        zorder=10,
    )

    handles, labels = ax_trend.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.92), ncol=2, frameon=False, fontsize=10, labelcolor="white")
    fig.suptitle(titel, fontsize=13, fontweight="bold", y=0.97, color=KLEUREN["tekst"])
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.10, top=0.82, wspace=0.25)
    return fig


def teken_zwem_tempo_vs_slagen(
    df_s1: pd.DataFrame,
    stats_s1: dict,
    label_s1: str,
    df_s2: pd.DataFrame,
    stats_s2: dict,
    label_s2: str,
    referentie_swolf: float = 45.0,
    titel: str = "GLIJDEN VS. TEMPO: WAAR KOMT DE SWOLF-WINST VANDAAN?",
) -> plt.Figure:
    """Visualiseert de uitsplitsing van SWOLF in tijd/baan vs. slagen/baan (links) en slaglengte (rechts)."""
    pas_stijl_toe()
    fig = plt.figure(figsize=(14, 6.8), dpi=300)
    kolommen = fig.add_gridspec(1, 2, width_ratios=[2.2, 1.2], wspace=0.25)
    ax_scatter = fig.add_subplot(kolommen[0])
    ax_lengte = fig.add_subplot(kolommen[1])

    kleur_s1, kleur_s2 = KLEUREN["snelheid"], KLEUREN["hardlopen"]

    ax_scatter.scatter(df_s1["tijd_s"], df_s1["slagen"], color=kleur_s1, alpha=0.35, s=42, zorder=2)
    ax_scatter.scatter(df_s2["tijd_s"], df_s2["slagen"], color=kleur_s2, alpha=0.35, s=42, zorder=3)

    t1, s1 = df_s1["tijd_s"].mean(), df_s1["slagen"].mean()
    t2, s2 = df_s2["tijd_s"].mean(), df_s2["slagen"].mean()
    ax_scatter.scatter([t1], [s1], color=kleur_s1, edgecolor="white", linewidth=1.8, s=180, marker="o", label=label_s1, zorder=5)
    ax_scatter.scatter([t2], [s2], color=kleur_s2, edgecolor="white", linewidth=1.8, s=180, marker="o", label=label_s2, zorder=6)

    s_min = min(df_s1["slagen"].min(), df_s2["slagen"].min()) - 1.5
    s_max = max(df_s1["slagen"].max(), df_s2["slagen"].max()) + 1.5
    t_min = min(df_s1["tijd_s"].min(), df_s2["tijd_s"].min()) - 1.0
    t_max = max(df_s1["tijd_s"].max(), df_s2["tijd_s"].max()) + 1.0

    x_ref_start = max(t_min, referentie_swolf - s_max)
    x_ref_end = min(t_max, referentie_swolf - s_min)
    if x_ref_end > x_ref_start:
        x_ref = np.linspace(x_ref_start, x_ref_end, 100)
        ax_scatter.plot(x_ref, referentie_swolf - x_ref, color=KLEUREN["tekst"], linestyle="--", linewidth=1.1, alpha=0.40, zorder=1)
        label_t = x_ref_start + 0.25 * (x_ref_end - x_ref_start)
        label_s = referentie_swolf - label_t
        ax_scatter.text(
            label_t + 0.4, label_s + 0.25, f"SWOLF = {referentie_swolf:.0f}",
            color=KLEUREN["tekst"], alpha=0.65, fontsize=8.5, ha="left", va="bottom",
        )

    ax_scatter.set_title("TIJD PER BAAN VS. SLAGEN PER BAAN (25M BORSTCRAWL)", color=KLEUREN["tekst"], fontweight="bold", fontsize=11, pad=12)
    ax_scatter.set_xlabel("Tijd per baan (seconden)", color=KLEUREN["tekst"], fontweight="bold", fontsize=10, labelpad=8)
    ax_scatter.set_ylabel("Slagen per baan", color=KLEUREN["tekst"], fontweight="bold", fontsize=10, labelpad=8)
    ax_scatter.set_xlim(t_min, t_max)
    ax_scatter.set_ylim(s_min, s_max)
    ax_scatter.grid(True, linestyle=":", alpha=0.15)

    d_tijd, d_slag = t2 - t1, s2 - s1
    stats_tekst = (
        f"Verschil Sessie 2 t.o.v. 1:\n"
        f"Tijd/baan:   {d_tijd:+.2f} s ({d_tijd * 4:+.1f} s/100m)\n"
        f"Slagen/baan: {d_slag:+.2f} slagen"
    )
    ax_scatter.text(
        0.98, 0.96, stats_tekst, transform=ax_scatter.transAxes, ha="right", va="top",
        fontsize=9, color=KLEUREN["tekst"], family="monospace",
        bbox=dict(boxstyle="round,pad=0.5", facecolor=KLEUREN["blok"], edgecolor=KLEUREN["blokrand"], alpha=0.92),
        zorder=10,
    )

    lengtes = [stats_s1["gem_slaglengte_m"], stats_s2["gem_slaglengte_m"]]
    delta_cm = (lengtes[1] - lengtes[0]) * 100.0
    staven = ax_lengte.bar(
        [label_s1.replace(" (", "\n("), label_s2.replace(" (", "\n(")],
        lengtes, color=[kleur_s1, kleur_s2], width=0.52, alpha=0.92,
    )
    for staaf, waarde in zip(staven, lengtes):
        ax_lengte.text(
            staaf.get_x() + staaf.get_width() / 2, waarde + 0.025, f"{waarde:.2f} m",
            ha="center", va="bottom", color="white", fontsize=11, fontweight="bold",
        )

    ax_lengte.set_title(f"GEMIDDELDE SLAGLENGTE\n({delta_cm:+.0f} cm per slag)", color=KLEUREN["tekst"], fontweight="bold", fontsize=11, pad=12)
    ax_lengte.set_ylabel("Afstand per slag (meter)", color=KLEUREN["tekst"], fontweight="bold", fontsize=10)
    ax_lengte.set_ylim(0, max(lengtes) * 1.15)
    ax_lengte.grid(True, axis="y", linestyle=":", alpha=0.15)

    handles, labels = ax_scatter.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.92), ncol=2, frameon=False, fontsize=10, labelcolor="white")
    fig.suptitle(titel, fontsize=13, fontweight="bold", y=0.97, color=KLEUREN["tekst"])
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.11, top=0.81, wspace=0.25)
    return fig


def teken_trailrun_vergelijking(
    km_1: pd.DataFrame,
    stats_1: dict,
    label_1: str,
    km_2: pd.DataFrame,
    stats_2: dict,
    label_2: str,
    grens_km: float = 13.0,
    titel: str = "VOORNE'S DUIN TRAIL: TESTRUN (13 KM) VS. WEDSTRIJD (15 KM)",
) -> plt.Figure:
    """Vergelijkt twee trailruns op tempoverloop per km (links) en hartslag/drift Helft 1 vs. 2 (rechts)."""
    pas_stijl_toe()
    fig = plt.figure(figsize=(14, 6.8), dpi=300)
    kolommen = fig.add_gridspec(1, 2, width_ratios=[2.2, 1.2], wspace=0.25)
    ax_tempo = fig.add_subplot(kolommen[0])
    ax_hr = fig.add_subplot(kolommen[1])

    kleur_1 = KLEUREN["snelheid"]
    kleur_2 = KLEUREN["hardlopen"]

    ax_tempo.plot(
        km_1["km"], km_1["tempo_min_km"],
        color=kleur_1, marker="o", linewidth=2.3, markersize=6.5, label=label_1, zorder=3,
    )
    ax_tempo.plot(
        km_2["km"], km_2["tempo_min_km"],
        color=kleur_2, marker="s", linewidth=2.5, markersize=6.5, label=label_2, zorder=4,
    )

    ax_tempo.axvline(grens_km, color=KLEUREN["tekst"], linestyle="--", linewidth=1.2, alpha=0.45, zorder=2)

    alle_tempi = pd.concat([km_1["tempo_min_km"], km_2["tempo_min_km"]]).dropna()
    min_t, max_t = float(alle_tempi.min()), float(alle_tempi.max())
    marge_boven = 0.35
    marge_onder = 0.75
    ax_tempo.set_ylim(max_t + marge_onder, max(3.0, min_t - marge_boven))
    ax_tempo.yaxis.set_major_formatter(ticker.FuncFormatter(lambda val, _: _format_min_km(val)))

    ax_tempo.text(
        grens_km + 0.15, max(3.0, min_t - marge_boven) + 0.18,
        f"{grens_km:.0f} km grens\n(PR-zone →)",
        color=KLEUREN["tekst"], alpha=0.75, fontsize=8.5, fontweight="bold", ha="left", va="top",
    )

    max_km = int(max(km_1["km"].max(), km_2["km"].max()))
    ax_tempo.set_xticks(np.arange(1, max_km + 1))
    ax_tempo.set_title("TEMPOVERLOOP PER KILOMETER (HOGER = SNELLER)", color=KLEUREN["tekst"], fontweight="bold", fontsize=11, pad=12)
    ax_tempo.set_xlabel("Afstand (kilometer)", color=KLEUREN["tekst"], fontweight="bold", fontsize=10, labelpad=8)
    ax_tempo.set_ylabel("Tempo (min/km)", color=KLEUREN["tekst"], fontweight="bold", fontsize=10, labelpad=8)
    ax_tempo.grid(True, linestyle=":", alpha=0.15)

    stats_tekst = (
        f"{label_1}: gem. {_format_min_km(stats_1['gem_tempo_min_km'])}/km | "
        f"{stats_1['gem_hartslag']:.0f} bpm | drift {stats_1['drift_pct']:+.1f}%\n"
        f"{label_2}: gem. {_format_min_km(stats_2['gem_tempo_min_km'])}/km | "
        f"{stats_2['gem_hartslag']:.0f} bpm | drift {stats_2['drift_pct']:+.1f}%"
    )
    ax_tempo.text(
        0.02, 0.04, stats_tekst,
        transform=ax_tempo.transAxes, ha="left", va="bottom",
        fontsize=8.8, color=KLEUREN["tekst"], family="monospace",
        bbox=dict(boxstyle="round,pad=0.5", facecolor=KLEUREN["blok"], edgecolor=KLEUREN["blokrand"], alpha=0.92),
        zorder=10,
    )

    x_indices = np.arange(2)
    breedte = 0.34
    hr_1 = [stats_1["gem_hartslag_helft1"], stats_1["gem_hartslag_helft2"]]
    hr_2 = [stats_2["gem_hartslag_helft1"], stats_2["gem_hartslag_helft2"]]

    staven_1 = ax_hr.bar(x_indices - breedte / 2, hr_1, width=breedte, color=kleur_1, alpha=0.92)
    staven_2 = ax_hr.bar(x_indices + breedte / 2, hr_2, width=breedte, color=kleur_2, alpha=0.92)

    for staaf, waarde in zip(list(staven_1) + list(staven_2), hr_1 + hr_2):
        if pd.notna(waarde):
            ax_hr.text(
                staaf.get_x() + staaf.get_width() / 2, waarde + 1.2, f"{waarde:.0f}",
                ha="center", va="bottom", color="white", fontsize=10, fontweight="bold",
            )

    geldige_hr = [w for w in hr_1 + hr_2 if pd.notna(w)]
    onder_hr = max(0, min(geldige_hr) - 25) if geldige_hr else 100
    boven_hr = (max(geldige_hr) + 15) if geldige_hr else 190

    ax_hr.set_title("HARTSLAGOPBOUW: HELFT 1 VS. HELFT 2", color=KLEUREN["tekst"], fontweight="bold", fontsize=11, pad=12)
    ax_hr.set_xticks(x_indices)
    ax_hr.set_xticklabels(["Helft 1", "Helft 2"], fontsize=10, color=KLEUREN["tekst"], fontweight="bold")
    ax_hr.set_ylabel("Gem. Hartslag (bpm)", color=KLEUREN["tekst"], fontweight="bold", fontsize=10)
    ax_hr.set_ylim(onder_hr, boven_hr)
    ax_hr.grid(True, axis="y", linestyle=":", alpha=0.15)

    handles, labels = ax_tempo.get_legend_handles_labels()
    fig.legend(
        handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.92),
        ncol=2, frameon=False, fontsize=10, labelcolor="white",
    )
    fig.suptitle(titel, fontsize=13, fontweight="bold", y=0.97, color=KLEUREN["tekst"])
    fig.subplots_adjust(left=0.07, right=0.97, bottom=0.11, top=0.81, wspace=0.25)
    return fig

def teken_beweegratio(
    df: pd.DataFrame,
    resultaat: dict,
    etappe_nr: int | None = None,
    titel: str | None = None,
) -> plt.Figure:
    """Tekent de gladgestreken snelheid met gemarkeerde rustpauzes en beweegratio."""
    pas_stijl_toe()
    fig, ax = plt.subplots(figsize=(13.33, 7.5), dpi=300)

    x = df["verstreken_minuten"]
    if "hoogte" in df.columns and df["hoogte"].notna().any():
        teken_hoogteprofiel(ax, x, df["hoogte"], ruimte_boven=0.35)

    ax.plot(x, df["snelheid_glad_kmh"], color=KLEUREN["snelheid"], linewidth=2.0, label="Snelheid (km/u)", zorder=3)

    # Markeer rustpauzes op de achtergrond
    if "is_pauze" in df.columns and df["is_pauze"].any():
        ax.fill_between(
            x,
            0,
            df["snelheid_glad_kmh"].max() * 1.15,
            where=df["is_pauze"],
            color=KLEUREN["hardlopen"],
            alpha=0.20,
            label="Rustpauze",
            zorder=2,
        )

    ax.set_ylabel("Snelheid (km/u)", color=KLEUREN["snelheid"], fontweight="bold", fontsize=11)
    ax.tick_params(axis="y", labelcolor=KLEUREN["snelheid"])
    ax.set_ylim(0, max(df["snelheid_glad_kmh"].max() * 1.15, 5))
    formatteer_tijdas(ax)

    voeg_statistiekenblok_toe(
        ax,
        [
            f"Totale tijd:  {formatteer_duur(resultaat['totale_tijd_s'], stijl='kort')}",
            f"In beweging:  {formatteer_duur(resultaat['beweging_s'], stijl='kort')}",
            f"Stilstand:    {formatteer_duur(resultaat['stilstand_s'], stijl='kort')}",
            f"Beweegratio:  {resultaat['beweegratio_pct']:.1f}%",
        ],
        vaste_breedte=True,
    )

    grafiek_titel = titel if titel is not None else maak_titel("Beweegratio en rustpauzes", etappe_nr)
    ax.set_title(grafiek_titel, fontsize=13, fontweight="bold", pad=15, color=KLEUREN["tekst"])
    ax.legend(loc="upper right", **_LEGENDA)
    fig.tight_layout()
    return fig

def teken_helling_cadans(
    klim: pd.DataFrame,
    resultaat: dict,
    etappe_nr: int | None = None,
    titel: str | None = None,
) -> plt.Figure:
    """Tekent de relatie tussen hellingspercentage en cadans met een lineaire trendlijn."""
    pas_stijl_toe()
    fig, ax = plt.subplots(figsize=(10, 6.5), dpi=300)

    # Puntenwolk van de klimmetingen
    ax.scatter(
        klim["helling_pct"],
        klim["cadans"],
        color=KLEUREN["cadans"],
        alpha=0.25,
        s=22,
        label="Klimmetingen",
        zorder=2,
    )

    # Lineaire regressielijn
    x_lijn = np.linspace(klim["helling_pct"].min(), klim["helling_pct"].max(), 100)
    y_lijn = resultaat["hellingscoefficient"] * x_lijn + resultaat["intercept"]
    ax.plot(
        x_lijn,
        y_lijn,
        color=KLEUREN["hardlopen"],
        linewidth=3.0,
        label=f"Trend ({resultaat['verandering_per_10_pct']:+.1f} spm per +10%)",
        zorder=4,
    )

    voeg_statistiekenblok_toe(
        ax,
        [
            f"Gem. cadans:   {resultaat['gemiddelde_cadans']:.1f} spm",
            f"Trend (+10%):  {resultaat['verandering_per_10_pct']:+.1f} spm",
            f"Max. helling:  {resultaat['max_helling_pct']:.1f}%",
            f"Meetpunten:    {resultaat['aantal_punten']}",
        ],
        vaste_breedte=True,
    )

    ax.set_xlabel("Helling (%)", fontsize=11, fontweight="bold", labelpad=8, color=KLEUREN["tekst"])
    ax.set_ylabel("Cadans (stappen/min)", fontsize=11, fontweight="bold", labelpad=8, color=KLEUREN["tekst"])
    grafiek_titel = titel if titel is not None else maak_titel("Helling versus cadans", etappe_nr)
    ax.set_title(grafiek_titel, fontsize=13, fontweight="bold", pad=15, color=KLEUREN["tekst"])
    ax.grid(True, linestyle=":", alpha=0.15)
    ax.legend(loc="upper right", **_LEGENDA)
    fig.tight_layout()
    return fig

def teken_herstelhartslag(
    df: pd.DataFrame,
    pauzes: pd.DataFrame,
    beweegtijden: dict | None = None,
    etappe_nr: int | None = None,
    titel: str | None = None,
) -> plt.Figure:
    """Tekent de hartslag over de tijd met gemarkeerde rustpauzes en herstelhartslag (HRR)."""
    pas_stijl_toe()
    fig, ax = plt.subplots(figsize=(13.33, 7.5), dpi=300)

    if "hartslag_glad" in df.columns:
        hartslag_glad = df["hartslag_glad"]
    else:
        from utils.berekeningen import maak_hartslagreeks_voor_weergave
        hartslag_glad = maak_hartslagreeks_voor_weergave(df)

    x = df["verstreken_minuten"]
    if "hoogte" in df.columns and df["hoogte"].notna().any():
        teken_hoogteprofiel(ax, x, df["hoogte"], ruimte_boven=0.35)

    # Gladgestreken hartslag
    ax.plot(x, hartslag_glad, color=KLEUREN["hardlopen"], linewidth=2.0, label="Hartslag (bpm)", zorder=3)

    # Markeer elke gevonden rustpauze en het herstel in bpm
    if not pauzes.empty:
        for i, rij in pauzes.iterrows():
            start = rij["start_minuut"]
            eind = start + rij["duur_min"]
            ax.axvspan(
                start,
                eind,
                color=KLEUREN["snelheid"],
                alpha=0.18,
                label="Rustpauze" if i == 0 else None,
                zorder=2,
            )
            ax.scatter(
                [start],
                [rij["hartslag_start"]],
                color=KLEUREN["tekst"],
                s=35,
                zorder=5,
            )
            ax.annotate(
                f"-{rij['herstel_bpm']:.0f} bpm",
                xy=(start, rij["hartslag_start"]),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=8.5,
                fontweight="bold",
                color=KLEUREN["tekst"],
                bbox=dict(
                    boxstyle="round,pad=0.25",
                    facecolor=KLEUREN["blok"],
                    edgecolor=KLEUREN["blokrand"],
                    alpha=0.9,
                ),
                zorder=6,
            )

    # Statistiekenblok samenstellen
    regels = [f"Gem. hartslag:  {df['hartslag'].mean():.0f} bpm"]
    if not pauzes.empty:
        regels.append(f"Aantal pauzes:  {len(pauzes)}")
        regels.append(f"Gem. herstel:   -{pauzes['herstel_bpm'].mean():.1f} bpm")
        regels.append(f"Max. herstel:   -{pauzes['herstel_bpm'].max():.0f} bpm")
    else:
        regels.append("Aantal pauzes:  0")

    if beweegtijden:
        regels.append(f"Verstreken:     {formatteer_duur(beweegtijden['verstreken_s'], stijl='kort')}")
        regels.append(f"Bewogen:        {formatteer_duur(beweegtijden['bewogen_s'], stijl='kort')}")

    voeg_statistiekenblok_toe(ax, regels, vaste_breedte=True)

    ax.set_ylabel("Hartslag (bpm)", color=KLEUREN["hardlopen"], fontweight="bold", fontsize=11)
    ax.tick_params(axis="y", labelcolor=KLEUREN["hardlopen"])
    geldige_hr = hartslag_glad.dropna()
    if not geldige_hr.empty:
        ax.set_ylim(max(40, geldige_hr.min() - 15), geldige_hr.max() + 20)

    formatteer_tijdas(ax)
    grafiek_titel = titel if titel is not None else maak_titel("Herstelhartslag tijdens rustpauzes", etappe_nr)
    ax.set_title(grafiek_titel, fontsize=13, fontweight="bold", pad=15, color=KLEUREN["tekst"])
    ax.grid(True, axis="y", linestyle=":", alpha=0.15)
    ax.legend(loc="upper right", **_LEGENDA)
    fig.tight_layout()
    return fig

def teken_hoogtefactor(
    df: pd.DataFrame,
    etappe_nr: int | None = None,
    titel: str | None = None,
) -> plt.Figure:
    """Tekent het verschil tussen 2D-afstand (kaart) en 3D-afstand (terrein) over de etappe."""
    pas_stijl_toe()
    fig, ax = plt.subplots(figsize=(13.33, 7.5), dpi=300)

    x = df["afstand_2d_km"]
    hoogte_kolom = "hoogte_glad" if "hoogte_glad" in df.columns else "hoogte"
    if hoogte_kolom in df.columns and df[hoogte_kolom].notna().any():
        teken_hoogteprofiel(ax, x, df[hoogte_kolom], ruimte_boven=0.35)

    # Cumulatieve extra meters door stijgen en dalen
    ax.plot(
        x,
        df["cumulatief_extra_m"],
        color=KLEUREN["snelheid"],
        linewidth=2.4,
        label="Cumulatieve extra afstand (m)",
        zorder=3,
    )
    ax.fill_between(
        x,
        0,
        df["cumulatief_extra_m"],
        color=KLEUREN["snelheid"],
        alpha=0.12,
        zorder=2,
    )

    afstand_2d = float(df["afstand_2d_km"].iloc[-1])
    afstand_3d = float(df["afstand_3d_km"].iloc[-1])
    extra_totaal = float(df["cumulatief_extra_m"].iloc[-1])
    extra_pct = ((afstand_3d - afstand_2d) / afstand_2d * 100.0) if afstand_2d > 0 else 0.0

    voeg_statistiekenblok_toe(
        ax,
        [
            f"2D-afstand (kaart):  {afstand_2d:.2f} km",
            f"3D-afstand (echt):   {afstand_3d:.2f} km",
            f"Extra afstand:       +{extra_totaal:.0f} m",
            f"Hoogtefactor:        +{extra_pct:.2f}%",
        ],
        vaste_breedte=True,
    )

    ax.set_xlabel("2D-afstand op kaart (km)", fontweight="bold", fontsize=11, color=KLEUREN["tekst"], labelpad=8)
    ax.set_ylabel("Cumulatieve extra afstand (m)", color=KLEUREN["snelheid"], fontweight="bold", fontsize=11)
    ax.tick_params(axis="y", labelcolor=KLEUREN["snelheid"])
    ax.set_ylim(0, max(df["cumulatief_extra_m"].max() * 1.25, 10))

    grafiek_titel = titel if titel is not None else maak_titel("2D- versus 3D-afstand (hoogtefactor)", etappe_nr)
    ax.set_title(grafiek_titel, fontsize=13, fontweight="bold", pad=15, color=KLEUREN["tekst"])
    ax.grid(True, axis="y", linestyle=":", alpha=0.15)
    ax.legend(loc="upper right", **_LEGENDA)
    fig.tight_layout()
    return fig

def teken_hrv_readiness(
    herstel: pd.DataFrame,
    df: pd.DataFrame | None = None,
    etappe_nr: int | None = None,
    titel: str | None = None,
) -> plt.Figure:
    """Tekent het verloop van HRV (RMSSD) en Readiness-score over de etappedagen."""
    # Vang zowel (herstel, df) als (df, herstel) als volgorde van argumenten op
    if "hrv_rmssd" not in herstel.columns and df is not None and "hrv_rmssd" in df.columns:
        herstel, df = df, herstel

    pas_stijl_toe()
    fig, ax1 = plt.subplots(figsize=(13.33, 7.5), dpi=300)

    dagen = herstel["dag"].to_numpy()
    lijn1 = ax1.plot(
        dagen,
        herstel["hrv_rmssd"],
        color=KLEUREN["hardlopen"],
        marker="o",
        linewidth=2.8,
        markersize=8,
        label="HRV (RMSSD in ms)",
        zorder=4,
    )
    ax1.set_ylabel("HRV (RMSSD in ms)", color=KLEUREN["hardlopen"], fontweight="bold", fontsize=11)
    ax1.tick_params(axis="y", labelcolor=KLEUREN["hardlopen"])
    hrv_min, hrv_max = herstel["hrv_rmssd"].min(), herstel["hrv_rmssd"].max()
    ax1.set_ylim(max(0, hrv_min - 12), hrv_max + 15)

    ax2 = ax1.twinx()
    lijn2 = ax2.plot(
        dagen,
        herstel["readiness_score"],
        color=KLEUREN["snelheid"],
        marker="s",
        linestyle="--",
        linewidth=2.4,
        markersize=7,
        label="Readiness score (0-100)",
        zorder=3,
    )
    ax2.set_ylabel("Readiness score (0-100)", color=KLEUREN["snelheid"], fontweight="bold", fontsize=11)
    ax2.tick_params(axis="y", labelcolor=KLEUREN["snelheid"])
    ax2.set_ylim(0, 108)

    # Markeer de huidige etappedag als etappe_nr is meegegeven
    if etappe_nr is not None and etappe_nr in dagen:
        ax1.axvline(etappe_nr, color=KLEUREN["tekst"], linestyle=":", linewidth=1.3, alpha=0.5, zorder=2)

    regels = [
        f"Gem. HRV:        {herstel['hrv_rmssd'].mean():.0f} ms",
        f"HRV bereik:      {hrv_min:.0f} - {hrv_max:.0f} ms",
        f"Gem. Readiness:  {herstel['readiness_score'].mean():.0f} / 100",
    ]
    if df is not None and "hartslag" in df.columns and df["hartslag"].notna().any():
        regels.append(f"Gem. HR etappe:  {df['hartslag'].mean():.0f} bpm")

    voeg_statistiekenblok_toe(ax1, regels, vaste_breedte=True)

    ax1.set_xlabel("Etappedag", fontweight="bold", fontsize=11, color=KLEUREN["tekst"], labelpad=8)
    ax1.set_xticks(dagen)
    ax1.set_xticklabels([f"Dag {int(d)}" for d in dagen])
    ax1.grid(True, axis="y", linestyle=":", alpha=0.15)

    lijnen = lijn1 + lijn2
    labels = [l.get_label() for l in lijnen]
    ax1.legend(lijnen, labels, loc="upper right", **_LEGENDA)

    grafiek_titel = titel if titel is not None else maak_titel("HRV en Readiness-score per etappe", etappe_nr)
    ax1.set_title(grafiek_titel, fontsize=13, fontweight="bold", pad=15, color=KLEUREN["tekst"])
    fig.tight_layout()
    return fig

def teken_cadanstrend(
    gefilterd: pd.DataFrame,
    profiel: pd.DataFrame | None = None,
    baseline_spm: float | None = None,
    etappe_nr: int | None = None,
    terrein: str = "klim",
    titel: str | None = None,
) -> plt.Figure:
    """Tekent het verloop van de cadans over de afstand ten opzichte van de baseline."""
    pas_stijl_toe()
    fig, ax = plt.subplots(figsize=(13.33, 7.5), dpi=300)

    hoogte_bron = profiel if (profiel is not None and "hoogte" in profiel.columns) else gefilterd
    if "hoogte" in hoogte_bron.columns and hoogte_bron["hoogte"].notna().any():
        teken_hoogteprofiel(ax, hoogte_bron["afstand_km"], hoogte_bron["hoogte"], ruimte_boven=0.35)

    terrein_labels = {
        "klim": "Klimcadans",
        "afdaling": "Daalcadans",
        "vlak": "Cadans (vlak)",
    }
    label_basis = terrein_labels.get(terrein, f"Cadans ({terrein})")

    ax.scatter(
        gefilterd["afstand_km"],
        gefilterd["cadans"],
        color=KLEUREN["cadans"],
        alpha=0.25,
        s=18,
        label=f"{label_basis} (ruw)",
        zorder=2,
    )
    ax.plot(
        gefilterd["afstand_km"],
        gefilterd["cadans_glad"],
        color=KLEUREN["cadans"],
        linewidth=2.6,
        label=f"{label_basis} (trend)",
        zorder=4,
    )

    if baseline_spm is not None and not pd.isna(baseline_spm):
        ax.axhline(
            baseline_spm,
            color=KLEUREN["snelheid"],
            linestyle="--",
            linewidth=2.0,
            label=f"Baseline ({baseline_spm:.1f} spm)",
            zorder=3,
        )

    gem_cadans = float(gefilterd["cadans"].mean())
    start_cadans = float(gefilterd["cadans_glad"].iloc[0])
    eind_cadans = float(gefilterd["cadans_glad"].iloc[-1])
    regels = [
        f"Gem. cadans:    {gem_cadans:.1f} spm",
        f"Start -> eind:  {start_cadans:.1f} -> {eind_cadans:.1f} spm",
    ]
    if baseline_spm is not None and not pd.isna(baseline_spm):
        regels.append(f"Baseline:       {baseline_spm:.1f} spm")
        regels.append(f"Verschil:       {gem_cadans - baseline_spm:+.1f} spm")

    voeg_statistiekenblok_toe(ax, regels, vaste_breedte=True)

    ax.set_xlabel("Afstand (km)", fontweight="bold", fontsize=11, color=KLEUREN["tekst"], labelpad=8)
    ax.set_ylabel("Cadans (stappen/min)", color=KLEUREN["cadans"], fontweight="bold", fontsize=11)
    ax.tick_params(axis="y", labelcolor=KLEUREN["cadans"])

    alle_waarden = [gefilterd["cadans"].min(), gefilterd["cadans"].max()]
    if baseline_spm is not None and not pd.isna(baseline_spm):
        alle_waarden.append(baseline_spm)
    ax.set_ylim(max(0, min(alle_waarden) - 12), max(alle_waarden) + 15)

    onderwerp = f"Cadanstrend tijdens {terrein}" if terrein != "klim" else "Cadanstrend tijdens klimmen"
    grafiek_titel = titel if titel is not None else maak_titel(onderwerp, etappe_nr)
    ax.set_title(grafiek_titel, fontsize=13, fontweight="bold", pad=15, color=KLEUREN["tekst"])
    ax.grid(True, axis="y", linestyle=":", alpha=0.15)
    ax.legend(loc="upper right", **_LEGENDA)
    fig.tight_layout()
    return fig

def teken_helling_hartslag(
    df_helling: pd.DataFrame,
    statistiek: pd.DataFrame,
    gem_hartslag: float | None = None,
    stijging_m: float | None = None,
    daling_m: float | None = None,
    etappe_nr: int | None = None,
    titel: str | None = None,
) -> plt.Figure:
    """Tekent de gemiddelde hartslag (met standaarddeviatie) per hellingsklasse."""
    pas_stijl_toe()
    fig, ax = plt.subplots(figsize=(13.33, 7.5), dpi=300)

    statistiek = statistiek.copy()
    statistiek["midden"] = statistiek["midden"].astype(float)

    verschillen = np.diff(np.sort(statistiek["midden"].to_numpy()))
    breedte = float(verschillen.min()) * 0.78 if len(verschillen) > 0 else 3.8

    dalen = statistiek[statistiek["midden"] < 0]
    klim_vlak = statistiek[statistiek["midden"] >= 0]

    error_stijl = dict(ecolor=KLEUREN["tekst"], alpha=0.6, lw=1.1)
    if not dalen.empty:
        ax.bar(
            dalen["midden"],
            dalen["gemiddelde"],
            width=breedte,
            yerr=dalen["standaarddeviatie"].fillna(0),
            color=KLEUREN["snelheid"],
            alpha=0.88,
            capsize=3,
            error_kw=error_stijl,
            label="Dalen (< 0%)",
            zorder=3,
        )
    if not klim_vlak.empty:
        ax.bar(
            klim_vlak["midden"],
            klim_vlak["gemiddelde"],
            width=breedte,
            yerr=klim_vlak["standaarddeviatie"].fillna(0),
            color=KLEUREN["hardlopen"],
            alpha=0.88,
            capsize=3,
            error_kw=error_stijl,
            label="Vlak / klimmen (≥ 0%)",
            zorder=3,
        )

    if not dalen.empty and not klim_vlak.empty:
        ax.axvline(0, color=KLEUREN["tekst"], linestyle="--", linewidth=1.0, alpha=0.4, zorder=2)

    if gem_hartslag is not None and pd.notna(gem_hartslag):
        ax.axhline(
            gem_hartslag,
            color=KLEUREN["tekst"],
            linestyle=":",
            linewidth=1.5,
            alpha=0.75,
            label=f"Gem. hartslag ({gem_hartslag:.0f} bpm)",
            zorder=4,
        )

    for _, rij in statistiek.iterrows():
        std = 0.0 if pd.isna(rij["standaarddeviatie"]) else float(rij["standaarddeviatie"])
        ax.text(
            rij["midden"],
            rij["gemiddelde"] + std + 1.5,
            f"{rij['gemiddelde']:.0f}",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=KLEUREN["tekst"],
            zorder=5,
        )

    regels = []
    if gem_hartslag is not None and pd.notna(gem_hartslag):
        regels.append(f"Gem. hartslag:  {gem_hartslag:.0f} bpm")
    if stijging_m is not None and pd.notna(stijging_m):
        regels.append(f"Stijging:       +{int(round(stijging_m))} m")
    if daling_m is not None and pd.notna(daling_m):
        regels.append(f"Daling:         -{int(round(abs(daling_m)))} m")
    regels.append(f"Meetpunten:     {int(statistiek['aantal'].sum())}")

    voeg_statistiekenblok_toe(ax, regels, vaste_breedte=True)

    y_onder = (statistiek["gemiddelde"] - statistiek["standaarddeviatie"].fillna(0)).min()
    y_boven = (statistiek["gemiddelde"] + statistiek["standaarddeviatie"].fillna(0)).max()
    if gem_hartslag is not None and pd.notna(gem_hartslag):
        y_onder = min(y_onder, float(gem_hartslag))
        y_boven = max(y_boven, float(gem_hartslag))
    ax.set_ylim(max(40, y_onder - 15), y_boven + 20)

    ax.set_xlabel("Hellingsklasse (%)", fontweight="bold", fontsize=11, color=KLEUREN["tekst"], labelpad=8)
    ax.set_ylabel("Gemiddelde hartslag (bpm)", color=KLEUREN["hardlopen"], fontweight="bold", fontsize=11)
    ax.tick_params(axis="y", labelcolor=KLEUREN["hardlopen"])
    ax.set_xticks(statistiek["midden"])
    ax.set_xticklabels([f"{m:+.1f}%" for m in statistiek["midden"]], rotation=30, ha="right")

    grafiek_titel = titel if titel is not None else maak_titel("Hartslag per hellingsklasse", etappe_nr)
    ax.set_title(grafiek_titel, fontsize=13, fontweight="bold", pad=15, color=KLEUREN["tekst"])
    ax.grid(True, axis="y", linestyle=":", alpha=0.15)
    ax.legend(loc="upper right", **_LEGENDA)
    fig.tight_layout()
    return fig

def teken_daal_profiel(
    eerste: pd.DataFrame,
    tweede: pd.DataFrame | dict | None = None,
    derde: dict | None = None,
    etappe_nr: int | None = None,
    titel: str | None = None,
) -> plt.Figure:
    """Tekent het verloop van daalsnelheid (VDM), helling, hartslag en cadans tijdens de afdaling."""
    if isinstance(tweede, pd.DataFrame):
        df_dalen = tweede
        statistieken = derde if isinstance(derde, dict) else {}
    else:
        df_dalen = eerste
        statistieken = tweede if isinstance(tweede, dict) else {}

    pas_stijl_toe()
    x_kolom = "elapsed_min" if "elapsed_min" in df_dalen.columns else "verstreken_minuten"
    x = df_dalen[x_kolom]

    heeft_hr = "hartslag_glad" in df_dalen.columns and df_dalen["hartslag_glad"].notna().any()
    heeft_cadans = "cadans_glad" in df_dalen.columns and df_dalen["cadans_glad"].notna().any()
    heeft_onderpaneel = heeft_hr or heeft_cadans

    if heeft_onderpaneel:
        fig, (ax_vdm, ax_fysio) = plt.subplots(
            2, 1, figsize=(13.33, 8.5), dpi=300, sharex=True, gridspec_kw={"height_ratios": [1.4, 1]}
        )
    else:
        fig, ax_vdm = plt.subplots(figsize=(13.33, 7.5), dpi=300)
        ax_fysio = None

    # Hoogteprofiel op de achtergrond
    if "hoogte" in df_dalen.columns and df_dalen["hoogte"].notna().any():
        teken_hoogteprofiel(ax_vdm, x, df_dalen["hoogte"], ruimte_boven=0.35)

    # Daalsnelheid (VDM)
    lijnen_boven = ax_vdm.plot(
        x,
        df_dalen["vdm_rolling"],
        color=KLEUREN["snelheid"],
        linewidth=2.4,
        label="Daalsnelheid VDM (m/u)",
        zorder=4,
    )
    ax_vdm.set_ylabel("Daalsnelheid VDM (m/u)", color=KLEUREN["snelheid"], fontweight="bold", fontsize=11)
    ax_vdm.tick_params(axis="y", labelcolor=KLEUREN["snelheid"])
    max_vdm = df_dalen["vdm_rolling"].max()
    if pd.notna(max_vdm) and max_vdm > 0:
        ax_vdm.set_ylim(0, max_vdm * 1.28)

    # Dalingspercentage op tweede y-as
    if "helling_glad" in df_dalen.columns and df_dalen["helling_glad"].notna().any():
        ax_helling = ax_vdm.twinx()
        lijnen_helling = ax_helling.plot(
            x,
            df_dalen["helling_glad"],
            color=KLEUREN["zwemmen"],
            linestyle="--",
            linewidth=1.5,
            alpha=0.8,
            label="Dalingspercentage (%)",
            zorder=3,
        )
        ax_helling.set_ylabel("Dalingspercentage (%)", color=KLEUREN["zwemmen"], fontweight="bold", fontsize=10)
        ax_helling.tick_params(axis="y", labelcolor=KLEUREN["zwemmen"])
        max_helling = df_dalen["helling_glad"].max()
        if pd.notna(max_helling) and max_helling > 0:
            ax_helling.set_ylim(0, max_helling * 1.35)
        ax_helling.grid(False)
        lijnen_boven = lijnen_boven + lijnen_helling

    regels = [
        f"Gem. VDM:       {statistieken.get('gem_vdm', 0):.0f} m/u",
        f"Max. VDM:       {statistieken.get('max_vdm', 0):.0f} m/u",
        f"Start -> eind:  {statistieken.get('vdm_start', 0):.0f} -> {statistieken.get('vdm_einde', 0):.0f} m/u",
        f"VDM-verval:     {statistieken.get('decay_percentage', 0):+.1f}%",
    ]
    voeg_statistiekenblok_toe(ax_vdm, regels, vaste_breedte=True)

    ax_vdm.grid(True, axis="y", linestyle=":", alpha=0.15)
    ax_vdm.legend(lijnen_boven, [l.get_label() for l in lijnen_boven], loc="upper right", **_LEGENDA)

    grafiek_titel = titel if titel is not None else maak_titel("Daalprofiel en vermoeidheid (VDM)", etappe_nr)
    ax_vdm.set_title(grafiek_titel, fontsize=13, fontweight="bold", pad=15, color=KLEUREN["tekst"])

    # Onderste paneel: Hartslag en cadans tijdens de afdaling
    if ax_fysio is not None:
        lijnen_onder = []
        if heeft_hr:
            l_hr = ax_fysio.plot(
                x,
                df_dalen["hartslag_glad"],
                color=KLEUREN["hardlopen"],
                linewidth=2.0,
                label="Hartslag (bpm)",
                zorder=3,
            )
            ax_fysio.set_ylabel("Hartslag (bpm)", color=KLEUREN["hardlopen"], fontweight="bold", fontsize=11)
            ax_fysio.tick_params(axis="y", labelcolor=KLEUREN["hardlopen"])
            hr_geldig = df_dalen["hartslag_glad"].dropna()
            ax_fysio.set_ylim(max(40, hr_geldig.min() - 12), hr_geldig.max() + 15)
            lijnen_onder += l_hr

        if heeft_cadans:
            ax_cad = ax_fysio.twinx() if heeft_hr else ax_fysio
            l_cad = ax_cad.plot(
                x,
                df_dalen["cadans_glad"],
                color=KLEUREN["cadans"],
                linewidth=2.0,
                label="Cadans (spm)",
                zorder=4,
            )
            ax_cad.set_ylabel("Cadans (spm)", color=KLEUREN["cadans"], fontweight="bold", fontsize=11)
            ax_cad.tick_params(axis="y", labelcolor=KLEUREN["cadans"])
            cad_geldig = df_dalen["cadans_glad"].dropna()
            ax_cad.set_ylim(max(0, cad_geldig.min() - 15), cad_geldig.max() + 18)
            if heeft_hr:
                ax_cad.grid(False)
            lijnen_onder += l_cad

        ax_fysio.grid(True, axis="y", linestyle=":", alpha=0.15)
        ax_fysio.legend(lijnen_onder, [l.get_label() for l in lijnen_onder], loc="upper right", **_LEGENDA)
        formatteer_tijdas(ax_fysio)
    else:
        formatteer_tijdas(ax_vdm)

    fig.tight_layout()
    return fig

def teken_segment_profiel(
    df_klim: pd.DataFrame,
    df_rest: pd.DataFrame | None = None,
    beste_segment: pd.DataFrame | dict | None = None,
    statistieken: dict | None = None,
    etappe_nr: int | None = None,
    doel_afstand_m: float | None = None,
    titel: str | None = None,
) -> plt.Figure:
    """Tekent het hoogteprofiel van de klim en markeert het steilste segment met vergelijkende cijfers."""
    if isinstance(beste_segment, dict) and statistieken is None:
        statistieken = beste_segment
        beste_segment = df_rest
        df_rest = None

    pas_stijl_toe()
    fig, ax = plt.subplots(figsize=(13.33, 7.5), dpi=300)

    delen = [df_klim]
    if df_rest is not None and not df_rest.empty:
        delen.append(df_rest.iloc[1:] if len(df_rest) > 1 else df_rest)
    volledige_df = pd.concat(delen, ignore_index=True)

    laagste = float(volledige_df["hoogte"].min())
    hoogste = float(volledige_df["hoogte"].max())
    bereik = hoogste - laagste if hoogste > laagste else 10.0

    # 1. Hoogteprofiel van de hoofdklim en de rest van de etappe
    lijnen = ax.plot(
        df_klim["afstand_km"],
        df_klim["hoogte"],
        color=KLEUREN["cadans"],
        linewidth=2.2,
        label="Hoofdklim",
        zorder=3,
    )
    ax.fill_between(df_klim["afstand_km"], laagste, df_klim["hoogte"], color=KLEUREN["hoogte"], alpha=0.22, zorder=1)

    if df_rest is not None and not df_rest.empty:
        lijnen += ax.plot(
            df_rest["afstand_km"],
            df_rest["hoogte"],
            color=KLEUREN["tekst"],
            linestyle="--",
            linewidth=1.4,
            alpha=0.55,
            label="Rest van etappe",
            zorder=2,
        )
        ax.fill_between(df_rest["afstand_km"], laagste, df_rest["hoogte"], color=KLEUREN["blok"], alpha=0.20, zorder=1)

    # 2. Steilste segment uitlichten
    seg_m = int(round(doel_afstand_m)) if doel_afstand_m is not None else 0
    seg_bereik_tekst = ""
    if isinstance(beste_segment, pd.DataFrame) and len(beste_segment) >= 2:
        if seg_m == 0 and "afstand_m" in beste_segment.columns:
            seg_m = int(round(float(beste_segment["afstand_m"].iloc[-1] - beste_segment["afstand_m"].iloc[0])))
        seg_start_km = float(beste_segment["afstand_km"].iloc[0])
        seg_eind_km = float(beste_segment["afstand_km"].iloc[-1])
        seg_bereik_tekst = f" (km {seg_start_km:.1f}-{seg_eind_km:.1f})"

        segment_label = f"Steilste segment ({seg_m} m)" if seg_m > 0 else "Steilste segment"
        lijnen += ax.plot(
            beste_segment["afstand_km"],
            beste_segment["hoogte"],
            color=KLEUREN["hardlopen"],
            linewidth=3.8,
            label=segment_label,
            zorder=5,
        )
        ax.fill_between(
            beste_segment["afstand_km"],
            laagste,
            beste_segment["hoogte"],
            color=KLEUREN["hardlopen"],
            alpha=0.35,
            zorder=4,
        )
        ax.scatter(
            [seg_start_km, seg_eind_km],
            [float(beste_segment["hoogte"].iloc[0]), float(beste_segment["hoogte"].iloc[-1])],
            color=KLEUREN["snelheid"],
            edgecolor="white",
            s=45,
            zorder=6,
        )

    # Top van de klim markeren
    if not df_klim.empty:
        top_km = float(df_klim["afstand_km"].iloc[-1])
        top_h = float(df_klim["hoogte"].iloc[-1])
        ax.scatter([top_km], [top_h], color=KLEUREN["tekst"], s=40, zorder=6)
        ax.annotate(
            f"Top: {int(round(top_h))} m",
            xy=(top_km, top_h),
            xytext=(0, 8),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=KLEUREN["tekst"],
            zorder=7,
        )

    # 3. Optionele hartslaglijn op tweede y-as
    if "hartslag" in volledige_df.columns and volledige_df["hartslag"].notna().any():
        ax_hr = ax.twinx()
        hr_glad = volledige_df["hartslag"].rolling(window=30, min_periods=1).mean()
        lijnen += ax_hr.plot(
            volledige_df["afstand_km"],
            hr_glad,
            color=KLEUREN["snelheid"],
            linewidth=1.4,
            alpha=0.75,
            label="Hartslag (bpm)",
            zorder=4,
        )
        ax_hr.set_ylabel("Hartslag (bpm)", color=KLEUREN["snelheid"], fontweight="bold", fontsize=11)
        ax_hr.tick_params(axis="y", labelcolor=KLEUREN["snelheid"])
        ax_hr.set_ylim(max(40, hr_glad.min() - 15), hr_glad.max() + 20)
        ax_hr.grid(False)

    # 4. Statistiekenblok (segment vs. volledige klim)
    if isinstance(statistieken, dict):
        klim_stats = statistieken.get("klim", {})
        seg_stats = statistieken.get("segment", {})
        regels = [
            f"Steilste segment:  {seg_m} m{seg_bereik_tekst}" if seg_m > 0 else f"Steilste segment{seg_bereik_tekst}",
            f"Helling segment:   {seg_stats.get('gem_helling_pct', 0):.1f}% (klim: {klim_stats.get('gem_helling_pct', 0):.1f}%)",
            f"VAM segment:       {seg_stats.get('vam', 0)} m/u (klim: {klim_stats.get('vam', 0)} m/u)",
            f"Gem. HR segment:   {seg_stats.get('hartslag', 0)} bpm (klim: {klim_stats.get('hartslag', 0)} bpm)",
        ]
        voeg_statistiekenblok_toe(ax, regels, vaste_breedte=True)

    ax.set_xlabel("Afstand (km)", fontweight="bold", fontsize=11, color=KLEUREN["tekst"], labelpad=8)
    ax.set_ylabel("Hoogte (m)", color=KLEUREN["cadans"], fontweight="bold", fontsize=11)
    ax.tick_params(axis="y", labelcolor=KLEUREN["cadans"])
    ax.set_ylim(laagste - bereik * 0.05, hoogste + bereik * 0.35)

    grafiek_titel = titel if titel is not None else maak_titel("Hoogteprofiel en steilste klimsegment", etappe_nr)
    ax.set_title(grafiek_titel, fontsize=13, fontweight="bold", pad=15, color=KLEUREN["tekst"])
    ax.grid(True, axis="y", linestyle=":", alpha=0.15)
    ax.legend(lijnen, [l.get_label() for l in lijnen], loc="upper right", **_LEGENDA)
    fig.tight_layout()
    return fig