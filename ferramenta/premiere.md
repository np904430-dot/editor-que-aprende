# O Premiere pelas ferramentas

Anotado em uso real entre novembro e dezembro de 2026, no Windows, com o Premiere em **português** (2026 e 2027) e o plugin Higgsfield. Em outra versão ou idioma, teste num projeto vazio antes de confiar.

**Regra número 1: "ok" não prova nada.** Algumas ferramentas respondem que fizeram sem ter feito. Leia a sequência de novo e confira no vídeo exportado.

## Conexão
- `get_host_status` precisa mostrar `ppro: true`. Para isso: Premiere aberto com um projeto, painel **Janela → Extensões → Higgsfield** aberto e conta logada.
- Não há ferramenta para criar projeto. A pessoa cria em **Arquivo → Novo → Projeto**.
- Janela de aviso aberta no Premiere trava todas as ferramentas até alguém fechar.
- Duas sessões não devem usar o mesmo Premiere ao mesmo tempo: as ferramentas agem na sequência ativa.

## Os nomes mudam com o idioma
Num Premiere em português, nome em inglês dá "Effect not found". Confirme com `pr_get_clip_properties` num clipe.

| Inglês (não testado aqui) | Português (testado) |
|---|---|
| Motion → Scale | `Movimento` → `Escala` |
| Opacity → Opacity | `Opacidade` → `Opacidade` |
| Volume → Level | `Volume` → `Nível` |
| Gaussian Blur → Blurriness | `Desfoque gaussiano` → `Valor` |

## Funciona, conferido no vídeo exportado
| Tarefa | Como |
|---|---|
| Importar | `pr_import_media` com caminho completo. No Windows, não importe de `AppData\Local` |
| Montar com cortes | `pr_assemble_edit`, um item por trecho: `{item, in, out, track: "V", butt: true}` |
| Fade | Keyframes de opacidade: 0 → 100 no começo, 100 → 0 no fim |
| Zoom | Keyframes de escala: 100 → 115 é leve, acima de 150 é um soco |
| Fade e volume do áudio | Keyframe ou valor fixo em `Volume` → `Nível`, com a fórmula abaixo |
| Desfoque | `pr_apply_effect("Desfoque gaussiano")` e depois a propriedade `Valor`, fixa ou com keyframe |
| Giro | Keyframes em `Movimento` → `Rotação`, em graus. Aumente a escala junto, para o canto preto não aparecer |
| Clarão na batida | Clipe branco curto na trilha de cima (`pr_apply_cut_plan` com `idx: 1`) e opacidade de 45 a 80 até 0 em 5 quadros. Dez quadros com 85 a 100 lavaram a imagem |
| Trocar um keyframe | `pr_add_keyframe` no mesmo tempo troca o valor, sem criar outro |
| Legenda | Importar um `.srt` e usar `pr_create_caption_track` |
| Título | Imagem PNG transparente na trilha de cima |
| Vertical | `pr_set_sequence_format(1080, 1920)` e escala 177,8 em vídeo 1920×1080 |
| Exportar | `pr_export_sequence` com `preset_path` e caminho com barra do Windows |

**Volume:** o valor não é em dB. `valor = 10 ^ ((dB − 15) / 20)`. Volume original = 0.17782794; −15 dB = 0.0316228; silêncio = 0.000178.

**Escala:** 100 é o tamanho original do arquivo, não "encaixado na tela". Para preencher: `max(largura da sequência ÷ largura do vídeo, altura ÷ altura) × 100`.

**Preset de exportação:** pasta `MediaIO\systempresets\4E49434B_48323634` dentro da instalação do Premiere, arquivo `00 - Match Source - High bitrate.epr`.

## Responde "feito" e não faz
- `pr_trim_clip`: a duração na linha do tempo não muda. Remonte a sequência.
- `pr_fit_all_video`: o clipe fica no tamanho original.
- `pr_apply_effect`: responde "aplicado" para qualquer nome.
- `pr_set_effect_property` em posição, que tem dois números.
- `pr_remove_from_timeline` com `ripple`: deixa o buraco.

## Falhou aqui
Velocidade do clipe, transição pronta, correção de cor, trocar o texto de um modelo de título, `pr_set_clip_transform`, `pr_add_audio_fade`, `pr_set_audio_level` e `pr_duck_music`. Transição sai por keyframe de opacidade; velocidade, por uma cópia feita no `ffmpeg`.

## Perigo
- Arquivo com proporção de pixel diferente de 1:1 aparece esticado, sem aviso. No `ffmpeg`, termine o recorte com `setsar=1`.
- `pr_close_gaps` refaz os clipes e **apaga efeitos e keyframes**. Feche buracos antes de aplicar qualquer efeito.
- `pr_split_clip` erra o ponto em vídeo de 60 quadros por segundo.
- Exportação longa pode dar "timeout" e continuar rodando. Espere o arquivo parar de crescer, não mande de novo.

## Sai da máquina ou pode gastar crédito
`pr_upload_media`, `pr_export_sequence_frame`, `pr_detect_silence`, `pr_detect_beats`, `pr_probe_media`, `pr_extract_frames`, transcrição e tudo que começa com `generate_`. Peça autorização. O `ffmpeg` faz quase tudo isso sem enviar nada.
