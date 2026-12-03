from collections.abc import Iterable
from typing import Protocol


class ItemRodizio(Protocol):
    rota_id: int
    onibus_id: str
    turno: str


def calcular_onibus_da_semana(
    itens: Iterable[ItemRodizio], semana: int
) -> dict[tuple[int, str], str]:
    """Semana zero mantém os vínculos escolhidos; cada turno tem seu próprio ciclo."""
    por_turno: dict[str, list[ItemRodizio]] = {}
    for item in itens:
        por_turno.setdefault(item.turno, []).append(item)

    resultado = {}
    for turno, base in por_turno.items():
        placas = sorted({item.onibus_id.strip().upper().replace("-", "") for item in base})
        for item in base:
            placa_base = item.onibus_id.strip().upper().replace("-", "")
            resultado[(item.rota_id, turno)] = placas[
                (placas.index(placa_base) + semana) % len(placas)
            ]
    return resultado
