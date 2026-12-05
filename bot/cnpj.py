"""Consulta de CNPJ na BrasilAPI (#5).

MEI ativo = situação cadastral ATIVA e opção pelo MEI.
Na demo usamos um CNPJ fictício (dígito verificador errado de propósito, não existe na Receita):
ele não vai para a BrasilAPI e responde MEI ativo simulado. Nada de CNPJ real no código.
"""

import re
from dataclasses import dataclass

import httpx

URL = "https://brasilapi.com.br/api/cnpj/v1/{cnpj}"
ACHA_CNPJ = re.compile(r"(?<!\d)\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}(?!\d)")


@dataclass
class Consulta:
    situacao: str  # "ATIVA", "BAIXADA", "INAPTA"...
    mei: bool

    @property
    def mei_ativo(self) -> bool:
        return self.situacao == "ATIVA" and self.mei


class CNPJInvalido(Exception):
    """Dígito verificador errado: nem consulta a BrasilAPI."""


class CNPJNaoEncontrado(Exception):
    pass


class ConsultaFalhou(Exception):
    """BrasilAPI fora do ar ou demorando."""


def achar(texto: str) -> str | None:
    """Devolve os 14 dígitos do primeiro CNPJ na mensagem, ou None."""
    m = ACHA_CNPJ.search(texto or "")
    return re.sub(r"\D", "", m.group()) if m else None


def digitos_validos(cnpj: str) -> bool:
    if len(cnpj) != 14 or len(set(cnpj)) == 1:
        return False
    nums = [int(c) for c in cnpj]

    def dv(base: list[int], pesos: list[int]) -> int:
        r = sum(n * p for n, p in zip(base, pesos)) % 11
        return 0 if r < 2 else 11 - r

    d1 = dv(nums[:12], [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    d2 = dv(nums[:12] + [d1], [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    return nums[12:] == [d1, d2]


def formatar(cnpj: str) -> str:
    return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"


class ConsultaBrasilAPI:
    def __init__(self, cnpj_demo: str = ""):
        self.cnpj_demo = re.sub(r"\D", "", cnpj_demo)

    def __call__(self, cnpj: str) -> Consulta:
        if self.cnpj_demo and cnpj == self.cnpj_demo:
            return Consulta(situacao="ATIVA", mei=True)  # demo: MEI ativo simulado
        if not digitos_validos(cnpj):
            raise CNPJInvalido()
        try:
            r = httpx.get(URL.format(cnpj=cnpj), timeout=15)
        except httpx.HTTPError as e:
            raise ConsultaFalhou() from e
        if r.status_code in (400, 404):
            raise CNPJNaoEncontrado()
        if r.status_code != 200:
            raise ConsultaFalhou()
        d = r.json()
        # Só o que precisamos. A razão social (que no MEI é o nome dela) não é guardada.
        return Consulta(
            situacao=str(d.get("descricao_situacao_cadastral") or "").upper(),
            mei=bool(d.get("opcao_pelo_mei")),
        )
