"""Contratos de propuestas: incompletas hasta confirmarse con MovementIn."""
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from fierro_api.dinero_models import Amount, Category, MovementIn, MovementOut, Scope, Weight

ProposalField = Literal[
    'kind', 'category', 'amount_mxn', 'weight_kg', 'occurred_on',
    'period_start', 'period_end', 'scope', 'corral', 'animals',
]


class ProposalData(BaseModel):
    model_config = ConfigDict(extra='forbid')
    kind: Literal['gasto', 'compra', 'venta'] | None = None
    category: Category | None = None
    amount_mxn: Amount | None = None
    weight_kg: Weight | None = None
    occurred_on: date | None = None
    period_start: date | None = None
    period_end: date | None = None
    scope: Scope | None = None
    corral: str | None = Field(default=None, min_length=1, max_length=120)
    animals: list[str] = Field(default_factory=list, max_length=100)

    @field_validator('animals')
    @classmethod
    def tags(cls, values: list[str]) -> list[str]:
        return MovementIn.tags(values)


class ExtractedProposal(ProposalData):
    campos_supuestos: list[ProposalField] = Field(default_factory=list, max_length=10)
    campos_pendientes: list[ProposalField] = Field(default_factory=list, max_length=10)
    pregunta: str | None = Field(default=None, min_length=1, max_length=300)
    evidencia_monto: str | None = Field(default=None, min_length=1, max_length=160)

    @model_validator(mode='after')
    def one_question(self) -> 'ExtractedProposal':
        if self.pregunta and self.pregunta.count('?') > 1:
            raise ValueError('Como máximo una pregunta por propuesta')
        self.campos_supuestos = list(dict.fromkeys(self.campos_supuestos))
        self.campos_pendientes = list(dict.fromkeys(self.campos_pendientes))
        return self


class Extraction(BaseModel):
    model_config = ConfigDict(extra='forbid')
    propuestas: list[ExtractedProposal] = Field(default_factory=list, max_length=10)


class ProposalOut(BaseModel):
    proposal_id: UUID
    source_entry_id: UUID
    org: str
    status: Literal['propuesto', 'confirmado', 'descartado']
    data: ProposalData
    campos_supuestos: list[ProposalField]
    campos_pendientes: list[ProposalField]
    pregunta: str | None
    model: str
    model_version: str
    created_at: datetime
    confirmed_movement_id: UUID | None
    resolved_at: datetime | None
    resolved_by: int | None
    nota_original: str
    confirmed_movement: MovementOut | None = None


class ProposalPage(BaseModel):
    propuestas: list[ProposalOut]
    next_cursor: str | None


class ProposalConfirmIn(ProposalData):
    """Solo campos editables. Id, autor, org y fuente los fija el servidor."""
