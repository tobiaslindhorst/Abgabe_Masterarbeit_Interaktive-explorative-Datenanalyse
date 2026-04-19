# Interaktive explorative Datenanalyse – agentenbasierter Workflow

Dieses Repository enthält den Prototypen und die begleitenden Auswertungsartefakte zur Masterarbeit **„Interaktive explorative Datenanalyse: Implementierung und Evaluation eines agentenbasierten Workflows“**.

Der Prototyp verarbeitet natürlichsprachige Analysefragen zu Berliner Verkehrsunfalldaten, erzeugt dafür SQL-Abfragen, führt diese gegen eine lokale SQLite-Datenbank aus und kann bei Bedarf zusätzliche Python-basierte Analyseschritte oder Visualisierungen generieren. Die Orchestrierung erfolgt als agentischer Workflow auf Basis von **LangGraph**. Für die Modellanbindung wird **LangChain** mit der **OpenAI API** (standardmäßig `gpt-5.4-mini`) oder alternativ Gemini verwendet.

## Ziel des Projekts

Das System dient **nicht** als produktives Analysewerkzeug, sondern als **experimentelle Ausführungsumgebung** für drei Workflow-Varianten:

1. **Einmalgenerierung**  
   Eine Anfrage wird in einem Durchlauf verarbeitet.

2. **Human-in-the-Loop**  
   Nach einer ersten Antwort kann eine zusätzliche Nutzernachricht in denselben Chatkontext eingegeben werden.

3. **Selbstkorrigierende Feedbackschleife**  
   Generierte SQL- und Python-Artefakte können vor der Ausführung validiert und innerhalb begrenzter Retry-Schleifen überarbeitet werden.

Zusätzlich werden Laufzeiten, Zwischenartefakte und Endergebnisse zur späteren Auswertung protokolliert.

---

## Architekturüberblick

Der Prototyp besteht aus vier zentralen Komponenten:

- **Frontend**  
  Ein leichtgewichtiges Browser-Frontend (`frontend/`) für die Eingabe von Fragen und die Anzeige von Antworten, SQL, Python-Code und ggf. Visualisierungen.

- **FastAPI-Backend**  
  Das Backend (`backend/main.py`) stellt die HTTP-Schnittstelle bereit, initialisiert die Datenbank und ruft den agentischen Workflow auf.

- **Agentischer Workflow mit LangGraph**  
  Der Workflow ist in `backend/graph/` implementiert und zerlegt die Verarbeitung in spezialisierte Knoten, z. B.:
  - Kontextualisierung der Frage
  - Machbarkeitsprüfung
  - Strategiewahl
  - SQL-Generierung
  - SQL-Validierung
  - SQL-Ausführung
  - Python-Generierung
  - Python-Validierung
  - Python-Ausführung
  - finale Antworterzeugung

- **Datenhaltung und Logging**
  - **SQLite** für die eigentlichen Analysedaten
  - **MongoDB** (optional) für Logging und Experimentprotokolle

---

## Projektstruktur

```text
.
├── backend/
│   ├── main.py
│   ├── graph/
│   │   ├── workflow.py
│   │   ├── state.py
│   │   ├── schemas.py
│   │   ├── nodes/
│   │   └── prompts/
│   ├── tests/
│   └── utils/
├── frontend/
├── Dokumentation/
│   ├── Anhang/
│   ├── Bewertung/
│   ├── Evaluation/
│   └── Musterlösung/
├── requirements.txt
└── pytest.ini
```

### Wichtige Verzeichnisse

#### `backend/`
Enthält die eigentliche Anwendung.

- `main.py`  
  FastAPI-App, API-Endpunkte, Frontend-Mounting, Graph-Aufruf

- `graph/`  
  Definition des agentischen Workflows

- `graph/nodes/`  
  Implementierung der einzelnen Agenten- und Tool-Knoten

- `graph/prompts/`  
  Promptvorlagen für die einzelnen Agenten

- `utils/db_utils.py`  
  Initialisierung der SQLite-Datenbank und SQL-Ausführung

- `utils/df_utils.py`  
  Hilfsfunktionen für DataFrame-Transformation und Profiling

- `utils/llm_factory.py`  
  Anbindung von OpenAI bzw. Gemini über LangChain

- `utils/mongo_logger.py`  
  Logging in MongoDB

#### `frontend/`
Statische Weboberfläche, die vom FastAPI-Backend ausgeliefert wird.

#### `Dokumentation/`
Begleitende Artefakte zur Arbeit:

- `Anhang/`  
  Exportskripte und LaTeX-Exporte der Experimentprotokolle

- `Bewertung/`  
  Bewertungsdateien der Experimentdurchläufe

- `Evaluation/`  
  Notebooks und CSV-Dateien für die Auswertung

- `Musterlösung/`  
  Referenzlösungen und erwartete Ergebnisdateien

---

## Voraussetzungen

- Python **3.12**
- `pip`
- optional:
  - MongoDB Atlas / MongoDB-Instanz für Logging
  - OpenAI API Key
  - Google API Key für Gemini

Die im Repository angegebene Python-Version ist:

```text
3.12.7
```

---

## Installation

### 1. Repository klonen

```bash
git clone <REPO-URL>
cd tobiaslindhorst-konzept_ma
```

### 2. Virtuelle Umgebung anlegen

```bash
python -m venv .venv
source .venv/bin/activate      # macOS / Linux
# .venv\Scripts\activate       # Windows
```

### 3. Abhängigkeiten installieren

```bash
pip install -r requirements.txt
```

---

## Konfiguration

Lege im Projekt eine `.env`-Datei an. Benötigt werden mindestens die Zugangsdaten für das gewünschte Sprachmodell.

### Beispiel `.env`

```env
OPENAI_API_KEY=your_openai_key
GOOGLE_API_KEY=your_google_key
MONGO_URI=your_mongodb_uri
```

### Hinweise

- **OpenAI** wird standardmäßig verwendet.
- **Gemini** ist optional.
- **MongoDB** ist optional. Wenn `MONGO_URI` fehlt, läuft der Prototyp weiterhin, aber ohne persistentes Logging.

---

## Datenbasis

Beim Start wird die SQLite-Datenbank automatisch initialisiert.  
Dafür erwartet das Backend die CSV-Datei unter:

```text
backend/data/berlin_accidents_2020_2021.csv
```

Die Datenbank wird automatisch unter folgendem Pfad angelegt:

```text
backend/data/database.db
```

### Verhalten beim Start

- Falls die Tabelle `accidents` noch nicht existiert, wird die CSV-Datei eingelesen.
- Die Spaltennamen werden vereinheitlicht (Großschreibung).
- Die Daten werden in SQLite importiert.
- Falls die CSV-Datei fehlt, startet die Anwendung zwar, die Datenbank bleibt jedoch leer.

> Hinweis: Die Datendatei ist in dieser Repository-Struktur nicht zwingend enthalten und muss ggf. separat bereitgestellt werden.

---

## Start der Anwendung

### Entwicklungsstart

```bash
python backend/main.py
```

oder alternativ:

```bash
uvicorn backend.main:app --reload
```

Die Anwendung ist anschließend standardmäßig unter folgendem Endpunkt erreichbar:

```text
http://127.0.0.1:8000
```

Da das Frontend direkt als statische Datei ausgeliefert wird, kann die Oberfläche ebenfalls unter dieser Adresse geöffnet werden.

---

## API-Überblick

### `POST /chat`

Startet einen neuen Verarbeitungslauf.

#### Beispiel-Request

```json
{
  "message": "Wie viele Unfälle wurden insgesamt in den Jahren 2020 und 2021 erfasst?",
  "provider": "openai",
  "thread_id": "exp1_q1_run1",
  "use_correction": false,
  "require_review": false,
  "experiment_phase": 1,
  "question_id": 1,
  "run_number": 1
}
```

#### Wichtige Parameter

- `message`  
  Nutzereingabe in natürlicher Sprache

- `provider`  
  `"openai"` oder `"gemini"`

- `thread_id`  
  Eindeutige ID für den Gesprächsverlauf

- `use_correction`  
  Aktiviert interne Validierungs- und Korrekturschleifen

- `experiment_phase`  
  Kennzeichnung des Experiments

- `question_id`  
  Kennzeichnung der Frage

- `run_number`  
  Kennzeichnung des Durchlaufs


## Workflow-Logik

Der agentische Workflow ist in `backend/graph/workflow.py` definiert.

### Vereinfachter Ablauf

1. **Frage kontextualisieren**
2. **Machbarkeit prüfen**
3. **Strategie wählen**
   - `sql_aggregation`
   - `python_analysis`
4. **SQL generieren**
5. optional: **SQL validieren**
6. **SQL ausführen**
7. optional: **Python-Code generieren**
8. optional: **Python-Code validieren**
9. **Python ausführen**
10. **finale Antwort formulieren**

### Validierung und Korrektur

Wenn `use_correction=True` gesetzt ist:

- SQL wird vor der Ausführung validiert
- Python-Code wird vor der Ausführung validiert
- bei Fehlern sind 3 Retry-Schleifen möglich

## Modellanbindung

Die Modellanbindung erfolgt in `backend/utils/llm_factory.py`.

### Aktueller Standard

- **OpenAI via LangChain / OpenAI API**
- Modell: `gpt-5.4-mini`

### Optional

- Gemini via `ChatGoogleGenerativeAI`

## Tests

Die Tests liegen unter:

```text
backend/tests/
```

Ausgeführt werden sie mit:

```bash
pytest
```

## Logging und Export

### MongoDB-Logging

Wenn `MONGO_URI` gesetzt ist, werden unter anderem folgende Informationen gespeichert:

- Eingabefrage
- interpretierte Frage
- Strategiewahl
- SQL
- SQL-Validität
- SQL-Retries
- Python-Code
- Python-Validität
- Python-Retries
- finale Antwort
- Laufzeit
- Trace des Graphen

### LaTeX-Export

Unter `Dokumentation/Anhang/export_logs.py` befindet sich ein Exportskript, das geloggte Experimente in LaTeX-kompatible Artefakte für den Anhang überführt.

---

## Begleitende Auswertungen

Das Repository enthält zusätzlich Materialien für die empirische Auswertung:

- `Dokumentation/Evaluation/evaluation.ipynb`
- CSV-Dateien mit aggregierten Ergebnissen
- Bewertungsdateien der Durchläufe
- Musterlösungen für die Referenzfragen

Diese Artefakte dienen der Nachvollziehbarkeit der Experimente und der Ergebnisanalyse im Rahmen der Arbeit.

---

## Bekannte Einschränkungen

- Der Prototyp ist auf **eine zentrale Tabelle** (`accidents`) ausgelegt.
- Der Datenzugriff ist auf **lesende SQL-Abfragen** (`SELECT`, `WITH`) beschränkt.
- Python-Code wird kontrolliert, aber nicht in einer vollständig isolierten Sandbox ausgeführt.
- Das System ist für **experimentelle Reproduzierbarkeit**, nicht für Produktivbetrieb ausgelegt.
- Einige Bestandteile des Repositories dienen primär der Dokumentation und Auswertung der Arbeit.

---

## Lizenz und Nutzungshinweise
Der Quellcode in diesem Repository ist unter der MIT-Lizenz lizenziert. Weitere Details hierzu sind der Datei LICENSE zu entnehmen. Das Projekt entstand im Rahmen einer wissenschaftlichen Masterarbeit und ist primär für experimentelle sowie evaluative Zwecke konzipiert.

Es wird ausdrücklich darauf hingewiesen, dass sich die MIT-Lizenz ausschließlich auf den hier entwickelten Quellcode bezieht. Bei einer Weiterverwendung, Modifikation oder Überführung des Systems in einen produktiven Kontext obliegt es der anwendenden Person, folgende Aspekte eigenverantwortlich zu prüfen:

- Datensätze: Die Lizenzen und rechtlichen Rahmenbedingungen der zugrunde liegenden Rohdaten (Berliner Verkehrsunfallstatistik).

- Modellanbieter: Die spezifischen Nutzungsbedingungen (Terms of Service) und Datenverarbeitungsrichtlinien der integrierten LLM-Provider (z. B. OpenAI, Google).

- Produktivbetrieb: Die Einhaltung geltender Datenschutz- und Sicherheitsanforderungen, da das System im akademischen Kontext als Proof of Concept (PoC) entwickelt wurde.