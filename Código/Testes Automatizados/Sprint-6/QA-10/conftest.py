"""Configuracao dos testes independentes da QA10 - BE16."""

import os
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

api_root_text = os.environ.get("LABES_API_ROOT")
if not api_root_text:
    raise RuntimeError("Defina LABES_API_ROOT com o caminho do backend.")

API_ROOT = Path(api_root_text).resolve()
if not (API_ROOT / "main.py").is_file():
    raise RuntimeError(f"Backend invalido: {API_ROOT}")

if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from main import app  # noqa: E402
from app.core.dependencies import get_distorcao_idade_serie_service  # noqa: E402
from app.services.distorcao_idade_serie_service import DistorcaoIdadeSerieService  # noqa: E402


MUNICIPIO = {
    "co_municipio": 1500107,
    "no_municipio": "Abaetetuba",
}

HASH_FIXTURE = "a" * 64


def criar_registro(indicador, disponibilidade, taxa, valor_original, linha):
    """Cria registro sintético com proveniencia valida."""
    return {
        "co_municipio": 1500107,
        "ano": 2025,
        "dependencia": "Total",
        "localizacao": "Total",
        "indicador": indicador,
        "disponibilidade": disponibilidade,
        "taxa": Decimal(taxa) if taxa is not None else None,
        "valor_original": valor_original,
        "sha256": HASH_FIXTURE,
        "origem": "fixture_qa10",
        "arquivo": "dados_sinteticos.xlsx",
        "planilha": "Distorcao",
        "linha": linha,
    }


REGISTROS_SINTETICOS = [
    criar_registro("FUN_CAT_0", "disponivel", "17.0", "17.0", 10),
    criar_registro("MED_02_CAT_0", "disponivel", "0", "0", 11),
    criar_registro("MED_04_CAT_0", "sem_taxa_publicada", None, "--", 12),
]


class RepositorioTdiControlado:
    """Repositorio em memoria; nao consulta PostgreSQL nem dados oficiais."""

    async def find_municipio(self, codigo):
        return MUNICIPIO if codigo == MUNICIPIO["co_municipio"] else None

    async def find_anos_disponiveis(self):
        return [2022, 2023, 2024, 2025]

    async def find_disponibilidade(self, co_municipio=None, ano=None):
        return [
            {
                "co_municipio": registro["co_municipio"],
                "no_municipio": MUNICIPIO["no_municipio"],
                "ano": registro["ano"],
                "dependencia": registro["dependencia"],
                "localizacao": registro["localizacao"],
                "indicador": registro["indicador"],
            }
            for registro in REGISTROS_SINTETICOS
            if (co_municipio is None or registro["co_municipio"] == co_municipio)
            and (ano is None or registro["ano"] == ano)
        ]

    async def find_data_carga(self, co_municipio=None, ano=None):
        return datetime(
            2026, 11, 29, 23, 30,
            tzinfo=timezone(timedelta(hours=-3)),
        )

    async def find_taxas(
        self, co_municipio, ano, dependencia, localizacao, indicadores
    ):
        return [
            registro.copy()
            for registro in REGISTROS_SINTETICOS
            if registro["co_municipio"] == co_municipio
            and registro["ano"] == ano
            and registro["dependencia"] == dependencia
            and registro["localizacao"] == localizacao
            and registro["indicador"] in indicadores
        ]


@pytest.fixture
def repositorio_tdi():
    return RepositorioTdiControlado()


@pytest.fixture
def servico_tdi(repositorio_tdi):
    return DistorcaoIdadeSerieService(repositorio_tdi)


@pytest.fixture
def api_client(servico_tdi):
    anterior = app.dependency_overrides.get(get_distorcao_idade_serie_service)
    app.dependency_overrides[get_distorcao_idade_serie_service] = (
        lambda: servico_tdi
    )

    try:
        with TestClient(app) as client:
            yield client
    finally:
        if anterior is None:
            app.dependency_overrides.pop(
                get_distorcao_idade_serie_service, None
            )
        else:
            app.dependency_overrides[get_distorcao_idade_serie_service] = anterior
