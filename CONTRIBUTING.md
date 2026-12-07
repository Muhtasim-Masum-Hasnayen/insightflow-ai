# Contributing to InsightFlow AI

1. Fork the repository and create a feature branch.
2. Backend: `cd backend && pytest` must pass before you open a pull request.
3. Frontend: `cd frontend && npm run build` must succeed.
4. Keep analytics deterministic. Numbers must come from pandas calculations, never from LLM output.
5. Do not add real personal or company data to `backend/sample_data`. Sample files are synthetic.
