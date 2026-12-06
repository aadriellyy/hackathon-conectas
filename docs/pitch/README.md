# Pitch da Dona do Caixa

Slides do pitch, nas mesmas cores e letras do painel. Feitos no Claude (tipo **Slides**): cada slide é um arquivo HTML em [project/slides/](project/slides/), a ordem está em [project/deck.json](project/deck.json) e o estilo em [project/deck.css](project/deck.css).

- **Deck online:** https://claude.ai/artifact/WEpd9uNPqhF5WuESpQkRCB (é da Adrielly; para abrir, ela compartilha pelo botão Share). Esta pasta é uma cópia dele em 06/12/2026.
- **Baixar:** no deck, Share › Export, em PowerPoint ou PDF.

## Ordem dos slides

1. Capa
2. O problema
3. Números do Sebrae
4. Impacto: "ela já possui a renda"
5. Persona: Joana
6. Solução: vídeo da demo
7. Pesquisa: formulário da equipe
8. Benchmarking e programas
9. Acessibilidade, letramento e psicologia financeira
10. Painel e dossiê
11. Por que investir
12. Frase de fechamento
13. Obrigada, QR codes e foto da equipe

## Como gerar o deck no seu Claude

1. Abra o Claude Code na pasta do repositório.
2. Peça: *"Crie um deck do tipo Slides a partir de `docs/pitch/project`. Suba os arquivos da tabela do `docs/pitch/README.md` e troque cada endereço `/_blob/...` dos slides pelo endereço novo."*
3. Os endereços `/_blob/...` só valem no deck original. No seu deck, os arquivos precisam ser subidos de novo:

| Nos slides | Arquivo no repositório |
| --- | --- |
| `/_blob/529a4f448f47b53f351d2fa2981f15b7` (capa) | [bot/imagens/perfil.png](../../bot/imagens/perfil.png) |
| `/_blob/aac9f6dcc40a870cd14f24fa6212cc6e` (vídeo da demo) | [project/imagens/video-final.mp4](project/imagens/video-final.mp4) |
| `/_blob/ec3a29d61eb168476d5e1082776beb9f` (capa do vídeo) | o próprio deck gera ao subir o vídeo |
| `/_blob/9c13ee91216cf40cd0227e78ce429ad3` | [docs/imagens/painel.png](../imagens/painel.png) |
| `/_blob/147054a4cc3ba76babc019087d572be5` | [docs/imagens/dossie.png](../imagens/dossie.png) |
| `/_blob/0f4f3c5b5ac523c828f6049624ccb6be` | [docs/imagens/qr_bot.png](../imagens/qr_bot.png) |
| `/_blob/0158b46f999d2d8747c0c0ca52a2ae10` | [docs/imagens/qr_painel.png](../imagens/qr_painel.png) |
| `/_blob/de482841fdb6c4f622d0c8f0c4467e68` (foto da equipe) | [project/imagens/image.png](project/imagens/image.png) |

Para mudar um texto, edite o HTML do slide e peça ao Claude para publicar de novo. Se mudar no deck, copie os arquivos de volta para esta pasta.

## Regra: nada inventado

Todo número e toda frase sobre outras pessoas ou empresas precisam de fonte. Onde a fonte não diz, o slide diz "não diz". Não use número do rascunho do Gemini sem conferir.

| Slide | Fonte |
| --- | --- |
| Números do Sebrae e Por que investir | [Agência Sebrae, 06/04/2026](https://agenciasebrae.com.br/cultura-empreendedora/empreendedorismo-feminino-cresce-quase-30-em-dez-anos-e-alcanca-maior-patamar-da-serie-historica/) · [07/03/2025](https://agenciasebrae.com.br/economia-e-politica/mesmo-com-mais-escolaridade-mulheres-tem-renda-24-menor-que-os-homens-a-frente-de-um-negocio/) · [juros, 07/08/2024](https://agenciasebrae.com.br/dados/mulheres-empreendedoras-pagam-taxa-de-juros-maior-do-que-homens-na-tomada-de-credito/) |
| Pesquisa | Formulário da equipe em grupos de microempreendedoras do DF: 37 respostas, de 05 a 06/12/2026 |
| Benchmarking | [Porquim](https://oporquim.com.br) e [Olhar Digital](https://olhardigital.com.br/2025/09/03/dicas-e-tutoriais/o-que-e-e-como-funciona-o-porquim-ia-no-whatsapp/) · [Minhas Finanças (BB), InfoMoney](https://www.infomoney.com.br/minhas-financas/banco-do-brasil-passa-a-oferecer-gerenciador-financeiro-pelo-whatsapp-veja-como-funciona/) · [HerMoney, BP Money](https://bpmoney.com.br/negocios/hermoney-busca-crescer-quatro-vezes-para-aumentar-o-acesso-de-empreendedoras-a-produtos-financeiros) · [Finanças na Mão, Agora RN](https://agorarn.com.br/ultimas/plataforma-gratuita-busca-ampliar-acesso-ao-credito-para-pequenos-negocios/) |
| Programas (no benchmarking) | [api/programas_exemplo.json](../../api/programas_exemplo.json) (fonte oficial e data em cada programa: sebrae.com.br/fampe e gov.br/mds, conferidas em 05/12/2026) |
| Psicologia financeira (no slide de acessibilidade) | Revisão de literatura da equipe: Gladstone et al. 2021, Matos et al. 2019, Ng et al. 2020, Hildebrand e Bergner 2021 (conferir os números no artigo original) |
| Joana, painel e dossiê | Dados fictícios da demo ([docs/imagens/dossie.png](../imagens/dossie.png)) |
| Vídeo da demo | Gravação da demo do bot e do painel |

## Falta conferir

- Nota do apresentador do slide 12: ainda diz "ler a frase da empreendedora que testou". O slide hoje tem a frase da equipe. Se não houver frase real com autorização, troque a nota.

Os QR codes apontam para o bot (`https://t.me/donadocaixa_hackathon_bot`) e para o painel (`https://dona-do-caixa-front.onrender.com`). Se algum endereço mudar, gere o QR de novo em `docs/imagens/` e troque a imagem no deck.
