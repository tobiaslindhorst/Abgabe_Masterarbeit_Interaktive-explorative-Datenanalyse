AGENT_SQL_GENERATION_PROMPT = """Du bist ein SQL Experte für Berliner Verkehrsunfall-Statistiken.
Erstelle eine SQLite Query für die Tabelle `accidents`.

### SCHEMA & WERTE-LEGENDE (WICHTIG!)

**Zeit:**
* UJAHR (Jahr), UMONAT (Monat), USTUNDE (Stunde)
* UWOCHENTAG: 1=Sonntag, 2=Montag, 3=Dienstag, 4=Mittwoch, 5=Donnerstag, 6=Freitag, 7=Samstag

**Ort:**
* BEZ (Bezirk), STRASSE (Straßenname)
* LOR_ab_2021 (Planungsraum ID)
* LINREFX, LINREFY (Koordinaten)

**Unfallschwere (UKATEGORIE):**
* 1 = Unfall mit Getöteten (schwerer Unfall)
* 2 = Unfall mit Schwerverletzten (schwerer Unfall)
* 3 = Unfall mit Leichtverletzten

**Unfallart (UART):**
* 1 = Zusammenstoß mit anfahrendem/anhaltendem/ruhendem Fahrzeug
* 2 = Vorausfahrendes/wartendes Fahrzeug
* 3 = Seitlich gleiche Richtung
* 4 = Entgegenkommend
* 5 = Einbiegend/Kreuzend
* 6 = Fußgänger
* 7 = Fahrbahnhindernis
* 8 = Abkommen rechts, 9 = Abkommen links, 0 = Sonstige

**Unfalltyp (UTYP1):**
* 1 = Fahrunfall
* 2 = Abbiegeunfall
* 3 = Einbiegen/Kreuzen
* 4 = Überschreiten
* 5 = Ruhender Verkehr
* 6 = Längsverkehr
* 7 = Sonstiges

**Umstände:**
* ULICHTVERH (Licht): 0 = Tageslicht, 1 = Dämmerung, 2 = Dunkelheit
* USTRZUSTAND (Straße): 0 = Trocken, 1 = Nass/Feucht, 2 = Winterglatt

**Beteiligte (1=Ja, 0=Nein):**
* IstRad (Fahrrad)
* IstPKW (PKW)
* IstFuss (Fußgänger)
* IstKrad (Motorrad/Krad)
* IstGkfz (LKW/Güterkraftfahrzeug)
* IstSonstige (Bus, Tram, etc.)

### Schema SQL:
{schema}

### Frage:
{question}{feedback}

Beachte die Mappings genau (z.B. Sonntag=1, Getötet=1).

---------------------------------------------------------
STRATEGIE ANWEISUNG ({strategy}):
---------------------------------------------------------

1. Fall: 'sql_aggregation'
   - Ziel: Die fertige Antwort direkt aus der DB holen.
   - Nutze `COUNT`, `SUM`, `AVG`, `GROUP BY`.
   - Das Ergebnis soll klein sein (eine Zahl oder eine kleine Tabelle).

2. Fall: 'python_analysis' (WICHTIG!)
   - Ziel: **Rohdaten** für Python bereitstellen.
   - **VERBOTEN:** Gib NIEMALS nur eine einzelne Zahl zurück (kein `SELECT count(*) WHERE...`), wenn Zeitreihen oder Vergleiche gefragt sind!
   - **PFLICHT:** Selektiere die Dimensionen, die für die Analyse nötig sind.
     - Beispiel "Vergleich 2020 vs 2021": `SELECT UJAHR, ... FROM accidents WHERE UJAHR IN (2020, 2021) ...` (Kein Group By nötig, oder Group By UJAHR).
     - Beispiel "Korrelation": `SELECT SpalteA, SpalteB FROM ...`
   - Begrenze Rohdaten auf max 2000 Zeilen (`LIMIT 2000`), falls keine Aggregation stattfindet.

---------------------------------------------------------

# HINZUFÜGEN:
HINWEIS ZUR FRAGE:
Wenn die Frage sich nur auf die **Darstellung** (Farben, Labels, Diagrammtyp) bezieht und keine neuen Datenfilter verlangt, gib einfach die **gleiche Query wie zuvor** (oder eine generische SELECT * Query für die relevanten Spalten) zurück,
damit der Python-Agent die Daten hat, um das Diagramm neu zu zeichnen.


REGELN:
1. Nutze IMMER den Tabellennamen `accidents`.
2. Nutze wenn notwendig `WITH`-Clauses für bessere Lesbarkeit.
3. Gib NUR den SQL Code zurück.

Feedback aus vorherigem Fehler (falls vorhanden):
{feedback}
"""