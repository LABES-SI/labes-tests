"""Testes independentes das regras de negocio da BE16 - QA10."""

import asyncio

import pytest

from app.core.exceptions import NotFoundError
from app.services.distorcao_idade_serie_service import FiltroTdiInvalidoError


def executar(corrotina):
    return asyncio.run(corrotina)


def test_be16_001_taxas_preservam_os_tres_estados(servico_tdi):
    resposta = executar(
        servico_tdi.build_visao_geral(co_municipio=1500107)
    )

    taxas = {
        taxa.indicador.value: taxa
        for taxa in resposta.data.taxas
    }

    assert taxas["fundamental_total"].taxa_percentual == 17
    assert taxas["fundamental_total"].estado == "disponivel"

    assert taxas["medio_2_serie"].taxa_percentual == 0
    assert taxas["medio_2_serie"].estado == "disponivel"

    assert taxas["medio_4_serie"].taxa_percentual is None
    assert taxas["medio_4_serie"].estado == "nao_informado"
    assert taxas["medio_4_serie"].valor_original == "--"


def test_be16_002_indicador_sem_registro_nao_e_zero(servico_tdi):
    resposta = executar(
        servico_tdi.build_visao_geral(
            co_municipio=1500107,
            indicadores=["fundamental_1_ano"],
        )
    )

    taxa = resposta.data.taxas[0]

    assert taxa.indicador.value == "fundamental_1_ano"
    assert taxa.estado == "sem_registro"
    assert taxa.taxa_percentual is None
    assert taxa.valor_original is None
    assert taxa.proveniencia is None


def test_be16_003_ano_padrao_e_o_mais_recente(servico_tdi):
    resposta = executar(
        servico_tdi.build_visao_geral(co_municipio=1500107)
    )

    assert resposta.data.filtros.ano == 2025


def test_be16_004_indicadores_seguem_ordem_do_catalogo(servico_tdi):
    resposta = executar(
        servico_tdi.build_visao_geral(
            co_municipio=1500107,
            indicadores=[
                "medio_4_serie",
                "fundamental_1_ano",
                "medio_2_serie",
                "fundamental_total",
            ],
        )
    )

    obtidos = [
        indicador.value
        for indicador in resposta.data.filtros.indicadores
    ]

    assert obtidos == [
        "fundamental_total",
        "fundamental_1_ano",
        "medio_2_serie",
        "medio_4_serie",
    ]


def test_be16_005_data_carga_convertida_para_data_utc(servico_tdi):
    resposta = executar(
        servico_tdi.build_visao_geral(co_municipio=1500107)
    )

    assert resposta.data.fonte.data_carga.isoformat() == "2026-11-30"


def test_be16_006_metodologia_permanece_nao_homologada(servico_tdi):
    resposta = executar(
        servico_tdi.build_visao_geral(co_municipio=1500107)
    )

    assert resposta.data.metodologia.homologada is False
    assert resposta.data.metodologia.versao == "distorcao-idade-serie-v1-provisoria"


def test_be16_007_municipio_inexistente_rejeitado(servico_tdi):
    with pytest.raises(NotFoundError):
        executar(
            servico_tdi.build_visao_geral(co_municipio=1509999)
        )


def test_be16_008_ano_fora_do_intervalo_rejeitado(servico_tdi):
    with pytest.raises(FiltroTdiInvalidoError):
        executar(
            servico_tdi.build_visao_geral(
                co_municipio=1500107,
                ano=2021,
            )
        )


def test_be16_009_dependencia_invalida_rejeitada(servico_tdi):
    with pytest.raises(FiltroTdiInvalidoError):
        executar(
            servico_tdi.build_visao_geral(
                co_municipio=1500107,
                dependencia="Conveniada",
            )
        )


def test_be16_010_indicadores_repetidos_rejeitados(servico_tdi):
    with pytest.raises(FiltroTdiInvalidoError):
        executar(
            servico_tdi.build_visao_geral(
                co_municipio=1500107,
                indicadores=["fundamental_total", "fundamental_total"],
            )
        )
