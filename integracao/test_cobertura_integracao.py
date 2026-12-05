"""Tabela de cobertura topografica, gravada e lida de volta com o GDAL de verdade.

O que se confere: o arquivo que sai ao lado dos produtos abre como tabela, com os
numeros como numeros; diz o mesmo que o registro tecnico; e nunca derruba o
calculo -- sem driver XLSX vira CSV, arquivo aberto em outro programa vira um
arquivo novo ao lado, e qualquer outra falha vira aviso.
"""
import importlib.util
import json
import os

import numpy as np

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXEMPLO = os.path.join(RAIZ, "exemplo")


def _parametros(saida, **extras):
    spec = importlib.util.spec_from_file_location("tt_exemplo_parametros_cobertura",
                                                  os.path.join(EXEMPLO, "executar.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    parametros = modulo.parametros(os.path.join(EXEMPLO, "mde.tif"), os.path.join(EXEMPLO, "origem.geojson"),
                                   os.path.join(EXEMPLO, "destino.geojson"), None, saida)
    parametros.update(extras)
    return parametros


def _ler(ogr, caminho):
    """[(nome da camada, [(nome, tipo) de cada campo], [linhas])] de cada camada do arquivo.

    Nome e tipo saem antes de fechar a fonte: o FieldDefn e da fonte, e lido depois dela
    fechada devolvia lixo no QGIS 3.40 (nome vazio, uma vez em 05/12).
    """
    fonte = ogr.Open(caminho)
    saida = []
    for indice in range(fonte.GetLayerCount()):
        camada = fonte.GetLayer(indice)
        definicao = camada.GetLayerDefn()
        campos = [(definicao.GetFieldDefn(i).GetName(), definicao.GetFieldDefn(i).GetType())
                  for i in range(definicao.GetFieldCount())]
        linhas = [[feicao.GetField(i) for i in range(len(campos))] for feicao in camada]
        saida.append((camada.GetName(), campos, linhas))
    fonte = None
    return saida


class _Feedback:
    def __init__(self):
        self.info, self.avisos = [], []

    def pushInfo(self, texto):
        self.info.append(texto)

    def pushWarning(self, texto):
        self.avisos.append(texto)


def _relatorio(plugin):
    dem = np.tile(np.arange(100, dtype=float), (100, 1)) + 1000.0
    zonas = dem < 1050.0
    return plugin.zone_representativeness(zonas, np.ones(dem.shape, bool), {"altitude": dem})


def test_o_exemplo_grava_a_tabela_e_ela_diz_o_mesmo_que_o_registro(executar, ogr, plugin, tmp_path):
    resultado, feedback, erro = executar(_parametros(str(tmp_path / "c.gpkg")))
    assert erro is None, erro
    caminho = resultado["OUTPUT_COVERAGE"]
    assert caminho == str(tmp_path / "c_cobertura.xlsx") and os.path.isfile(caminho)
    assert feedback.procurar("Tabela de cobertura topográfica salva")

    with open(resultado["OUTPUT_DEBUG_LOG"], encoding="utf-8") as log:
        eventos = [json.loads(linha) for linha in log if linha.strip()]
    relatorio = next(e for e in eventos if e.get("event") == "representatividade_das_zonas")
    salva = next(e for e in eventos if e.get("event") == "tabela_cobertura_salva")
    assert salva["formato"] == "XLSX"

    (aba, campos, linhas), (aba_notas, _, notas) = _ler(ogr, caminho)
    texto = plugin.mensagens.texto
    assert aba == texto("tab_folha_dados", "pt") and aba_notas == texto("tab_folha_notas", "pt")
    assert [nome for nome, _ in campos] == [texto(k, "pt") for k, _ in plugin._TABELA_COLUNAS]
    # numeros como numeros, e nao como texto
    assert [tipo for _, tipo in campos[1:7]] == [ogr.OFTInteger] + [ogr.OFTReal] * 5
    for nome, chave, _ in plugin._TABELA_VARIAVEIS:
        if nome not in relatorio:
            continue
        minhas = [linha for linha in linhas if linha[0] == texto(chave, "pt")]
        assert len(minhas) == len(relatorio[nome]["situacao_por_faixa"])
        cobertas = sum(linha[7] == texto("tab_sit_coberta", "pt") for linha in minhas)
        assert cobertas == relatorio[nome]["faixas_cobertas"], nome
        for linha, razao in zip(minhas, relatorio[nome]["razao_por_faixa"]):
            assert linha[6] == razao or (razao is None and linha[6] is None)
    # a aba "Como ler" so tem texto: o GDAL nao reconhece o cabecalho e o le como linha
    assert aba_notas == "Como ler"
    assert notas[0] == [texto("tab_col_topico", "pt"), texto("tab_col_explicacao", "pt")]
    assert [tuple(linha) for linha in notas[1:]] == plugin.coverage_notes(
        {nome: relatorio[nome] for nome in ("altitude", "face_norte", "umidade") if nome in relatorio})
    assert plugin.PLUGIN_VERSION in str(notas)


def test_a_tabela_abre_formatada_no_excel(executar, ogr, plugin, tmp_path):
    """Larguras, cabecalho congelado e em negrito, filtro, casas decimais e quebra de linha nas notas."""
    import re
    import zipfile

    resultado, _, erro = executar(_parametros(str(tmp_path / "f.gpkg"), START_POINT_FILE=None,
                                              END_POINT_FILE=None))
    assert erro is None, erro
    caminho = resultado["OUTPUT_COVERAGE"]
    with zipfile.ZipFile(caminho) as arquivo:
        assert arquivo.testzip() is None
        estilos = arquivo.read("xl/styles.xml").decode("utf-8")
        dados = arquivo.read("xl/worksheets/sheet1.xml").decode("utf-8")
        leitura = arquivo.read("xl/worksheets/sheet2.xml").decode("utf-8")
        livro = arquivo.read("xl/workbook.xml").decode("utf-8")
    assert not [p for p in os.listdir(tmp_path) if "formatando" in p]
    assert "<b/>" in estilos and 'wrapText="1"' in estilos
    for aba in (dados, leitura):
        assert 'state="frozen"' in aba and 'customWidth="1"' in aba
    assert '<autoFilter ref="A1:H31"/>' in dados and "_xlnm._FilterDatabase" in livro
    larguras = [float(w) for w in re.findall(r'<col min="\d+" max="\d+" width="([\d.]+)"', dados)]
    assert len(larguras) == 8 and larguras[0] >= len("Face norte/sul (−1 sul, +1 norte)")
    # o cabecalho e cada celula da tabela tem estilo; os valores continuam os que o GDAL gravou
    assert len(re.findall(r'<c r="[A-H]1"[^>]* s="', dados)) == 8
    (_, campos, linhas), (_, _, notas) = _ler(ogr, caminho)
    assert len(linhas) == 30 and len(notas) == len(plugin.coverage_notes(_relatorio_do_log(resultado))) + 1


def test_se_a_formatacao_falhar_a_tabela_sai_sem_formato(executar, plugin, tmp_path, monkeypatch):
    def quebra(*_args, **_kwargs):
        raise ValueError("teste")
    monkeypatch.setattr(plugin, "_formatar_xlsx", quebra)
    resultado, feedback, erro = executar(_parametros(str(tmp_path / "n.gpkg"), START_POINT_FILE=None,
                                                     END_POINT_FILE=None))
    assert erro is None, erro
    assert os.path.isfile(resultado["OUTPUT_COVERAGE"])
    assert feedback.procurar("Tabela de cobertura topográfica salva")


def _relatorio_do_log(resultado):
    with open(resultado["OUTPUT_DEBUG_LOG"], encoding="utf-8") as log:
        eventos = [json.loads(linha) for linha in log if linha.strip()]
    relatorio = next(e for e in eventos if e.get("event") == "representatividade_das_zonas")
    return {nome: relatorio[nome] for nome in ("altitude", "face_norte", "umidade") if nome in relatorio}


def test_rodar_de_novo_substitui_a_tabela(executar, tmp_path):
    for _ in range(2):
        resultado, _, erro = executar(_parametros(str(tmp_path / "d.gpkg"), START_POINT_FILE=None,
                                                  END_POINT_FILE=None))
        assert erro is None, erro
    assert resultado["OUTPUT_COVERAGE"] == str(tmp_path / "d_cobertura.xlsx")
    assert sorted(p for p in os.listdir(tmp_path) if "cobertura" in p) == ["d_cobertura.xlsx"]


def test_sem_zonas_nao_ha_tabela(executar, tmp_path):
    resultado, _, erro = executar(_parametros(str(tmp_path / "s.gpkg"), GENERATE_ZONES=False))
    assert erro is None, erro
    assert "OUTPUT_COVERAGE" not in resultado
    assert not [p for p in os.listdir(tmp_path) if "cobertura" in p]


def test_sem_drenagem_a_tabela_fica_sem_umidade_e_a_nota_diz_por_que(executar, ogr, plugin, tmp_path):
    resultado, _, erro = executar(_parametros(str(tmp_path / "u.gpkg"), STREAMS_FROM_DEM=False,
                                              START_POINT_FILE=None, END_POINT_FILE=None))
    assert erro is None, erro
    (_, _, linhas), (_, _, notas) = _ler(ogr, resultado["OUTPUT_COVERAGE"])
    texto = plugin.mensagens.texto
    variaveis = {linha[0] for linha in linhas}
    assert texto("tab_var_umidade", "pt") not in variaveis
    assert variaveis == {texto("tab_var_altitude", "pt"), texto("tab_var_face", "pt")}
    assert [texto("tab_top_variaveis", "pt"), texto("tab_nota_sem_umidade", "pt")] in notas


def test_sem_driver_xlsx_a_tabela_sai_em_csv(plugin, ogr, tmp_path, monkeypatch):
    original = plugin.ogr.GetDriverByName
    monkeypatch.setattr(plugin.ogr, "GetDriverByName",
                        lambda nome: None if nome == "XLSX" else original(nome))
    feedback = _Feedback()
    caminho = plugin.save_coverage_table(_relatorio(plugin), str(tmp_path / "x.gpkg"), feedback)
    monkeypatch.undo()
    assert caminho == str(tmp_path / "x_cobertura.csv")
    assert os.path.isfile(caminho + "t")                     # o .csvt guarda os tipos
    with open(caminho, "rb") as arquivo:
        assert arquivo.read(3) == b"\xef\xbb\xbf"             # BOM: o Excel le os acentos
    _, campos, linhas = _ler(ogr, caminho)[0]
    assert campos[4][1] == ogr.OFTReal and len(linhas) == 10
    assert any("CSV" in m for m in feedback.info)


def test_arquivo_aberto_em_outro_programa_grava_ao_lado(plugin, tmp_path, monkeypatch):
    feedback = _Feedback()
    primeiro = plugin.save_coverage_table(_relatorio(plugin), str(tmp_path / "b.gpkg"), feedback)
    assert primeiro == str(tmp_path / "b_cobertura.xlsx")

    def bloqueado(caminho):
        raise PermissionError(caminho)

    monkeypatch.setattr(plugin.os, "remove", bloqueado)
    segundo = plugin.save_coverage_table(_relatorio(plugin), str(tmp_path / "b.gpkg"), feedback)
    monkeypatch.undo()
    assert segundo and segundo != primeiro and os.path.isfile(segundo)
    assert os.path.basename(segundo).startswith("b_cobertura_") and segundo.endswith(".xlsx")
    assert feedback.avisos and segundo in feedback.avisos[-1]


def test_falha_ao_gravar_vira_aviso_e_nao_erro(plugin, tmp_path, monkeypatch):
    def quebra(*args, **kwargs):
        raise RuntimeError("disco cheio")

    monkeypatch.setattr(plugin, "_gravar_tabela", quebra)
    feedback = _Feedback()
    assert plugin.save_coverage_table(_relatorio(plugin), str(tmp_path / "f.gpkg"), feedback) is None
    assert feedback.avisos and "disco cheio" in feedback.avisos[-1]


def test_relevo_plano_grava_limites_distintos_com_casas(ogr, plugin, tmp_path):
    """Faixas de 0,8 m: limites com uma casa, no formato de duas casas, e nao inteiros repetidos."""
    import re
    import zipfile
    dem = np.tile(np.linspace(10.0, 18.0, 100)[:, None], (1, 100))
    r = plugin.zone_representativeness(dem < 14.0, np.ones(dem.shape, bool), {"altitude": dem})
    caminho = plugin.save_coverage_table(r, str(tmp_path / "p.gpkg"))
    _, _, linhas = _ler(ogr, caminho)[0]
    assert all(linha[3] > linha[2] for linha in linhas) and linhas[0][3] == 10.8
    with zipfile.ZipFile(caminho) as arquivo:
        dados = arquivo.read("xl/worksheets/sheet1.xml").decode("utf-8")
        estilos = arquivo.read("xl/styles.xml").decode("utf-8")
    formatos = re.findall(r"<xf [^>]*>", estilos.split("<cellXfs")[1].split("</cellXfs>")[0])
    estilo = int(re.search(r'<c r="C2"[^>]* s="(\d+)"', dados).group(1))
    assert 'numFmtId="2"' in formatos[estilo]
