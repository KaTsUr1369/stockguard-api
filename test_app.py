import pytest
from fastapi.testclient import TestClient

from app import app, db_produtos, processar_baixa, EstoqueInsuficienteError

client = TestClient(app)


@pytest.fixture(autouse=True)
def limpar_banco():
    db_produtos.clear()


# CT-01 | Unidade (caixa branca)
def test_unidade_baixa_valida():
    assert processar_baixa(10, 4) == 6


# CT-02 | Unidade (caixa branca)
def test_unidade_baixa_saldo_insuficiente():
    with pytest.raises(EstoqueInsuficienteError):
        processar_baixa(3, 5)


# CT-03 | Integração: rota + regra de domínio + armazenamento
def test_integracao_entrada_e_baixa_atualizam_saldo():
    prod_id = client.post("/produtos", json={"nome": "Vela Lavanda", "saldo": 5}).json()["id"]
    client.post(f"/produtos/{prod_id}/entrada", json={"quantidade": 10})
    client.post(f"/produtos/{prod_id}/baixa", json={"quantidade": 3})
    assert client.get(f"/produtos/{prod_id}").json()["saldo"] == 12


# CT-04 | Sistema / validação (caixa preta)
def test_validacao_bloqueia_saldo_negativo_na_api():
    prod_id = client.post("/produtos", json={"nome": "Mouse Gamer", "saldo": 2}).json()["id"]
    res = client.post(f"/produtos/{prod_id}/baixa", json={"quantidade": 5})
    assert res.status_code == 400
    assert client.get(f"/produtos/{prod_id}").json()["saldo"] == 2


# CT-05 | Sistema / validação (caixa preta)
def test_validacao_rejeita_payload_invalido():
    res = client.post("/produtos", json={"nome": "X", "saldo": -1})
    assert res.status_code == 422


# CT-06 | Sistema (caixa preta)
def test_sistema_produto_inexistente_retorna_404():
    assert client.get("/produtos/999").status_code == 404


# CT-07 | Sistema: fluxo completo do usuário
def test_sistema_fluxo_completo_estoque():
    res = client.post("/produtos", json={"nome": "Teclado Mecânico", "saldo": 10})
    assert res.status_code == 201
    prod_id = res.json()["id"]
    res_baixa = client.post(f"/produtos/{prod_id}/baixa", json={"quantidade": 3})
    assert res_baixa.status_code == 200
    assert res_baixa.json()["saldo"] == 7
