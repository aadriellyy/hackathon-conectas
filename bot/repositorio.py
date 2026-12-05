"""Acesso aos dados (tabelas do CONTRATO.md).

Com SUPABASE_URL e SUPABASE_SERVICE_KEY no .env, usa o Supabase.
Sem eles, guarda tudo em memória: serve para rodar o bot e os testes sem banco.
"""

import uuid
from typing import Protocol


class Repositorio(Protocol):
    def usuaria_por_chat(self, chat_id: str) -> str | None:
        """Devolve o id da usuária ou None se ela ainda não aceitou."""

    def criar_usuaria(self, chat_id: str) -> str:
        """Cria a usuária (só depois do aceite) e devolve o id."""

    def gravar_lancamentos(self, linhas: list[dict]) -> None:
        """Grava linhas na tabela lancamentos."""

    def apagar_usuaria(self, usuaria_id: str) -> None:
        """Apaga a usuária; os lançamentos dela vão junto (on delete cascade)."""


class RepositorioMemoria:
    def __init__(self):
        self.usuarias: dict[str, str] = {}  # chat_id -> id
        self.lancamentos: list[dict] = []

    def usuaria_por_chat(self, chat_id: str) -> str | None:
        return self.usuarias.get(chat_id)

    def criar_usuaria(self, chat_id: str) -> str:
        if chat_id not in self.usuarias:
            self.usuarias[chat_id] = str(uuid.uuid4())
        return self.usuarias[chat_id]

    def gravar_lancamentos(self, linhas: list[dict]) -> None:
        self.lancamentos.extend(linhas)

    def apagar_usuaria(self, usuaria_id: str) -> None:
        self.usuarias = {c: u for c, u in self.usuarias.items() if u != usuaria_id}
        self.lancamentos = [l for l in self.lancamentos if l.get("usuaria_id") != usuaria_id]


class RepositorioSupabase:
    def __init__(self, url: str, chave: str):
        from supabase import create_client

        self.db = create_client(url, chave)

    def usuaria_por_chat(self, chat_id: str) -> str | None:
        r = self.db.table("usuarias").select("id").eq("chat_id", chat_id).limit(1).execute()
        return r.data[0]["id"] if r.data else None

    def criar_usuaria(self, chat_id: str) -> str:
        r = (
            self.db.table("usuarias")
            .upsert({"chat_id": chat_id}, on_conflict="chat_id")
            .execute()
        )
        return r.data[0]["id"]

    def gravar_lancamentos(self, linhas: list[dict]) -> None:
        if linhas:
            self.db.table("lancamentos").insert(linhas).execute()

    def apagar_usuaria(self, usuaria_id: str) -> None:
        self.db.table("usuarias").delete().eq("id", usuaria_id).execute()


def criar_repositorio() -> Repositorio:
    import config

    if config.SUPABASE_URL and config.SUPABASE_SERVICE_KEY:
        return RepositorioSupabase(config.SUPABASE_URL, config.SUPABASE_SERVICE_KEY)
    print("Aviso: sem SUPABASE_URL/SUPABASE_SERVICE_KEY no .env. Dados só em memória.")
    return RepositorioMemoria()
