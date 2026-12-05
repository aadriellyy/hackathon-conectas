"""API do Caixa no Zap. Rodar de dentro de api/: uvicorn main:app --reload"""

from fastapi import FastAPI

from open_finance.rotas import router as open_finance

app = FastAPI(title="Caixa no Zap")
app.include_router(open_finance)


@app.get("/")
def saude() -> dict:
    return {"ok": True}
