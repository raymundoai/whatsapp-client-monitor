-- Monitor de Clientes — schema do projeto Supabase dedicado
--
-- Rodar no SQL Editor do projeto Supabase novo, criado em 2026-08-22.
-- Única tabela: a contingência de @lid. Mensagem e lista de clientes vivem
-- no Google Sheets, não aqui.
--
-- ATENÇÃO: este DDL foi RECONSTRUÍDO a partir das colunas que a CTE de
-- resolução usa na Portfolio V8 — o DDL original da `whatsapp_identities` não
-- está versionado em lugar nenhum do workspace. Os tipos e defaults abaixo
-- são compatíveis com o uso, mas podem divergir da tabela da Portfolio em
-- detalhes que ninguém consulta (comentários, nomes de índice).

create table if not exists public.whatsapp_identities (
  id              bigint generated always as identity primary key,
  lid_jid         text not null unique,
  phone_jid       text,
  phone_canonical text,
  phone_with_9    text,
  push_name       text,
  resolved_by     text,
  -- Escala 0–100. Na Portfolio a CTE grava 0.95 numa coluna smallint e o valor
  -- vira 1 — bug conhecido, registrado em Base para Novos Agentes.md. Aqui a
  -- CTE grava 95, que é o que a escala pede.
  confidence      smallint default 0 check (confidence between 0 and 100),
  source          text,
  raw_key         jsonb,
  last_seen_at    timestamptz default now(),
  created_at      timestamptz default now(),
  updated_at      timestamptz default now()
);

create index if not exists whatsapp_identities_phone_canonical_idx
  on public.whatsapp_identities (phone_canonical);

-- Linha com phone_canonical nulo e source = 'webhook_unresolved' NÃO é bug:
-- é um @lid que apareceu sozinho e cujo par telefônico nunca veio. Fica
-- registrado esperando o pareamento.
