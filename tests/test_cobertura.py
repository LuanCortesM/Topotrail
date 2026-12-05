"""Tabela de cobertura topografica (1.6.0): o relatorio de representatividade, faixa por faixa.

A frase do andamento dizia "altitude em 5 de 10 faixas" e sumia com a janela. A
tabela fica com o pesquisador, e por isso a situacao de cada faixa, a razao e os
textos tem de dizer a mesma coisa que a frase, nos seis idiomas.
"""
import json
import pathlib

import numpy as np
import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
IDIOMAS = ("pt", "en", "es", "fr", "ja", "zh")


def _idioma(codigo):
    return json.loads((RAIZ / "i18n" / f"{codigo}.json").read_text(encoding="utf-8"))


def _rampa(linhas=100, colunas=100):
    """Altitude crescendo de oeste para leste, 1 m por coluna."""
    return np.tile(np.arange(colunas, dtype=float), (linhas, 1)) + 1000.0


def _altitude(algorithm, zonas, dem=None, area=None):
    dem = _rampa() if dem is None else dem
    area = np.ones(dem.shape, bool) if area is None else area
    return algorithm.zone_representativeness(zonas, area, {"altitude": dem})["altitude"]


def test_situacao_e_razao_por_faixa(algorithm):
    dem = _rampa()
    zonas = dem < 1050.0                                    # so a metade oeste
    alt = _altitude(algorithm, zonas, dem)
    assert alt["situacao_por_faixa"] == ["coberta"] * 5 + ["ausente"] * 5
    assert alt["razao_por_faixa"] == [2.0] * 5 + [0.0] * 5   # 20% das zonas onde a area tem 10%
    assert alt["situacao_por_faixa"].count("coberta") == alt["faixas_cobertas"]


def test_faixa_com_pouca_zona_e_sub_representada_e_nao_ausente(algorithm):
    dem = _rampa()
    zonas = dem < 1050.0
    zonas[0, 95] = True                                     # uma celula na ultima faixa
    alt = _altitude(algorithm, zonas, dem)
    assert alt["situacao_por_faixa"][-1] == "sub_representada"
    assert alt["razao_por_faixa"][-1] < 0.2 and alt["parcela_por_faixa"][-1] > 0.0
    assert alt["situacao_por_faixa"][5] == "ausente"
    # na tabela, a celula aparece: porcentagem a 0,01
    linha = algorithm.coverage_table({"altitude": alt})[1][-1]
    assert linha[5] == 0.02 and linha[7] == "Abaixo do mínimo"


def test_razao_guarda_quatro_casas_e_a_situacao_vem_do_valor_exato(algorithm):
    """0,1996 fica 0,1996 e abaixo do minimo; a planilha mostra 0,20 e a aba "Como ler" avisa."""
    dem = np.repeat([0.0, 10.0], 5000).reshape(1000, 10)    # duas faixas de 5000 celulas
    zonas = np.zeros(dem.shape, bool)
    zonas.flat[:4501] = True                                 # em baixo
    zonas.flat[5000:5499] = True                             # 499 em cima: 0,0998 / 0,5 = 0,1996
    r = algorithm.zone_representativeness(zonas, np.ones(dem.shape, bool), {"altitude": dem})["altitude"]
    assert r["situacao_por_faixa"][-1] == "sub_representada"
    assert r["razao_por_faixa"][-1] == 0.1996


def test_razao_exatamente_no_limiar_conta_como_coberta(algorithm):
    # duas faixas de mesmo tamanho; nas zonas, 1 celula na de cima para 4 na de baixo:
    # parcela 0,2 nas zonas contra 0,5 na area -> razao 0,4; com 1 para 9, 0,1/0,5 = 0,2
    dem = np.repeat([[0.0], [10.0]], 50, axis=0) * np.ones((1, 20))
    zonas = np.zeros(dem.shape, bool)
    zonas[:9, 0] = True
    zonas[60, 0] = True
    r = algorithm.zone_representativeness(zonas, np.ones(dem.shape, bool), {"altitude": dem})["altitude"]
    ultima = [i for i, p in enumerate(r["parcela_area_por_faixa"]) if p > 0][-1]
    assert r["razao_por_faixa"][ultima] == 0.2
    assert r["situacao_por_faixa"][ultima] == "coberta"


def test_a_razao_gravada_concorda_com_a_situacao(algorithm):
    """A situacao vem do valor exato; com quatro casas, so um valor colado no limiar arredonda para 0,2."""
    rng = np.random.default_rng(3)
    for _ in range(40):
        dem = rng.normal(1000.0, 200.0, (80, 80))
        zonas = rng.random(dem.shape) < rng.uniform(0.01, 0.3)
        alt = _altitude(algorithm, zonas, dem)
        for situacao, razao in zip(alt["situacao_por_faixa"], alt["razao_por_faixa"]):
            if situacao == "coberta":
                assert razao >= 0.2
            elif situacao in ("sub_representada", "ausente"):
                assert razao <= 0.2
            else:
                assert razao is None


def test_faixa_com_exatamente_meio_por_cento_da_area_entra_na_conta(algorithm):
    # 1000 celulas: 5 (0,5%) no topo, o resto embaixo; sem zona no topo -> ausente, nao "nao avaliada"
    dem = np.zeros((1, 1000))
    dem[0, :5] = 100.0
    zonas = np.zeros(dem.shape, bool)
    zonas[0, 500:600] = True
    r = algorithm.zone_representativeness(zonas, np.ones(dem.shape, bool), {"altitude": dem})["altitude"]
    assert r["parcela_area_por_faixa"][-1] == 0.005
    assert r["situacao_por_faixa"][-1] == "ausente"
    # e com 4 celulas (0,4%) a faixa fica fora
    dem[0, 4] = 0.0
    r = algorithm.zone_representativeness(zonas, np.ones(dem.shape, bool), {"altitude": dem})["altitude"]
    assert r["situacao_por_faixa"][-1] == "nao_avaliada" and r["razao_por_faixa"][-1] is None


def test_decis_com_valores_repetidos_nao_contam_celula_duas_vezes(algorithm):
    valores = np.repeat(np.arange(4, dtype=float), 250).reshape(20, 50)   # so 4 valores distintos
    zonas = np.zeros(valores.shape, bool)
    zonas[:, ::3] = True
    r = algorithm.zone_representativeness(zonas, np.ones(valores.shape, bool),
                                          {"umidade": valores})["umidade"]
    assert len(r["situacao_por_faixa"]) == len(r["limites"]) - 1 < 10
    assert abs(sum(r["parcela_area_por_faixa"]) - 1.0) < 0.01
    assert abs(sum(r["parcela_por_faixa"]) - 1.0) < 0.01


def test_mde_plano_nao_derruba_a_tabela(algorithm):
    dem = np.full((60, 60), 500.0)
    face = algorithm.northness(dem, (0.0, 30.0, 0.0, 0.0, 0.0, -30.0))
    zonas = np.zeros(dem.shape, bool)
    zonas[::2, ::2] = True
    r = algorithm.zone_representativeness(zonas, np.ones(dem.shape, bool),
                                          {"altitude": dem, "face_norte": face})
    assert r == {}                                          # nada para dividir em faixas
    cabecalho, linhas = algorithm.coverage_table(r)
    assert linhas == [] and len(cabecalho) == 8


def test_a_tabela_tem_uma_linha_por_faixa_e_diz_o_mesmo_que_a_frase(algorithm):
    dem = _rampa()
    zonas = dem < 1050.0
    zonas[0, 95] = True
    face = algorithm.northness(dem + np.arange(100)[:, None] * 0.5, (0.0, 30.0, 0.0, 0.0, 0.0, -30.0))
    r = algorithm.zone_representativeness(zonas, np.ones(dem.shape, bool),
                                          {"altitude": dem, "face_norte": face, "umidade": None})
    cabecalho, linhas = algorithm.coverage_table(r)
    assert cabecalho == ["Variável", "Faixa", "De", "Até", "Parcela da área analisada (%)",
                         "Parcela das zonas (%)", "Razão zonas/área", "Situação"]
    altitude = [linha for linha in linhas if linha[0] == "Altitude (m)"]
    assert [linha[1] for linha in altitude] == list(range(1, 11))
    assert altitude[0][2:4] == [1000.0, 1010.0]              # limites a 1 m
    assert altitude[0][4] == 10.0 and altitude[0][6] == 1.9996       # 1000 de 5001 celulas; a planilha mostra 2,00
    assert [linha[7] for linha in altitude].count("Coberta") == r["altitude"]["faixas_cobertas"]
    assert altitude[-1][7] == "Abaixo do mínimo" and altitude[5][7] == "Sem zonas"
    # porcentagens somam 100 por variavel, nas duas colunas
    assert abs(sum(linha[4] for linha in altitude) - 100.0) < 0.5
    assert abs(sum(linha[5] for linha in altitude) - 100.0) < 0.5


@pytest.mark.parametrize("codigo", IDIOMAS)
def test_cabecalhos_e_situacoes_no_idioma_escolhido(algorithm, codigo):
    dem = _rampa()
    r = algorithm.zone_representativeness(dem < 1050.0, np.ones(dem.shape, bool), {"altitude": dem})
    textos = _idioma(codigo)
    algorithm.mensagens.definir_idioma(codigo)
    try:
        cabecalho, linhas = algorithm.coverage_table(r)
    finally:
        algorithm.mensagens.definir_idioma("pt")
    assert cabecalho == [textos[chave] for chave, _ in algorithm._TABELA_COLUNAS]
    assert len(set(cabecalho)) == len(cabecalho)            # nome de campo repetido o OGR recusa
    assert {linha[7] for linha in linhas} == {textos["tab_sit_coberta"], textos["tab_sit_ausente"]}
    assert {linha[0] for linha in linhas} == {textos["tab_var_altitude"]}


@pytest.mark.parametrize("codigo", IDIOMAS)
def test_as_notas_usam_os_mesmos_nomes_da_tabela(codigo):
    """Quem le a aba de notas procura na tabela a coluna e a situacao que ela cita."""
    textos = _idioma(codigo)
    for coluna in ("tab_col_area", "tab_col_zonas", "tab_col_razao"):
        assert textos[coluna] in textos["tab_nota_3"], (codigo, coluna)
    for situacao in ("tab_sit_coberta", "tab_sit_sub", "tab_sit_ausente"):
        assert textos[situacao] in textos["tab_nota_4"], (codigo, situacao)
    nao_avaliada = textos["tab_sit_nao_avaliada"].split("(")[0].split("（")[0].strip()
    assert nao_avaliada in textos["tab_nota_4"], codigo


@pytest.mark.parametrize("codigo,razao,parcela,mostrada,pct", [
    ("pt", "0,2", "0,5%", "0,20", "20%"), ("en", "0.2", "0.5%", "0.20", "20%"),
    ("fr", "0,2", "0,5 %", "0,20", "20 %"), ("ja", "0.2", "0.5%", "0.20", "20%")])
def test_os_limiares_das_notas_saem_do_codigo_no_formato_da_lingua(algorithm, codigo, razao, parcela, mostrada,
                                                                   pct):
    algorithm.mensagens.definir_idioma(codigo)
    try:
        nota = dict(algorithm.coverage_notes({}))[algorithm.t("tab_col_situacao")]
    finally:
        algorithm.mensagens.definir_idioma("pt")
    assert razao in nota and parcela in nota and mostrada in nota and pct in nota


def test_sem_umidade_uma_nota_diz_por_que(algorithm):
    """Com a drenagem desligada nao ha TWI: a tabela fica sem essas linhas e as notas explicam."""
    dem = _rampa()
    zonas = dem < 1050.0
    area = np.ones(dem.shape, bool)
    sem = algorithm.zone_representativeness(zonas, area, {"altitude": dem, "umidade": None})
    com = algorithm.zone_representativeness(zonas, area, {"altitude": dem, "umidade": dem.copy()})
    nota = (algorithm.t("tab_top_variaveis"), algorithm.t("tab_nota_sem_umidade"))
    notas_sem, notas_com = algorithm.coverage_notes(sem), algorithm.coverage_notes(com)
    # antes dos limites, logo depois da explicacao das variaveis
    assert notas_sem[-2] == nota and notas_sem[-1][0] == algorithm.t("tab_top_limites")
    assert nota not in notas_com
    assert len(notas_sem) == len(notas_com)                  # o resumo da umidade sai, a nota entra


def test_como_ler_comeca_pela_tabela_e_traz_o_resumo_de_cada_variavel(algorithm):
    dem = _rampa()
    face = np.tile(np.linspace(-1.0, 1.0, 100)[:, None], (1, 100))   # varia de sul a norte nas linhas
    r = algorithm.zone_representativeness(dem < 1050.0, np.ones(dem.shape, bool),
                                          {"altitude": dem, "face_norte": face, "umidade": dem.copy()})
    notas = algorithm.coverage_notes(r)
    assert all(isinstance(topico, str) and isinstance(texto, str) and texto for topico, texto in notas)
    assert notas[0] == ("Tabela", algorithm.t("tab_nota_1", version=algorithm.PLUGIN_VERSION))
    assert algorithm.PLUGIN_VERSION in notas[0][1]
    resumo = [texto for topico, texto in notas if topico == "Resumo"]
    assert [frase.split(":")[0] for frase in resumo] == [
        "Altitude (m)", "Face norte/sul (−1 sul, +1 norte)", "Índice topográfico de umidade (TWI)"]
    assert [topico for topico, _ in notas][-1] == "Limites"


def test_o_resumo_diz_os_mesmos_numeros_que_a_frase(algorithm):
    """Cobertas e avaliadas no resumo sao faixas_cobertas e faixas, os numeros da frase do andamento."""
    dem = _rampa()
    zonas = dem < 1050.0
    zonas[0, 85] = True                                      # faixa 9: uma celula, abaixo do minimo
    area = np.ones(dem.shape, bool)
    area[:, 90:99] = False
    area[3:, 99] = False                                     # faixa 10: tres celulas, nao avaliada
    r = algorithm.zone_representativeness(zonas, area, {"altitude": dem})["altitude"]
    s = r["situacao_por_faixa"]
    assert {"coberta", "sub_representada", "ausente", "nao_avaliada"} <= set(s), s
    (frase,) = algorithm.coverage_summary({"altitude": r})
    esperado = algorithm.t("tab_resumo_item", name=algorithm.t("tab_var_altitude"), covered=r["faixas_cobertas"],
                           assessed=r["faixas"], below=s.count("sub_representada"), none=s.count("ausente"),
                           skipped=s.count("nao_avaliada"))
    assert frase == esperado


@pytest.mark.parametrize("codigo", IDIOMAS)
def test_resumo_e_topicos_em_cada_idioma(algorithm, codigo):
    dem = _rampa()
    r = algorithm.zone_representativeness(dem < 1050.0, np.ones(dem.shape, bool), {"altitude": dem})
    textos = _idioma(codigo)
    algorithm.mensagens.definir_idioma(codigo)
    try:
        notas = algorithm.coverage_notes(r)
    finally:
        algorithm.mensagens.definir_idioma("pt")
    assert notas[0][0] == textos["tab_top_tabela"]
    assert any(topico == textos["tab_top_resumo"] and texto.startswith(textos["tab_var_altitude"])
               for topico, texto in notas)
    assert "{" not in str(notas)                               # nenhum marcador sem valor


@pytest.mark.parametrize("codigo", ["ja", "zh"])
def test_notas_com_ideogramas_nao_quebram_a_linha_no_espaco(algorithm, codigo):
    """O Excel quebra no ultimo espaco, e nao entre ideogramas: o espaco vira inseparavel."""
    dem = _rampa()
    r = algorithm.zone_representativeness(dem < 1050.0, np.ones(dem.shape, bool), {"altitude": dem})
    algorithm.mensagens.definir_idioma(codigo)
    try:
        notas = algorithm.coverage_notes(r)
    finally:
        algorithm.mensagens.definir_idioma("pt")
    assert not [texto for _, texto in notas if " " in texto]
    assert any("\u00a0" in texto for _, texto in notas)
    # nas linguas com espaco entre palavras nada muda
    assert not [texto for _, texto in algorithm.coverage_notes(r) if "\u00a0" in texto]


def test_largura_no_excel_conta_ideogramas_como_duas_colunas(algorithm):
    assert algorithm._largura_no_excel("Altitude (m)") == 12
    assert algorithm._largura_no_excel("標高（m）") == 2 * 4 + 1


def test_estilo_por_celula_sem_estragar_o_xml(algorithm):
    xml = '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1"/></row><row r="2"><c r="B2" s="3"><v>1</v></c></row>'
    novo = algorithm._estilizar_celulas(xml, lambda coluna, linha: 7 if linha == 1 else 9)
    assert '<c r="A1" t="s" s="7">' in novo and '<c r="B1" s="7"/>' in novo
    assert '<c r="B2" s="3">' in novo                          # estilo que ja existe nao muda


def test_nome_de_aba_aceito_pelo_excel(algorithm):
    assert algorithm._nome_de_planilha("a/b:c*d?e[f]g\\h") == "a b c d e f g h"
    assert len(algorithm._nome_de_planilha("x" * 40)) == 31
    assert algorithm._nome_de_planilha("  ") == "TopoTrail"


def test_faixas_de_menos_de_um_metro_ganham_casas_para_nao_se_repetirem(algorithm):
    """Relevo plano (8 m de amplitude, faixas de 0,8 m): a 1 m saiam "12-13", "13-13", "13-14"."""
    dem = np.tile(np.linspace(10.0, 18.0, 100)[:, None], (1, 100))
    r = algorithm.zone_representativeness(dem < 14.0, np.ones(dem.shape, bool), {"altitude": dem})
    _, linhas = algorithm.coverage_table(r)
    assert all(linha[3] > linha[2] for linha in linhas)
    assert (linhas[0][2], linhas[0][3]) == (10.0, 10.8)
    # relevo comum: inteiros, como antes
    _, linhas = algorithm.coverage_table(algorithm.zone_representativeness(_rampa() < 1050.0, np.ones((100, 100), bool), {"altitude": _rampa()}))
    assert all(float(linha[2]).is_integer() and float(linha[3]).is_integer() for linha in linhas)


def test_casas_dos_limites(algorithm):
    assert algorithm._casas_dos_limites([1000.0, 1009.9, 1019.8], 0) == 0
    assert algorithm._casas_dos_limites([12.0, 12.8, 13.6, 14.4], 0) == 1     # 12, 13, 14, 14
    assert algorithm._casas_dos_limites([-1.0, -0.998, -0.995, 0.5], 2) == 3
    assert algorithm._casas_dos_limites([-1.0, -1.0, 0.5], 2) == 3     # nao da: fica nas do relatorio


def test_a_nota_sem_twi_segue_o_calculo_e_nao_o_relatorio(algorithm):
    """Um TWI calculado pode faltar no relatorio (decis que colapsam): a nota "nao calculado" mentiria."""
    r = algorithm.zone_representativeness(_rampa() < 1050.0, np.ones((100, 100), bool), {"altitude": _rampa()})
    nota = (algorithm.t("tab_top_variaveis"), algorithm.t("tab_nota_sem_umidade"))
    assert nota in algorithm.coverage_notes(r)                        # sem dizer: deduz do relatorio
    assert nota in algorithm.coverage_notes(r, twi_calculado=False)
    assert nota not in algorithm.coverage_notes(r, twi_calculado=True)
