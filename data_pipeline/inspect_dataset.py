from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


def load_datasets() -> dict[str, pd.DataFrame]:
    datasets = {}

    for file_path in sorted(DATA_DIR.glob("*.csv")):
        datasets[file_path.name] = pd.read_csv(
            file_path,
            low_memory=False,
        )

    if not datasets:
        raise FileNotFoundError(f"No CSV files found in {DATA_DIR}")

    return datasets


def inspect_datasets(
    datasets: dict[str, pd.DataFrame],
) -> None:
    for file_name, df in datasets.items():
        print(f"\nDataset: {file_name}")
        print(f"Rows: {df.shape[0]}")
        print(f"Columns: {df.shape[1]}")

        print("\nData types:")
        print(df.dtypes)

        print("\nMissing values:")
        print(df.isna().sum())

        print("\nDuplicate rows:")
        print(df.duplicated().sum())

        print("\nUnique products:")
        print(df["id"].nunique())

        print("\nRating distribution:")
        print(df["reviews.rating"].value_counts().sort_index())


def inspect_combined_datasets(
    datasets: dict[str, pd.DataFrame],
) -> None:
    combined_df = pd.concat(
        datasets.values(),
        ignore_index=True,
    )

    print("\nCombined datasets:")
    print(f"Total rows: {len(combined_df)}")
    print(f"Unique product IDs: {combined_df['id'].nunique()}")
    print(f"Unique ASIN values: {combined_df['asins'].nunique()}")

    print("\nProducts without names:")
    print(combined_df.loc[combined_df["name"].isna(), "id"].nunique())

    print("\nUnique names per product ID:")
    print(
        combined_df.groupby("id")["name"].nunique().value_counts().sort_index()
    )

    print("\nASIN values per product ID:")
    print(
        combined_df.groupby("id")["asins"]
        .nunique()
        .value_counts()
        .sort_index()
    )

    print("\nProduct IDs per ASIN value:")
    print(
        combined_df.groupby("asins")["id"]
        .nunique()
        .value_counts()
        .sort_index()
    )

    print("\nProducts without any name:")

    name_counts = combined_df.groupby("id")["name"].nunique()
    missing_ids = name_counts[name_counts == 0].index

    print(
        combined_df.loc[
            combined_df["id"].isin(missing_ids),
            ["id", "asins", "brand"],
        ]
        .drop_duplicates()
        .to_string(index=False)
    )

    print("\nProducts with multiple names:")
    print(name_counts[name_counts > 1].sort_values(ascending=False).head(10))

    print("\nMaximum field lengths:")

    for column in [
        "id",
        "name",
        "brand",
        "categories",
        "primaryCategories",
        "reviews.title",
    ]:
        max_length = combined_df[column].str.len().max()
        print(f"{column}: {max_length}")

    print("\nPrimary categories:")
    print(combined_df["primaryCategories"].value_counts().to_string())


def inspect_product_conflicts(
    datasets: dict[str, pd.DataFrame],
) -> None:
    for file_name, df in datasets.items():
        name_counts = df.groupby("id")["name"].nunique()
        conflicts = name_counts[name_counts > 1]

        print(f"\nDataset: {file_name}")
        print(f"Unique product IDs: {df['id'].nunique()}")
        print(f"Conflicting product IDs: {len(conflicts)}")
        print(f"Maximum name length: {df['name'].str.len().max()}")

        print("\nTop conflicts:")
        print(conflicts.sort_values(ascending=False).head(10))

        print("\nAffected rows:")
        print(df["id"].isin(conflicts.index).sum())


def main() -> None:
    datasets = load_datasets()

    inspect_datasets(datasets)
    inspect_combined_datasets(datasets)
    inspect_product_conflicts(datasets)


if __name__ == "__main__":
    main()
