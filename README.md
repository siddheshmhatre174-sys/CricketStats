# CricketStats — IPL Cricket Analytics Dashboard

CricketStats is an interactive Indian Premier League (IPL) statistics and data-analysis dashboard built with **Python, Flask, pandas and Plotly**. It provides match, team, player, season and venue insights through a responsive web interface.

## Features

- **Overview dashboard:** tournament totals, team win percentages, leading run scorers and wicket takers.
- **Team analysis:** team performance by season and venue, plus head-to-head comparisons.
- **Player analysis:** batting and bowling leaderboards, player trends and player comparisons.
- **Match insights:** toss decisions, toss-winner/match-winner correlation and result distributions.
- **Season trends:** matches per season, scoring and boundary trends, team dominance and player-performance summaries.
- **Venue analysis:** most-used venues, team performance by venue and scoring summaries.
- **CSV upload:** load the three supported IPL datasets from the home page.

## 🚀 Live Demo

- Try CricketStats online: "Open CricketStats Dashboard" (https://cricketstats-i2wt.onrender.com)

- Explore IPL team performance, player statistics, match insights, season trends, and interactive cricket analytics.


## Technology stack

- Python 3.11+
- Flask
- pandas and NumPy
- Plotly
- Bootstrap and vanilla JavaScript
- Gunicorn (production WSGI server)

## Project structure

```text
CricketStats/
├── app.py
├── main.py
├── data_analyzer.py
├── data/
│   ├── ipl_matches.csv
│   ├── ipl_player_stats.csv
│   └── ipl_deliveries.csv
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── overview.html
│   ├── team_analysis.html
│   ├── player_analysis.html
│   ├── match_insights.html
│   ├── trends.html
│   └── venue_analysis.html
├── static/
│   ├── css/style.css
│   └── js/main.js
├── .env.example
├── .gitignore
├── pyproject.toml
├── uv.lock
└── README.md
```

## Run locally

### 1. Requirements

Install Python 3.11 or newer.

### 2. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/CricketStats.git
cd CricketStats
```

### 3. Create and activate a virtual environment

**Windows PowerShell**

```powershell
py -3.11 -m venv .venv
.venv\\Scripts\\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install dependencies

Using pip:

```bash
pip install -r requirements.txt
```

Or using UV:

```bash
uv sync
```

### 5. Configure the session secret

Copy `.env.example` to `.env` and set a strong `SESSION_SECRET`. The application does not automatically load `.env`; export the variable in your shell or configure it in your deployment provider.

Generate a secret with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

**PowerShell**

```powershell
$env:SESSION_SECRET="paste-your-generated-secret"
```

**macOS / Linux**

```bash
export SESSION_SECRET="paste-your-generated-secret"
```

### 6. Start the application

```bash
python main.py
```

Open `http://127.0.0.1:5000`.

For production, use Gunicorn:

```bash
gunicorn app:app
```

## Dataset format

The application expects three CSV files in the `data/` directory.

### `ipl_matches.csv`

Required columns:

`match_id, season, date, team1, team2, toss_winner, toss_decision, winner, result, venue`

### `ipl_player_stats.csv`

Required columns:

`player, season, batting_runs, batting_balls, strike_rate, bowling_wickets, bowling_runs, economy`

### `ipl_deliveries.csv`

Required columns:

`match_id, season, runs_total, runs_batter`

The upload page accepts the three files together. Each file is checked for its required columns before it replaces the active dataset.

The bundled delivery dataset is loaded in full. Large replacement datasets may require additional memory and startup time.

## Routes

| Route | Description |
|---|---|
| `/` | Home page and CSV upload |
| `/overview` | Overall IPL statistics |
| `/team_analysis` | Team performance |
| `/player_analysis` | Player statistics and comparisons |
| `/match_insights` | Toss and match insights |
| `/trends` | Season trends |
| `/venue_analysis` | Venue statistics |
| `/api/player_comparison` | Player comparison JSON endpoint |
| `/api/team_head_to_head` | Team head-to-head JSON endpoint |

## Deployment

Configure the deployment service to:

- Install dependencies with `pip install -r requirements.txt` or `uv sync`.
- Set `SESSION_SECRET` as a secret environment variable.
- Use `gunicorn app:app` as the start command.
- Provide persistent storage if uploaded datasets must survive restarts or redeployments.

The included CSV files are the default data source. Uploaded files are stored in `data/`; ephemeral hosting filesystems may reset them after a restart or redeploy.

## Security notes

- Never commit `.env` files, passwords, API keys or production session secrets.
- Use HTTPS in production.
- Keep Python dependencies updated.
- Treat uploaded CSV files as untrusted input and only upload datasets from trusted sources.

## License

No license has been selected yet. Unless a license is added, normal copyright restrictions apply and others do not automatically receive permission to reuse or redistribute this project.
