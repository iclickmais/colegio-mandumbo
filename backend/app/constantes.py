"""Valores de domínio partilhados pela API e pelo formulário do site."""
from __future__ import annotations

CLASSES = ["Pré-escolar"] + [f"{n}.ª classe" for n in range(1, 14)]
TURNOS = ["Manhã", "Tarde"]
GENEROS = ["Masculino", "Feminino"]
PARENTESCOS = ["Pai", "Mãe", "Tutor legal", "Outro familiar"]
NACIONALIDADES = ["Angolana", "Outra"]

ESTADOS = {
    "recebida": "Recebida",
    "em_analise": "Em análise",
    "documentos_pendentes": "Documentos pendentes",
    "aprovada": "Aprovada",
    "lista_espera": "Lista de espera",
    "rejeitada": "Não aceite",
}
