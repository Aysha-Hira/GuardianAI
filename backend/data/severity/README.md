# Severity training dataset (Stage 3)

This file documents **`data/severity_training.csv`**, used to train the Random Forest alert severity model.

## Label type

**Expert-labeled prototype dataset** — not mined from production incidents.

Labels were assigned using explicit security-operator rules applied to realistic Guardian AI scenarios (restricted zone entry, loitering, watchlist match). This supports reproducible capstone training and evaluation; it is **not** a claim of real-world operational accuracy.

## Features

| Column | Description |
|--------|-------------|
| `event_type` | `restricted_entry`, `loitering`, `watchlist_match` |
| `zone_duration_seconds` | Time inside zone (loitering duration; 0 for entry/watchlist) |
| `watchlist_match` | 1 if identity matched local watchlist |
| `watchlist_risk_level` | `none`, `low`, `medium`, `high`, `critical` |
| `face_match_distance` | DeepFace cosine distance (0 when N/A) |
| `people_count` | Active people count on channel at alert time |
| `hour_of_day` | 0–23 local hour |
| `detection_confidence` | YOLO/track confidence |
| `track_duration_seconds` | Track visible duration |
| `source_type` | `webcam` or `video` |
| `restricted_entry` | Binary helper |
| `loitering_detected` | Binary helper |
| `severity` | Label: `low`, `medium`, `high`, `critical` |

## Labeling rules (summary)

- **Restricted entry** → typically **HIGH**; **CRITICAL** when many people present at night.
- **Loitering** → **LOW/MEDIUM** for brief stays; **HIGH** for long duration or groups.
- **Watchlist match** → driven by enrolled **risk level**; strong matches on **critical** identities → **CRITICAL**.
- Combined high-risk scenarios (watchlist + zone context) labeled **CRITICAL**.

## Train the model

```bash
cd Guardian-AI   # the project root
source .venv/bin/activate
pip install scikit-learn joblib pandas
python ml/severity/train_random_forest.py
```

Artifacts:

- `models/severity_random_forest.joblib`
- `models/severity_metrics.json`

## Runtime

Set `ENABLE_RF_SEVERITY=1` (default). If the model is missing or fails to load, Guardian AI falls back to rule-based severity in `alerts/severity.py`.
