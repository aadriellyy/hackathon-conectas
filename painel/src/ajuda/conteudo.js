/* ================================================================
   Conteúdo da Ajuda (#25). Edite aqui sem mexer no layout.

   Cada pergunta tem:
   - id: usado pelos "?" ao lado dos termos no painel (ex.: <TermoAjuda id="cet" />)
   - pergunta: o título que abre e fecha
   - resposta: lista de blocos. Texto = parágrafo. Lista de textos = lista com marcadores.
   - fontes (opcional): lista de { nome, url, conferido } — obrigatória para regra ou valor
     de MEI, DAS, Fampe, Bolsa Família, CET e Open Finance. Sem fonte oficial conferida,
     não coloque número. Valores mudam (salário mínimo, limite do MEI): confira de novo
     e troque a data de "conferido".

   Regras: frases curtas, sem jargão, termo técnico explicado logo em seguida.
   Não recomendar investimento (só reserva de emergência, de forma genérica).
   ================================================================ */

export const AJUDA = [
  {
    grupo: 'Como o app funciona',
    perguntas: [
      {
        id: 'caixa-no-zap',
        pergunta: 'O que é o Caixa no Zap?',
        resposta: [
          'É um assistente no Zap para quem vende por conta própria.',
          'Ele organiza o seu caixa a partir do seu Pix, transforma as suas vendas em prova de renda e mostra o crédito mais barato que combina com você.',
          'Você conversa com ele por mensagem ou áudio, como fala com uma amiga.',
        ],
      },
      {
        id: 'painel',
        pergunta: 'O que tem no meu painel?',
        resposta: [
          'O painel é a página com os seus números. Ele mostra, de cima para baixo:',
          [
            'Quanto você vendeu nos últimos 12 meses.',
            'Seus números: clientes diferentes, quem voltou a comprar, quanto foi para a casa e se o DAS está em dia.',
            'Mês a mês: quanto entrou no negócio e quanto foi para a casa.',
            'A Nota de Constância: o quanto o seu caixa é regular e organizado.',
            'A parcela cabe: mostra se a parcela de um crédito caberia em cada mês.',
            'Mapa do Crédito Delas: créditos para mulheres e o que falta para cada um.',
            'Seus lançamentos: cada Pix e cada venda que você contou, com filtros.',
          ],
          'O botão "Gerar meu dossiê" monta uma folha para levar ao banco. Você pode salvar em PDF ou imprimir.',
          'Tudo o que aparece aqui vem do seu Pix e do que você contou no Zap.',
        ],
      },
      {
        id: 'como-funciona',
        pergunta: 'Como o Caixa no Zap funciona?',
        resposta: [
          [
            'Você autoriza o app a ler o seu Pix (Open Finance).',
            'O app separa sozinho o que é venda e o que é gasto da casa. Quando fica na dúvida, ele pergunta no Zap.',
            'Dinheiro vivo você conta por áudio ou mensagem.',
            'Com isso, o app monta o seu dossiê: a prova de quanto você ganha.',
            'O app mostra os créditos para mulheres que combinam com você e testa se a parcela cabe no seu caixa.',
          ],
        ],
      },
      {
        id: 'open-finance',
        pergunta: 'Open Finance é seguro?',
        resposta: [
          'Você autoriza no seu próprio banco, e é você quem confirma cada passo.',
          'A regra do Banco Central não deixa o app receber a senha do seu banco.',
          'O Caixa no Zap só pede para ler o seu extrato. Ler os dados é diferente de fazer um pagamento: pagamento precisa de outra autorização sua.',
          'Você pode cancelar a autorização quando quiser, pelo mesmo lugar onde autorizou.',
        ],
        fontes: [
          {
            nome: 'Banco Central: Resolução Conjunta nº 1/2020 (regras do Open Finance)',
            url: 'https://normativos.bcb.gov.br/Lists/Normativos/Attachments/51028/Res_Conj_0001_v10_P.pdf',
            conferido: '05/12/2026',
          },
          {
            nome: 'Open Finance Brasil: para o consumidor',
            url: 'https://openfinancebrasil.org.br/consumidor/',
            conferido: '05/12/2026',
          },
        ],
      },
      {
        id: 'verificado',
        pergunta: 'O que é "verificado" e "declarado"?',
        resposta: [
          [
            'Verificado ✅: veio do banco, pelo Pix. Vale mais como prova.',
            'Declarado 🗣️: foi você quem contou, por áudio ou texto.',
          ],
          'Os dois entram nas suas contas. O dossiê mostra de onde veio cada número.',
        ],
      },
      {
        id: 'nota',
        pergunta: 'O que é a Nota de Constância?',
        resposta: [
          'É uma nota de 0 a 100 que mostra se o seu caixa é regular e organizado.',
          [
            'Se você vende quase toda semana.',
            'Se as vendas não sobem e descem demais.',
            'Se o dinheiro da casa está separado do negócio.',
            'Se sobra dinheiro no fim do mês.',
            'Se as contas e o DAS estão em dia.',
          ],
          'Ela não é o score do banco e não decide o crédito. Ela ajuda você a mostrar que é organizada.',
        ],
      },
      {
        id: 'seus-dados',
        pergunta: 'O que o app faz com os meus dados?',
        resposta: [
          'O app não guarda o nome dos seus clientes. Cada um vira um código, como "cliente_12".',
          'Você pode pedir no Zap para apagar os seus dados.',
        ],
      },
    ],
  },
  {
    grupo: 'O dinheiro do negócio',
    perguntas: [
      {
        id: 'faturamento',
        pergunta: 'Faturamento é o mesmo que lucro?',
        resposta: [
          'Não.',
          [
            'Faturamento: tudo o que entrou de venda.',
            'Lucro: o que sobra depois de pagar material, embalagem, frete e as contas do negócio.',
          ],
          'Nem todo Pix que entra é dinheiro livre para gastar.',
        ],
      },
      {
        id: 'separar',
        pergunta: 'Por que separar o dinheiro da casa?',
        resposta: [
          'Quando tudo cai na mesma conta, você trabalha muito e não sabe se o negócio deu lucro. O banco também não sabe.',
          'Separar mostra quanto sobra de verdade.',
        ],
      },
      {
        id: 'renda',
        pergunta: 'Como provar renda sem holerite?',
        resposta: [
          'Quem vende no Pix tem renda, mas não tem contracheque. O banco costuma tratar essa pessoa como se ela não ganhasse nada.',
          'O dossiê junta o seu histórico de vendas e vira a sua prova de renda.',
        ],
      },
      {
        id: 'capital-de-giro',
        pergunta: 'O que é capital de giro?',
        resposta: [
          'É o dinheiro para comprar material e manter o negócio rodando enquanto a cliente ainda não pagou.',
          'Não é coisa só de empresa grande.',
        ],
      },
      {
        id: 'reserva',
        pergunta: 'O que é reserva de emergência?',
        resposta: [
          'É um dinheiro guardado para os meses fracos ou para um imprevisto.',
          'Guardar um pouco todo mês ajuda a passar pelos meses fracos sem precisar de empréstimo.',
        ],
      },
    ],
  },
  {
    grupo: 'MEI e impostos',
    perguntas: [
      {
        id: 'mei',
        pergunta: 'O que é MEI?',
        resposta: [
          'MEI quer dizer Microempreendedora Individual. É o CNPJ mais simples, para quem trabalha sozinha ou com no máximo 1 funcionária.',
          'Abrir é de graça, no gov.br.',
          'Existe um limite de quanto o MEI pode faturar por ano. Hoje ele é de R$\u00a081 mil por ano (dá R$\u00a06.750 por mês, em média).',
          'Há uma proposta para aumentar esse limite, mas ela ainda não está valendo.',
        ],
        fontes: [
          {
            nome: 'gov.br: Realizar registro como MEI',
            url: 'https://www.gov.br/pt-br/servicos/realizar-registro-como-microempreendedor-individual-mei',
            conferido: '05/12/2026',
          },
          {
            nome: 'Ministério do Empreendedorismo: Teto do MEI',
            url: 'https://www.gov.br/memp/pt-br/teto-do-mei',
            conferido: '05/12/2026',
          },
        ],
      },
      {
        id: 'das',
        pergunta: 'O que é o DAS?',
        resposta: [
          'É o boleto mensal do MEI. Vence todo dia 20.',
          'Em 2026, ele custa de R$\u00a082,05 a R$\u00a087,05 por mês, conforme a atividade (comércio, serviço ou os dois). O valor muda quando o salário mínimo muda.',
          'Pagando em dia, você tem direitos no INSS:',
          ['Aposentadoria por idade.', 'Auxílio-doença.', 'Salário-maternidade.', 'Pensão por morte para a família.'],
          'Cada direito pede um tempo mínimo de pagamento. Pergunte no INSS ou no Sebrae.',
        ],
        fontes: [
          {
            nome: 'Receita Federal: valores do DAS do MEI em 2026',
            url: 'https://www8.receita.fazenda.gov.br/simplesnacional/Noticias/NoticiaCompleta.aspx?id=c3b2044c-ff97-432a-b33c-ecf2a3df6dc3',
            conferido: '05/12/2026',
          },
          {
            nome: 'Sebrae: direitos do MEI no INSS',
            url: 'https://sebrae.com.br/content/dam/portal-sebrae/na/midias/documentos/pdfs/ebook_direitos-previdenciarios-mei-beneficios-inss.pdf',
            conferido: '05/12/2026',
          },
        ],
      },
      {
        id: 'bolsa-familia',
        pergunta: 'Abrir MEI corta o Bolsa Família?',
        resposta: [
          'Ter CNPJ não corta o benefício sozinho. O que conta é a renda da família por pessoa.',
          'Se a renda melhorar um pouco, a família continua recebendo parte do benefício por um tempo. Isso se chama Regra de Proteção.',
          'Mantenha o CadÚnico atualizado. Para saber o prazo e o seu caso, pergunte no CRAS ou veja no app Bolsa Família.',
        ],
        fontes: [
          {
            nome: 'Ministério do Desenvolvimento Social: Informe Bolsa Família nº 97 (Regra de Proteção)',
            url: 'https://www.gov.br/mds/pt-br/acoes-e-programas/bolsa-familia/informes/informe-bolsa-familia-97',
            conferido: '05/12/2026',
          },
        ],
      },
    ],
  },
  {
    grupo: 'Crédito sem cair em dívida cara',
    perguntas: [
      {
        id: 'cet',
        pergunta: 'O que é CET?',
        resposta: [
          'CET quer dizer Custo Efetivo Total. É o preço real do empréstimo, em porcentagem por ano: juros, mais impostos (como o IOF), tarifas, seguros e outras despesas.',
          'O juro anunciado sozinho engana. Sempre peça o CET antes de assinar e compare o CET de um banco com o de outro.',
          'O banco é obrigado a informar o CET, também para MEI.',
        ],
        fontes: [
          {
            nome: 'Banco Central: Resolução CMN nº 4.881/2020 (CET)',
            url: 'https://www.bcb.gov.br/content/estabilidadefinanceira/especialnor/Resolu%C3%A7%C3%A3o4881.pdf',
            conferido: '05/12/2026',
          },
        ],
      },
      {
        id: 'parcela',
        pergunta: 'O que é "a parcela cabe"?',
        resposta: [
          'O app pega o que sobrou do negócio em cada um dos seus 12 meses e vê se a parcela caberia ali.',
          'Parcela boa é a que cabe até no seu mês mais fraco, não só no melhor.',
        ],
      },
      {
        id: 'garantia',
        pergunta: 'Por que o banco pede garantia?',
        resposta: [
          'Garantia é a segurança do banco caso a parcela não seja paga.',
          'Quem não tem casa ou carro no nome costuma ouvir "não" por isso.',
        ],
      },
      {
        id: 'fampe',
        pergunta: 'O que é o Fampe?',
        resposta: [
          'É um fundo do Sebrae que funciona como aval, uma espécie de fiador: ele cobre a garantia do empréstimo para quem não tem bens para dar.',
          'Normalmente cobre até 80% do valor. Para negócios liderados por mulheres, o Sebrae está garantindo 100% em operações especiais até março de 2027.',
          'Você não pede o Fampe direto ao Sebrae. Fale com o gerente de um banco conveniado e pergunte se a linha tem Fampe.',
          'Existe uma taxa pelo aval. Pergunte quanto é e peça o CET com tudo incluído.',
        ],
        fontes: [
          {
            nome: 'Agência Sebrae: Fampe Mulher',
            url: 'https://agenciasebrae.com.br/economia-e-politica/empreendedoras-acessam-r-734-milhoes-em-credito-com-aval-do-fampe-mulher/',
            conferido: '05/12/2026',
          },
          {
            nome: 'Sebrae/PR: como funciona o Fampe',
            url: 'https://sebraepr.com.br/servicos/fampe/',
            conferido: '05/12/2026',
          },
        ],
      },
      {
        id: 'divida-cara',
        pergunta: 'Como fugir de dívida cara?',
        resposta: [
          [
            'Cartão rotativo, cheque especial e agiota estão entre as dívidas mais caras que existem. Evite usar para o negócio.',
            'Existem créditos mais baratos para mulheres, mas as regras ficam espalhadas. O app junta tudo para você.',
            'Parcela boa é a que cabe até no seu mês mais fraco, não só no melhor.',
          ],
        ],
      },
    ],
  },
]

export const PERGUNTAS = AJUDA.flatMap((g) => g.perguntas)
