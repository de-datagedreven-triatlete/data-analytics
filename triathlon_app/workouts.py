def sec_naar_minsec(seconden: float) -> str:
    m = int(seconden // 60)
    s = int(round(seconden % 60))
    if s == 60:
        m += 1
        s = 0
    return f"{m}:{s:02d}"

def parse_tempo(tempo_str: str) -> int:
    if not isinstance(tempo_str, str) or ":" not in tempo_str:
        return 346
    m, s = map(int, tempo_str.split(":"))
    return m * 60 + s

def get_workout_templates() -> dict:
    """
    Complete wetenschappelijk onderbouwde triatlon workout-bibliotheek.
    Gebaseerd op principes van Coggan (fietsen), Jack Daniels (lopen) en CSS (zwemmen).
    """
    return {
        "Fietsen": {
            "Uithoudingsvermogen": [
                {
                    "naam": "Aerobe Basisduur (Z2)",
                    "beschrijving": "Rustige, gelijkmatige duurrit op praattempo. Houd een soepele cadans (85–95 rpm) en vermijd pieken bij heuvels of tegenwind.",
                    "doel_uitleg": "Vergroot de mitochondriale dichtheid, haarvatvorming en vetverbranding zonder noemenswaardige spierschade.",
                    "kleur": "#38BDF8",
                    "if_waarde": 0.68,
                    "rpe": "4-5",
                    "hr_zone": "Z2",
                    "ftp_range": (0.60, 0.72),
                    "blok_duur": 0,
                    "rust_duur": 0,
                    "max_blokken": 1,
                },
                {
                    "naam": "Duur met Cadans-drills",
                    "beschrijving": "Aerobe duurrit waarbij je in elk blok 1 minuut op hoge cadans (100–110 rpm) rijdt zonder te stuiteren in het zadel.",
                    "doel_uitleg": "Verbetert de neuromusculaire aansturing en trapefficiëntie terwijl de metabole belasting laag blijft.",
                    "kleur": "#38BDF8",
                    "if_waarde": 0.70,
                    "rpe": "4-5",
                    "hr_zone": "Z2",
                    "ftp_range": (0.62, 0.72),
                    "blok_duur": 10,
                    "rust_duur": 2,
                    "max_blokken": 6,
                },
                {
                    "naam": "Triatlon Aero-houding Duur",
                    "beschrijving": "Blokken in je ligstuur/aerohouding op stevig duurtempo. Focus op ontspannen schouders, stabiele romp en rustige buikademhaling.",
                    "doel_uitleg": "Gewenning van nek, onderrug en heuphoek aan de tijdritpositie zodat je efficiënt blijft voor het afsluitende hardlopen.",
                    "kleur": "#38BDF8",
                    "if_waarde": 0.73,
                    "rpe": "5",
                    "hr_zone": "Z2",
                    "ftp_range": (0.65, 0.75),
                    "blok_duur": 15,
                    "rust_duur": 3,
                    "max_blokken": 5,
                },
                {
                    "naam": "Actief Herstel (Losrijden Z1)",
                    "beschrijving": "Extreem lichte rit met licht verzet en hoge cadans (90–100 rpm). Absoluut niet aanzetten bij stoplichten of bruggen.",
                    "doel_uitleg": "Stimuleert de doorbloeding en afvoer van afvalstoffen zonder nieuwe vermoeidheid toe te voegen.",
                    "kleur": "#9CA3AF",
                    "if_waarde": 0.52,
                    "rpe": "2-3",
                    "hr_zone": "Z1",
                    "ftp_range": (0.45, 0.55),
                    "blok_duur": 0,
                    "rust_duur": 0,
                    "max_blokken": 1,
                },
            ],
            "Kracht": [
                {
                    "naam": "5x 5 min Kracht (Lage Cadans)",
                    "beschrijving": "Blokken hoog in de tempozone / laag in de omslagzone met lage cadans (60–70 rpm). In de rustblokken soepel draaien (90+ rpm).",
                    "doel_uitleg": "Versterkt specifieke fietskracht, core-stabiliteit en spieruithoudingsvermogen voor steile hellingen en tegenwind.",
                    "kleur": "#10B981",
                    "if_waarde": 0.87,
                    "rpe": "7-8",
                    "hr_zone": "Z3",
                    "ftp_range": (0.82, 0.92),
                    "blok_duur": 5,
                    "rust_duur": 5,
                    "max_blokken": 6,
                },
                {
                    "naam": "Big Gear Klimblokken",
                    "beschrijving": "Langere krachtblokken op zwaar verzet (55–65 rpm) terwijl je stevig in het zadel blijft zitten. Trek niet aan je stuur, maar druk vanuit je core.",
                    "doel_uitleg": "Rekruteert type IIa-spiervezels op lagere hartslag en verbetert je vermogen om langdurig kracht te leveren.",
                    "kleur": "#10B981",
                    "if_waarde": 0.84,
                    "rpe": "7",
                    "hr_zone": "Z3",
                    "ftp_range": (0.80, 0.88),
                    "blok_duur": 8,
                    "rust_duur": 4,
                    "max_blokken": 4,
                },
                {
                    "naam": "Kracht-Acceleraties",
                    "beschrijving": "Start elk blok vanuit lage snelheid op een zwaar verzet (15 sec krachtig aanzetten), en rijd de rest van het blok door op stevig tempovermogen.",
                    "doel_uitleg": "Traint explosieve spierkracht en schakelen tussen piekbelasting en constant vermogen.",
                    "kleur": "#10B981",
                    "if_waarde": 0.89,
                    "rpe": "7-8",
                    "hr_zone": "Z3",
                    "ftp_range": (0.85, 0.95),
                    "blok_duur": 6,
                    "rust_duur": 4,
                    "max_blokken": 5,
                },
            ],
            "Omslagpunt": [
                {
                    "naam": "Sweet Spot Blokken",
                    "beschrijving": "Gecontroleerde blokken net onder je omslagpunt (88–94% FTP). Stevig, maar goed vol te houden met constante druk op de pedalen.",
                    "doel_uitleg": "Hoogste fysiologische rendement voor het verhogen van je FTP met relatief korte hersteltijd.",
                    "kleur": "#10B981",
                    "if_waarde": 0.91,
                    "rpe": "7",
                    "hr_zone": "Z3",
                    "ftp_range": (0.88, 0.94),
                    "blok_duur": 12,
                    "rust_duur": 4,
                    "max_blokken": 4,
                },
                {
                    "naam": "Over-Unders (Lactaat-klaring)",
                    "beschrijving": "Wissel binnen elk blok elke 2 min op 92% FTP af met 1 min op 105% FTP. Leer verzuring verwerken terwijl je tempo blijft rijden.",
                    "doel_uitleg": "Verbetert het vermogen van je spieren om lactaat als brandstof te hergebruiken op hoge snelheid.",
                    "kleur": "#F97316",
                    "if_waarde": 0.96,
                    "rpe": "8",
                    "hr_zone": "Z4",
                    "ftp_range": (0.92, 1.05),
                    "blok_duur": 9,
                    "rust_duur": 4,
                    "max_blokken": 4,
                },
                {
                    "naam": "FTP Cruise Intervals",
                    "beschrijving": "Strakke blokken exact op je omslagpunt (95–100% FTP) met cadans 85–95 rpm. Begin beheerst zodat je het laatste blok net zo sterk rijdt.",
                    "doel_uitleg": "Directe prikkel op je functionele drempelvermogen (FTP) en mentale weerbaarheid op wedstrijdtempo.",
                    "kleur": "#F97316",
                    "if_waarde": 0.98,
                    "rpe": "8",
                    "hr_zone": "Z4",
                    "ftp_range": (0.95, 1.00),
                    "blok_duur": 10,
                    "rust_duur": 5,
                    "max_blokken": 4,
                },
                {
                    "naam": "Triatlon Brick (Race-Pace + 15 min Loopwissel)",
                    "beschrijving": "Rijd gecontroleerde blokken op triatlon-wedstrijdvermogen, wissel direct (T2) en loop 15 minuten ontspannen los met hoge pasfrequentie.",
                    "doel_uitleg": "Traint het lopen met vermoeide fietsbenen en versnelt de neuromusculaire aanpassing na T2.",
                    "kleur": "#F97316",
                    "if_waarde": 0.85,
                    "rpe": "7-8",
                    "hr_zone": "Z3",
                    "ftp_range": (0.80, 0.88),
                    "blok_duur": 15,
                    "rust_duur": 4,
                    "max_blokken": 3,
                    "is_brick": True,
                },
            ],
            "VO2max": [
                {
                    "naam": "Klassieke VO2max (3 min)",
                    "beschrijving": "Harde blokken van 3 minuten ruim boven je omslagpunt. Focus op een diepe, ritmische ademhaling en maximale zuurstofopname.",
                    "doel_uitleg": "Verhoogt je maximale zuurstofopname (VO2max) en trekt het plafond van je aerobe vermogen omhoog.",
                    "kleur": "#EF4444",
                    "if_waarde": 1.12,
                    "rpe": "9",
                    "hr_zone": "Z5",
                    "ftp_range": (1.06, 1.18),
                    "blok_duur": 3,
                    "rust_duur": 3,
                    "max_blokken": 6,
                },
                {
                    "naam": "40/20s Micro-intervallen",
                    "beschrijving": "Blokken waarin je 40 seconden hard aanzet en 20 seconden rustig uitbolt. Houd het vermogen tot de allerlaatste herhaling constant.",
                    "doel_uitleg": "Houdt je hartslag en zuurstofopname lang in de VO2max-zone zonder dat je benen direct vollopen met lactaat.",
                    "kleur": "#EF4444",
                    "if_waarde": 1.04,
                    "rpe": "8-9",
                    "hr_zone": "Z5",
                    "ftp_range": (1.12, 1.25),
                    "blok_duur": 8,
                    "rust_duur": 5,
                    "max_blokken": 3,
                    "sub_interval": (40, 20),
                },
                {
                    "naam": "30/30s Billat-intervallen",
                    "beschrijving": "Wissel 30 seconden zeer intensief af met 30 seconden rustig doortrappen (50% FTP). Ideaal om hoog volume in Zone 5 te verzamelen.",
                    "doel_uitleg": "Wetenschappelijk bewezen methode (Veronique Billat) om de tijd op >90% VO2max te maximaliseren.",
                    "kleur": "#EF4444",
                    "if_waarde": 1.00,
                    "rpe": "8-9",
                    "hr_zone": "Z5",
                    "ftp_range": (1.15, 1.25),
                    "blok_duur": 10,
                    "rust_duur": 5,
                    "max_blokken": 3,
                    "sub_interval": (30, 30),
                },
            ],
            "Conditietest": [
                {
                    "naam": "20-minuten FTP Test (Allen & Coggan)",
                    "beschrijving": "Rijd 20 minuten zo constant en hard mogelijk (geen eindsprint, verdeel je energie). Je nieuwe FTP is 95% van het gemiddelde vermogen.",
                    "doel_uitleg": "Nauwkeurige nulmeting van je actuele omslagpunt om je trainingszones scherp te houden.",
                    "kleur": "#F97316",
                    "if_waarde": 1.05,
                    "rpe": "9-10",
                    "hr_zone": "Z4",
                    "ftp_range": (1.00, 1.08),
                    "blok_duur": 20,
                    "rust_duur": 0,
                    "max_blokken": 1,
                },
            ],
        },
        "Hardlopen": {
            "Uithoudingsvermogen": [
                {
                    "naam": "Aerobe Duurloop (Z2)",
                    "beschrijving": "Ontspannen duurloop op praattempo. Houd je pas licht en kort met een pasfrequentie rond 170–180 stappen/min.",
                    "doel_uitleg": "Bouwt pees- en spierbelastbaarheid op en versterkt je aerobe basis zonder overbelasting.",
                    "kleur": "#38BDF8",
                    "if_waarde": 0.72,
                    "rpe": "4",
                    "hr_zone": "Z2",
                    "pace_factor": (1.25, 1.15),
                    "blok_duur": 0,
                    "rust_duur": 0,
                    "max_blokken": 1,
                },
                {
                    "naam": "Duurloop met Steigerungen",
                    "beschrijving": "Rustige duurloop met in de laatste 10 minuten 4x 20 seconden vlotte versnellingen op techniek (geen maximale sprint, 40s rustig dribbelen).",
                    "doel_uitleg": "Combineert aerobe opbouw met loopefficiëntie, reactiviteit en souplesse.",
                    "kleur": "#38BDF8",
                    "if_waarde": 0.74,
                    "rpe": "4-5",
                    "hr_zone": "Z2",
                    "pace_factor": (1.22, 1.14),
                    "blok_duur": 0,
                    "rust_duur": 0,
                    "max_blokken": 1,
                },
                {
                    "naam": "Progressieve Duurloop",
                    "beschrijving": "Start rustig in Zone 2 en bouw het tempo in het laatste derde deel gecontroleerd op naar een vlot, ontspannen wedstrijdgevoel.",
                    "doel_uitleg": "Leert je lichaam om met vermoeide benen efficiënt te blijven lopen — essentieel voor triatlon.",
                    "kleur": "#38BDF8",
                    "if_waarde": 0.78,
                    "rpe": "5-6",
                    "hr_zone": "Z2",
                    "pace_factor": (1.20, 1.10),
                    "blok_duur": 0,
                    "rust_duur": 0,
                    "max_blokken": 1,
                },
                {
                    "naam": "Herstelloop (Z1)",
                    "beschrijving": "Zeer rustig dribbelen op zachte ondergrond indien mogelijk. Blijf strikt onder je Zone 2-grens.",
                    "doel_uitleg": "Bevordert herstel met minimale orthopedische schokbelasting.",
                    "kleur": "#9CA3AF",
                    "if_waarde": 0.60,
                    "rpe": "2-3",
                    "hr_zone": "Z1",
                    "pace_factor": (1.35, 1.26),
                    "blok_duur": 0,
                    "rust_duur": 0,
                    "max_blokken": 1,
                },
            ],
            "Omslagpunt": [
                {
                    "naam": "Cruise Intervals (Jack Daniels)",
                    "beschrijving": "Lange blokken op je drempeltempo (T-pace) met korte actieve jogpauzes. Comfortabel hard, zonder te forceren.",
                    "doel_uitleg": "Verschuift je lactaatdrempel zodat je een hoger tempo langer kunt volhouden met gecontroleerde verzuring.",
                    "kleur": "#F97316",
                    "if_waarde": 0.98,
                    "rpe": "7-8",
                    "hr_zone": "Z4",
                    "pace_factor": (1.03, 0.98),
                    "blok_duur": 8,
                    "rust_duur": 2,
                    "max_blokken": 4,
                },
                {
                    "naam": "Halve Marathon Tempoblokken",
                    "beschrijving": "Langere blokken net onder je omslagpunt. Focus op ontspannen armzwaai en een constant ritme.",
                    "doel_uitleg": "Verbetert je loopeconomie en uithoudingsvermogen op halve-triatlon / halve-marathontempo.",
                    "kleur": "#10B981",
                    "if_waarde": 0.92,
                    "rpe": "7",
                    "hr_zone": "Z3",
                    "pace_factor": (1.08, 1.03),
                    "blok_duur": 15,
                    "rust_duur": 3,
                    "max_blokken": 3,
                },
                {
                    "naam": "Wisselduurloop (Fartlek Drempel)",
                    "beschrijving": "Wissel 5 minuten op drempeltempo af met 3 minuten vlot duurtempo (niet wandelen). Leer herstellen terwijl je doorloopt.",
                    "doel_uitleg": "Traint lactaatklaring in beweging en versterkt het aerobe uithoudingsvermogen rond het omslagpunt.",
                    "kleur": "#F97316",
                    "if_waarde": 0.96,
                    "rpe": "7-8",
                    "hr_zone": "Z4",
                    "pace_factor": (1.04, 0.99),
                    "blok_duur": 5,
                    "rust_duur": 3,
                    "max_blokken": 5,
                },
            ],
            "VO2max": [
                {
                    "naam": "VO2max Intervallen (3 min)",
                    "beschrijving": "Stevige intervallen op 5km-wedstrijdtempo met ruime rust ertussen om volledig op adem te komen.",
                    "doel_uitleg": "Prikkelt maximale zuurstofopname en verbetert je loopsnelheid op hoge intensiteit.",
                    "kleur": "#EF4444",
                    "if_waarde": 1.08,
                    "rpe": "9",
                    "hr_zone": "Z5",
                    "pace_factor": (0.94, 0.89),
                    "blok_duur": 3,
                    "rust_duur": 3,
                    "max_blokken": 5,
                },
                {
                    "naam": "Korte VO2max (90 sec)",
                    "beschrijving": "Snelle, krachtige blokken van 90 seconden met focus op kniehef en reactieve afzet. Herstel rustig wandelend of joggend.",
                    "doel_uitleg": "Verhoogt je topsnelheid en neuromusculaire efficiëntie zonder te veel spierschade per blok.",
                    "kleur": "#EF4444",
                    "if_waarde": 1.06,
                    "rpe": "9",
                    "hr_zone": "Z5",
                    "pace_factor": (0.92, 0.86),
                    "blok_duur": 2,
                    "rust_duur": 2,
                    "max_blokken": 7,
                },
                {
                    "naam": "Heuvelintervallen (Kracht + VO2max)",
                    "beschrijving": "Zoek een helling (4–6%) of stel de loopband in. Loop 1 minuut krachtig omhoog en dribbel 2 minuten rustig terug.",
                    "doel_uitleg": "Hoge cardiovasculaire prikkel en specifieke loopkracht met aanzienlijk minder impact op je gewrichten.",
                    "kleur": "#EF4444",
                    "if_waarde": 1.04,
                    "rpe": "8-9",
                    "hr_zone": "Z5",
                    "pace_factor": (1.00, 0.92),
                    "blok_duur": 1,
                    "rust_duur": 2,
                    "max_blokken": 8,
                },
            ],
        },
        "Zwemmen": {
            "Uithoudingsvermogen": [
                {
                    "naam": "Aerobe Basis & Techniek",
                    "beschrijving": "Lange, ontspannen slagen. Focus op hoge elleboog, volledig uitademen onder water en een gestroomlijnde waterligging.",
                    "doel_uitleg": "Verlaagt je weerstand in het water (SWOLF) en bouwt aerobe zwemconditie op zonder schokbelasting.",
                    "kleur": "#38BDF8",
                    "if_waarde": 0.72,
                    "rpe": "4-5",
                    "hr_zone": "Z2",
                    "css_offset": (16, 10),
                    "blok_duur": 0,
                    "rust_duur": 0,
                    "max_blokken": 1,
                },
                {
                    "naam": "Pullbuoy & Paddles Duurset",
                    "beschrijving": "Zwem blokken met pullbuoy (en optioneel kleine paddles) om je benen rust te geven en je doorhaal en core te versterken.",
                    "doel_uitleg": "Ideaal voor triatleten: spaart vermoeide fiets-/loopbenen terwijl je zwemspecifieke kracht opbouwt.",
                    "kleur": "#38BDF8",
                    "if_waarde": 0.76,
                    "rpe": "5",
                    "hr_zone": "Z2",
                    "css_offset": (12, 6),
                    "blok_duur": 6,
                    "rust_duur": 1,
                    "max_blokken": 6,
                },
                {
                    "naam": "Open-Water Sighting Duur",
                    "beschrijving": "Rustige duurset waarbij je elke 6 tot 8 slagen kort vooruit kijkt (krokodillenogen) zonder je heupen te laten zakken.",
                    "doel_uitleg": "Traint efficiënte navigatie voor triatlon-wedstrijden in open water.",
                    "kleur": "#38BDF8",
                    "if_waarde": 0.74,
                    "rpe": "4-5",
                    "hr_zone": "Z2",
                    "css_offset": (15, 9),
                    "blok_duur": 8,
                    "rust_duur": 1,
                    "max_blokken": 5,
                },
            ],
            "Omslagpunt": [
                {
                    "naam": "CSS Drempelblokken",
                    "beschrijving": "Zwem strakke blokken op je Critical Swim Speed (CSS) met korte wandrust. Houd het tempo per 100m exact gelijk.",
                    "doel_uitleg": "Verhoogt je duurzame kruissnelheid in het water voor Olympische en halve triatlons.",
                    "kleur": "#F97316",
                    "if_waarde": 0.98,
                    "rpe": "7",
                    "hr_zone": "Z4",
                    "css_offset": (2, -2),
                    "blok_duur": 4,
                    "rust_duur": 1,
                    "max_blokken": 6,
                },
                {
                    "naam": "Triatlon Race-Pace Set",
                    "beschrijving": "Langere blokken net boven je CSS-tempo (wedstrijdritme). Focus op constant ademhalingsritme (om de 2 of 3 slagen).",
                    "doel_uitleg": "Traint pacing-gevoel en efficiëntie zodat je fris uit het water richting T1 komt.",
                    "kleur": "#10B981",
                    "if_waarde": 0.92,
                    "rpe": "6-7",
                    "hr_zone": "Z3",
                    "css_offset": (6, 2),
                    "blok_duur": 6,
                    "rust_duur": 1,
                    "max_blokken": 5,
                },
                {
                    "naam": "Negatieve Split Blokken",
                    "beschrijving": "Zwem de eerste helft van elk blok beheerst (CSS + 4s) en versnel in de tweede helft naar CSS - 2s.",
                    "doel_uitleg": "Voorkomt te hard starten en leert je versnellen met opbouwende vermoeidheid.",
                    "kleur": "#F97316",
                    "if_waarde": 0.96,
                    "rpe": "7",
                    "hr_zone": "Z4",
                    "css_offset": (4, -2),
                    "blok_duur": 5,
                    "rust_duur": 1,
                    "max_blokken": 5,
                },
            ],
            "VO2max": [
                {
                    "naam": "Anaërobe Snelheidsblokken",
                    "beschrijving": "Korte, krachtige zwemblokken sneller dan je CSS met ruime rust. Houd je slaglengte groot, ga niet 'maaien'.",
                    "doel_uitleg": "Verhoogt je topsnelheid, slagkracht en maximale zuurstofopname in het water.",
                    "kleur": "#EF4444",
                    "if_waarde": 1.06,
                    "rpe": "9",
                    "hr_zone": "Z5",
                    "css_offset": (-4, -8),
                    "blok_duur": 2,
                    "rust_duur": 2,
                    "max_blokken": 6,
                },
                {
                    "naam": "Race-Start Simulatie",
                    "beschrijving": "Start elk blok met 30 seconden hoog tempo (uit het gedrang zwemmen) en zak daarna direct terug in strak CSS-wedstrijdtempo.",
                    "doel_uitleg": "Bereidt je lichaam voor op de hoge hartslagpiek bij een massastart en snel herstel in zwemritme.",
                    "kleur": "#EF4444",
                    "if_waarde": 1.03,
                    "rpe": "8-9",
                    "hr_zone": "Z5",
                    "css_offset": (-2, -6),
                    "blok_duur": 3,
                    "rust_duur": 2,
                    "max_blokken": 5,
                },
            ],
        },
    }

def genereer_workout(sport: str, categorie: str, beschikbare_tijd: int, atleet, variant_index: int = 0) -> dict:
    """
    Selecteert een workout op basis van sport en categorie, begrenst het aantal intervallen
    fysiologisch via max_blokken, vult eventuele extra tijd aan met Z2-duur en berekent gewogen TSS.
    """
    templates = get_workout_templates()
    if sport == "Fietsen" and categorie == "Omslagpunt / Kracht":
        kandidaten = templates["Fietsen"]["Omslagpunt"] + templates["Fietsen"]["Kracht"]
    else:
        sport_dict = templates.get(sport, templates["Fietsen"])
        kandidaten = sport_dict.get(categorie, sport_dict["Uithoudingsvermogen"])

    workout = kandidaten[variant_index % len(kandidaten)]

    ftp = atleet.ftp
    drempel_sec_km = parse_tempo(getattr(atleet, "drempeltempo", "5:46"))
    css_sec_100m = 100 / atleet.CSS_ZWEMMEN if hasattr(atleet, "CSS_ZWEMMEN") else 130

    z1_max = round(atleet.hr_zones["Z1 Herstel"][1])
    z2_max = round(atleet.hr_zones["Z2 Duur"][1])
    z3_max = round(atleet.hr_zones["Z3 Tempo"][1])
    z4_max = (
        round(atleet.hr_zones["Z4 Drempel"][1])
        if "Z4 Drempel" in atleet.hr_zones
        else round(atleet.max_hartslag * 0.92)
    )
    hr_max = atleet.max_hartslag

    # Corrigeer hartslagdoelen bij fietsen (-5 bpm t.o.v. loopzones) voor realistische interne sturing
    offset = -5 if sport == "Fietsen" else 0
    hr_map = {
        "Z1": f"{90 + offset} - {z1_max + offset} bpm",
        "Z2": f"{z1_max + 1 + offset} - {z2_max + offset} bpm",
        "Z3": f"{z2_max + 1 + offset} - {z3_max + offset} bpm",
        "Z4": f"{z3_max + 1 + offset} - {z4_max + offset} bpm",
        "Z5": f"{z4_max + 1 + offset} - {hr_max + offset} bpm",
    }

    if sport == "Fietsen":
        header_metric = "Vermogen"
        wu_doel = f"{int(ftp * 0.40)} - {int(ftp * 0.55)} W"
        z2_doel = f"{int(ftp * 0.60)} - {int(ftp * 0.72)} W"
        rust_doel = f"{int(ftp * 0.45)} - {int(ftp * 0.58)} W"
        cd_doel = f"{int(ftp * 0.35)} - {int(ftp * 0.50)} W"
        f_min, f_max = workout["ftp_range"]
        kern_doel = f"{int(ftp * f_min)} - {int(ftp * f_max)} W"
        hr_wu, hr_z2, hr_kern = hr_map["Z1"], hr_map["Z2"], hr_map[workout["hr_zone"]]
    elif sport == "Hardlopen":
        header_metric = "Tempo (/km)"
        wu_doel = f"{sec_naar_minsec(drempel_sec_km * 1.38)} - {sec_naar_minsec(drempel_sec_km * 1.28)}/km"
        z2_doel = f"{sec_naar_minsec(drempel_sec_km * 1.25)} - {sec_naar_minsec(drempel_sec_km * 1.15)}/km"
        rust_doel = f"{sec_naar_minsec(drempel_sec_km * 1.45)} - {sec_naar_minsec(drempel_sec_km * 1.35)}/km"
        cd_doel = f"{sec_naar_minsec(drempel_sec_km * 1.42)} - {sec_naar_minsec(drempel_sec_km * 1.32)}/km"
        p_slow, p_fast = workout["pace_factor"]
        kern_doel = f"{sec_naar_minsec(drempel_sec_km * p_slow)} - {sec_naar_minsec(drempel_sec_km * p_fast)}/km"
        hr_wu, hr_z2, hr_kern = hr_map["Z1"], hr_map["Z2"], hr_map[workout["hr_zone"]]
    else:  # Zwemmen
        header_metric = "Tempo (/100m)"
        wu_doel = f"{sec_naar_minsec(css_sec_100m + 24)} - {sec_naar_minsec(css_sec_100m + 18)}/100m"
        z2_doel = f"{sec_naar_minsec(css_sec_100m + 16)} - {sec_naar_minsec(css_sec_100m + 10)}/100m"
        rust_doel = f"{sec_naar_minsec(css_sec_100m + 28)} - {sec_naar_minsec(css_sec_100m + 22)}/100m"
        cd_doel = f"{sec_naar_minsec(css_sec_100m + 28)} - {sec_naar_minsec(css_sec_100m + 22)}/100m"
        o_slow, o_fast = workout["css_offset"]
        kern_doel = f"{sec_naar_minsec(css_sec_100m + o_slow)} - {sec_naar_minsec(css_sec_100m + o_fast)}/100m"
        hr_wu, hr_z2, hr_kern = "N.v.t.", "N.v.t.", "N.v.t."

    wu_tijd = min(15, max(5, int(beschikbare_tijd * 0.15))) if beschikbare_tijd >= 30 else 5
    cd_tijd = min(10, max(5, int(beschikbare_tijd * 0.10))) if beschikbare_tijd >= 30 else 5
    brick_tijd = 15 if (workout.get("is_brick") and beschikbare_tijd >= 60) else 0
    kern_tijd = max(5, beschikbare_tijd - wu_tijd - cd_tijd - brick_tijd)

    blokken = [
        {
            "fase": "Warming-up",
            "tijd_min": wu_tijd,
            "rpe": "2-3",
            "hr": hr_wu,
            "doel": wu_doel,
            "is_rust": False,
            "is_kern": False,
            "sub_interval": None,
            "blok_if": 0.52,
        }
    ]

    blok_duur = workout["blok_duur"]
    rust_duur = workout["rust_duur"]
    max_blokken = workout.get("max_blokken", 99)
    sub_int = workout.get("sub_interval")

    if blok_duur > 0 and rust_duur == 0 and kern_tijd >= blok_duur:
        # Specifiek voor bijv. de 20-minuten FTP Test (1 vast kernblok, rest Z2)
        blokken.append({
            "fase": "Testblok (Max Effort)",
            "tijd_min": blok_duur,
            "rpe": workout["rpe"],
            "hr": hr_kern,
            "doel": kern_doel,
            "is_rust": False,
            "is_kern": True,
            "sub_interval": None,
            "blok_if": workout["if_waarde"],
        })
        rest_tijd = kern_tijd - blok_duur
        if rest_tijd >= 10:
            blokken.append({
                "fase": "Aerobe Duur (Z2 uitrijden)",
                "tijd_min": rest_tijd,
                "rpe": "4",
                "hr": hr_z2,
                "doel": z2_doel,
                "is_rust": False,
                "is_kern": False,
                "sub_interval": None,
                "blok_if": 0.65,
            })
        else:
            cd_tijd += max(0, rest_tijd)
    elif blok_duur > 0 and rust_duur > 0 and kern_tijd >= (blok_duur + rust_duur):
        cyclus = blok_duur + rust_duur
        aantal_blokken = min(max_blokken, max(1, (kern_tijd + rust_duur) // cyclus))
        gebruikte_kern_tijd = aantal_blokken * blok_duur + (aantal_blokken - 1) * rust_duur
        rest_tijd = kern_tijd - gebruikte_kern_tijd

        for i in range(aantal_blokken):
            if sub_int:
                w_sec, r_sec = sub_int
                herhalingen = int((blok_duur * 60) // (w_sec + r_sec))
                fase_label = f"Serie {i + 1}: {herhalingen}x ({w_sec}s aan / {r_sec}s rust)"
            else:
                fase_label = f"Blok {i + 1}"

            blokken.append({
                "fase": fase_label,
                "tijd_min": blok_duur,
                "rpe": workout["rpe"],
                "hr": hr_kern,
                "doel": kern_doel,
                "is_rust": False,
                "is_kern": True,
                "sub_interval": sub_int,
                "blok_if": workout["if_waarde"],
            })
            if i < aantal_blokken - 1:
                blokken.append({
                    "fase": "↳ Actieve Rust",
                    "tijd_min": rust_duur,
                    "rpe": "2",
                    "hr": hr_wu,
                    "doel": rust_doel,
                    "is_rust": True,
                    "is_kern": False,
                    "sub_interval": None,
                    "blok_if": 0.50,
                })

        if rest_tijd >= 10:
            blokken.append({
                "fase": "Aerobe Duur (Z2 aanvulling)",
                "tijd_min": rest_tijd,
                "rpe": "4-5",
                "hr": hr_z2,
                "doel": z2_doel,
                "is_rust": False,
                "is_kern": False,
                "sub_interval": None,
                "blok_if": 0.68,
            })
        else:
            cd_tijd += max(0, rest_tijd)
    else:
        blokken.append({
            "fase": "Kern (Steady)",
            "tijd_min": kern_tijd,
            "rpe": workout["rpe"],
            "hr": hr_kern,
            "doel": kern_doel,
            "is_rust": False,
            "is_kern": True,
            "sub_interval": None,
            "blok_if": workout["if_waarde"],
        })

    if brick_tijd > 0:
        loop_z2 = f"{sec_naar_minsec(drempel_sec_km * 1.22)} - {sec_naar_minsec(drempel_sec_km * 1.14)}/km"
        blokken.append({
            "fase": "🏃 Brick-Loop (direct na T2)",
            "tijd_min": brick_tijd,
            "rpe": "5-6",
            "hr": f"{z1_max + 1} - {z2_max} bpm",
            "doel": f"{loop_z2} (175+ spm)",
            "is_rust": False,
            "is_kern": True,
            "sub_interval": None,
            "blok_if": 0.78,
        })

    blokken.append(
        {
            "fase": "Cooling-down",
            "tijd_min": cd_tijd,
            "rpe": "2",
            "hr": hr_wu,
            "doel": cd_doel,
            "is_rust": False,
            "is_kern": False,
            "sub_interval": None,
            "blok_if": 0.48,
        }
    )

    exponent = 3 if sport == "Zwemmen" else 2
    geschatte_tss = round(sum((b["tijd_min"] / 60.0) * (b["blok_if"] ** exponent) * 100 for b in blokken))

    return {
        "naam": workout["naam"],
        "beschrijving": workout["beschrijving"],
        "doel_uitleg": workout["doel_uitleg"],
        "kleur": workout["kleur"],
        "geschatte_tss": geschatte_tss,
        "totale_tijd": sum(b["tijd_min"] for b in blokken),
        "header_metric": header_metric,
        "aantal_varianten": len(kandidaten),
        "blokken": blokken,
    }