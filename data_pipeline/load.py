import pandas as pd
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.apps.core.base_models import async_session_maker
from app.apps.products.models import Product
from app.apps.reviews.models import Review

BATCH_SIZE = 1000


def dataframe_to_records(df: pd.DataFrame) -> list[dict]:
    return df.astype(object).where(df.notna(), None).to_dict(orient="records")


async def import_to_database(
    products: pd.DataFrame,
    reviews: pd.DataFrame,
) -> None:
    product_records = dataframe_to_records(products)

    async with async_session_maker.begin() as session:
        statement = insert(Product).on_conflict_do_nothing(
            index_elements=["external_id"],
        )

        await session.execute(statement, product_records)

        result = await session.execute(select(Product.external_id, Product.id))

        product_mapping = dict(result.all())

        reviews = reviews.copy()

        reviews["product_id"] = reviews["product_external_id"].map(
            product_mapping
        )

        if reviews["product_id"].isna().any():
            raise ValueError("Some reviews have no matching product.")

        reviews = reviews.drop(columns=["product_external_id"])

        review_records = dataframe_to_records(reviews)

        statement = insert(Review).on_conflict_do_nothing(
            index_elements=["external_id"],
        )

        total = len(review_records)

        for start in range(0, total, BATCH_SIZE):
            batch = review_records[start : start + BATCH_SIZE]

            await session.execute(statement, batch)

            print(
                f"Processed reviews: {min(start + BATCH_SIZE, total)}/{total}"
            )

    print("\nDatabase import completed.")
