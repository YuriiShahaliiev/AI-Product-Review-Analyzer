import asyncio
import sys
from pathlib import Path

import pandas as pd

from app.apps.core.base_models import engine
from data_pipeline.load import import_to_database
from data_pipeline.products import (
    build_products_dataframe,
    normalize_manufacturers,
    process_products,
)
from data_pipeline.reviews import (
    REVIEW_IDENTITY_COLUMNS,
    build_reviews_dataframe,
    normalize_optional_review_fields,
    process_reviews,
)
from data_pipeline.validation import (
    validate_dataset,
    validate_final_dataframes,
)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
REJECTED_DIR = DATA_DIR / "rejected"


def load_datasets() -> pd.DataFrame:
    frames = []

    for file_path in sorted(RAW_DIR.glob("*.csv")):
        df = pd.read_csv(
            file_path,
            low_memory=False,
            dtype={"reviews.id": "string"},
        )
        df["source_file"] = file_path.name
        frames.append(df)

    if not frames:
        raise FileNotFoundError("No CSV datasets found.")

    return pd.concat(frames, ignore_index=True)


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    column_mapping = {
        "id": "product_external_id",
        "name": "product_name",
        "asins": "asins",
        "brand": "brand",
        "categories": "categories",
        "primaryCategories": "primary_category",
        "reviews.id": "review_external_id",
        "reviews.rating": "review_rating",
        "reviews.title": "review_title",
        "reviews.text": "review_body",
        "reviews.date": "review_date",
        "reviews.username": "review_username",
        "source_file": "source_file",
        "manufacturer": "manufacturer",
        "reviews.numHelpful": "review_num_helpful",
        "reviews.doRecommend": "review_do_recommend",
    }

    return df[list(column_mapping)].rename(columns=column_mapping)


def export_datasets(
    products: pd.DataFrame,
    reviews: pd.DataFrame,
    rejected: pd.DataFrame,
    duplicates: pd.DataFrame,
) -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REJECTED_DIR.mkdir(parents=True, exist_ok=True)

    datasets = {
        PROCESSED_DIR / "products.csv": products,
        PROCESSED_DIR / "reviews.csv": reviews,
        REJECTED_DIR / "rejected.csv": rejected,
        REJECTED_DIR / "duplicates.csv": duplicates,
    }

    print("\nDataset export:")

    for file_path, df in datasets.items():
        df.to_csv(
            file_path,
            index=False,
            encoding="utf-8",
        )

        print(f"{file_path.name}: {len(df)} rows")

    print("\nDataset export completed.")


async def load_database(
    products: pd.DataFrame,
    reviews: pd.DataFrame,
) -> None:
    try:
        await import_to_database(products, reviews)
    finally:
        await engine.dispose()


def main() -> None:
    dataset = load_datasets()
    original_count = len(dataset)

    dataset = normalize_columns(dataset)
    dataset, rejected = process_products(dataset)

    dataset, rejected, duplicates = process_reviews(
        dataset,
        rejected,
    )

    dataset = normalize_manufacturers(dataset)

    validate_dataset(
        dataset,
        duplicates,
        rejected,
        original_count,
        REVIEW_IDENTITY_COLUMNS,
    )

    dataset = normalize_optional_review_fields(dataset)

    products_df = build_products_dataframe(dataset)
    reviews_df = build_reviews_dataframe(dataset)

    validate_final_dataframes(
        products_df,
        reviews_df,
        original_count - len(rejected) - len(duplicates),
    )

    export_datasets(
        products_df,
        reviews_df,
        rejected,
        duplicates,
    )

    loop_factory = (
        asyncio.SelectorEventLoop if sys.platform == "win32" else None
    )
    asyncio.run(
        load_database(products_df, reviews_df),
        loop_factory=loop_factory,
    )

    print("\n" + "=" * 40)
    print("DATA PIPELINE SUMMARY")
    print("=" * 40)
    print(f"Original rows: {original_count}")
    print(f"Products: {len(products_df)}")
    print(f"Reviews: {len(reviews_df)}")
    print(f"Rejected rows: {len(rejected)}")
    print(f"Removed duplicates: {len(duplicates)}")
    print("=" * 40)


if __name__ == "__main__":
    main()
