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


if __name__ == "__main__":
    unittest.main()
