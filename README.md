# Autonomous Product Management Studio

Autonomous Product Management Studio is a multi-agent PM workflow built with Python, CrewAI, and the OpenAI API.

It helps turn messy product inputs into structured outputs:

- problem briefs from raw feedback
- prioritized opportunities
- PRDs for top bets
- a weekly product report

You can run it either from the CLI or from the Streamlit UI.

## What It Does

The workflow reads product feedback and metrics, then runs four stages:

1. Research: cluster feedback into themes and problem briefs.
2. Prioritization: rank the best opportunities with a lightweight RICE-style structure.
3. PRD drafting: generate PRDs for the top opportunities.
4. Reporting: produce a concise weekly product report.

Generated artifacts are saved to `pm_copilot/outputs/`.

## Project Structure

```text
pm_copilot/
  agents/
    research_agent.py
    prioritization_agent.py
    prd_agent.py
    reporting_agent.py
  crew/
    orchestrator.py
  data/
    sample_feedback.txt
    sample_feedback.csv
    metrics.json
  docs/
    templates/
      prd_template.md
  outputs/
  utils/
    file_utils.py
  config.py
main.py
streamlit_app.py
requirements.txt
README.md
```

## Requirements

- Python 3.11 to 3.13
- An `OPENAI_API_KEY`

Python 3.14 is not supported by the current dependency set used in this project.

## Setup

### 1. Create a virtual environment

Windows PowerShell:

```powershell
py -3.13 -m venv .venv
```

macOS / Linux:

```bash
python3.13 -m venv .venv
```

### 2. Activate it

Windows PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

If PowerShell activation is blocked, use Command Prompt instead:

```cmd
.venv\Scripts\activate.bat
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Set your OpenAI API key

Windows PowerShell:

```powershell
$env:OPENAI_API_KEY="your_api_key_here"
```

macOS / Linux:

```bash
export OPENAI_API_KEY="your_api_key_here"
```

## Run the CLI

```bash
python main.py
```

Optional flags:

```bash
python main.py --feedback-file pm_copilot/data/sample_feedback.txt --metrics-file pm_copilot/data/metrics.json --top-n 2
```

Arguments:

- `--feedback-file`: optional `.txt` or `.csv` file
- `--metrics-file`: optional metrics JSON path
- `--top-n`: number of top opportunities to convert into PRDs

## Run the UI

```bash
streamlit run streamlit_app.py
```

The UI supports:

- rotating sample scenarios
- pasted raw notes and optional CSV feedback
- uploaded `.txt`, `.csv`, and `.json` files
- model, temperature, and verbosity controls
- viewing and downloading generated artifacts
- browsing recent saved runs

## Data Inputs

You can use the bundled samples in `pm_copilot/data/` or bring your own:

- `.txt` for interviews, tickets, call notes, or research summaries
- `.csv` for structured feedback rows
- `metrics.json` for KPI snapshots

If you omit `--feedback-file` in the CLI, the app reads all `.txt` and `.csv` files in `pm_copilot/data/`.

## Outputs

Typical generated files:

- `problem_briefs_*.md`
- `prioritized_opportunities_*.md`
- `prd_*.md`
- `weekly_report_*.md`
- `run_summary_*.json`

## Notes

- The internal package path remains `pm_copilot`.
- The workflow uses CrewAI agents defined directly in Python rather than YAML.
- Runtime settings such as model name and temperature are read from `pm_copilot/config.py`.
