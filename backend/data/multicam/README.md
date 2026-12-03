# Multi-Camera Re-ID Development Subset

Isolated dataset storage for the offline cross-camera person re-identification experiment.
Does **not** replace `uploads/` or live webcam footage.

## Recommended dataset: CITIC-MTMC

| Field | Value |
|-------|-------|
| Name | [CITIC-MTMC](https://github.com/GTEC-UDC/citic-mtmc-dataset) |
| License | **CC BY-NC-SA 4.0** (academic / non-commercial) |
| Cameras | 5 indoor CCTV feeds (HallWide, HallSeg, PF, PC, Showroom) |
| Ground truth | Global person IDs via indoor waypoint system (`capture*_gt.mot.txt`) |
| Download | Zenodo DOI [10.5281/zenodo.17512043](https://doi.org/10.5281/zenodo.17512043) (~727 MB zip) |

### Why not DukeMTMC / AI City 2019?

- **DukeMTMC** — discontinued (privacy); do not use.
- **AI City 2019 CityFlow** — no longer hosted on the official portal; vehicle-focused anyway.
- **WILDTRACK** — excellent pedestrian multi-cam data but ~8 GB per camera on Academic Torrents.

### Development subset (2 cameras)

For the capstone experiment we use **capture1** entrance hall views by default:

| Folder slot | Source file | Camera |
|-------------|-------------|--------|
| `raw/camera_01/` | `capture1/HallWide.mp4` | Wide hall view |
| `raw/camera_02/` | `capture1/HallSeg.mp4` | Segmented hall view |

Both cameras cover the same indoor area; people appear across both feeds.

### Multi-person presets (capture 2 / 3)

CITIC records **two people** walking overlapping routes in capture 2 and 3. Use these for multi-person Re-ID testing:

```bash
# Hall multi-person (recommended)
python scripts/download_multicam_dataset.py --preset capture2_hall

# Or from the Multi-Cam Re-ID tab → Dataset preset → Hall — Capture 2
```

| Preset ID | Cameras | People |
|-----------|---------|--------|
| `capture1_hall` | HallWide + HallSeg (capture 1) | Often 1 visible |
| `capture2_hall` | HallWide + HallSeg (capture 2) | 2+ people |
| `capture3_hall` | HallWide + HallSeg (capture 3) | 2+ people |
| `capture2_passage` | PF + PC passageways (capture 2) | 2+ people |

Presets are cached under `data/multicam/raw/presets/` and copied into the active `camera_01/` / `camera_02/` slots.

## Automatic download

```bash
python scripts/download_multicam_dataset.py
```

Extracts only `capture1/HallWide.mp4`, `capture1/HallSeg.mp4`, and ground-truth files.

## Manual download

1. Download: https://zenodo.org/records/17512043/files/GTEC-UDC/citic-mtmc-dataset-v2025-11-03_lfs.zip
2. Unzip and copy:
   - `capture1/HallWide.mp4` → `data/multicam/raw/camera_01/video.mp4`
   - `capture1/HallSeg.mp4` → `data/multicam/raw/camera_02/video.mp4`
   - `capture1_gt.mot.txt` → `data/multicam/metadata/capture1_gt.mot.txt`
   - `timesyncs.csv` → `data/multicam/metadata/timesyncs.csv`

## Run experiment

Camera 1 is processed first (local DeepSORT + global IDs), then Camera 2 (matches against camera 1).

**Quick test** (uses default files under `data/multicam/raw/`):

```bash
bash scripts/run_multicam_test.sh
```

Or directly:

```bash
python experiments/multicam_reid.py --threshold 0.42 --sequential
```

Outputs:
- `outputs/multicam/sequential_annotated.mp4` — **camera 1, then camera 2** back-to-back
- `outputs/multicam/camera_01_annotated.mp4` / `camera_02_annotated.mp4`
- `outputs/multicam/transitions.json`

Full run with explicit paths:

```bash
python experiments/multicam_reid.py \
  --cam1 data/multicam/raw/camera_01/video.mp4 \
  --cam2 data/multicam/raw/camera_02/video.mp4 \
  --gt data/multicam/metadata/capture1_gt.mot.txt \
  --threshold 0.42 \
  --sequential
```

Outputs land in `outputs/multicam/`.
