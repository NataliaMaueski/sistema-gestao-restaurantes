from fastapi import FastAPI

app = FastAPI(
    title="Sistema de Gestão para Restaurantes",
    description="API modular para operação, estoque, financeiro, relatórios e multiunidade.",
    version="0.1.0",
)


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Sistema de Gestão para Restaurantes API"}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
