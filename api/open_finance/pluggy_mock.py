"""Cliente Pluggy SIMULADO.

Tem os mesmos métodos que um cliente da API real teria. Para usar o Pluggy de
verdade, basta escrever uma classe PluggyApi com estes métodos chamando:

    criar_item        -> o widget Pluggy Connect (a usuária autoriza no app do banco)
    obter_item        -> GET  https://api.pluggy.ai/items/{id}
    listar_contas     -> GET  https://api.pluggy.ai/accounts?itemId={id}
    listar_transacoes -> GET  https://api.pluggy.ai/transactions?accountId={id}&from=&to=&page=&pageSize=

O importador não muda: ele só conversa com esta interface.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

ARQUIVO_PADRAO = Path(__file__).parent / "dados" / "joana_pluggy.json"


class PluggyMock:
    def __init__(self, arquivo: Path = ARQUIVO_PADRAO) -> None:
        self._dados = json.loads(Path(arquivo).read_text(encoding="utf-8"))

    def criar_item(self, connector_id: int | None = None) -> dict:
        """Na API real, o item nasce quando a usuária termina o consentimento no Pluggy Connect."""
        return self._dados["item"]

    def obter_item(self, item_id: str) -> dict:
        item = self._dados["item"]
        if item["id"] != item_id:
            raise KeyError(f"item {item_id} não encontrado")
        return item

    def listar_contas(self, item_id: str) -> dict:
        self.obter_item(item_id)
        return self._dados["accounts"]

    def listar_transacoes(self, account_id: str, de: str | None = None, ate: str | None = None,
                          page: int = 1, page_size: int = 500) -> dict:
        txs = self._dados["transactions"].get(account_id, [])
        if de:
            txs = [t for t in txs if t["date"][:10] >= de]
        if ate:
            txs = [t for t in txs if t["date"][:10] <= ate]
        inicio = (page - 1) * page_size
        return {
            "total": len(txs),
            "totalPages": max(1, math.ceil(len(txs) / page_size)),
            "page": page,
            "results": txs[inicio:inicio + page_size],
        }
