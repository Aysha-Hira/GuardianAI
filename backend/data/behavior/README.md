# Behavior anomaly training data

## Normal clips

The Conv-LSTM autoencoder learns **normal** pedestrian surveillance motion only.
Anomalies are detected at runtime when reconstruction error exceeds a validation threshold.

### Option A — EPFL / mall test videos (recommended)

```bash
python scripts/download_test_cctv.py
python ml/behavior/train_convlstm_autoencoder.py
```

Clips are read from `test_videos/*.mp4`.

### Option B — Manual clips

Place fixed-camera MP4 files in `data/behavior/clips/`.

### Option C — Synthetic fallback

If no videos are present, the training script generates smooth synthetic motion clips
so the pipeline remains runnable for demos.

## UCSD Ped2 / Avenue

For paper-grade evaluation, download UCSD Ped2 or CUHK Avenue from their official pages
and extract short normal segments into `data/behavior/clips/`. There is no bundled mirror
in this repo due to size (~700 MB).

## Outputs

| File | Purpose |
|------|---------|
| `models/convlstm_autoencoder.pt` | Trained weights |
| `models/convlstm_threshold.json` | p95 validation MSE threshold |
| `models/convlstm_metrics.json` | Training summary |

## Runtime

Set `ENABLE_CONVLSTM=1` (default). The engine scores every N frames once a 12-frame
buffer is full; two consecutive high-score windows trigger a `behavior_anomaly` alert.
