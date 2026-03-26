# HDT Image Processing (FastAPI)

Minimal FastAPI service implementing the "medical image conversion" slice:

- `POST /api/upload` (Bearer upload auth)
- `GET /api/conversion/{sampleImageID}` (Bearer client status)
- `GET /conversion/job` (Basic auth polling for `hipa-converter`)
- `PATCH /conversion/job/{id}` (Basic auth job updates)
- `GET /dzi/{groupId}/dzi.dzi` + tile + thumbnail serving from disk

## Local development

1. Configure environment from `.env.example`
2. Run:
   - `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`

This project creates the required database tables on startup (no migrations yet, for simplicity).

