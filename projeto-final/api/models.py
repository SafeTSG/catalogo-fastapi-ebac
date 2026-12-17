"""Tabela relacional com garantia de unicidade e limites de atributos."""

from sqlalchemy import CheckConstraint, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Pokemon(Base):
    __tablename__ = "pokemons"
    __table_args__ = (
        UniqueConstraint("chave_nome", name="uq_pokemons_chave_nome"),
        CheckConstraint("hp BETWEEN 1 AND 255", name="ck_hp"),
        CheckConstraint("ataque BETWEEN 1 AND 255", name="ck_ataque"),
        CheckConstraint("defesa BETWEEN 1 AND 255", name="ck_defesa"),
        CheckConstraint("velocidade BETWEEN 1 AND 255", name="ck_velocidade"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(64))
    chave_nome: Mapped[str] = mapped_column(String(192))
    tipo: Mapped[str] = mapped_column(String(24))
    hp: Mapped[int]
    ataque: Mapped[int]
    defesa: Mapped[int]
    velocidade: Mapped[int]
