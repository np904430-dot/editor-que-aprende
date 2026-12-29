"""Mede um vídeo no seu computador, sem enviar nada para fora.

  python medir.py estudar  referencia.mp4 --nome meu-estilo
  python medir.py comparar referencia.mp4 minha-edicao.mp4

Precisa só do Python 3.10+ e do ffmpeg/ffprobe no PATH.
"""
import argparse
import array
import json
import math
import re
import shutil
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from operator import sub
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
GRADE = (24, 14)     # miniatura usada para comparar cores
TAXA = 8000          # amostras por segundo usadas só para medir volume
LIMIAR = 0.04        # pulo mínimo de cor para contar como corte
SILENCIO = -90.0     # piso, em dB


class ErroDeMedida(Exception):
    pass


def rodar(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        raise ErroDeMedida(r.stderr.decode("utf-8", "replace").strip()[-600:])
    return r.stdout


def informacoes(video):
    bruto = rodar(["ffprobe", "-v", "error", "-show_entries",
                   "format=duration:stream=codec_type,width,height,avg_frame_rate,sample_aspect_ratio",
                   "-of", "json", str(video)])
    dados = json.loads(bruto)
    imagem = next((x for x in dados["streams"] if x["codec_type"] == "video"), None)
    if not imagem:
        raise ErroDeMedida(f"{video} não tem imagem.")
    n, d = imagem["avg_frame_rate"].split("/")
    pixel = imagem.get("sample_aspect_ratio", "1:1")
    return {
        "largura": imagem["width"], "altura": imagem["height"],
        "qps": round(int(n) / int(d), 3) if int(d) else 0,
        "pixel_quadrado": pixel in ("1:1", "0:1", "N/A"),
        "duracao": round(float(dados["format"]["duration"]), 3),
        "tem_audio": any(x["codec_type"] == "audio" for x in dados["streams"]),
    }


def cortes_e_brilho(video, qps, limiar):
    """Compara as cores de cada quadro com as do anterior, numa miniatura.

    Corte é um pulo de cor que passa do limiar e também se destaca dos quadros
    vizinhos. Assim, câmera em movimento não vira corte.
    """
    qps = min(qps or 30, 30)
    bruto = rodar(["ffmpeg", "-v", "error", "-i", str(video), "-an", "-vf",
                   f"fps={qps},scale={GRADE[0]}:{GRADE[1]}:flags=area",
                   "-pix_fmt", "rgb24", "-f", "rawvideo", "-"])
    n = GRADE[0] * GRADE[1] * 3
    quadros = [bruto[i:i + n] for i in range(0, len(bruto) - n + 1, n)]
    pulo = [0.0] + [sum(map(abs, map(sub, x, y))) / n / 255 for x, y in zip(quadros, quadros[1:])]
    achados = []
    for i, valor in enumerate(pulo):
        vizinhos = pulo[max(1, i - 8):max(1, i - 1)] + pulo[i + 2:i + 9]
        comum = statistics.median(vizinhos) if vizinhos else 0
        # dois avisos colados são o mesmo corte (clarão, fusão curta)
        if (valor >= limiar and valor >= 5 * (comum + 0.002)
                and (not achados or i / qps - achados[-1][0] > 0.25)):
            achados.append((round(i / qps, 3), valor))
    # o que é pequeno perto dos outros cortes do mesmo vídeo costuma ser efeito
    piso = 0.35 * statistics.median(v for _, v in achados) if achados else 0
    cortes = [t for t, v in achados if v >= piso]
    return cortes, [(i / qps, sum(q) / n) for i, q in enumerate(quadros)]


def trechos_pretos(brilho, duracao, limite=3.0, minimo=0.1):
    saida, inicio = [], None
    for t, y in brilho:
        if y <= limite and inicio is None:
            inicio = t
        elif y > limite and inicio is not None:
            if t - inicio >= minimo:
                saida.append([round(inicio, 2), round(t, 2)])
            inicio = None
    if inicio is not None and duracao - inicio >= minimo:
        saida.append([round(inicio, 2), round(duracao, 2)])
    return saida


def volume_por_segundo(video):
    pcm = array.array("h")
    bruto = rodar(["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1",
                   "-ar", str(TAXA), "-f", "s16le", "-"])
    pcm.frombytes(bruto[:len(bruto) // 2 * 2])
    if sys.byteorder == "big":
        pcm.byteswap()
    saida = []
    for i in range(0, len(pcm), TAXA):
        bloco = pcm[i:i + TAXA]
        if len(bloco) < TAXA // 4:
            break
        rms = math.sqrt(sum(a * a for a in bloco) / len(bloco)) / 32768
        saida.append(round(max(SILENCIO, 20 * math.log10(rms)), 1) if rms else SILENCIO)
    return saida


def medir(video, limiar=LIMIAR):
    video = Path(video)
    if not video.is_file():
        raise ErroDeMedida(f"Não achei o arquivo: {video}")
    info = informacoes(video)
    with ThreadPoolExecutor(2) as grupo:
        imagem = grupo.submit(cortes_e_brilho, video, info["qps"], limiar)
        som = grupo.submit(volume_por_segundo, video) if info["tem_audio"] else None
        cortes, brilho = imagem.result()
        volume = som.result() if som else []
    pontos = [0.0, *cortes, info["duracao"]]
    planos = [round(b - a, 3) for a, b in zip(pontos, pontos[1:])]
    com_som = [v for v in volume if v > -60]
    return {
        **info, "limiar_de_corte": limiar, "cortes": cortes,
        "numero_de_cortes": len(cortes),
        "cortes_por_minuto": round(len(cortes) * 60 / info["duracao"], 1),
        "plano_mediano": round(statistics.median(planos), 2),
        "plano_mais_curto": round(min(planos), 2), "plano_mais_longo": round(max(planos), 2),
        "primeiro_corte": cortes[0] if cortes else None,
        "trechos_pretos": trechos_pretos(brilho, info["duracao"]),
        "volume_medio_db": round(statistics.fmean(com_som), 1) if com_som else None,
        "volume_por_segundo": volume,
    }


def folha(video, duracao, destino, quadros=20):
    rodar(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-an", "-vf",
           f"fps={quadros / duracao:.6f},scale=360:360:force_original_aspect_ratio=decrease,"
           f"pad=360:360:(ow-iw)/2:(oh-ih)/2,tile=5x{math.ceil(quadros / 5)}",
           "-frames:v", "1", "-q:v", "3", str(destino)])


def br(valor, unidade=""):
    return "não medido" if valor is None else f"{valor}{unidade}".replace(".", ",")


def ficha(nome, m):
    pretos = "; ".join(f"{br(a)} a {br(b)} s" for a, b in m["trechos_pretos"]) or "nenhum"
    lista = " · ".join(br(c) for c in m["cortes"][:80]) or "nenhum"
    if len(m["cortes"]) > 80:
        lista += " · (a lista inteira está em medidas.json)"
    return f"""# Referência: {nome}

## Medido pelo programa
| O quê | Valor |
|---|---|
| Formato | {m['largura']}×{m['altura']}, {br(m['qps'])} quadros por segundo |
| Duração | {br(m['duracao'], ' s')} |
| Cortes achados | {m['numero_de_cortes']} ({br(m['cortes_por_minuto'])} por minuto) |
| Primeiro corte | {br(m['primeiro_corte'], ' s')} |
| Plano mediano | {br(m['plano_mediano'], ' s')} |
| Plano mais curto e mais longo | {br(m['plano_mais_curto'], ' s')} e {br(m['plano_mais_longo'], ' s')} |
| Trechos pretos | {pretos} |
| Volume médio | {br(m['volume_medio_db'], ' dB')} |

Cortes, em segundos: {lista}

A contagem pode errar: fusão lenta escapa, e clarão ou pulo brusco da imagem pode contar como corte.

## Preencher olhando `quadros.jpg`
O agente escreve aqui o que **vê**. O que ele não consegue ver ou ouvir, ele diz que não sabe.

- **Abertura (3 primeiros segundos):**
- **O recurso que mais chama atenção:**
- **Zoom e movimento:**
- **Texto e legenda (posição, cor, tamanho):**
- **Cor:**
- **Como termina:**

## Regras para copiar
De 3 a 6 frases que dá para seguir numa edição. Copie a **técnica**, nunca os clipes, a música ou o texto do autor.

1.

## O que a pessoa corrigiu depois
Data, o que ela disse e a regra que ficou.
"""


def estudar(a):
    nome = re.sub(r"[^\w-]+", "-", a.nome or Path(a.video).stem).strip("-").lower()
    if not nome:
        raise ErroDeMedida("Escolha um nome com letras ou números em --nome.")
    pasta = Path(a.saida or RAIZ / "referencias") / nome
    if (pasta / "ficha.md").exists():
        raise ErroDeMedida(f"Já existe uma ficha em {pasta}. Use outro --nome: "
                           "ela pode ter anotações suas.")
    m = medir(a.video, a.limiar)
    pasta.mkdir(parents=True, exist_ok=True)
    folha(a.video, m["duracao"], pasta / "quadros.jpg")
    (pasta / "medidas.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), "utf-8")
    (pasta / "ficha.md").write_text(ficha(nome, m), "utf-8")
    print(f"{m['numero_de_cortes']} cortes, plano mediano de {br(m['plano_mediano'], ' s')}.")
    print(f"Ficha pronta em {pasta}")


def comparar(a):
    with ThreadPoolExecutor(2) as grupo:
        ref, meu = grupo.map(lambda v: medir(v, a.limiar), (a.referencia, a.edicao))
    campos = [("Duração", "duracao", " s"), ("Cortes por minuto", "cortes_por_minuto", ""),
              ("Primeiro corte", "primeiro_corte", " s"), ("Plano mediano", "plano_mediano", " s"),
              ("Volume médio", "volume_medio_db", " dB")]
    print(f"{'':20}{'referência':>14}{'sua edição':>14}")
    for rotulo, chave, unidade in campos:
        print(f"{rotulo:20}{br(ref[chave], unidade):>14}{br(meu[chave], unidade):>14}")
    for ini, fim in meu["trechos_pretos"]:
        print(f"Confira: tela preta de {br(ini)} a {br(fim)} s na sua edição.")
    if not meu["pixel_quadrado"]:
        print("Confira: a proporção do pixel não é 1:1, a imagem pode aparecer esticada.")
    if meu["volume_medio_db"] is None:
        print("Confira: a sua edição está sem som audível.")
    print("Números parecidos não provam que ficou bom. Assista antes de publicar.")


def main():
    for fluxo in (sys.stdout, sys.stderr):
        fluxo.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="acao", required=True)
    e = sub.add_parser("estudar", help="cria a ficha de um vídeo de referência")
    e.add_argument("video")
    e.add_argument("--nome")
    e.add_argument("--saida", help="pasta de destino (padrão: referencias/)")
    c = sub.add_parser("comparar", help="mede a sua edição contra a referência")
    c.add_argument("referencia")
    c.add_argument("edicao")
    for x in (e, c):
        x.add_argument("--limiar", type=float, default=LIMIAR,
                       help="0 a 1; menor acha mais cortes (padrão %(default)s)")
    a = p.parse_args()
    try:
        for programa in ("ffmpeg", "ffprobe"):
            if not shutil.which(programa):
                raise ErroDeMedida(f"{programa} não encontrado. Instale o ffmpeg e abra o terminal de novo.")
        (estudar if a.acao == "estudar" else comparar)(a)
    except ErroDeMedida as erro:
        sys.exit(f"Erro: {erro}")


if __name__ == "__main__":
    main()
