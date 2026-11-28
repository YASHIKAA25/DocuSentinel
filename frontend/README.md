# DocuSentinel frontend

This is intentionally a small Next.js client for the DocuSentinel FastAPI backend. It has one workspace route and keeps the GenAI key in the backend only.

Run it through the repository Compose stack from Ubuntu WSL:

```bash
cd /mnt/c/Users/yashi/OneDrive/Desktop/switch/docusentinel
docker compose up --build
```

Open http://localhost:3001. The screen supports:

- JWT login or explicit backend demo mode
- document upload and processing status
- hybrid evidence search
- grounded AI analyst questions with citations
- compliance finding review
- version comparison

The browser only needs `NEXT_PUBLIC_API_BASE_URL`. Put `GROQ_API_KEY` in the root `.env`, never in `frontend/.env.local`.
