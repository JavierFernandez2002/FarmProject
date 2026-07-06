"""
(FUTURO) Adapter relacional: PostgreSQL.
Usuarios, historial de piezas, costos de filamento, asignación de órdenes.

Puerto/interfaz por ahora; se implementa cuando entre la capa de persistencia.
"""
from __future__ import annotations

from ...domain.models import PrintJob


class JobRepository:
    async def save(self, job: PrintJob) -> None:
        raise NotImplementedError


class NullJobRepository(JobRepository):
    async def save(self, job: PrintJob) -> None:
        return None
