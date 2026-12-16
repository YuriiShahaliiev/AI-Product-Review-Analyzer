import pandas as pd


def validate_dataset(
    df: pd.DataFrame,
    duplicates: pd.DataFrame,
    rejected: pd.DataFrame,
    original_count: int,
    identity_columns: list[str],
) -> None:
    errors = []
    if len(df) + len(duplicates) + len(rejected) != original_count:
        errors.append("Dataset row count mismatch.")
    if df.duplicated(subset=identity_columns).any():
        errors.append("Exact duplicates remain.")
    keys = pd.MultiIndex.from_frame(df[identity_columns])
    removed = pd.MultiIndex.from_frame(duplicates[identity_columns])
    if not removed.isin(keys).all():
        errors.append("Removed duplicates have no retained review.")

    original = df["original_review_external_id"]
    ids = df["review_external_id"]
    generated = original.isna() | original.duplicated(keep=False)
    if not ids[generated].str.fullmatch(r"gen_[0-9a-f]{40}", na=False).all():
        errors.append("Invalid generated review IDs.")
    if not ids[~generated].equals(original[~generated]):
        errors.append("Original review IDs were modified.")
    retained = df[identity_columns + ["original_review_external_id"]].rename(
        columns={"original_review_external_id": "review_external_id"},
    )
    removed_ids = duplicates.loc[
        duplicates["review_external_id"].notna(),
        identity_columns + ["review_external_id"],
    ]
    if (
        not pd.MultiIndex.from_frame(removed_ids)
        .isin(pd.MultiIndex.from_frame(retained))
        .all()
    ):
        errors.append("Original duplicate review IDs were lost.")

    if df["manufacturer"].isna().any() or (
        df["manufacturer"].str.strip().eq("").any()
    ):
        errors.append("Missing or empty manufacturers.")
    if df.groupby("product_external_id")["manufacturer"].nunique().gt(1).any():
        errors.append("Conflicting product manufacturers.")
    if errors:
        raise ValueError("Dataset validation failed:\n" + "\n".join(errors))
    print("Dataset validation passed.")


def validate_final_dataframes(
    products: pd.DataFrame,
    reviews: pd.DataFrame,
    expected_review_count: int,
) -> None:
    errors = []

    required_product_fields = [
        "external_id",
        "brand",
        "category",
        "categories",
        "manufacturer",
    ]

    required_review_fields = [
        "external_id",
        "product_external_id",
        "text",
        "rating",
    ]

    for df, fields in [
        (products, required_product_fields),
        (reviews, required_review_fields),
    ]:
        for field in fields:
            if df[field].isna().any():
                errors.append(f"Missing values in {field}.")

            if df[field].astype("string").str.strip().eq("").any():
                errors.append(f"Empty values in {field}.")

    product_limits = {
        "external_id": 50,
        "name": 255,
        "asins": 100,
        "brand": 100,
        "category": 100,
        "manufacturer": 100,
    }

    review_limits = {
        "external_id": 50,
        "product_external_id": 50,
        "title": 255,
        "username": 100,
    }

    for df, limits in [
        (products, product_limits),
        (reviews, review_limits),
    ]:
        for field, limit in limits.items():
            if df[field].str.len().gt(limit).any():
                errors.append(f"{field} exceeds {limit} characters.")

    if products["external_id"].duplicated().any():
        errors.append("Duplicate product IDs.")

    if reviews["external_id"].duplicated().any():
        errors.append("Duplicate review IDs.")

    if not pd.api.types.is_integer_dtype(reviews["rating"]):
        errors.append("Review ratings must be integers.")
    if not pd.api.types.is_datetime64_any_dtype(reviews["review_date"]):
        errors.append("Invalid review date type.")
    elif str(reviews["review_date"].dt.tz) != "UTC":
        errors.append("Review dates must use UTC.")
    for field in ["text", "title", "username"]:
        if reviews[field].str.contains("\x00", regex=False).any():
            errors.append(f"Null characters in {field}.")
        if reviews[field].str.strip().eq("").any():
            errors.append(f"Empty values in {field}.")
    if not reviews["rating"].isin([1, 2, 3, 4, 5]).all():
        errors.append("Invalid review ratings.")

    if not reviews["product_external_id"].isin(products["external_id"]).all():
        errors.append("Reviews reference unknown products.")

    if len(reviews) != expected_review_count:
        errors.append("Review count mismatch.")

    if errors:
        raise ValueError("Final validation failed:\n" + "\n".join(errors))

    print("\nFinal validation passed.")
    print(f"Products: {len(products)}")
    print(f"Reviews: {len(reviews)}")
