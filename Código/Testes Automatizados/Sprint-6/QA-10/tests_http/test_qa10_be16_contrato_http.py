"""Testes independentes do contrato HTTP da BE16 - QA10."""


def test_qa10_001_endpoint_filtros_retorna_contrato(api_client):
    resposta = api_client.get("/distorcao-idade-serie/filtros")

    assert resposta.status_code == 200

    corpo = resposta.json()
    assert corpo["descricao"] == "filtros_distorcao_idade_serie"

    dados = corpo["data"]
    assert dados["anos"] == [2025]
    assert dados["municipios"] == [
        {"co_municipio": 1500107, "no_municipio": "Abaetetuba"}
    ]

    assert "Total" in dados["dependencias"]
    assert "Total" in dados["localizacoes"]

    chaves = [item["chave"] for item in dados["indicadores"]]
    assert "fundamental_total" in chaves
    assert "medio_4_serie" in chaves


def test_qa10_002_endpoint_visao_geral_retorna_taxas(api_client):
    resposta = api_client.get(
        "/distorcao-idade-serie/municipios/1500107"
    )

    assert resposta.status_code == 200

    corpo = resposta.json()
    assert corpo["descricao"] == (
        "visao_geral_distorcao_idade_serie_municipio"
    )

    dados = corpo["data"]
    assert dados["municipio"]["co_municipio"] == 1500107
    assert dados["filtros"]["ano"] == 2025
    assert len(dados["taxas"]) == 17


def test_qa10_003_endpoint_preserva_zero_e_marcador(api_client):
    resposta = api_client.get(
        "/distorcao-idade-serie/municipios/1500107",
        params=[
            ("indicadores", "medio_2_serie"),
            ("indicadores", "medio_4_serie"),
        ],
    )

    assert resposta.status_code == 200

    taxas = {
        item["indicador"]: item
        for item in resposta.json()["data"]["taxas"]
    }

    assert taxas["medio_2_serie"]["taxa_percentual"] == 0
    assert taxas["medio_2_serie"]["estado"] == "disponivel"

    assert taxas["medio_4_serie"]["taxa_percentual"] is None
    assert taxas["medio_4_serie"]["estado"] == "nao_informado"
    assert taxas["medio_4_serie"]["valor_original"] == "--"


def test_qa10_004_endpoint_retorna_sem_registro(api_client):
    resposta = api_client.get(
        "/distorcao-idade-serie/municipios/1500107",
        params={"indicadores": "fundamental_1_ano"},
    )

    assert resposta.status_code == 200

    taxa = resposta.json()["data"]["taxas"][0]

    assert taxa["estado"] == "sem_registro"
    assert taxa["taxa_percentual"] is None
    assert taxa["valor_original"] is None
    assert taxa["proveniencia"] is None


def test_qa10_005_endpoint_rejeita_ano_invalido(api_client):
    resposta = api_client.get(
        "/distorcao-idade-serie/municipios/1500107",
        params={"ano": 2021},
    )

    assert resposta.status_code == 422


def test_qa10_006_endpoint_rejeita_municipio_inexistente(api_client):
    resposta = api_client.get(
        "/distorcao-idade-serie/municipios/1509999"
    )

    assert resposta.status_code == 404


def test_qa10_007_endpoint_rejeita_indicadores_repetidos(api_client):
    resposta = api_client.get(
        "/distorcao-idade-serie/municipios/1500107",
        params=[
            ("indicadores", "fundamental_total"),
            ("indicadores", "fundamental_total"),
        ],
    )

    assert resposta.status_code == 422


def test_qa10_008_openapi_documenta_endpoints_be16(api_client):
    esquema = api_client.get("/openapi.json")

    assert esquema.status_code == 200

    caminhos = esquema.json()["paths"]

    assert "/distorcao-idade-serie/filtros" in caminhos
    assert "/distorcao-idade-serie/municipios/{co_municipio}" in caminhos

    filtros = caminhos["/distorcao-idade-serie/filtros"]["get"]
    visao = caminhos[
        "/distorcao-idade-serie/municipios/{co_municipio}"
    ]["get"]

    assert "200" in filtros["responses"]
    assert "422" in filtros["responses"]
    assert "200" in visao["responses"]
    assert "404" in visao["responses"]
    assert "422" in visao["responses"]
