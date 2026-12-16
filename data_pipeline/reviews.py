import hashlib
import json

import pandas as pd

REVIEW_IDENTITY_COLUMNS = [
    "product_external_id",
    "review_rating",
    "review_title",
    "review_body",
    "review_date",
    "review_username",
]


def normalize_review_ratings(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = df.copy()

    ratings = pd.to_numeric(
        df["review_rating"],
        errors="coerce",
    )

    valid_mask = ratings.isin([1, 2, 3, 4, 5])

    accepted = df.loc[valid_mask].copy()
    rejected = df.loc[~valid_mask].copy()

    accepted["review_rating"] = ratings.loc[valid_mask].astype("int64")

    rejected["rejection_reason"] = "invalid_review_rating"

    return accepted, rejected


def clean_review_bodies(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = df.copy()

    bodies = (
        df["review_body"]
        .astype("string")
        .str.replace("\x00", "", regex=False)
        .str.replace("\r\n", "\n", regex=False)
        .str.replace("\r", "\n", regex=False)
        .str.strip()
    )

    valid_mask = bodies.notna() & bodies.ne("").fillna(False)

    accepted = df.loc[valid_mask].copy()
    rejected = df.loc[~valid_mask].copy()

    accepted["review_body"] = bodies.loc[valid_mask]

    rejected["rejection_reason"] = "invalid_review_body"

    return accepted, rejected


def normalize_review_titles(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    helpful_pattern = (
        r"\s*\d+\s+(?:people|person)\s+"
        r"found this helpful\.\s*"
        r"Was this review helpful to you\??\s*"
        r"Yes\s+No\s*$"
    )

    titles = (
        df["review_title"]
        .astype("string")
        .str.replace("\x00", "", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .str.replace(
            helpful_pattern,
            "",
            case=False,
            regex=True,
        )
        .str.strip()
        .str.slice(stop=255)
        .str.rstrip()
    )

    df["review_title"] = titles.replace("", pd.NA)

    return df


def normalize_review_dates(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    dates = pd.to_datetime(
        df["review_date"],
        format="ISO8601",
        errors="coerce",
        utc=True,
    )

    df["review_date"] = dates.dt.tz_localize(None)

    return df


def normalize_review_usernames(
    df: pd.DataFrame,
) -> pd.DataFrame:
    df = df.copy()

    usernames = (
        df["review_username"]
        .astype("string")
        .str.replace("\x00", "", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
    )

    df["review_username"] = usernames.replace("", pd.NA)

    return df


def deduplicate_reviews(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = df.copy()

    columns = REVIEW_IDENTITY_COLUMNS

    source_priority = {
        "amazon_reviews_may19.csv": 1,
        "amazon_reviews.csv": 2,
        "amazon_reviews_1429.csv": 3,
    }

    id_counts = df.groupby(columns, dropna=False)[
        "review_external_id"
    ].nunique()

    if id_counts.gt(1).any():
        raise ValueError(
            "Exact duplicate groups contain conflicting review IDs."
        )

    df["_has_review_id"] = df["review_external_id"].notna()
    df["_source_priority"] = df["source_file"].map(source_priority)

    df = df.sort_values(
        by=["_has_review_id", "_source_priority"],
        ascending=[False, True],
    )

    duplicate_mask = df.duplicated(
        subset=columns,
        keep="first",
    )

    unique_reviews = df.loc[~duplicate_mask].copy()
    duplicates = df.loc[duplicate_mask].copy()

    temporary_columns = [
        "_has_review_id",
        "_source_priority",
    ]

    unique_reviews = unique_reviews.drop(
        columns=temporary_columns
    ).reset_index(drop=True)

    duplicates = duplicates.drop(columns=temporary_columns).reset_index(
        drop=True
    )

    duplicates["duplicate_reason"] = "exact_review_duplicate"

    return unique_reviews, duplicates


def generate_review_id(row: pd.Series) -> str:
    columns = REVIEW_IDENTITY_COLUMNS

    values = [
        None if pd.isna(row[column]) else str(row[column])
        for column in columns
    ]

    payload = json.dumps(
        values,
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")

    digest = hashlib.sha256(payload).hexdigest()

    return f"gen_{digest[:40]}"


def normalize_optional_review_fields(
    df: pd.DataFrame,
) -> pd.DataFrame:
    df = df.copy()

    helpful = pd.to_numeric(
        df["review_num_helpful"],
        errors="coerce",
    )

    valid_mask = (
        helpful.ge(0) & helpful.le(2_147_483_647) & helpful.mod(1).eq(0)
    )

    df["review_num_helpful"] = helpful.where(valid_mask).astype("Int64")

    df["review_do_recommend"] = (
        df["review_do_recommend"]
        .astype("string")
        .str.strip()
        .str.lower()
        .map({"true": True, "false": False})
        .astype("boolean")
    )

    return df


def build_reviews_dataframe(
    df: pd.DataFrame,
) -> pd.DataFrame:
    columns = {
        "review_external_id": "external_id",
        "product_external_id": "product_external_id",
        "review_title": "title",
        "review_body": "text",
        "review_rating": "rating",
        "review_date": "review_date",
        "review_username": "username",
        "review_num_helpful": "num_helpful",
        "review_do_recommend": "do_recommend",
    }

    reviews = df[list(columns)].rename(columns=columns).reset_index(drop=True)

    reviews["review_date"] = reviews["review_date"].dt.tz_localize("UTC")

    return reviews


def normalize_review_metadata(df: pd.DataFrame) -> pd.DataFrame:
    df = normalize_review_titles(df)
    df = normalize_review_dates(df)
    return normalize_review_usernames(df)


def assign_review_ids(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    original_ids = df["review_external_id"].copy()
    df["original_review_external_id"] = original_ids
    mask = original_ids.isna() | original_ids.duplicated(keep=False)
    df.loc[mask, "review_external_id"] = df.loc[mask].apply(
        generate_review_id,
        axis=1,
    )
    return df


def process_reviews(
    dataset: pd.DataFrame,
    rejected: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    dataset, invalid_ratings = normalize_review_ratings(dataset)
    dataset, invalid_bodies = clean_review_bodies(dataset)
    rejected = pd.concat(
        [rejected, invalid_ratings, invalid_bodies],
        ignore_index=True,
    )
    dataset = normalize_review_metadata(dataset)
    dataset, duplicates = deduplicate_reviews(dataset)
    dataset = assign_review_ids(dataset)
    return dataset, rejected, duplicates
