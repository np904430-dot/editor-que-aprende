"""Cria vídeos com cortes em tempos conhecidos e confere se o programa os acha."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import medir  # noqa: E402


def criar(destino, planos, som=True):
    """planos: lista de (cor, segundos)."""
    entradas, total = [], sum(d for _, d in planos)
    for cor, d in planos:
        entradas += ["-f", "lavfi", "-i", f"color={cor}:s=320x180:r=30:d={d}"]
    juncao = "".join(f"[{i}:v]" for i in range(len(planos))) + f"concat=n={len(planos)}[v]"
    if som:
        entradas += ["-f", "lavfi", "-i", f"sine=440:d={total}"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *entradas, "-filter_complex", juncao, "-map", "[v]",
                    *(["-map", f"{len(planos)}:a"] if som else []), "-pix_fmt", "yuv420p", str(destino)],
                   check=True)


class Medir(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.p = Path(cls.tmp.name)
        criar(cls.p / "a b ção.mp4", [("white", 1), ("blue", 2), ("yellow", 1.5)])
        criar(cls.p / "buraco.mp4", [("white", 1), ("black", 0.5), ("yellow", 1)], som=False)
        cls.m = medir.medir(cls.p / "a b ção.mp4")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_acha_os_cortes_no_tempo_certo(self):
        self.assertEqual(len(self.m["cortes"]), 2)
        for achado, certo in zip(self.m["cortes"], (1.0, 3.0)):
            self.assertAlmostEqual(achado, certo, delta=0.04)

    def test_medidas_basicas(self):
        self.assertEqual((self.m["largura"], self.m["altura"], self.m["qps"]), (320, 180, 30))
        self.assertAlmostEqual(self.m["plano_mediano"], 1.5, delta=0.05)
        self.assertEqual(self.m["trechos_pretos"], [])
        self.assertIsNotNone(self.m["volume_medio_db"])

    def test_acha_buraco_preto_e_aceita_video_mudo(self):
        m = medir.medir(self.p / "buraco.mp4")
        self.assertEqual(len(m["trechos_pretos"]), 1)
        self.assertAlmostEqual(m["trechos_pretos"][0][0], 1.0, delta=0.05)
        self.assertIsNone(m["volume_medio_db"])

    def test_cenas_de_cor_parecida_e_camera_andando(self):
        """Dois trechos parecidos e em movimento: um corte só, no lugar certo."""
        v = self.p / "parecidas.mp4"
        fundo = "geq=r='{r}+30*sin((X+T*60)/25)':g='60+30*sin(Y/25)':b='40':s=320x180"
        partes = [f"nullsrc=s=320x180:r=30:d=2,format=rgb24,{fundo.format(r=r).rsplit(':s=', 1)[0]}" for r in (110, 150)]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", partes[0], "-f", "lavfi", "-i", partes[1],
                        "-filter_complex", "[0][1]concat=n=2,format=yuv420p", str(v)], check=True)
        cortes = medir.medir(v)["cortes"]
        self.assertEqual(len(cortes), 1, cortes)
        self.assertAlmostEqual(cortes[0], 2.0, delta=0.04)

    def test_avisa_imagem_esticada(self):
        v = self.p / "esticada.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=red:s=320x180:r=30:d=1",
                        "-vf", "setsar=16/9", "-pix_fmt", "yuv420p", str(v)], check=True)
        self.assertIn("esticada", self.rodar("comparar", v, v).stdout)

    def rodar(self, *args):
        return subprocess.run([sys.executable, str(RAIZ / "medir.py"), *map(str, args)],
                              capture_output=True, text=True, encoding="utf-8")

    def test_estudar_cria_ficha_e_nao_apaga_a_antiga(self):
        args = ("estudar", self.p / "a b ção.mp4", "--nome", "teste", "--saida", self.p)
        self.assertEqual(self.rodar(*args).returncode, 0)
        ficha = self.p / "teste" / "ficha.md"
        self.assertGreater((self.p / "teste" / "quadros.jpg").stat().st_size, 1000)
        ficha.write_text("minhas anotações", "utf-8")
        self.assertNotEqual(self.rodar(*args).returncode, 0)
        self.assertEqual(ficha.read_text("utf-8"), "minhas anotações")

    def test_comparar_avisa_do_buraco(self):
        r = self.rodar("comparar", self.p / "a b ção.mp4", self.p / "buraco.mp4")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("tela preta de 1", r.stdout)
        self.assertIn("sem som", r.stdout)

    def test_arquivo_que_nao_existe(self):
        r = self.rodar("estudar", "nao-existe.mp4")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Não achei o arquivo", r.stderr)


if __name__ == "__main__":
    unittest.main()
