from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.apps.core.query_utils import (
    apply_filters,
    apply_pagination,
    apply_sorting,
)
from app.apps.products.models import Product
from app.apps.products.schemas import ProductQuerySchema


class ProductRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_all(
        self,
        query: ProductQuerySchema,
    ) -> list[Product]:
        stmt = select(Product)

        conditions = []

        if query.brand is not None:
            conditions.append(Product.brand == query.brand)

        if query.category is not None:
            conditions.append(Product.category == query.category)

        if query.manufacturer is not None:
            conditions.append(Product.manufacturer == query.manufacturer)

        stmt = apply_filters(stmt, conditions)

        sort_column = getattr(Product, query.sort_by)
        stmt = apply_sorting(stmt, sort_column, query.sort_order)

        if query.sort_by != "id":
            stmt = stmt.order_by(Product.id.asc())

        stmt = apply_pagination(stmt, query.limit, query.offset)

        result = await self.session.scalars(stmt)
        return list(result.all())

    async def get_by_id(self, product_id: int) -> Product | None:
        return await self.session.get(Product, product_id)
