# Pitch da Dona do Caixa

Slides do pitch, nas mesmas cores e letras do painel. Feitos no Claude (tipo **Slides**): cada slide é um arquivo HTML em [project/slides/](project/slides/), a ordem está em [project/deck.json](project/deck.json) e o estilo em [project/deck.css](project/deck.css).

- **Deck online:** https://claude.ai/artifact/WJNJpweV4oZ9p84mnKozvU (é da Giovanna; para abrir, ela compartilha pelo botão Share).
- **Baixar:** no deck, Share › Export, em PowerPoint ou PDF.

## Como gerar o deck no seu Claude

1. Abra o Claude Code na pasta do repositório.
2. Peça: *"Crie um deck do tipo Slides a partir de `docs/pitch/project`. Suba as imagens da tabela do `docs/pitch/README.md` e troque cada endereço `/_blob/...` dos slides pelo endereço novo."*
3. As imagens dos slides apontam para o deck da Giovanna. No seu deck, elas precisam ser subidas de novo:

| Nos slides | Arquivo no repositório |
| --- | --- |
| `/_blob/5bb004dd0588bf0cf63f87e90a36082f` | [bot/imagens/perfil.png](../../bot/imagens/perfil.png) |
| `/_blob/2155c148baa46301285dcc411109e039` | [docs/imagens/painel.png](../imagens/painel.png) |
| `/_blob/35f1634ec5b74a91e709da885082b522` | [docs/imagens/dossie.png](../imagens/dossie.png) |
| `/_blob/90cd6069b64fea98c91ad266c7909b12` | [docs/imagens/qr_bot.png](../imagens/qr_bot.png) |
| `/_blob/05b58ffc436a06bc7f5f0b8f1e20ce29` | [docs/imagens/qr_painel.png](../imagens/qr_painel.png) |

Para mudar um texto, edite o HTML do slide e peça ao Claude para publicar de novo.

## Regra: nada inventado

Todo número e toda frase sobre outras pessoas ou empresas precisam de fonte. Onde a fonte não diz, o slide diz "não diz". Não use número do rascunho do Gemini sem conferir.

| Slide | Fonte |
| --- | --- |
| Números do Sebrae | [Agência Sebrae, 06/04/2026](https://agenciasebrae.com.br/cultura-empreendedora/empreendedorismo-feminino-cresce-quase-30-em-dez-anos-e-alcanca-maior-patamar-da-serie-historica/) · [07/03/2025](https://agenciasebrae.com.br/economia-e-politica/mesmo-com-mais-escolaridade-mulheres-tem-renda-24-menor-que-os-homens-a-frente-de-um-negocio/) · [juros, 07/08/2024](https://agenciasebrae.com.br/dados/mulheres-empreendedoras-pagam-taxa-de-juros-maior-do-que-homens-na-tomada-de-credito/) |
| Formulário | Formulário da equipe (4 respostas até 06/12/2026) |
| Benchmarking | [Porquim](https://oporquim.com.br) e [Olhar Digital](https://olhardigital.com.br/2025/09/03/dicas-e-tutoriais/o-que-e-e-como-funciona-o-porquim-ia-no-whatsapp/) · [Minhas Finanças (BB), InfoMoney](https://www.infomoney.com.br/minhas-financas/banco-do-brasil-passa-a-oferecer-gerenciador-financeiro-pelo-whatsapp-veja-como-funciona/) · [HerMoney, BP Money](https://bpmoney.com.br/negocios/hermoney-busca-crescer-quatro-vezes-para-aumentar-o-acesso-de-empreendedoras-a-produtos-financeiros) · [Finanças na Mão, Agora RN](https://agorarn.com.br/ultimas/plataforma-gratuita-busca-ampliar-acesso-ao-credito-para-pequenos-negocios/) |
| Programas | [api/programas_exemplo.json](../../api/programas_exemplo.json) (fonte oficial e data em cada programa) |
| Psicologia financeira | Revisão de literatura da equipe: Gladstone et al. 2021, Matos et al. 2019, Ng et al. 2020, Hildebrand e Bergner 2021 (conferir os números no artigo original) |
| Joana, painel e parcela | Dados fictícios da demo ([docs/imagens/dossie.png](../imagens/dossie.png)) |
| Mensagens do bot | Textos reais do bot ([bot/textos.py](../../bot/textos.py), [bot/duvidas.py](../../bot/duvidas.py)) |

## Falta preencher

Está marcado em rosa nos slides:

- número de respostas do formulário (e o gráfico, se chegarem mais);
- outros programas da tabela da Gabi;
- tamanho do piloto no DF;
- vídeo da demo (#37);
- frase de validação de uma empreendedora (real, com autorização dela);
- foto da equipe.

Os QR codes apontam para o bot (`https://t.me/donadocaixa_hackathon_bot`) e para o painel (`https://dona-do-caixa-front.onrender.com`). Nos slides, troque as imagens dos QR pelos arquivos `docs/imagens/qr_bot.png` e `qr_painel.png`, que já estão com esses endereços.
