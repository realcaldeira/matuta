"""Testes das contas da prova. Uso: python3 -m unittest testes/programacao/test_comparar.py"""
import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import comparar  # noqa: E402


class Permutacao(unittest.TestCase):
    def test_todas_para_o_mesmo_lado_so_empata_com_o_oposto(self):
        self.assertEqual(comparar.permutacao([0.2] * 5), 2 / 2 ** 5)  # só a troca de todos os sinais dá uma soma tão grande

    def test_sem_diferenca_nenhuma_o_p_e_1(self):
        self.assertEqual(comparar.permutacao([0, 0, 0]), 1)

    def test_diferencas_que_se_anulam_dao_p_1(self):
        self.assertEqual(comparar.permutacao([0.4, -0.4, 0.2, -0.2]), 1)

    def test_tarefa_empatada_nao_muda_o_p(self):
        self.assertEqual(comparar.permutacao([0.2, 0.4, 0.6]), comparar.permutacao([0.2, 0.4, 0.6, 0, 0]))

    def test_o_sentido_da_diferenca_nao_muda_o_p(self):
        d = [0.2, -0.4, 0.6, 0.8, 0.2]
        self.assertEqual(comparar.permutacao(d), comparar.permutacao([-x for x in d]))

    def test_exata_e_sorteada_concordam(self):
        sorteio = random.Random(7)
        d = [sorteio.gauss(0.1, 0.3) for _ in range(16)]
        self.assertAlmostEqual(comparar.permutacao(d), comparar.permutacao(d, limite=0), delta=0.01)


class Intervalo(unittest.TestCase):
    def test_diferencas_iguais_dao_intervalo_sem_largura(self):
        for ponta in comparar.intervalo([0.2] * 10):
            self.assertAlmostEqual(ponta, 0.2)

    def test_contem_a_media_e_repete_o_mesmo_resultado(self):
        d = [0.6, 0.2, 0, -0.2, 0.4, 0.8, 0, 0.2]
        a, b = comparar.intervalo(d)
        self.assertLess(a, sum(d) / len(d))
        self.assertGreater(b, sum(d) / len(d))
        self.assertEqual((a, b), comparar.intervalo(d))


class PorTarefa(unittest.TestCase):
    def linha(self, forma, tarefa, passou, tokens):
        return dict(config=forma, tarefa=tarefa, passou=passou, tokens=tokens)

    def test_cada_tarefa_pesa_o_mesmo(self):
        # t1 foi de 0 de 4 para 4 de 4, e t2 ficou em 1 de 1: a diferença é a média das tarefas (50%), não a das respostas
        linhas = ([self.linha("a", "t1", False, 100)] * 4 + [self.linha("b", "t1", True, 50)] * 4
                  + [self.linha("a", "t2", True, 100), self.linha("b", "t2", True, 50)])
        self.assertEqual(comparar.diferencas(linhas, "b", "a"), [1, 0])

    def test_tokens_sao_comparados_pela_razao(self):
        linhas = [self.linha("a", "t1", True, 100), self.linha("b", "t1", True, 50),
                  self.linha("a", "t2", True, 1000), self.linha("b", "t2", True, 2000)]
        d = comparar.razoes(linhas, "b", "a")
        self.assertAlmostEqual(d[0], math.log(0.5))
        self.assertAlmostEqual(sum(d), 0)  # metade numa tarefa e o dobro na outra: na média, o mesmo tamanho

    def test_tarefa_que_falta_numa_das_formas_e_erro(self):
        linhas = [self.linha("a", "t1", True, 1), self.linha("a", "t2", True, 1), self.linha("b", "t1", True, 1)]
        with self.assertRaises(ValueError):
            comparar.diferencas(linhas, "b", "a")

    def test_juntar_formas_da_o_mesmo_peso_a_cada_uma(self):
        # t1: 4 de 4 num jeito de pedir e 0 de 1 no outro. Juntos valem a média dos dois (50%), e não 4 de 5
        linhas = ([self.linha("a", "t1", True, 1)] * 4 + [self.linha("a casos", "t1", False, 1)]
                  + [self.linha("b", "t1", False, 1), self.linha("b casos", "t1", False, 1)])
        self.assertEqual(comparar.diferencas(linhas, ("a", "a casos"), ("b", "b casos")), [0.5])

    def test_tarefa_que_falta_em_uma_das_formas_juntas_e_erro(self):
        linhas = [self.linha("a", t, True, 1) for t in ("t1", "t2")] + [self.linha("a casos", "t1", True, 1)] \
            + [self.linha(f, t, True, 1) for f in ("b", "b casos") for t in ("t1", "t2")]
        with self.assertRaises(ValueError):
            comparar.diferencas(linhas, ("a", "a casos"), ("b", "b casos"))

    def test_avisa_quando_faltam_rodadas(self):
        linhas = [self.linha("a", "t1", True, 1)] * 5 + [self.linha("a", "t2", True, 1)] * 4
        self.assertEqual(comparar.incompletas(linhas), {"a": ["t2"]})
        self.assertEqual(comparar.incompletas(linhas + [self.linha("a", "t2", True, 1)]), {})


class Arredondar(unittest.TestCase):
    def test_meio_sobe_como_na_pagina_de_resultados(self):
        # o formato do Python arredonda 264,5 para 264 e 229,5 para 230, o par mais perto
        self.assertEqual([comparar.inteiro(x) for x in (264.5, 229.5, 948.5, 174.8, 155)], [265, 230, 949, 175, 155])

    def test_diferenca_zero_nao_ganha_sinal_de_menos(self):
        self.assertEqual([comparar.pontos(x) for x in (-1e-17, 0.055, -0.1)], ["0", "+6", "-10"])


class Placar(unittest.TestCase):
    """O resumo que docs/graficos.py lê para o quadro dos três modelos."""

    def test_conta_por_linguagem_e_arredonda_os_tokens_com_o_meio_para_cima(self):
        forma = comparar.ORNITH + comparar.SO
        linhas = [dict(config=forma, tarefa="a", passou=True, tokens=10), dict(config=forma, tarefa="a", passou=False, tokens=13),
                  dict(config=forma, tarefa="b", passou=True, tokens=20), dict(config=forma, tarefa="b", passou=True, tokens=11)]
        self.assertEqual(comparar.placar(linhas, {"a": "py", "b": "js"}),
                         {forma: dict(todas=[3, 4], python=[1, 2], javascript=[2, 2], tokens_mediana=12, tokens_media=14)})

    def test_forma_sem_resposta_nao_aparece(self):
        self.assertEqual(comparar.placar([], {}), {})


if __name__ == "__main__":
    unittest.main()
