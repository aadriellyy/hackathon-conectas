-- Dona do Caixa: tabelas do contrato de dados (ver CONTRATO.md)
-- Como usar: Supabase > SQL Editor > colar e rodar.

create table if not exists usuarias (
  id uuid primary key default gen_random_uuid(),
  chat_id text unique,
  nome text,
  cnpj text,
  mei_ativo boolean default false,
  cadunico boolean default false,
  valor_desejado numeric,
  criado_em timestamptz default now()
);

create table if not exists lancamentos (
  id uuid primary key default gen_random_uuid(),
  usuaria_id uuid not null references usuarias(id) on delete cascade,
  data date not null,
  tipo text not null check (tipo in ('entrada', 'saida')),
  valor numeric not null check (valor >= 0),
  escopo text not null default 'duvida' check (escopo in ('negocio', 'casa', 'duvida')),
  categoria text,
  pagamento text check (pagamento in ('pix', 'dinheiro', 'cartao', 'boleto')),
  contraparte text,
  descricao text,
  origem text not null check (origem in ('open_finance', 'audio')),
  status text not null default 'pendente' check (status in ('pendente', 'confirmado')),
  criado_em timestamptz default now()
);

create index if not exists lancamentos_usuaria_data on lancamentos (usuaria_id, data);

-- RLS ligado e sem políticas: a chave pública (anon) não lê nem grava nada.
-- O bot e a API usam a SUPABASE_SERVICE_KEY, que só fica no .env do servidor.
-- O painel nunca acessa o Supabase direto: ele lê da API.
alter table usuarias enable row level security;
alter table lancamentos enable row level security;

-- Projetos novos do Supabase não dão acesso automático às tabelas pela API.
-- Libera só para a service_role (bot e API). anon e authenticated continuam sem acesso.
grant usage on schema public to service_role;
grant select, insert, update, delete on table usuarias, lancamentos to service_role;
