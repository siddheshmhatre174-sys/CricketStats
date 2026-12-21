import logging
import os
import secrets
import tempfile
from pathlib import Path

import pandas as pd
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename

from data_analyzer import IPLDataAnalyzer

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "data"
ALLOWED_EXTENSIONS = {".csv"}
MAX_UPLOAD_BYTES = 100 * 1024 * 1024

logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SESSION_SECRET") or secrets.token_hex(32),
    UPLOAD_FOLDER=str(UPLOAD_FOLDER),
    MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES,
)

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
analyzer = IPLDataAnalyzer()

DATA_FILES = {
    "matches_file": ("ipl_matches.csv", {"match_id", "season", "date", "team1", "team2", "winner", "venue", "toss_winner", "toss_decision", "result"}),
    "players_file": ("ipl_player_stats.csv", {"player", "season", "batting_runs", "batting_balls", "strike_rate", "bowling_wickets", "bowling_runs", "economy"}),
    "deliveries_file": ("ipl_deliveries.csv", {"match_id", "season", "runs_total", "runs_batter"}),
}


def load_default_data():
    paths = [UPLOAD_FOLDER / filename for filename, _ in DATA_FILES.values()]
    if all(path.is_file() for path in paths):
        try:
            analyzer.load_data(*[str(path) for path in paths])
            logging.info("Loaded bundled IPL datasets")
        except Exception:
            logging.exception("Bundled IPL datasets could not be loaded")


def allowed_file(filename):
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def validate_csv(path, required_columns, label):
    try:
        columns = set(pd.read_csv(path, nrows=0).columns)
    except Exception as exc:
        raise ValueError(f"{label} is not a readable CSV file.") from exc
    missing = required_columns - columns
    if missing:
        raise ValueError(f"{label} is missing required columns: {', '.join(sorted(missing))}")


load_default_data()


@app.route("/")
def index():
    return render_template("index.html", data_status=analyzer.get_data_status())


@app.route("/upload", methods=["POST"])
def upload_files():
    staged_paths = {}
    try:
        uploads = {}
        for field, (filename, required_columns) in DATA_FILES.items():
            uploaded = request.files.get(field)
            if uploaded is None or not uploaded.filename:
                flash("Please select all three CSV files.", "error")
                return redirect(url_for("index"))
            if not allowed_file(uploaded.filename):
                flash("Only CSV files are allowed.", "error")
                return redirect(url_for("index"))
            uploads[field] = (filename, required_columns, uploaded)

        # Stage and validate every file before replacing any existing dataset.
        with tempfile.TemporaryDirectory(prefix="cricketstats-upload-") as temp_dir:
            temp_dir = Path(temp_dir)
            for field, (filename, required_columns, uploaded) in uploads.items():
                staged = temp_dir / secure_filename(filename)
                uploaded.save(staged)
                validate_csv(staged, required_columns, filename)
                staged_paths[filename] = staged

            # Load staged data first. Keep the currently active analyzer if validation/loading fails.
            candidate = IPLDataAnalyzer()
            candidate.load_data(
                str(staged_paths["ipl_matches.csv"]),
                str(staged_paths["ipl_player_stats.csv"]),
                str(staged_paths["ipl_deliveries.csv"]),
            )
            for filename, staged in staged_paths.items():
                staged.replace(UPLOAD_FOLDER / filename)
            analyzer.__dict__.update(candidate.__dict__)

        flash("Files uploaded and data loaded successfully.", "success")
        return redirect(url_for("overview"))
    except Exception:
        logging.exception("Dataset upload failed")
        flash("Upload failed. Please check that all three files are valid IPL CSV datasets.", "error")
        return redirect(url_for("index"))


def require_data():
    return analyzer.data_loaded


@app.route("/overview")
def overview():
    if not require_data():
        flash("Please upload data files first.", "error")
        return redirect(url_for("index"))
    return render_template("overview.html", data=analyzer.get_overview_stats())


@app.route("/team_analysis")
def team_analysis():
    if not require_data():
        flash("Please upload data files first.", "error")
        return redirect(url_for("index"))
    return render_template("team_analysis.html", data=analyzer.get_team_analysis())


@app.route("/player_analysis")
def player_analysis():
    if not require_data():
        flash("Please upload data files first.", "error")
        return redirect(url_for("index"))
    return render_template("player_analysis.html", data=analyzer.get_player_analysis())


@app.route("/match_insights")
def match_insights():
    if not require_data():
        flash("Please upload data files first.", "error")
        return redirect(url_for("index"))
    return render_template("match_insights.html", data=analyzer.get_match_insights())


@app.route("/trends")
def trends():
    if not require_data():
        flash("Please upload data files first.", "error")
        return redirect(url_for("index"))
    return render_template("trends.html", data=analyzer.get_trends_analysis())


@app.route("/venue_analysis")
def venue_analysis():
    if not require_data():
        flash("Please upload data files first.", "error")
        return redirect(url_for("index"))
    return render_template("venue_analysis.html", data=analyzer.get_venue_analysis())


@app.route("/api/player_comparison")
def api_player_comparison():
    if not require_data():
        return jsonify({"error": "Data not loaded"}), 503
    players = request.args.getlist("players[]")
    if len(players) < 2:
        return jsonify({"error": "Select at least two players."}), 400
    return jsonify(analyzer.get_player_comparison(players))


@app.route("/api/team_head_to_head")
def api_team_head_to_head():
    if not require_data():
        return jsonify({"error": "Data not loaded"}), 503
    team1 = request.args.get("team1", "").strip()
    team2 = request.args.get("team2", "").strip()
    if not team1 or not team2:
        return jsonify({"error": "Both teams must be specified."}), 400
    if team1 == team2:
        return jsonify({"error": "Please select two different teams."}), 400
    return jsonify(analyzer.get_team_head_to_head(team1, team2))


@app.errorhandler(413)
def request_entity_too_large(_error):
    flash("Upload is too large. The combined request limit is 100 MB.", "error")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(
        host=os.environ.get("HOST", "0.0.0.0"),
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "").lower() in {"1", "true", "yes"},
    )
