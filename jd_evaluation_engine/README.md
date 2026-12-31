# JD Intelligence Engine

An integrated Streamlit application that evaluates job descriptions, separates stated facts from inferences, matches a candidate profile, extracts ATS keywords, compares opportunities and exports PDF/Markdown reports.

## Included roadmap stages

1. **Foundation:** Streamlit dashboard, navigation, session state and sample data.
2. **JD Intelligence:** Metadata extraction, responsibilities, skills, missing-information detection and evidence table.
3. **AI Evaluation:** Exactly five role-explanation lines, likely workday, hidden expectations, ideal candidate and cautious inference labels. Rule-based mode works without a key; optional OpenAI mode is enabled with an API key.
4. **Candidate Matching:** Editable candidate profile, strong/partial/missing skills, heuristic score and preparation priorities.
5. **ATS Intelligence:** Technical skills, tools, security concepts, certifications and experience keywords.
6. **JD Comparison:** Compare two or more JDs; unknown fields remain “Not specified”; export CSV.
7. **Reports:** Download PDF and Markdown reports.
8. **Competition Demo:** BlueBricks sample, eSecurify sample and judge walkthrough.

## Windows 11 setup

Use Python 3.11 or 3.12 (recommended). Open PowerShell in the project directory:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
streamlit run app.py
```

Open the local URL printed by Streamlit (normally http://localhost:8501).

If PowerShell blocks activation, run this once in the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.venv\Scripts\Activate.ps1
```

## Optional AI configuration

The application works without an API key using its rule-based demo engine. To enable OpenAI-assisted interpretation, edit `.env`:

```text
OPENAI_API_KEY=your_api_key_here
OPENAI_MODEL=gpt-4o-mini
```

Restart Streamlit after changing `.env`. Never commit or share `.env`. API usage may incur charges. When the provider fails, the app falls back to the deterministic engine and indicates the fallback.

## Tests

```powershell
python -m pytest -q
```

## Competition walkthrough

1. Open **Competition Demo** and run the BlueBricks end-to-end demo.
2. In **Analyze a JD**, review extracted details and missing salary/team fields.
3. Explain the five-line role summary and the separate confirmed/inferred workflow.
4. Open **Candidate Profile**, verify or edit profile evidence, then evaluate the candidate.
5. Open **Compare JDs** and compare BlueBricks with eSecurify.
6. Open **Reports** and download the PDF.

## Accuracy and limitations

- “Not specified” means the parser did not find the information; it does not mean the benefit or detail does not exist.
- The parser is a transparent heuristic and can miss unusual wording. Review all extracted fields.
- Hidden expectations and daily workflows are labelled as inferences unless directly stated in the JD.
- Candidate matching is a keyword-overlap heuristic, not a validated hiring probability or guarantee of eligibility. It can miss synonyms and cannot verify claimed experience.
- LLM analysis may produce mistakes. Validate it against the JD and ask recruiters about missing details.
- Do not add sensitive personal information to a profile unless necessary. The default profile is editable example data.
