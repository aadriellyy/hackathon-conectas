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

    def listar_duvidas(self, usuaria_id: str) -> list[dict]:
        """Lançamentos com escopo = duvida ainda sem resposta, do mais novo para o mais antigo."""

    def resolver_duvida(self, lancamento_id: str, escopo: str) -> None:
        """Grava a resposta dela: escopo negocio ou casa, status confirmado."""

    def atualizar_cnpj(self, usuaria_id: str, cnpj: str, mei_ativo: bool) -> None:
        """Grava o CNPJ (só dígitos) e se ela é MEI ativa, conforme a BrasilAPI."""

    def atualizar_valor_desejado(self, usuaria_id: str, valor: float) -> None:
        """Quanto ela pensa em pedir de crédito. A API usa para testar a parcela."""

    def vendas_anotadas(self, usuaria_id: str, desde: str) -> list[float]:
        """Valores das vendas que ela anotou (áudio/texto, confirmadas) com data >= desde (AAAA-MM-DD)."""

    def situacao(self, usuaria_id: str) -> dict:
        """Em que passo ela está: {"tem_extrato": bool, "cnpj": str | None, "mei_ativo": bool, "nome": str | None}."""

    def atualizar_nome(self, usuaria_id: str, nome: str) -> None:
        """Como ela quer ser chamada (usuarias.nome). O painel mostra "Olá, <nome>!"."""

    def lancamento(self, usuaria_id: str, lancamento_id: str) -> dict | None:
        """O lançamento, só se for dela. None se não existe ou é de outra pessoa."""

    def corrigir_gaveta(self, usuaria_id: str, lancamento_id: str, escopo: str) -> None:
        """Ela corrigiu a gaveta (negocio ou casa). Valor e data, que vieram do banco, não mudam."""


def _e_venda_anotada(l: dict) -> bool:
    return (l.get("tipo") == "entrada" and l.get("escopo") == "negocio"
            and l.get("origem") == "audio" and l.get("status") == "confirmado")


class RepositorioMemoria:
    def __init__(self):
        self.usuarias: dict[str, str] = {}  # chat_id -> id
        self.lancamentos: list[dict] = []
        self.perfis: dict[str, dict] = {}  # id -> {cnpj, mei_ativo, valor_desejado}

    def usuaria_por_chat(self, chat_id: str) -> str | None:
        return self.usuarias.get(chat_id)

    def criar_usuaria(self, chat_id: str) -> str:
        if chat_id not in self.usuarias:
            self.usuarias[chat_id] = str(uuid.uuid4())
        return self.usuarias[chat_id]

    def gravar_lancamentos(self, linhas: list[dict]) -> None:
        self.lancamentos.extend({"id": str(uuid.uuid4()), **l} for l in linhas)

    def apagar_usuaria(self, usuaria_id: str) -> None:
        self.usuarias = {c: u for c, u in self.usuarias.items() if u != usuaria_id}
        self.lancamentos = [l for l in self.lancamentos if l.get("usuaria_id") != usuaria_id]
        self.perfis.pop(usuaria_id, None)  # CNPJ e MEI ativo também (no Supabase, ficam na linha apagada)

    def listar_duvidas(self, usuaria_id: str) -> list[dict]:
        duvidas = [l for l in self.lancamentos if l.get("usuaria_id") == usuaria_id
                   and l.get("escopo") == "duvida" and l.get("status") == "pendente"]
        return sorted(duvidas, key=lambda l: l["data"], reverse=True)

    def resolver_duvida(self, lancamento_id: str, escopo: str) -> None:
        for l in self.lancamentos:
            if l["id"] == lancamento_id:
                l.update(escopo=escopo, status="confirmado")

    def atualizar_cnpj(self, usuaria_id: str, cnpj: str, mei_ativo: bool) -> None:
        self.perfis.setdefault(usuaria_id, {}).update(cnpj=cnpj, mei_ativo=mei_ativo)

    def atualizar_valor_desejado(self, usuaria_id: str, valor: float) -> None:
        self.perfis.setdefault(usuaria_id, {})["valor_desejado"] = valor

    def atualizar_nome(self, usuaria_id: str, nome: str) -> None:
        self.perfis.setdefault(usuaria_id, {})["nome"] = nome

    def vendas_anotadas(self, usuaria_id: str, desde: str) -> list[float]:
        return [float(l["valor"]) for l in self.lancamentos
                if l.get("usuaria_id") == usuaria_id and l["data"] >= desde and _e_venda_anotada(l)]

    def lancamento(self, usuaria_id: str, lancamento_id: str) -> dict | None:
        return next((l for l in self.lancamentos
                     if l["id"] == lancamento_id and l.get("usuaria_id") == usuaria_id), None)

    def corrigir_gaveta(self, usuaria_id: str, lancamento_id: str, escopo: str) -> None:
        lanc = self.lancamento(usuaria_id, lancamento_id)
        if lanc:
            lanc.update(escopo=escopo, status="confirmado")

    def situacao(self, usuaria_id: str) -> dict:
        perfil = self.perfis.get(usuaria_id, {})
        return {
            "tem_extrato": any(l.get("usuaria_id") == usuaria_id and l.get("origem") == "open_finance"
                               for l in self.lancamentos),
            "cnpj": perfil.get("cnpj"),
            "mei_ativo": bool(perfil.get("mei_ativo")),
            "nome": perfil.get("nome"),
        }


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

    def listar_duvidas(self, usuaria_id: str) -> list[dict]:
        r = (
            self.db.table("lancamentos")
            .select("id,data,tipo,valor,pagamento,contraparte,descricao")
            .eq("usuaria_id", usuaria_id).eq("escopo", "duvida").eq("status", "pendente")
            .order("data", desc=True)
            .execute()
        )
        return r.data

    def resolver_duvida(self, lancamento_id: str, escopo: str) -> None:
        (
            self.db.table("lancamentos")
            .update({"escopo": escopo, "status": "confirmado"})
            .eq("id", lancamento_id).eq("escopo", "duvida")  # não sobrescreve resposta já dada
            .execute()
        )

    def atualizar_cnpj(self, usuaria_id: str, cnpj: str, mei_ativo: bool) -> None:
        self.db.table("usuarias").update({"cnpj": cnpj, "mei_ativo": mei_ativo}).eq("id", usuaria_id).execute()

    def atualizar_valor_desejado(self, usuaria_id: str, valor: float) -> None:
        self.db.table("usuarias").update({"valor_desejado": valor}).eq("id", usuaria_id).execute()

    def atualizar_nome(self, usuaria_id: str, nome: str) -> None:
        self.db.table("usuarias").update({"nome": nome}).eq("id", usuaria_id).execute()

    def vendas_anotadas(self, usuaria_id: str, desde: str) -> list[float]:
        r = (
            self.db.table("lancamentos")
            .select("valor")
            .eq("usuaria_id", usuaria_id).gte("data", desde)
            .eq("tipo", "entrada").eq("escopo", "negocio").eq("origem", "audio").eq("status", "confirmado")
            .execute()
        )
        return [float(l["valor"]) for l in r.data]

    def lancamento(self, usuaria_id: str, lancamento_id: str) -> dict | None:
        r = (
            self.db.table("lancamentos")
            .select("id,data,tipo,valor,pagamento,contraparte,descricao,escopo,origem,status")
            .eq("id", lancamento_id).eq("usuaria_id", usuaria_id).limit(1).execute()
        )
        return r.data[0] if r.data else None

    def corrigir_gaveta(self, usuaria_id: str, lancamento_id: str, escopo: str) -> None:
        (
            self.db.table("lancamentos")
            .update({"escopo": escopo, "status": "confirmado"})
            .eq("id", lancamento_id).eq("usuaria_id", usuaria_id)  # só o que é dela
            .execute()
        )

    def situacao(self, usuaria_id: str) -> dict:
        u = self.db.table("usuarias").select("cnpj,mei_ativo,nome").eq("id", usuaria_id).limit(1).execute().data
        extrato = (
            self.db.table("lancamentos").select("id")
            .eq("usuaria_id", usuaria_id).eq("origem", "open_finance").limit(1).execute().data
        )
        perfil = u[0] if u else {}
        return {"tem_extrato": bool(extrato), "cnpj": perfil.get("cnpj") or None,
                "mei_ativo": bool(perfil.get("mei_ativo")), "nome": perfil.get("nome") or None}


def criar_repositorio() -> Repositorio:
    import config

    if config.SUPABASE_URL and config.SUPABASE_SERVICE_KEY:
        return RepositorioSupabase(config.SUPABASE_URL, config.SUPABASE_SERVICE_KEY)
    print("Aviso: sem SUPABASE_URL/SUPABASE_SERVICE_KEY no .env. Dados só em memória.")
    return RepositorioMemoria()
