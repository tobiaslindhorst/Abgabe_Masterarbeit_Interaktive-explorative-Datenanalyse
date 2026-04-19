
from pathlib import Path
import sqlite3

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

# ---------------------------------------------------------------------
# Konfiguration
# ---------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
ROOT_DIR = SCRIPT_DIR.parent.parent

DEFAULT_DB_PATH = ROOT_DIR / "backend" / "data" / "database.db"
INPUT_CSV_PATH = ROOT_DIR / "backend" / "data" / "berlin_accidents_2020_2021.csv"

# Output-Pfade
PLOT_DIR = SCRIPT_DIR / "plots"
CSV_DIR = SCRIPT_DIR / "csv"

# Verzeichnisse erstellen
PLOT_DIR.mkdir(parents=True, exist_ok=True)
CSV_DIR.mkdir(parents=True, exist_ok=True)

# Datenbank-Check
if not DEFAULT_DB_PATH.exists():
    print(f"Warnung: Datenbank nicht gefunden unter {DEFAULT_DB_PATH}")

TABLE_NAME = "accidents"

pd.options.display.width = 200
pd.options.display.max_columns = 50
pd.options.display.float_format = lambda x: f"{x:.4f}"

BEZ_LABELS = {
    1: "Mitte",
    2: "Friedrichshain-Kreuzberg",
    3: "Pankow",
    4: "Charlottenburg-Wilmersdorf",
    5: "Spandau",
    6: "Steglitz-Zehlendorf",
    7: "Tempelhof-Schöneberg",
    8: "Neukölln",
    9: "Treptow-Köpenick",
    10: "Marzahn-Hellersdorf",
    11: "Lichtenberg",
    12: "Reinickendorf",
}

MONTH_LABELS = {
    1: "Jan",
    2: "Feb",
    3: "Mrz",
    4: "Apr",
    5: "Mai",
    6: "Jun",
    7: "Jul",
    8: "Aug",
    9: "Sep",
    10: "Okt",
    11: "Nov",
    12: "Dez",
}

WEEKDAY_LABELS = {
    1: "So",
    2: "Mo",
    3: "Di",
    4: "Mi",
    5: "Do",
    6: "Fr",
    7: "Sa",
}

UKATEGORIE_LABELS = {
    1: "Getötete",
    2: "Schwerverletzte",
    3: "Leichtverletzte",
}

UART_LABELS = {
    0: "Unfall anderer Art",
    1: "Zusammenstoß mit anfahrendem/anhaltendem/ruhendem Fahrzeug",
    2: "Zusammenstoß mit vorausfahrendem/wartendem Fahrzeug",
    3: "Zusammenstoß mit seitlich in gleicher Richtung fahrendem Fahrzeug",
    4: "Zusammenstoß mit entgegenkommendem Fahrzeug",
    5: "Zusammenstoß mit einbiegendem/kreuzendem Fahrzeug",
    6: "Zusammenstoß zwischen Fahrzeug und Fußgänger",
    7: "Aufprall auf Fahrbahnhindernis",
    8: "Abkommen von Fahrbahn nach rechts",
    9: "Abkommen von Fahrbahn nach links",
}

UTYP1_LABELS = {
    1: "Fahrunfall",
    2: "Abbiegeunfall",
    3: "Einbiegen/Kreuzen-Unfall",
    4: "Überschreiten-Unfall",
    5: "Unfall durch ruhenden Verkehr",
    6: "Unfall im Längsverkehr",
    7: "Sonstiger Unfall",
}

ULICHTVERH_LABELS = {
    0: "Tageslicht",
    1: "Dämmerung",
    2: "Dunkelheit",
}

USTRZUSTAND_LABELS = {
    0: "trocken",
    1: "nass/feucht/schlüpfrig",
    2: "winterglatt",
}

print("=" * 100)
print("Verbindung zur Datengrundlage wird aufgebaut ...")

if DEFAULT_DB_PATH.exists():
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    print(f"SQLite-Datenbank gefunden: {DEFAULT_DB_PATH}")
elif INPUT_CSV_PATH.exists():
    print("Keine SQLite-Datei gefunden. CSV wird ersatzweise in eine In-Memory-SQLite-Datenbank geladen.")
    conn = sqlite3.connect(":memory:")
    pd.read_csv(INPUT_CSV_PATH, sep=";").to_sql(TABLE_NAME, conn, index=False, if_exists="replace")
else:
    raise FileNotFoundError(
        "Weder die SQLite-Datenbank noch die CSV-Datei wurden gefunden. "
        "Lege database.db oder berlin_accidents_2020_2021.csv neben dieses Skript."
    )

accidents_df = pd.read_sql_query(f"SELECT * FROM {TABLE_NAME}", conn)
accidents_df.columns = [col.upper() for col in accidents_df.columns]

# Falls die vorhandene SQLite-Datenbank ein reduziertes oder veraltetes Schema
# enthält, wird ersatzweise die CSV geladen, damit alle späteren Fragen
# vollständig ausgeführt werden können.
kritische_spalten_fuer_spaetere_fragen = {"OBJECTID", "LINREFX", "LINREFY", "XGCSWGS84", "YGCSWGS84"}
fehlende_kritische_spalten = kritische_spalten_fuer_spaetere_fragen.difference(accidents_df.columns)

if fehlende_kritische_spalten and INPUT_CSV_PATH.exists():
    print(
        "Hinweis: In der SQLite-Tabelle fehlen Spalten für spätere Analysen: "
        f"{sorted(fehlende_kritische_spalten)}"
    )
    print("Die CSV wird deshalb als verlässliche Grundlage in eine In-Memory-SQLite-Datenbank geladen.")
    conn.close()
    conn = sqlite3.connect(":memory:")
    pd.read_csv(INPUT_CSV_PATH, sep=";").to_sql(TABLE_NAME, conn, index=False, if_exists="replace")
    accidents_df = pd.read_sql_query(f"SELECT * FROM {TABLE_NAME}", conn)
    accidents_df.columns = [col.upper() for col in accidents_df.columns]

if "LOR_AB_2021" in accidents_df.columns:
    accidents_df["LOR_AB_2021"] = pd.to_numeric(accidents_df["LOR_AB_2021"], errors="coerce").astype("Int64")
elif "LOR_AB_2021" in accidents_df.columns:
    accidents_df["LOR_AB_2021"] = pd.to_numeric(accidents_df["LOR_AB_2021"], errors="coerce").astype("Int64")

print(f"Geladene Datensätze: {len(accidents_df):,}".replace(",", "."))
print("Verfügbare Spalten:")
print(", ".join(accidents_df.columns))
print("=" * 100)

# =====================================================================
# Frage 1
# Wie viele Unfälle wurden insgesamt in den Jahren 2020 und 2021 erfasst?
# =====================================================================
q01 = pd.read_sql_query(
    f"""
    SELECT COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    WHERE UJAHR IN (2020, 2021)
    """,
    conn,
)
print("\nFrage 1")
print(q01)
q01.to_csv(CSV_DIR / "q01_anzahl_unfaelle_insgesamt.csv", index=False)

# =====================================================================
# Frage 2
# Wie verteilt sich die Anzahl der Unfälle auf die einzelnen Berliner Bezirke?
# =====================================================================
q02 = pd.read_sql_query(
    f"""
    SELECT
        BEZ,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    GROUP BY BEZ
    ORDER BY anzahl_unfaelle DESC, BEZ ASC
    """,
    conn,
)
q02["bezirk"] = q02["BEZ"].map(BEZ_LABELS)
q02 = q02[["BEZ", "bezirk", "anzahl_unfaelle"]]
print("\nFrage 2")
print(q02)
q02.to_csv(CSV_DIR / "q02_unfaelle_nach_bezirk.csv", index=False)

# =====================================================================
# Frage 3
# In welchem Monat ist die Unfallzahl über beide Jahre hinweg am höchsten,
# in welchem Monat am niedrigsten, und wie groß ist der Unterschied?
# =====================================================================
q03 = pd.read_sql_query(
    f"""
    SELECT
        UMONAT,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    GROUP BY UMONAT
    ORDER BY UMONAT
    """,
    conn,
)
q03["monat"] = q03["UMONAT"].map(MONTH_LABELS)
q03_max = q03.loc[q03["anzahl_unfaelle"].idxmax()]
q03_min = q03.loc[q03["anzahl_unfaelle"].idxmin()]
q03_summary = pd.DataFrame(
    {
        "monat_max": [q03_max["monat"]],
        "unfaelle_max": [int(q03_max["anzahl_unfaelle"])],
        "monat_min": [q03_min["monat"]],
        "unfaelle_min": [int(q03_min["anzahl_unfaelle"])],
        "differenz": [int(q03_max["anzahl_unfaelle"] - q03_min["anzahl_unfaelle"])],
    }
)
print("\nFrage 3")
print(q03)
print(q03_summary)
q03.to_csv(CSV_DIR / "q03_monatsverteilung.csv", index=False)
q03_summary.to_csv(CSV_DIR / "q03_monat_max_min_unterschied.csv", index=False)

# =====================================================================
# Frage 4
# Wie hoch ist der Anteil schwerer Unfälle an allen erfassten Unfällen?
# Definition: schwere Unfälle = UKATEGORIE IN (1, 2)
# =====================================================================
q04 = pd.read_sql_query(
    f"""
    SELECT
        COUNT(*) AS anzahl_unfaelle,
        SUM(CASE WHEN UKATEGORIE IN (1, 2) THEN 1 ELSE 0 END) AS anzahl_schwere_unfaelle,
        100.0 * SUM(CASE WHEN UKATEGORIE IN (1, 2) THEN 1 ELSE 0 END) / COUNT(*) AS anteil_schwere_unfaelle_prozent
    FROM {TABLE_NAME}
    """,
    conn,
)
print("\nFrage 4")
print(q04)
q04.to_csv(CSV_DIR / "q04_anteil_schwere_unfaelle.csv", index=False)

# =====================================================================
# Frage 5
# Wie verteilen sich die Unfallarten nach UART über den gesamten Datensatz?
# =====================================================================
q05 = pd.read_sql_query(
    f"""
    SELECT
        UART,
        COUNT(*) AS anzahl_unfaelle,
        100.0 * COUNT(*) / (SELECT COUNT(*) FROM {TABLE_NAME}) AS anteil_prozent
    FROM {TABLE_NAME}
    GROUP BY UART
    ORDER BY anzahl_unfaelle DESC, UART ASC
    """,
    conn,
)
q05["unfallart"] = q05["UART"].map(UART_LABELS)
q05 = q05[["UART", "unfallart", "anzahl_unfaelle", "anteil_prozent"]]
print("\nFrage 5")
print(q05)
q05.to_csv(CSV_DIR / "q05_verteilung_uart.csv", index=False)

# =====================================================================
# Frage 6
# Wie unterscheidet sich die Gesamtzahl der Unfälle zwischen 2020 und 2021
# absolut und prozentual?
# =====================================================================
q06 = pd.read_sql_query(
    f"""
    SELECT
        UJAHR,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    GROUP BY UJAHR
    ORDER BY UJAHR
    """,
    conn,
)
q06_2020 = q06.loc[q06["UJAHR"] == 2020, "anzahl_unfaelle"].iloc[0]
q06_2021 = q06.loc[q06["UJAHR"] == 2021, "anzahl_unfaelle"].iloc[0]
q06_change = pd.DataFrame(
    {
        "unfaelle_2020": [int(q06_2020)],
        "unfaelle_2021": [int(q06_2021)],
        "absolute_differenz_2021_minus_2020": [int(q06_2021 - q06_2020)],
        "prozentuale_veraenderung": [100.0 * (q06_2021 - q06_2020) / q06_2020],
    }
)
print("\nFrage 6")
print(q06)
print(q06_change)
q06.to_csv(CSV_DIR / "q06_unfaelle_je_jahr.csv", index=False)
q06_change.to_csv(CSV_DIR / "q06_vergleich_2020_2021.csv", index=False)

# =====================================================================
# Frage 7
# Bestimme getrennt für das Morgenfenster 7-9 Uhr und das
# Nachmittagsfenster 16-18 Uhr die Stunde mit der höchsten Unfallzahl.
# =====================================================================
q07 = pd.read_sql_query(
    f"""
    SELECT
        CASE
            WHEN USTUNDE BETWEEN 7 AND 9 THEN '07-09 Uhr'
            WHEN USTUNDE BETWEEN 16 AND 18 THEN '16-18 Uhr'
        END AS zeitfenster,
        USTUNDE,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    WHERE (USTUNDE BETWEEN 7 AND 9) OR (USTUNDE BETWEEN 16 AND 18)
    GROUP BY zeitfenster, USTUNDE
    ORDER BY zeitfenster, anzahl_unfaelle DESC, USTUNDE ASC
    """,
    conn,
)
q07_top = (
    q07.sort_values(["zeitfenster", "anzahl_unfaelle", "USTUNDE"], ascending=[True, False, True])
      .groupby("zeitfenster", as_index=False)
      .head(1)
      .reset_index(drop=True)
)
print("\nFrage 7")
print(q07)
print(q07_top)
q07.to_csv(CSV_DIR / "q07_unfaelle_zeitfenster_stunden.csv", index=False)
q07_top.to_csv(CSV_DIR / "q07_top_stunde_je_zeitfenster.csv", index=False)

# =====================================================================
# Frage 8
# Wie unterscheidet sich die Verteilung der Unfalltypen nach UTYP1
# zwischen Werktagen und Wochenenden?
# =====================================================================
q08 = pd.read_sql_query(
    f"""
    SELECT
        CASE
            WHEN UWOCHENTAG IN (2, 3, 4, 5, 6) THEN 'Werktag'
            WHEN UWOCHENTAG IN (1, 7) THEN 'Wochenende'
        END AS tagesgruppe,
        UTYP1,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    GROUP BY tagesgruppe, UTYP1
    ORDER BY tagesgruppe, UTYP1
    """,
    conn,
)
q08["unfalltyp"] = q08["UTYP1"].map(UTYP1_LABELS)
q08["anteil_innerhalb_tagesgruppe_prozent"] = (
    q08["anzahl_unfaelle"] / q08.groupby("tagesgruppe")["anzahl_unfaelle"].transform("sum") * 100.0
)
print("\nFrage 8")
print(q08)
q08.to_csv(CSV_DIR / "q08_verteilung_utyp1_werktag_wochenende.csv", index=False)

# =====================================================================
# Frage 9
# Welche saisonalen Muster zeigen sich bei Unfällen mit Radbeteiligung?
# Vergleiche die monatlichen Unfallzahlen mit Radbeteiligung zwischen
# 2020 und 2021.
# =====================================================================
q09 = pd.read_sql_query(
    f"""
    SELECT
        UJAHR,
        UMONAT,
        COUNT(*) AS anzahl_unfaelle_mit_rad
    FROM {TABLE_NAME}
    WHERE ISTRAD = 1
    GROUP BY UJAHR, UMONAT
    ORDER BY UJAHR, UMONAT
    """,
    conn,
)
q09["monat"] = q09["UMONAT"].map(MONTH_LABELS)
q09_pivot = q09.pivot(index="UMONAT", columns="UJAHR", values="anzahl_unfaelle_mit_rad").reset_index()
q09_pivot["monat"] = q09_pivot["UMONAT"].map(MONTH_LABELS)
if 2020 in q09_pivot.columns and 2021 in q09_pivot.columns:
    q09_pivot["differenz_2021_minus_2020"] = q09_pivot[2021] - q09_pivot[2020]
print("\nFrage 9")
print(q09)
print(q09_pivot)
q09.to_csv(CSV_DIR / "q09_radunfaelle_monat_jahr_lang.csv", index=False)
q09_pivot.to_csv(CSV_DIR / "q09_radunfaelle_monat_jahr_pivot.csv", index=False)

# =====================================================================
# Frage 10
# Welcher Zusammenhang zeigt sich zwischen Lichtverhältnissen und
# Unfallschwere? Vergleiche den Anteil schwerer Unfälle je Ausprägung
# von ULICHTVERH.
# =====================================================================
q10 = pd.read_sql_query(
    f"""
    SELECT
        ULICHTVERH,
        COUNT(*) AS anzahl_unfaelle,
        SUM(CASE WHEN UKATEGORIE IN (1, 2) THEN 1 ELSE 0 END) AS anzahl_schwere_unfaelle,
        100.0 * SUM(CASE WHEN UKATEGORIE IN (1, 2) THEN 1 ELSE 0 END) / COUNT(*) AS anteil_schwere_unfaelle_prozent
    FROM {TABLE_NAME}
    GROUP BY ULICHTVERH
    ORDER BY ULICHTVERH
    """,
    conn,
)
q10["lichtverhaeltnis"] = q10["ULICHTVERH"].map(ULICHTVERH_LABELS)
q10 = q10[["ULICHTVERH", "lichtverhaeltnis", "anzahl_unfaelle", "anzahl_schwere_unfaelle", "anteil_schwere_unfaelle_prozent"]]
print("\nFrage 10")
print(q10)
q10.to_csv(CSV_DIR / "q10_schwereanteil_nach_lichtverhaeltnis.csv", index=False)

# =====================================================================
# Frage 11
# Wie hoch ist der Anteil schwerer Unfälle bei Unfällen mit
# Güterkraftfahrzeugbeteiligung im Vergleich zu Unfällen, bei denen
# ein Pkw beteiligt ist, aber kein Radfahrer, Fußgänger, Kraftrad,
# Güterkraftfahrzeug oder sonstiges Verkehrsmittel?
# =====================================================================
q11 = pd.read_sql_query(
    f"""
    WITH gruppen AS (
        SELECT
            CASE
                WHEN ISTGKFZ = 1 THEN 'Mit Güterkraftfahrzeug'
                WHEN ISTPKW = 1
                     AND ISTRAD = 0
                     AND ISTFUSS = 0
                     AND ISTKRAD = 0
                     AND ISTGKFZ = 0
                     AND ISTSONSTIGE = 0
                THEN 'Nur Pkw (ohne Rad/Fuß/Krad/GKfz/Sonstige)'
            END AS gruppe,
            UKATEGORIE
        FROM {TABLE_NAME}
        WHERE
            ISTGKFZ = 1
            OR (
                ISTPKW = 1
                AND ISTRAD = 0
                AND ISTFUSS = 0
                AND ISTKRAD = 0
                AND ISTGKFZ = 0
                AND ISTSONSTIGE = 0
            )
    )
    SELECT
        gruppe,
        COUNT(*) AS anzahl_unfaelle,
        SUM(CASE WHEN UKATEGORIE IN (1, 2) THEN 1 ELSE 0 END) AS anzahl_schwere_unfaelle,
        100.0 * SUM(CASE WHEN UKATEGORIE IN (1, 2) THEN 1 ELSE 0 END) / COUNT(*) AS anteil_schwere_unfaelle_prozent
    FROM gruppen
    GROUP BY gruppe
    ORDER BY anteil_schwere_unfaelle_prozent DESC
    """,
    conn,
)
print("\nFrage 11")
print(q11)
q11.to_csv(CSV_DIR / "q11_vergleich_schwereanteil_gkfz_vs_nur_pkw.csv", index=False)

# =====================================================================
# Frage 12
# Welcher Unfalltyp nach UTYP1 tritt am häufigsten auf, wenn Radfahrer
# beteiligt sind?
# =====================================================================
q12 = pd.read_sql_query(
    f"""
    SELECT
        UTYP1,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    WHERE ISTRAD = 1
    GROUP BY UTYP1
    ORDER BY anzahl_unfaelle DESC, UTYP1 ASC
    """,
    conn,
)
q12["unfalltyp"] = q12["UTYP1"].map(UTYP1_LABELS)
q12_top = q12.head(1).copy()
print("\nFrage 12")
print(q12)
print(q12_top)
q12.to_csv(CSV_DIR / "q12_utyp1_bei_radbeteiligung.csv", index=False)
q12_top.to_csv(CSV_DIR / "q12_haeufigster_utyp1_bei_radbeteiligung.csv", index=False)

# =====================================================================
# Frage 13
# Folgefrage zu 12: Betrachte nur Unfälle bei Dunkelheit.
# =====================================================================
q13 = pd.read_sql_query(
    f"""
    SELECT
        UTYP1,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    WHERE ISTRAD = 1
      AND ULICHTVERH = 2
    GROUP BY UTYP1
    ORDER BY anzahl_unfaelle DESC, UTYP1 ASC
    """,
    conn,
)
q13["unfalltyp"] = q13["UTYP1"].map(UTYP1_LABELS)
q13_top = q13.head(1).copy()
print("\nFrage 13")
print(q13)
print(q13_top)
q13.to_csv(CSV_DIR / "q13_utyp1_bei_radbeteiligung_dunkelheit.csv", index=False)
q13_top.to_csv(CSV_DIR / "q13_haeufigster_utyp1_bei_radbeteiligung_dunkelheit.csv", index=False)

# =====================================================================
# Frage 14
# In welchem Bezirk ist der Anteil von Unfällen mit Kraftradbeteiligung
# an allen Unfällen des Bezirks am höchsten?
# =====================================================================
q14 = pd.read_sql_query(
    f"""
    SELECT
        BEZ,
        COUNT(*) AS anzahl_unfaelle,
        SUM(CASE WHEN ISTKRAD = 1 THEN 1 ELSE 0 END) AS anzahl_unfaelle_mit_kraftrad,
        100.0 * SUM(CASE WHEN ISTKRAD = 1 THEN 1 ELSE 0 END) / COUNT(*) AS anteil_kraftradunfaelle_prozent
    FROM {TABLE_NAME}
    GROUP BY BEZ
    ORDER BY anteil_kraftradunfaelle_prozent DESC, BEZ ASC
    """,
    conn,
)
q14["bezirk"] = q14["BEZ"].map(BEZ_LABELS)
q14_top = q14.head(1).copy()
print("\nFrage 14")
print(q14)
print(q14_top)
q14.to_csv(CSV_DIR / "q14_anteil_kraftradunfaelle_nach_bezirk.csv", index=False)
q14_top.to_csv(CSV_DIR / "q14_bezirk_mit_hoechstem_kraftradanteil.csv", index=False)

# =====================================================================
# Frage 15
# In welchen Bezirken ist der Anteil von Unfällen mit Beteiligung
# sonstiger Verkehrsmittel am höchsten? Gib die fünf Bezirke mit den
# höchsten Anteilen aus.
# =====================================================================
q15 = pd.read_sql_query(
    f"""
    SELECT
        BEZ,
        COUNT(*) AS anzahl_unfaelle,
        SUM(CASE WHEN ISTSONSTIGE = 1 THEN 1 ELSE 0 END) AS anzahl_unfaelle_mit_sonstigen,
        100.0 * SUM(CASE WHEN ISTSONSTIGE = 1 THEN 1 ELSE 0 END) / COUNT(*) AS anteil_sonstige_prozent
    FROM {TABLE_NAME}
    GROUP BY BEZ
    ORDER BY anteil_sonstige_prozent DESC, BEZ ASC
    LIMIT 5
    """,
    conn,
)
q15["bezirk"] = q15["BEZ"].map(BEZ_LABELS)
print("\nFrage 15")
print(q15)
q15.to_csv(CSV_DIR / "q15_top5_bezirke_sonstige_verkehrsmittel.csv", index=False)

# =====================================================================
# Frage 16
# Wie verändert sich der Anteil der Unfälle bei winterglatter Fahrbahn
# in den Wintermonaten zwischen 2020 und 2021?
# Wintermonate: Dezember, Januar, Februar
# =====================================================================
q16_year = pd.read_sql_query(
    f"""
    SELECT
        UJAHR,
        COUNT(*) AS anzahl_unfaelle_wintermonate,
        SUM(CASE WHEN USTRZUSTAND = 2 THEN 1 ELSE 0 END) AS anzahl_winterglatt,
        100.0 * SUM(CASE WHEN USTRZUSTAND = 2 THEN 1 ELSE 0 END) / COUNT(*) AS anteil_winterglatt_prozent
    FROM {TABLE_NAME}
    WHERE UMONAT IN (12, 1, 2)
    GROUP BY UJAHR
    ORDER BY UJAHR
    """,
    conn,
)
q16_month = pd.read_sql_query(
    f"""
    SELECT
        UJAHR,
        UMONAT,
        COUNT(*) AS anzahl_unfaelle,
        SUM(CASE WHEN USTRZUSTAND = 2 THEN 1 ELSE 0 END) AS anzahl_winterglatt,
        100.0 * SUM(CASE WHEN USTRZUSTAND = 2 THEN 1 ELSE 0 END) / COUNT(*) AS anteil_winterglatt_prozent
    FROM {TABLE_NAME}
    WHERE UMONAT IN (12, 1, 2)
    GROUP BY UJAHR, UMONAT
    ORDER BY UJAHR, UMONAT
    """,
    conn,
)
q16_month["monat"] = q16_month["UMONAT"].map(MONTH_LABELS)
if set(q16_year["UJAHR"]) == {2020, 2021}:
    q16_delta = pd.DataFrame(
        {
            "anteil_2020": [q16_year.loc[q16_year["UJAHR"] == 2020, "anteil_winterglatt_prozent"].iloc[0]],
            "anteil_2021": [q16_year.loc[q16_year["UJAHR"] == 2021, "anteil_winterglatt_prozent"].iloc[0]],
        }
    )
    q16_delta["differenz_prozentpunkte"] = q16_delta["anteil_2021"] - q16_delta["anteil_2020"]
else:
    q16_delta = pd.DataFrame()
print("\nFrage 16")
print(q16_year)
print(q16_month)
print(q16_delta)
q16_year.to_csv(CSV_DIR / "q16_winterglatt_aggregiert_nach_jahr.csv", index=False)
q16_month.to_csv(CSV_DIR / "q16_winterglatt_nach_jahr_monat.csv", index=False)
q16_delta.to_csv(CSV_DIR / "q16_winterglatt_differenz_2021_2020.csv", index=False)

# =====================================================================
# Frage 17
# Welche fünf LOR weisen die höchsten Unfallzahlen auf?
# =====================================================================
q17 = pd.read_sql_query(
    f"""
    SELECT
        CAST(LOR_AB_2021 AS INTEGER) AS LOR_AB_2021,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    WHERE LOR_AB_2021 IS NOT NULL
    GROUP BY CAST(LOR_AB_2021 AS INTEGER)
    ORDER BY anzahl_unfaelle DESC, CAST(LOR_AB_2021 AS INTEGER) ASC
    LIMIT 5
    """,
    conn,
)
print("\nFrage 17")
print(q17)
q17.to_csv(CSV_DIR / "q17_top5_lor_gesamt.csv", index=False)

# =====================================================================
# Frage 18
# Folgefrage zu 17: Beschränke die Analyse der LOR auf das Jahr 2021.
# =====================================================================
q18 = pd.read_sql_query(
    f"""
    SELECT
        CAST(LOR_AB_2021 AS INTEGER) AS LOR_AB_2021,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    WHERE LOR_AB_2021 IS NOT NULL
      AND UJAHR = 2021
    GROUP BY CAST(LOR_AB_2021 AS INTEGER)
    ORDER BY anzahl_unfaelle DESC, CAST(LOR_AB_2021 AS INTEGER) ASC
    LIMIT 5
    """,
    conn,
)
print("\nFrage 18")
print(q18)
q18.to_csv(CSV_DIR / "q18_top5_lor_2021.csv", index=False)

# =====================================================================
# Frage 19
# Teile die Unfallkoordinaten LINREFX und LINREFY in ein Raster von 10x10
# gleich großen Bereichen ein. In welchen drei Rasterzellen treten die
# meisten schweren Unfälle auf?
# =====================================================================
q19 = pd.read_sql_query(
    f"""
    SELECT
        LINREFX,
        LINREFY,
        UKATEGORIE
    FROM {TABLE_NAME}
    WHERE UKATEGORIE IN (1, 2)
    """,
    conn,
)
q19["x_bin"] = pd.cut(q19["LINREFX"], bins=10, include_lowest=True, duplicates="drop")
q19["y_bin"] = pd.cut(q19["LINREFY"], bins=10, include_lowest=True, duplicates="drop")
q19_grid = (
    q19.groupby(["x_bin", "y_bin"], observed=False)
       .size()
       .reset_index(name="anzahl_schwere_unfaelle")
       .sort_values(["anzahl_schwere_unfaelle"], ascending=False)
       .reset_index(drop=True)
)
q19_grid["x_intervall"] = q19_grid["x_bin"].astype(str)
q19_grid["y_intervall"] = q19_grid["y_bin"].astype(str)
q19_grid["rasterzelle"] = (
    "X: " + q19_grid["x_intervall"] + " | Y: " + q19_grid["y_intervall"]
)
q19_top3 = q19_grid.loc[q19_grid["anzahl_schwere_unfaelle"] > 0].head(3).copy()
print("\nFrage 19")
print(q19_top3[["rasterzelle", "anzahl_schwere_unfaelle"]])
q19_grid.to_csv(CSV_DIR / "q19_raster_schwere_unfaelle_10x10.csv", index=False)
q19_top3.to_csv(CSV_DIR / "q19_top3_rasterzellen_schwere_unfaelle.csv", index=False)

# =====================================================================
# Frage 20
# Für welche Bezirke liegt der Anteil einzelner Unfalltypen mindestens
# 10 Prozentpunkte über dem berlinweiten Anteil desselben Unfalltyps?
# =====================================================================
q20 = pd.read_sql_query(
    f"""
    SELECT
        BEZ,
        UTYP1,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    GROUP BY BEZ, UTYP1
    """,
    conn,
)
q20_bez_totals = pd.read_sql_query(
    f"""
    SELECT
        BEZ,
        COUNT(*) AS bezirk_total
    FROM {TABLE_NAME}
    GROUP BY BEZ
    """,
    conn,
)
q20_berlin = pd.read_sql_query(
    f"""
    SELECT
        UTYP1,
        COUNT(*) AS berlin_anzahl
    FROM {TABLE_NAME}
    GROUP BY UTYP1
    """,
    conn,
)
q20_berlin_total = pd.read_sql_query(
    f"SELECT COUNT(*) AS berlin_total FROM {TABLE_NAME}",
    conn,
)["berlin_total"].iloc[0]

q20 = q20.merge(q20_bez_totals, on="BEZ", how="left")
q20 = q20.merge(q20_berlin, on="UTYP1", how="left")
q20["bezirk_anteil_prozent"] = q20["anzahl_unfaelle"] / q20["bezirk_total"] * 100.0
q20["berlin_anteil_prozent"] = q20["berlin_anzahl"] / q20_berlin_total * 100.0
q20["differenz_prozentpunkte"] = q20["bezirk_anteil_prozent"] - q20["berlin_anteil_prozent"]
q20["bezirk"] = q20["BEZ"].map(BEZ_LABELS)
q20["unfalltyp"] = q20["UTYP1"].map(UTYP1_LABELS)
q20_result = q20.loc[q20["differenz_prozentpunkte"] >= 10].sort_values(
    ["differenz_prozentpunkte", "BEZ", "UTYP1"],
    ascending=[False, True, True],
)
print("\nFrage 20")
print(q20_result[["BEZ", "bezirk", "UTYP1", "unfalltyp", "bezirk_anteil_prozent", "berlin_anteil_prozent", "differenz_prozentpunkte"]])
q20_result.to_csv(CSV_DIR / "q20_bezirke_unfalltypen_10pp_ueber_berlin.csv", index=False)

# =====================================================================
# Frage 21
# Wie viele Unfälle des Unfalltyps "Einbiegen/Kreuzen-Unfall"
# ereigneten sich an Sonntagen?
# =====================================================================
q21 = pd.read_sql_query(
    f"""
    SELECT
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    WHERE UTYP1 = 3
      AND UWOCHENTAG = 1
    """,
    conn,
)
print("\nFrage 21")
print(q21)
q21.to_csv(CSV_DIR / "q21_einbiegen_kreuzen_sonntag.csv", index=False)

# =====================================================================
# Frage 22
# Gibt es Bezirke, in denen mehr als 90 % der Unfälle Pkw-Unfälle ohne
# Beteiligung von Radfahrern oder Fußgängern sind?
# =====================================================================
q22 = pd.read_sql_query(
    f"""
    SELECT
        BEZ,
        COUNT(*) AS anzahl_unfaelle,
        SUM(CASE WHEN ISTPKW = 1 AND ISTRAD = 0 AND ISTFUSS = 0 THEN 1 ELSE 0 END) AS anzahl_reine_pkw_unfaelle,
        100.0 * SUM(CASE WHEN ISTPKW = 1 AND ISTRAD = 0 AND ISTFUSS = 0 THEN 1 ELSE 0 END) / COUNT(*) AS anteil_reine_pkw_unfaelle_prozent
    FROM {TABLE_NAME}
    GROUP BY BEZ
    ORDER BY anteil_reine_pkw_unfaelle_prozent DESC, BEZ ASC
    """,
    conn,
)
q22["bezirk"] = q22["BEZ"].map(BEZ_LABELS)
q22_result = q22.loc[q22["anteil_reine_pkw_unfaelle_prozent"] > 90].copy()
print("\nFrage 22")
print(q22)
print(q22_result)
q22.to_csv(CSV_DIR / "q22_anteil_reine_pkw_unfaelle_nach_bezirk.csv", index=False)
q22_result.to_csv(CSV_DIR / "q22_bezirke_mehr_als_90_prozent_reine_pkw_unfaelle.csv", index=False)

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path


# =====================================================================
# Frage 23
# Untersuche deskriptiv, welche Merkmale am stärksten mit der
# Unfallschwere zusammenhängen.
# Definition: schwere Unfälle = UKATEGORIE IN (1, 2)
# =====================================================================
q23 = accidents_df.copy()
q23["is_severe"] = q23["UKATEGORIE"].isin([1, 2]).astype(int)

q23_features = [
    "UJAHR", "UMONAT", "USTUNDE", "UWOCHENTAG", "BEZ", 
    "LOR_AB_2021", "UART", "UTYP1", "ULICHTVERH", "ISTRAD", 
    "ISTPKW", "ISTFUSS", "ISTKRAD", "ISTGKFZ", "ISTSONSTIGE", 
    "USTRZUSTAND",
]

q23_rows = []
for feature in q23_features:
    q23_subset = q23[[feature, "is_severe"]].dropna()
    contingency = pd.crosstab(q23_subset[feature], q23_subset["is_severe"])
    
    if contingency.shape[0] < 2 or contingency.shape[1] < 2:
        continue
        
    observed = contingency.to_numpy()
    n = observed.sum()

    row_sums = observed.sum(axis=1)
    col_sums = observed.sum(axis=0)
    expected = np.outer(row_sums, col_sums) / n
    
    # Freiheitsgrade (Degrees of Freedom)
    dof = (observed.shape[0] - 1) * (observed.shape[1] - 1)
    
    # Chi-Quadrat berechnen 
    if dof == 1:
        chi2 = np.sum((np.abs(observed - expected) - 0.5) ** 2 / expected)
    else:
        chi2 = np.sum((observed - expected) ** 2 / expected)
    p_value = np.nan 

    # 2. Berechnung von Cramer's V
    min_dim = min(contingency.shape[0] - 1, contingency.shape[1] - 1)
    cramers_v = np.sqrt((chi2 / n) / min_dim) if min_dim > 0 else np.nan
    
    severe_rates = q23_subset.groupby(feature)["is_severe"].mean() * 100.0
    
    q23_rows.append({
        "merkmal": feature,
        "anzahl_auspraegungen": int(contingency.shape[0]),
        "cramers_v": cramers_v,
        "p_wert": p_value,
        "min_schwereanteil_prozent": severe_rates.min(),
        "max_schwereanteil_prozent": severe_rates.max(),
        "spannweite_prozentpunkte": severe_rates.max() - severe_rates.min(),
    })

# DataFrame erstellen und sortieren
q23_result = pd.DataFrame(q23_rows).sort_values(
    ["cramers_v", "spannweite_prozentpunkte"], ascending=[False, False]
)

q23_top_features = q23_result.head(5)["merkmal"].tolist()
q23_detail_frames = []

for feature in q23_top_features:
    q23_detail = (
        q23.groupby(feature)
           .agg(
               anzahl_unfaelle=("is_severe", "size"),
               anzahl_schwere_unfaelle=("is_severe", "sum"),
               schwereanteil_prozent=("is_severe", lambda s: s.mean() * 100.0),
           )
           .reset_index()
           .sort_values("schwereanteil_prozent", ascending=False)
    )
    q23_detail["merkmal"] = feature
    q23_detail_frames.append(q23_detail)

q23_details = pd.concat(q23_detail_frames, ignore_index=True) if q23_detail_frames else pd.DataFrame()

q23_numeric_cols = [col for col in ["LINREFX", "LINREFY", "XGCSWGS84", "YGCSWGS84"] if col in q23.columns]
if q23_numeric_cols:
    q23_numeric = q23[q23_numeric_cols + ["is_severe"]].corr(numeric_only=True)["is_severe"]
    q23_numeric = q23_numeric.drop(index="is_severe").reset_index()
    q23_numeric.columns = ["merkmal", "pearson_korrelation_mit_schwer"]
else:
    q23_numeric = pd.DataFrame(columns=["merkmal", "pearson_korrelation_mit_schwer"])

print("\nFrage 23")
print(q23_result)
print(q23_details.head(25))
print(q23_numeric)


q23_result.to_csv(CSV_DIR / "q23_merkmalsstaerke_mit_unfallschwere.csv", index=False)
q23_details.to_csv(CSV_DIR / "q23_details_top_merkmale_unfallschwere.csv", index=False)
q23_numeric.to_csv(CSV_DIR / "q23_korrelation_koordinaten_mit_unfallschwere.csv", index=False)


# =====================================================================
# Frage 24
# Wie viele fehlende Werte gibt es im Datensatz und in welchen Merkmalen
# treten sie auf?
# =====================================================================
q24 = accidents_df.isna().sum().reset_index()
q24.columns = ["merkmal", "anzahl_fehlende_werte"]
q24["anteil_fehlende_werte_prozent"] = q24["anzahl_fehlende_werte"] / len(accidents_df) * 100.0
q24 = q24.sort_values(["anzahl_fehlende_werte", "merkmal"], ascending=[False, True]).reset_index(drop=True)
print("\nFrage 24")
print(q24)
q24.to_csv(CSV_DIR / "q24_fehlende_werte.csv", index=False)

# =====================================================================
# Frage 25
# Gibt es vollständig identische Datenzeilen im Datensatz?
# Prüfe zusätzlich potenzielle Dubletten anhand gleicher Werte für
# Jahr, Monat, Stunde, Bezirk, Unfalltyp und Koordinaten.
# =====================================================================
q25_full_duplicates = accidents_df.loc[accidents_df.duplicated(keep=False)].copy()
if not q25_full_duplicates.empty:
    q25_full_duplicates = q25_full_duplicates.sort_values(list(accidents_df.columns)).reset_index(drop=True)

q25_subset_columns = [col for col in ["UJAHR", "UMONAT", "USTUNDE", "BEZ", "UTYP1", "LINREFX", "LINREFY"] if col in accidents_df.columns]
q25_subset_duplicates = accidents_df.loc[accidents_df.duplicated(subset=q25_subset_columns, keep=False)].copy()
q25_subset_sort_cols = q25_subset_columns.copy()
if "OBJECTID" in q25_subset_duplicates.columns:
    q25_subset_sort_cols.append("OBJECTID")
if not q25_subset_duplicates.empty:
    q25_subset_duplicates = q25_subset_duplicates.sort_values(q25_subset_sort_cols).reset_index(drop=True)

q25_summary = pd.DataFrame(
    {
        "anzahl_vollstaendig_identische_zeilen": [len(q25_full_duplicates)],
        "anzahl_potenzielle_dubletten_nach_subset": [len(q25_subset_duplicates)],
        "anzahl_potenzielle_dubletten_gruppen": [
            q25_subset_duplicates.groupby(q25_subset_columns).ngroups if not q25_subset_duplicates.empty else 0
        ],
    }
)

print("\nFrage 25")
print(q25_summary)
print(q25_subset_duplicates.head(25))
q25_summary.to_csv(CSV_DIR / "q25_dubletten_summary.csv", index=False)
q25_full_duplicates.to_csv(CSV_DIR / "q25_vollstaendig_identische_zeilen.csv", index=False)
q25_subset_duplicates.to_csv(CSV_DIR / "q25_potenzielle_dubletten_nach_subset.csv", index=False)

# =====================================================================
# Frage 26
# Gibt es auffällige oder unplausible Werte in den Zeitmerkmalen Monat,
# Stunde und Wochentagen, in den kodierten Merkmalen oder in den
# Koordinatenmerkmalen?
# =====================================================================
q26 = accidents_df.copy()

q26_checks = []
q26_checks.append(
    {
        "pruefung": "UMONAT außerhalb 1-12",
        "anzahl_auffaellig": int((~q26["UMONAT"].between(1, 12)).sum()),
    }
)
q26_checks.append(
    {
        "pruefung": "USTUNDE außerhalb 0-23",
        "anzahl_auffaellig": int((~q26["USTUNDE"].between(0, 23)).sum()),
    }
)
q26_checks.append(
    {
        "pruefung": "UWOCHENTAG außerhalb 1-7",
        "anzahl_auffaellig": int((~q26["UWOCHENTAG"].between(1, 7)).sum()),
    }
)

q26_valid_codes = {
    "UKATEGORIE": {1, 2, 3},
    "UART": {0, 1, 2, 3, 4, 5, 6, 7, 8, 9},
    "UTYP1": {1, 2, 3, 4, 5, 6, 7},
    "ULICHTVERH": {0, 1, 2},
    "ISTRAD": {0, 1},
    "ISTPKW": {0, 1},
    "ISTFUSS": {0, 1},
    "ISTKRAD": {0, 1},
    "ISTGKFZ": {0, 1},
    "ISTSONSTIGE": {0, 1},
    "USTRZUSTAND": {0, 1, 2},
}

for col, valid_values in q26_valid_codes.items():
    invalid_count = int((~q26[col].isin(valid_values)).sum())
    q26_checks.append(
        {
            "pruefung": f"{col} enthält ungültige Codes",
            "anzahl_auffaellig": invalid_count,
        }
    )

for coord_col in [col for col in ["LINREFX", "LINREFY", "XGCSWGS84", "YGCSWGS84"] if col in q26.columns]:
    q1_coord = q26[coord_col].quantile(0.25)
    q3_coord = q26[coord_col].quantile(0.75)
    iqr_coord = q3_coord - q1_coord
    lower_fence = q1_coord - 1.5 * iqr_coord
    upper_fence = q3_coord + 1.5 * iqr_coord
    q26_checks.append(
        {
            "pruefung": f"{coord_col} <= 0",
            "anzahl_auffaellig": int((q26[coord_col] <= 0).sum()),
        }
    )
    q26_checks.append(
        {
            "pruefung": f"{coord_col} außerhalb Tukey-Fences",
            "anzahl_auffaellig": int(((q26[coord_col] < lower_fence) | (q26[coord_col] > upper_fence)).sum()),
        }
    )

q26_checks = pd.DataFrame(q26_checks).sort_values(["anzahl_auffaellig", "pruefung"], ascending=[False, True])

q26_value_ranges = pd.DataFrame(
    {
        "merkmal": q26.columns,
        "min_wert": [q26[col].min() for col in q26.columns],
        "max_wert": [q26[col].max() for col in q26.columns],
        "anzahl_auspraegungen": [q26[col].nunique(dropna=True) for col in q26.columns],
    }
)

print("\nFrage 26")
print(q26_checks)
print(q26_value_ranges)
q26_checks.to_csv(CSV_DIR / "q26_pruefungen_unplausible_werte.csv", index=False)
q26_value_ranges.to_csv(CSV_DIR / "q26_wertbereiche_aller_merkmale.csv", index=False)


# =====================================================================
# Frage 27
# Wie verändern sich Mittelwert und Varianz der monatlichen Unfallzahlen
# zwischen 2020 und 2021? (Berechnung als Grundgesamtheit / ddof=0)
# =====================================================================
q27_monthly = pd.read_sql_query(
    f"""
    SELECT
        UJAHR,
        UMONAT,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    GROUP BY UJAHR, UMONAT
    ORDER BY UJAHR, UMONAT
    """,
    conn,
)
q27_stats = (
    q27_monthly.groupby("UJAHR")["anzahl_unfaelle"]
    .agg(
        mittelwert="mean", 
        varianz=lambda x: x.var(ddof=0), 
        minimum="min", 
        maximum="max"
    )
    .reset_index()
)

if set(q27_stats["UJAHR"]) == {2020, 2021}:
    q27_change = pd.DataFrame(
        {
            "mittelwert_2020": [q27_stats.loc[q27_stats["UJAHR"] == 2020, "mittelwert"].iloc[0]],
            "mittelwert_2021": [q27_stats.loc[q27_stats["UJAHR"] == 2021, "mittelwert"].iloc[0]],
            "varianz_2020": [q27_stats.loc[q27_stats["UJAHR"] == 2020, "varianz"].iloc[0]],
            "varianz_2021": [q27_stats.loc[q27_stats["UJAHR"] == 2021, "varianz"].iloc[0]],
        }
    )
    q27_change["delta_mittelwert"] = q27_change["mittelwert_2021"] - q27_change["mittelwert_2020"]
    q27_change["delta_varianz"] = q27_change["varianz_2021"] - q27_change["varianz_2020"]
else:
    q27_change = pd.DataFrame()

print("\nFrage 27")
print(q27_monthly)
print(q27_stats)
print(q27_change)

# Export
q27_monthly.to_csv(CSV_DIR / "q27_monatliche_unfallzahlen.csv", index=False)
q27_stats.to_csv(CSV_DIR / "q27_mittelwert_varianz_je_jahr.csv", index=False)
q27_change.to_csv(CSV_DIR / "q27_veraenderung_mittelwert_varianz.csv", index=False)


# =====================================================================
# Frage 28
# Erstelle eine Korrelationsmatrix für die binären Beteiligungsmerkmale.
# Welche auffälligen positiven oder negativen Zusammenhänge zeigen sich?
# =====================================================================
q28_features = ["ISTRAD", "ISTPKW", "ISTFUSS", "ISTKRAD", "ISTGKFZ", "ISTSONSTIGE"]
q28 = accidents_df[q28_features].copy()
q28_corr = q28.corr()

q28_pairs = q28_corr.where(np.triu(np.ones(q28_corr.shape), k=1).astype(bool)).stack().reset_index()
q28_pairs.columns = ["merkmal_1", "merkmal_2", "korrelation"]
q28_pairs = q28_pairs.sort_values("korrelation", ascending=False).reset_index(drop=True)
q28_top_positive = q28_pairs.head(5)
q28_top_negative = q28_pairs.sort_values("korrelation", ascending=True).head(5)

print("\nFrage 28")
print(q28_corr)
print(q28_top_positive)
print(q28_top_negative)
q28_corr.to_csv(CSV_DIR / "q28_korrelationsmatrix_beteiligungsmerkmale.csv")
q28_pairs.to_csv(CSV_DIR / "q28_korrelationen_paare.csv", index=False)

plt.figure(figsize=(8, 6))
plt.imshow(q28_corr.values, aspect="auto")
plt.colorbar(label="Korrelation")
plt.xticks(range(len(q28_features)), q28_features, rotation=45, ha="right")
plt.yticks(range(len(q28_features)), q28_features)
for i in range(len(q28_features)):
    for j in range(len(q28_features)):
        plt.text(j, i, f"{q28_corr.iloc[i, j]:.2f}", ha="center", va="center")
plt.title("Frage 28 - Korrelationsmatrix der Beteiligungsmerkmale")
plt.tight_layout()
plt.savefig(PLOT_DIR / "q28_korrelationsmatrix_beteiligungsmerkmale.png", dpi=200, bbox_inches="tight")
plt.close()

# =====================================================================
# Frage 29
# In welchen Stunden ist der Anteil schwerer Unfälle an allen Unfällen
# der jeweiligen Stunde am höchsten? Berücksichtige nur Stunden mit
# mindestens 100 Unfällen.
# =====================================================================
q29 = pd.read_sql_query(
    f"""
    SELECT
        USTUNDE,
        COUNT(*) AS anzahl_unfaelle,
        SUM(CASE WHEN UKATEGORIE IN (1, 2) THEN 1 ELSE 0 END) AS anzahl_schwere_unfaelle,
        100.0 * SUM(CASE WHEN UKATEGORIE IN (1, 2) THEN 1 ELSE 0 END) / COUNT(*) AS anteil_schwere_unfaelle_prozent
    FROM {TABLE_NAME}
    GROUP BY USTUNDE
    HAVING COUNT(*) >= 100
    ORDER BY anteil_schwere_unfaelle_prozent DESC, USTUNDE ASC
    """,
    conn,
)
print("\nFrage 29")
print(q29)
q29.to_csv(CSV_DIR / "q29_schwereanteil_nach_stunde_mind100.csv", index=False)

# =====================================================================
# Frage 30
# Welche LOR weisen einen Anteil schwerer Unfälle auf, der mindestens
# 10 Prozentpunkte über oder unter dem Berliner Durchschnitt liegt?
# Berücksichtige nur Räume mit mindestens 30 Unfällen.
# =====================================================================
q30 = pd.read_sql_query(
    f"""
    SELECT
        CAST(LOR_AB_2021 AS INTEGER) AS LOR_AB_2021,
        COUNT(*) AS anzahl_unfaelle,
        SUM(CASE WHEN UKATEGORIE IN (1, 2) THEN 1 ELSE 0 END) AS anzahl_schwere_unfaelle
    FROM {TABLE_NAME}
    WHERE LOR_AB_2021 IS NOT NULL
    GROUP BY CAST(LOR_AB_2021 AS INTEGER)
    HAVING COUNT(*) >= 30
    """,
    conn,
)
q30_berlin_average = pd.read_sql_query(
    f"""
    SELECT
        100.0 * SUM(CASE WHEN UKATEGORIE IN (1, 2) THEN 1 ELSE 0 END) / COUNT(*) AS berlin_schwereanteil_prozent
    FROM {TABLE_NAME}
    """,
    conn,
)["berlin_schwereanteil_prozent"].iloc[0]

q30["schwereanteil_prozent"] = q30["anzahl_schwere_unfaelle"] / q30["anzahl_unfaelle"] * 100.0
q30["berlin_schwereanteil_prozent"] = q30_berlin_average
q30["differenz_prozentpunkte"] = q30["schwereanteil_prozent"] - q30["berlin_schwereanteil_prozent"]
q30["abweichung"] = np.where(
    q30["differenz_prozentpunkte"] >= 10,
    "mindestens 10 Prozentpunkte über Berlin",
    np.where(
        q30["differenz_prozentpunkte"] <= -10,
        "mindestens 10 Prozentpunkte unter Berlin",
        "nahe am Berliner Durchschnitt",
    ),
)
q30_result = q30.loc[q30["differenz_prozentpunkte"].abs() >= 10].sort_values(
    "differenz_prozentpunkte", ascending=False
)
print("\nFrage 30")
print(q30_result)
q30.to_csv(CSV_DIR / "q30_schwereanteil_lor_alle_mind30.csv", index=False)
q30_result.to_csv(CSV_DIR / "q30_lor_abweichung_10pp_von_berlin.csv", index=False)

# =====================================================================
# Frage 31
# Erstelle eine Heatmap mit den Wochentagen auf der x-Achse und den
# Stunden auf der y-Achse. In welchen Zeitfenstern ist die
# Unfallhäufigkeit am stärksten?
# =====================================================================
q31 = pd.read_sql_query(
    f"""
    SELECT
        UWOCHENTAG,
        USTUNDE,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    GROUP BY UWOCHENTAG, USTUNDE
    """,
    conn,
)
weekday_order = [2, 3, 4, 5, 6, 7, 1]
q31_pivot = q31.pivot(index="USTUNDE", columns="UWOCHENTAG", values="anzahl_unfaelle").reindex(
    index=range(24),
    columns=weekday_order,
)
q31_top = q31.sort_values(["anzahl_unfaelle", "UWOCHENTAG", "USTUNDE"], ascending=[False, True, True]).head(10).copy()
q31_top["wochentag"] = q31_top["UWOCHENTAG"].map(WEEKDAY_LABELS)

print("\nFrage 31")
print(q31_top)
q31.to_csv(CSV_DIR / "q31_heatmap_wochentag_stunde.csv", index=False)
q31_top.to_csv(CSV_DIR / "q31_top10_zeitfenster.csv", index=False)

plt.figure(figsize=(9, 7))
plt.imshow(q31_pivot.values, aspect="auto")
plt.colorbar(label="Anzahl Unfälle")
plt.xticks(range(len(weekday_order)), [WEEKDAY_LABELS[d] for d in weekday_order])
plt.yticks(range(24), range(24))
plt.xlabel("Wochentag")
plt.ylabel("Stunde")
plt.title("Frage 31 - Heatmap Unfälle nach Wochentag und Stunde")
plt.tight_layout()
plt.savefig(PLOT_DIR / "q31_heatmap_wochentag_stunde.png", dpi=200, bbox_inches="tight")
plt.close()

# =====================================================================
# Frage 32
# Visualisiere die Unfallschwere pro Bezirk als gestapeltes
# Balkendiagramm. Welcher Bezirk weist relativ den höchsten Anteil
# schwerer Unfälle auf?
# =====================================================================
q32 = pd.read_sql_query(
    f"""
    SELECT
        BEZ,
        UKATEGORIE,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    GROUP BY BEZ, UKATEGORIE
    ORDER BY BEZ, UKATEGORIE
    """,
    conn,
)
q32["bezirk"] = q32["BEZ"].map(BEZ_LABELS)
q32["schweregrad"] = q32["UKATEGORIE"].map(UKATEGORIE_LABELS)
q32_pivot = q32.pivot(index="bezirk", columns="schweregrad", values="anzahl_unfaelle").fillna(0.0)
for col in ["Getötete", "Schwerverletzte", "Leichtverletzte"]:
    if col not in q32_pivot.columns:
        q32_pivot[col] = 0.0
q32_pivot = q32_pivot[["Getötete", "Schwerverletzte", "Leichtverletzte"]]
q32_props = q32_pivot.div(q32_pivot.sum(axis=1), axis=0)
q32_severe_share = (q32_pivot["Getötete"] + q32_pivot["Schwerverletzte"]) / q32_pivot.sum(axis=1) * 100.0
q32_severe_share = q32_severe_share.reset_index(name="anteil_schwere_unfaelle_prozent").sort_values(
    "anteil_schwere_unfaelle_prozent", ascending=False
)

print("\nFrage 32")
print(q32_severe_share)
q32.to_csv(CSV_DIR / "q32_unfallschwere_bezirk_lang.csv", index=False)
q32_props.reset_index().to_csv(CSV_DIR / "q32_unfallschwere_bezirk_anteile.csv", index=False)
q32_severe_share.to_csv(CSV_DIR / "q32_anteil_schwere_unfaelle_nach_bezirk.csv", index=False)

plt.figure(figsize=(12, 7))
bottom = np.zeros(len(q32_props))
for col in q32_props.columns:
    plt.bar(q32_props.index, q32_props[col].values, bottom=bottom, label=col)
    bottom += q32_props[col].values
plt.xticks(rotation=45, ha="right")
plt.ylabel("Anteil innerhalb des Bezirks")
plt.xlabel("Bezirk")
plt.title("Frage 32 - Relative Unfallschwere pro Bezirk")
plt.legend()
plt.tight_layout()
plt.savefig(PLOT_DIR / "q32_gestapeltes_balkendiagramm_unfallschwere_bezirk.png", dpi=200, bbox_inches="tight")
plt.close()

# =====================================================================
# Frage 33
# Visualisiere die Verteilung der Unfallstunden nach Lichtverhältnissen
# als Heatmap oder gruppiertes Balkendiagramm. Welche zeitlichen
# Schwerpunkte zeigen sich je Lichtverhältnis?
# =====================================================================
q33 = pd.read_sql_query(
    f"""
    SELECT
        ULICHTVERH,
        USTUNDE,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    GROUP BY ULICHTVERH, USTUNDE
    ORDER BY ULICHTVERH, USTUNDE
    """,
    conn,
)
q33["lichtverhaeltnis"] = q33["ULICHTVERH"].map(ULICHTVERH_LABELS)
q33_pivot = q33.pivot(index="USTUNDE", columns="lichtverhaeltnis", values="anzahl_unfaelle").reindex(index=range(24))
for col in ["Tageslicht", "Dämmerung", "Dunkelheit"]:
    if col not in q33_pivot.columns:
        q33_pivot[col] = 0
q33_pivot = q33_pivot[["Tageslicht", "Dämmerung", "Dunkelheit"]]
q33_peaks = (
    q33.sort_values(["ULICHTVERH", "anzahl_unfaelle", "USTUNDE"], ascending=[True, False, True])
       .groupby("lichtverhaeltnis", as_index=False)
       .head(3)
       .reset_index(drop=True)
)

print("\nFrage 33")
print(q33_peaks)
q33.to_csv(CSV_DIR / "q33_verteilung_stunden_lichtverhaeltnis.csv", index=False)
q33_peaks.to_csv(CSV_DIR / "q33_peaks_stunden_je_lichtverhaeltnis.csv", index=False)

plt.figure(figsize=(8, 7))
plt.imshow(q33_pivot.values, aspect="auto")
plt.colorbar(label="Anzahl Unfälle")
plt.xticks(range(len(q33_pivot.columns)), q33_pivot.columns, rotation=45, ha="right")
plt.yticks(range(24), range(24))
plt.xlabel("Lichtverhältnisse")
plt.ylabel("Stunde")
plt.title("Frage 33 - Unfallstunden nach Lichtverhältnissen")
plt.tight_layout()
plt.savefig(PLOT_DIR / "q33_heatmap_stunde_lichtverhaeltnis.png", dpi=200, bbox_inches="tight")
plt.close()

# =====================================================================
# Frage 34
# Plotte die Anzahl der Unfälle pro Monat als Liniendiagramm, getrennt
# nach 2020 und 2021. Sind die saisonalen Muster ähnlich?
# =====================================================================
q34 = pd.read_sql_query(
    f"""
    SELECT
        UJAHR,
        UMONAT,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    GROUP BY UJAHR, UMONAT
    ORDER BY UJAHR, UMONAT
    """,
    conn,
)
q34["monat"] = q34["UMONAT"].map(MONTH_LABELS)
q34_pivot = q34.pivot(index="UMONAT", columns="UJAHR", values="anzahl_unfaelle")
q34_similarity = pd.DataFrame()
if {2020, 2021}.issubset(set(q34_pivot.columns)):
    q34_similarity = pd.DataFrame(
        {
            "korrelation_monatsprofile": [q34_pivot[2020].corr(q34_pivot[2021])],
            "monat_peak_2020": [q34_pivot[2020].idxmax()],
            "monat_peak_2021": [q34_pivot[2021].idxmax()],
            "monat_tief_2020": [q34_pivot[2020].idxmin()],
            "monat_tief_2021": [q34_pivot[2021].idxmin()],
        }
    )
    q34_similarity["monat_peak_2020_label"] = q34_similarity["monat_peak_2020"].map(MONTH_LABELS)
    q34_similarity["monat_peak_2021_label"] = q34_similarity["monat_peak_2021"].map(MONTH_LABELS)
    q34_similarity["monat_tief_2020_label"] = q34_similarity["monat_tief_2020"].map(MONTH_LABELS)
    q34_similarity["monat_tief_2021_label"] = q34_similarity["monat_tief_2021"].map(MONTH_LABELS)

print("\nFrage 34")
print(q34)
print(q34_similarity)
q34.to_csv(CSV_DIR / "q34_unfaelle_pro_monat_jahr.csv", index=False)
q34_pivot.reset_index().to_csv(CSV_DIR / "q34_unfaelle_pro_monat_jahr_pivot.csv", index=False)
q34_similarity.to_csv(CSV_DIR / "q34_aehnlichkeit_saisonale_muster.csv", index=False)

plt.figure(figsize=(10, 6))
for year in sorted(q34["UJAHR"].unique()):
    q34_year = q34.loc[q34["UJAHR"] == year].sort_values("UMONAT")
    plt.plot(q34_year["UMONAT"], q34_year["anzahl_unfaelle"], marker="o", label=str(year))
plt.xticks(range(1, 13), [MONTH_LABELS[m] for m in range(1, 13)])
plt.xlabel("Monat")
plt.ylabel("Anzahl Unfälle")
plt.title("Frage 34 - Unfälle pro Monat in 2020 und 2021")
plt.legend()
plt.tight_layout()
plt.savefig(PLOT_DIR / "q34_liniendiagramm_monate_2020_2021.png", dpi=200, bbox_inches="tight")
plt.close()

# =====================================================================
# Frage 35
# Folgefrage zu 34: Zeige nur Unfälle mit Radbeteiligung.
# =====================================================================
q35 = pd.read_sql_query(
    f"""
    SELECT
        UJAHR,
        UMONAT,
        COUNT(*) AS anzahl_unfaelle
    FROM {TABLE_NAME}
    WHERE ISTRAD = 1
    GROUP BY UJAHR, UMONAT
    ORDER BY UJAHR, UMONAT
    """,
    conn,
)
q35["monat"] = q35["UMONAT"].map(MONTH_LABELS)
q35_pivot = q35.pivot(index="UMONAT", columns="UJAHR", values="anzahl_unfaelle")
q35_similarity = pd.DataFrame()
if {2020, 2021}.issubset(set(q35_pivot.columns)):
    q35_similarity = pd.DataFrame(
        {
            "korrelation_monatsprofile_rad": [q35_pivot[2020].corr(q35_pivot[2021])],
            "monat_peak_2020": [q35_pivot[2020].idxmax()],
            "monat_peak_2021": [q35_pivot[2021].idxmax()],
            "monat_tief_2020": [q35_pivot[2020].idxmin()],
            "monat_tief_2021": [q35_pivot[2021].idxmin()],
        }
    )
    q35_similarity["monat_peak_2020_label"] = q35_similarity["monat_peak_2020"].map(MONTH_LABELS)
    q35_similarity["monat_peak_2021_label"] = q35_similarity["monat_peak_2021"].map(MONTH_LABELS)
    q35_similarity["monat_tief_2020_label"] = q35_similarity["monat_tief_2020"].map(MONTH_LABELS)
    q35_similarity["monat_tief_2021_label"] = q35_similarity["monat_tief_2021"].map(MONTH_LABELS)

print("\nFrage 35")
print(q35)
print(q35_similarity)
q35.to_csv(CSV_DIR / "q35_radunfaelle_pro_monat_jahr.csv", index=False)
q35_pivot.reset_index().to_csv(CSV_DIR / "q35_radunfaelle_pro_monat_jahr_pivot.csv", index=False)
q35_similarity.to_csv(CSV_DIR / "q35_aehnlichkeit_saisonale_muster_rad.csv", index=False)

plt.figure(figsize=(10, 6))
for year in sorted(q35["UJAHR"].unique()):
    q35_year = q35.loc[q35["UJAHR"] == year].sort_values("UMONAT")
    plt.plot(q35_year["UMONAT"], q35_year["anzahl_unfaelle"], marker="o", label=str(year))
plt.xticks(range(1, 13), [MONTH_LABELS[m] for m in range(1, 13)])
plt.xlabel("Monat")
plt.ylabel("Anzahl Unfälle mit Radbeteiligung")
plt.title("Frage 35 - Radunfälle pro Monat in 2020 und 2021")
plt.legend()
plt.tight_layout()
plt.savefig(PLOT_DIR / "q35_liniendiagramm_radunfaelle_2020_2021.png", dpi=200, bbox_inches="tight")
plt.close()

conn.close()

print("\nAlle Referenzlösungen wurden ausgeführt.")
print(f"CSV-Ausgaben:  {CSV_DIR}")
print(f"Plot-Ausgaben: {PLOT_DIR}")
