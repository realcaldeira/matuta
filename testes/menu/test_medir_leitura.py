"""A régua da leitura do pedido: a nota de cada leitura e a conta que compara duas."""
import unittest

import medir_leitura as m


class Regua(unittest.TestCase):
    def nota(self, lido, pede=True, linguagem="py", nome="dobro"):
        return m.nota(dict(pede=pede, linguagem=linguagem, nome=nome), lido)

    def test_cada_erro_tem_o_seu_nome(self):
        for lido, esperada in ((("py", "dobro", True), "certo"), (("py", "dobro", False), "não sugeriu"), ((None, "dobro", True), "perguntou"),
                               (("js", "dobro", True), "linguagem errada"), (("py", "triplo", True), "nome errado"), (("py", None, True), "perguntou")):
            with self.subTest(lido):
                self.assertEqual(self.nota(lido), esperada)

    def test_pergunta_so_erra_se_o_menu_oferece_casos(self):
        self.assertEqual(self.nota(("js", "qualquer", False), pede=False), "certo")
        self.assertEqual(self.nota(("py", "dobro", True), pede=False), "sugeriu numa pergunta")

    def test_livre_aceita_o_que_o_menu_executa(self):
        self.assertEqual(self.nota(("ts", "inventado", True), linguagem="livre", nome="livre"), "certo")
        self.assertEqual(self.nota(("outra", "inventado", True), linguagem="livre", nome="livre"), "linguagem errada")

    def test_o_nome_muda_de_jeito_de_escrever_numa_conversao(self):
        self.assertEqual(self.nota(("js", "calcularFrete", True), linguagem="js", nome="calcular_frete"), "certo")

    def test_a_conta_so_olha_os_pedidos_em_que_uma_das_duas_errou(self):
        notas = lambda s: [dict(pedido=str(n), quem="a" if n < 6 else "b", nota="certo" if c == "1" else "nome errado") for n, c in enumerate(s)]
        a, b = notas("1111111100110"), notas("0000000011110")
        self.assertEqual(m.pareada(a, b), (8, 2, 0.109375))  # 8 a 2 no cara ou coroa: 2 * (1 + 10 + 45) / 1024
        self.assertEqual(m.pareada(a, a), (0, 0, 1.0))

    def test_a_conta_recusa_listas_de_pedidos_diferentes(self):
        a = [dict(pedido="um", quem="a", nota="certo")]
        with self.assertRaises(ValueError):
            m.pareada(a, [dict(a[0], pedido="outro")])


if __name__ == "__main__":
    unittest.main()
