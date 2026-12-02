import base64
from datetime import date
from io import BytesIO
import re
from unittest import TestCase
from zipfile import ZipFile
import zlib

from openpyxl import load_workbook
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from src.modulos.relatorios.application.dtos.relatorio_transporte_dto import RelatorioTransporteDTO
from src.modulos.relatorios.infrastructure.services.gerador_relatorio_transporte_pdf import (
    CardsResumo, gerar_pdf,
)
from src.modulos.relatorios.infrastructure.services.gerador_relatorio_transporte_planilha import gerar_planilha


def _relatorio(tipo="geral", texto="=SOMA(1+1)"):
    return RelatorioTransporteDTO(
        filtros=dict(tipo=tipo, data_inicio=date(2026, 11, 23), data_fim=date(2026, 11, 27),
                     faculdade_nome=texto, bairro_nome=texto),
        emitido_por="QA", emitido_em=date(2026, 11, 30),
        total_agendamentos=3, total_embarques=1, total_faltas=1, total_pendentes=1,
        taxa_comparecimento=33.3, taxa_faltas=33.3, rota_maior_demanda=texto,
        linhas=[dict(data=date(2026, 11, 23), rota=texto, localidades=[texto],
                     faculdades_destino=[texto], agendados=3, embarques=1, faltas=1,
                     pendentes=1, taxa_presenca=33.3)],
        motoristas=[dict(nome=texto, dias_trabalhados=0, rotas_alocadas=texto, escala=texto)],
        por_faculdade=[dict(nome=texto, agendamentos=3, embarques=1, faltas=1, pendentes=1)],
        por_bairro=[dict(nome=texto, agendamentos=3, embarques=1, faltas=1, pendentes=1)],
    )


def _conteudo_pdf(arquivo):
    """Lê os streams reais do ReportLab, sem executar conteúdo do documento."""
    return b"\n".join(
        zlib.decompress(base64.a85decode(stream.strip(), adobe=True))
        for stream in re.findall(rb"stream\r?\n(.*?)endstream", arquivo, re.S)
    )


class ExportacaoRelatorioHU022Test(TestCase):
    def test_planilhas_preservam_textos_literais_e_numeros_em_todas_as_abas(self):
        for tipo in ("geral", "agendamentos_embarques", "motoristas"):
            for texto in ("=SOMA(1+1)", "+QA", "-QA", "@QA"):
                with self.subTest(tipo=tipo, texto=texto):
                    arquivo = gerar_planilha(_relatorio(tipo, texto))
                    workbook = load_workbook(BytesIO(arquivo), data_only=False)
                    encontrados = 0
                    for folha in workbook:
                        for linha in folha:
                            for celula in linha:
                                self.assertNotEqual(celula.data_type, "f")
                                if celula.value == texto:
                                    encontrados += 1
                                    self.assertEqual(celula.data_type, "s")
                    self.assertGreaterEqual(encontrados, 6)
                    self.assertEqual(workbook["Resumo"]["B7"].value, 3)
                    self.assertEqual(workbook["Resumo"]["B7"].data_type, "n")
                    self.assertEqual(workbook["Resumo"]["B9"].value, 33.3)
                    with ZipFile(BytesIO(arquivo)) as zipfile:
                        for nome in zipfile.namelist():
                            if nome.startswith("xl/worksheets/") and nome.endswith(".xml"):
                                self.assertNotRegex(zipfile.read(nome), rb"<f(?:\s|>)")

    def test_pdf_sem_operacao_exibe_mensagem_mesmo_com_motoristas_cadastrados(self):
        relatorio = _relatorio("motoristas", "Motorista QA")
        relatorio.mensagem = "Nenhum dado encontrado para os filtros informados."
        conteudo = _conteudo_pdf(gerar_pdf(relatorio))
        self.assertIn(relatorio.mensagem.encode(), conteudo)
        self.assertIn(b"Motorista QA", conteudo)

    def test_card_preserva_nome_completo_e_adapta_altura(self):
        nome = "Rota Universitaria " + "com percurso pelo Centro " * 5 + "CampusFinalQA"
        itens = [("Agendamentos", "3", "#153E78")] * 3
        card = CardsResumo(itens + [("Rota com maior demanda", nome, "#153E78")], 180 * mm)
        arquivo = BytesIO()
        canvas = Canvas(arquivo)
        card.drawOn(canvas, 0, 0)
        canvas.save()
        self.assertGreater(card.height, 25 * mm)
        self.assertIn(b"CampusFinalQA", _conteudo_pdf(arquivo.getvalue()))

    def test_card_quebra_palavra_longa_sem_ultrapassar_largura(self):
        card = CardsResumo([("Rota", "R" * 150, "#153E78")] * 4, 180 * mm)
        arquivo = BytesIO()
        canvas = Canvas(arquivo)
        card.drawOn(canvas, 0, 0)
        canvas.save()
        trechos = re.findall(rb"\((R+)\) Tj", _conteudo_pdf(arquivo.getvalue()))
        self.assertEqual(sum(map(len, trechos)), 600)
        for trecho in trechos:
            self.assertLessEqual(stringWidth(trecho.decode(), "Helvetica-Bold", 8.4),
                                 (180 * mm - 3 * 2.2 * mm) / 4 - 5 * mm)
