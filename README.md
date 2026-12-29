# Editor que Aprende

Um editor de vídeo com IA que trabalha **dentro do Premiere Pro** e anota o seu jeito de editar.

Você manda um vídeo de referência. Ele mede os cortes, olha os quadros e escreve uma ficha com as regras daquele estilo. Depois monta a sua edição no Premiere, numa sequência que você abre e muda à vontade.

> Primeira versão, feita para quem edita testar e apontar o que quebra.

## Como ele aprende

Não há treino de modelo. O aprendizado é **anotação**:

1. Você manda a referência, e ela vira uma ficha em `referencias/`.
2. Ele edita seguindo a ficha.
3. Você corrige do seu jeito: "o zoom ficou forte".
4. A correção vira regra em `estilos/`, com a data e as suas palavras.
5. Na próxima edição ele lê tudo isso antes de começar.

Os arquivos são de texto. Você pode ler, corrigir ou apagar qualquer regra.

## O que você precisa

- **Adobe Premiere Pro.** Testei no 2026 e no 2027, no Windows e em português.
- **[Claude Code](https://claude.com/claude-code)**, com uma conta que dê acesso a ele.
- **[Plugin Higgsfield para o Premiere](https://higgsfield.ai/plugins/premiere-pro)**, a ponte entre os dois, e o conector dele ligado no Claude. A [página de ajuda oficial](https://higgsfield.ai/creator-hub/help-center/mcp-cli/external-integrations-higgsfield) mostra como. Testei com uma conta paga; não sei dizer se a gratuita basta.
- **Python 3.10 ou mais novo** e **[ffmpeg](https://ffmpeg.org/download.html)**, para medir os vídeos.

Este projeto não tem ligação com a Adobe, a Anthropic nem a Higgsfield.

## Teste em 1 minuto, sem Premiere e sem IA

```powershell
python medir.py estudar "C:\videos\referencia.mp4" --nome meu-estilo
```

Sai uma pasta em `referencias/meu-estilo/` com:

| Arquivo | O que é |
|---|---|
| `ficha.md` | Formato, cortes, ritmo, trechos pretos e volume, mais o espaço das regras |
| `quadros.jpg` | 20 quadros do vídeo numa imagem só |
| `medidas.json` | Todos os números |

Para comparar a sua edição com a referência:

```powershell
python medir.py comparar "referencia.mp4" "minha-edicao.mp4"
```

Ele mostra os números lado a lado e avisa se achou tela preta, falta de som ou imagem esticada. Tudo roda no seu computador. A contagem de cortes pode errar: clarão, pulo de câmera e fusão confundem o programa.

## Editar no Premiere

1. Abra um projeto no Premiere e o painel **Janela → Extensões → Higgsfield**, com a conta logada.
2. Abra o Claude Code nesta pasta.
3. Mande a referência:

> Estuda o vídeo `C:\videos\referencia.mp4` e chama esse estilo de CLARÃO.

4. Peça a edição:

> Edita `C:\videos\gravacao.mp4` no estilo CLARÃO, com 30 segundos.

5. Assista e corrija falando. Comece com uma **cópia** do vídeo e um projeto vazio.

## O que ele faz e o que ainda não faz

| Conferido no vídeo exportado | Falhou nos meus testes |
|---|---|
| Cortar e montar trechos | Mudar a velocidade do clipe |
| Fade de imagem e de som | Transição pronta do Premiere |
| Zoom e giro | Correção de cor |
| Volume e desfoque | Mover a imagem na tela |
| Legenda por arquivo `.srt` | Trocar o texto de um modelo de título |
| Vídeo vertical e exportação | Aparar um clipe já montado |

A lição que mais pesou: **algumas ferramentas respondem "feito" sem ter feito.** Por isso o agente é obrigado a conferir pelo vídeo exportado. A lista está em [`ferramenta/premiere.md`](ferramenta/premiere.md).

Ele também não assiste nem ouve: vê quadros e mede o som. O gosto continua sendo seu.

## Cuidados

- Copie a **técnica** da referência, nunca os clipes, a música ou o texto do autor.
- O `medir.py` não envia nada. Já os quadros e textos que o agente lê vão para o Claude, e algumas ferramentas do plugin enviam arquivo ou gastam crédito. O `CLAUDE.md` manda pedir autorização antes, mas isso é uma instrução, não uma trava.
- Vídeos, projetos e fichas de referência ficam fora do Git.

## Ajude a melhorar

Testou em outra versão, no Mac ou com o Premiere em inglês? [Abra uma issue](../../issues) contando a versão, o idioma, o que pediu e o que saiu.

```powershell
python -m unittest discover -s testes
```

Licença [MIT](LICENSE).
