import unittest
from itertools import permutations
from types import SimpleNamespace

from src.modulos.alocacao_diaria.application.services.rodizio_semanal import (
    calcular_onibus_da_semana,
)


def item(rota, placa, turno="ida"):
    return SimpleNamespace(rota_id=rota, onibus_id=placa, turno=turno)


class RodizioSemanalTest(unittest.TestCase):
    def test_preserva_todas_as_permutacoes_escolhidas_na_semana_inicial(self):
        for placas in permutations(("AAA1A11", "BBB2B22", "CCC3C33")):
            with self.subTest(placas=placas):
                itens = [item(rota, placa) for rota, placa in enumerate(placas, 1)]
                self.assertEqual(
                    calcular_onibus_da_semana(itens, 0),
                    {(rota, "ida"): placa for rota, placa in enumerate(placas, 1)},
                )

    def test_avanca_a_partir_do_onibus_escolhido_e_retorna_apos_o_ciclo(self):
        itens = [item(1, "BBB2B22"), item(2, "AAA1A11"), item(3, "CCC3C33")]
        self.assertEqual(calcular_onibus_da_semana(itens, 1), {
            (1, "ida"): "CCC3C33", (2, "ida"): "BBB2B22", (3, "ida"): "AAA1A11",
        })
        self.assertEqual(calcular_onibus_da_semana(itens, 3), calcular_onibus_da_semana(itens, 0))

    def test_turnos_independentes_e_onibus_nao_se_repetem_por_turno(self):
        itens = [item(1, "BBB2B22"), item(2, "AAA1A11"), item(1, "CCC3C33", "volta")]
        for semana in range(8):
            escala = calcular_onibus_da_semana(itens, semana)
            self.assertNotEqual(escala[(1, "ida")], escala[(2, "ida")])
            self.assertEqual(escala[(1, "volta")], "CCC3C33")

    def test_ordem_dos_itens_nao_altera_o_resultado(self):
        itens = [item(4, "BBB2B22"), item(2, "AAA1A11")]
        self.assertEqual(calcular_onibus_da_semana(itens, 5), calcular_onibus_da_semana(reversed(itens), 5))

    def test_normaliza_placa_e_aceita_conjunto_vazio(self):
        self.assertEqual(calcular_onibus_da_semana([item(1, " aaa-1a11 ")], 51), {(1, "ida"): "AAA1A11"})
        self.assertEqual(calcular_onibus_da_semana([], 0), {})
