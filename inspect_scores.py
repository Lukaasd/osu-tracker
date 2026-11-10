import json
from pathlib import Path


project_dir = Path(__file__).resolve().parent
scores_dir = project_dir / "data" / "raw" / "scores"

files = sorted(scores_dir.rglob("*_best_*.json"))

if not files:
    raise SystemExit("No se encontraron archivos de mejores jugadas.")

latest_file = files[-1]

with latest_file.open(encoding="utf-8") as file:
    scores = json.load(file)

if not scores:
    raise SystemExit("El archivo no contiene jugadas.")

first_score = scores[0]

print(f"Archivo: {latest_file.name}")
print(f"Jugadas: {len(scores)}")

print("\nBEATMAP")
print(json.dumps(first_score.get("beatmap"), ensure_ascii=False, indent=2))

print("\nBEATMAPSET")
print(json.dumps(first_score.get("beatmapset"), ensure_ascii=False, indent=2))

score_fields = (
    "id",
    "legacy_score_id",
    "user_id",
    "mode",
    "ruleset_id",
    "pp",
    "accuracy",
    "score",
    "total_score",
    "max_combo",
    "rank",
    "passed",
    "created_at",
    "ended_at",
    "mods",
    "statistics",
)

print("\nDATOS DE LA PRIMERA JUGADA")

for field in score_fields:
    if field in first_score:
        value = json.dumps(
            first_score[field],
            ensure_ascii=False,
        )
        print(f"{field}: {value}")
    else:
        print(f"{field}: <campo ausente>")