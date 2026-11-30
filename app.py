from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="StockGuard API")


class EstoqueInsuficienteError(Exception):
    """Erro de domínio: a baixa pedida é maior que o saldo disponível."""


class ProdutoCreate(BaseModel):
    nome: str = Field(..., min_length=2)
    saldo: int = Field(..., ge=0)


class Movimentacao(BaseModel):
    quantidade: int = Field(..., gt=0)


db_produtos: dict[int, dict] = {}


def processar_baixa(saldo_atual: int, quantidade: int) -> int:
    if quantidade > saldo_atual:
        raise EstoqueInsuficienteError("Saldo insuficiente para realizar a baixa.")
    return saldo_atual - quantidade


def buscar_ou_404(produto_id: int) -> dict:
    if produto_id not in db_produtos:
        raise HTTPException(status_code=404, detail="Produto não encontrado")
    return db_produtos[produto_id]


@app.post("/produtos", status_code=201)
def criar_produto(produto: ProdutoCreate):
    novo_id = len(db_produtos) + 1
    db_produtos[novo_id] = {"id": novo_id, "nome": produto.nome, "saldo": produto.saldo}
    return db_produtos[novo_id]


@app.get("/produtos/{produto_id}")
def obter_produto(produto_id: int):
    return buscar_ou_404(produto_id)


@app.post("/produtos/{produto_id}/entrada")
def entrada_estoque(produto_id: int, mov: Movimentacao):
    produto = buscar_ou_404(produto_id)
    produto["saldo"] += mov.quantidade
    return produto


@app.post("/produtos/{produto_id}/baixa")
def baixar_estoque(produto_id: int, mov: Movimentacao):
    produto = buscar_ou_404(produto_id)
    try:
        produto["saldo"] = processar_baixa(produto["saldo"], mov.quantidade)
    except EstoqueInsuficienteError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return produto
