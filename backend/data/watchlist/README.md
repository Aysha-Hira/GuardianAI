# Local watchlist (Stage 1)

Enrolled identities live in the database; face photos and embeddings are encrypted with `GUARDIAN_DATA_KEY` (see `.env.example`).

```
data/watchlist/
  entries.json
  images/
  embeddings/

data/deepface/.deepface/weights/
  facenet512_weights.h5   ← recommended when GitHub is blocked
  arcface_weights.h5      ← optional (ArcFace)
```

## Install model weights (required once)

**GitHub is blocked at many workplaces.** Use the Hugging Face mirror:

```bash
cd Guardian-AI   # the project root
source .venv/bin/activate
python scripts/setup_deepface_weights.py
```

This downloads **Facenet512** (~91 MB) from Hugging Face (not GitHub).

**Manual install:** download `facenet512_weights.h5` in a browser from  
https://huggingface.co/WePrompt/deepface-weights/resolve/main/facenet512_weights.h5  
and copy it to `data/deepface/.deepface/weights/facenet512_weights.h5`

Then restart FastAPI and retry enrollment.

## Models

| Model | File | Cosine threshold | Notes |
|-------|------|------------------|-------|
| Facenet512 | facenet512_weights.h5 | 0.30 | HF mirror, workplace-friendly |
| ArcFace | arcface_weights.h5 | 0.68 | Best accuracy; needs GitHub or manual copy |

## Privacy (prototype)

Use only consenting team/test subjects. Unknown faces are not stored.
