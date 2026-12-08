from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.apps.core.base_models import Base, UpdatedAtMixin


class Product(UpdatedAtMixin, Base):
    __tablename__ = "products"

    external_id: Mapped[str] = mapped_column(
        String(50),
        unique=True,
    )
    name: Mapped[str | None] = mapped_column(String(255))
    asins: Mapped[str | None] = mapped_column(String(100))
    brand: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(100))
    categories: Mapped[str] = mapped_column(Text)
    manufacturer: Mapped[str] = mapped_column(String(100))
