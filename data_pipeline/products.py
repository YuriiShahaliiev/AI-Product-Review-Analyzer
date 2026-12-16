import pandas as pd


def normalize_product_name(name: str) -> str:
    parts = [part.strip().rstrip(",").strip() for part in name.splitlines()]

    parts = [part for part in parts if part]

    return " | ".join(dict.fromkeys(parts))


def clean_product_names(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["product_name"] = df["product_name"].map(
        normalize_product_name,
        na_action="ignore",
    )

    return df


def build_product_reference(df: pd.DataFrame) -> pd.DataFrame:
    reference = df.loc[
        df["source_file"] != "amazon_reviews_1429.csv",
        [
            "product_external_id",
            "product_name",
            "asins",
            "brand",
            "primary_category",
            "source_file",
        ],
    ].copy()

    source_priority = {
        "amazon_reviews_may19.csv": 1,
        "amazon_reviews.csv": 2,
    }

    reference["priority"] = reference["source_file"].map(source_priority)

    reference = (
        reference.sort_values("priority")
        .drop_duplicates(subset=["product_external_id"])
        .drop(columns=["priority", "source_file"])
        .reset_index(drop=True)
    )

    return reference


def fill_missing_product_field(
    df: pd.DataFrame,
    column: str,
) -> pd.DataFrame:
    df = df.copy()

    counts = df.groupby("product_external_id")[column].nunique()

    valid_ids = counts[counts == 1].index

    mapping = (
        df.loc[
            df["product_external_id"].isin(valid_ids),
            ["product_external_id", column],
        ]
        .dropna(subset=[column])
        .drop_duplicates(subset=["product_external_id"])
        .set_index("product_external_id")[column]
    )

    df[column] = df[column].fillna(df["product_external_id"].map(mapping))

    return df


def restore_names_from_reference(
    df: pd.DataFrame,
    reference: pd.DataFrame,
) -> pd.DataFrame:
    df = df.copy()

    verified_ids = {
        "AVpfpK8KLJeJML43BCuD",
    }

    name_mapping = reference.set_index("product_external_id")["product_name"]

    mask = df["product_name"].isna() & df["product_external_id"].isin(
        verified_ids
    )

    df.loc[mask, "product_name"] = df.loc[mask, "product_external_id"].map(
        name_mapping
    )

    return df


def generate_fallback_names(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    name_counts = df.groupby("product_external_id")["product_name"].nunique()

    unknown_ids = name_counts[name_counts == 0].index

    mask = (
        df["product_name"].isna()
        & df["product_external_id"].isin(unknown_ids)
        & df["brand"].notna()
        & df["asins"].notna()
    )

    df.loc[mask, "product_name"] = (
        df.loc[mask, "brand"] + " (" + df.loc[mask, "asins"] + ")"
    )

    return df


def separate_ambiguous_products(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    mask = df["product_name"].isna() | df["product_name"].str.contains(
        " | ",
        regex=False,
        na=False,
    )

    accepted = df.loc[~mask].copy()
    rejected = df.loc[mask].copy()

    return accepted, rejected


def standardize_verified_names(
    df: pd.DataFrame,
    reference: pd.DataFrame,
) -> pd.DataFrame:
    df = df.copy()

    verified_ids = {
        "AVpfpK8KLJeJML43BCuD",
        "AVqkIdZiv8e3D1O-leaJ",
        "AVqkIh8WQMlgsOJE6fu-",
        "AVqkIhwDv8e3D1O-lebb",
        "AWK8z0pOIwln0LfXlSxH",
    }

    name_mapping = reference.set_index("product_external_id")["product_name"]

    mask = df["product_external_id"].isin(verified_ids) & df[
        "product_external_id"
    ].isin(name_mapping.index)

    df.loc[mask, "product_name"] = df.loc[mask, "product_external_id"].map(
        name_mapping
    )

    return df


def resolve_reference_conflicts(
    df: pd.DataFrame,
    original: pd.DataFrame,
    reference: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = df.copy()

    target_ids = {
        "AVpgdkC8ilAPnD_xsvyi",
        "AVph0EeEilAPnD_x9myq",
        "AVqVGWLKnnc1JgDc3jF1",
        "AVqVGWQDv8e3D1O-ldFr",
        "AVqVGZNvQMlgsOJE6eUY",
        "AVqkIhxunnc1JgDc3kg_",
        "AVzvXXwEvKc47QAVfRhx",
        "AVphPmHuilAPnD_x3E5h",
        "AVpjEN4jLJeJML43rpUe",
        "AVqVGZN9QMlgsOJE6eUZ",
        "AVqkIiKWnnc1JgDc3khH",
        "AVqkIj9snnc1JgDc3khU",
        "AVpftoij1cnluZ0-p5n2",
    }

    columns = ["product_external_id", "product_name"]

    valid_variants = original.loc[
        original["source_file"] != "amazon_reviews_1429.csv",
        columns,
    ].drop_duplicates()

    current_variants = df[columns].copy()

    valid_variants["product_name"] = valid_variants[
        "product_name"
    ].str.replace('"', "", regex=False)

    current_variants["product_name"] = current_variants[
        "product_name"
    ].str.replace('"', "", regex=False)

    valid_keys = pd.MultiIndex.from_frame(valid_variants)
    current_keys = pd.MultiIndex.from_frame(current_variants)

    target_mask = df["product_external_id"].isin(target_ids)
    valid_mask = current_keys.isin(valid_keys)

    rejected_mask = target_mask & ~valid_mask

    rejected = df.loc[rejected_mask].copy()
    rejected["rejection_reason"] = "product_name_conflict"

    accepted = df.loc[~rejected_mask].copy()

    name_mapping = reference.set_index("product_external_id")["product_name"]

    mask = accepted["product_external_id"].isin(target_ids)

    accepted.loc[mask, "product_name"] = accepted.loc[
        mask, "product_external_id"
    ].map(name_mapping)

    return accepted, rejected


def quarantine_conflicting_products(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    conflicting_ids = {
        "AVpfl8cLLJeJML43AE3S",
        "AV1YnRtnglJLPUi8IJmV",
        "AVsRjfwAU2_QcyX9PHqe",
        "AVpfBEWcilAPnD_xTGb7",
        "AVpe9CMS1cnluZ0-aoC5",
    }

    mask = df["product_external_id"].isin(conflicting_ids)

    accepted = df.loc[~mask].copy()
    rejected = df.loc[mask].copy()

    rejected["rejection_reason"] = "product_identity_conflict"

    return accepted, rejected


def resolve_last_product_conflict(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    product_id = "AVphgVaX1cnluZ0-DR74"
    valid_asin = "B018Y229OU"
    valid_name = (
        "Fire Tablet, 7 Display, Wi-Fi, 8 GB - "
        "Includes Special Offers, Magenta"
    )

    target_mask = df["product_external_id"].eq(product_id)

    valid_mask = df["product_name"].eq(valid_name) & df["asins"].eq(valid_asin)

    rejected_mask = target_mask & ~valid_mask

    accepted = df.loc[~rejected_mask].copy()
    rejected = df.loc[rejected_mask].copy()

    rejected["rejection_reason"] = "product_name_conflict"

    return accepted, rejected


def normalize_product_brands(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    brand_mapping = {
        "Amazon Echo": "Amazon",
        "Amazon Fire": "Amazon",
    }

    df["brand"] = df["brand"].replace(brand_mapping)

    return df


def normalize_product_asins(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["asins"] = df["asins"].map(
        lambda value: ",".join(
            sorted(
                {
                    asin.strip().upper()
                    for asin in value.split(",")
                    if asin.strip()
                }
            )
        ),
        na_action="ignore",
    )

    asin_mapping = {
        "AVpidLjVilAPnD_xEVpI": "B0189XYY0Q",
    }

    for product_id, asin in asin_mapping.items():
        mask = df["product_external_id"].eq(product_id)
        df.loc[mask, "asins"] = asin

    return df


def normalize_categories(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    category_mapping = {
        "AVpftoij1cnluZ0-p5n2": "Electronics",
        "AWK8z0pOIwln0LfXlSxH": "Electronics",
    }

    for product_id, category in category_mapping.items():
        mask = df["product_external_id"].eq(product_id)
        df.loc[mask, "primary_category"] = category

    df = fill_missing_product_field(df, "primary_category")

    electronics_ids = {
        "AV1YE_muvKc47QAVgpwE",
        "AV1YnR7wglJLPUi8IJmi",
        "AVpe7AsMilAPnD_xQ78G",
        "AVpf_4sUilAPnD_xlwYV",
        "AVpf_znpilAPnD_xlvAF",
        "AVpff7_VilAPnD_xc1E_",
        "AVpfiBlyLJeJML43-4Tp",
        "AVpfwS_CLJeJML43DH5w",
        "AVpg3q4RLJeJML43TxA_",
        "AVpggqsrLJeJML43O5zp",
        "AVphLY7v1cnluZ0-_Ty0",
        "AVphgVaX1cnluZ0-DR74",
        "AVpioXbb1cnluZ0-PImd",
        "AVqkEM34QMlgsOJE6e8q",
        "AVqkIdntQMlgsOJE6fuB",
        "AVzRlorb-jtxr-f3ygvQ",
        "AVzoGHhAglJLPUi8GfzY",
        "AVzvXXxbvKc47QAVfRhy",
    }

    mask = df["primary_category"].isna() & df["product_external_id"].isin(
        electronics_ids
    )

    df.loc[mask, "primary_category"] = "Electronics"

    unknown_mask = df["primary_category"].isna() & df[
        "product_external_id"
    ].eq("AVpe8PEVilAPnD_xRYIi")

    df.loc[unknown_mask, "primary_category"] = "Unknown"

    category_mapping = {
        "Toys & Games,Electronics": "Toys & Games",
        "Electronics,Hardware": "Electronics",
        "Office Supplies,Electronics": "Office Supplies",
        "Electronics,Media": "Electronics",
        "Electronics,Furniture": "Electronics",
    }

    df["category"] = df["primary_category"].replace(category_mapping)

    return df


def normalize_manufacturers(
    df: pd.DataFrame,
) -> pd.DataFrame:
    df = df.copy()

    manufacturer_mapping = {
        "Amazon Digital Services, Inc": "Amazon Digital Services",
    }

    df["manufacturer"] = (
        df["manufacturer"]
        .astype("string")
        .str.replace("\x00", "", regex=False)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .replace(manufacturer_mapping)
        .replace("", pd.NA)
    )

    return df


def build_products_dataframe(
    df: pd.DataFrame,
) -> pd.DataFrame:
    columns = {
        "product_external_id": "external_id",
        "product_name": "name",
        "asins": "asins",
        "brand": "brand",
        "category": "category",
        "categories": "categories",
        "manufacturer": "manufacturer",
    }

    return (
        df[list(columns)]
        .drop_duplicates(subset=["product_external_id"])
        .rename(columns=columns)
        .reset_index(drop=True)
    )


def process_products(
    dataset: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    dataset = clean_product_names(dataset)

    original = dataset.copy()
    reference = build_product_reference(dataset)

    dataset = fill_missing_product_field(dataset, "product_name")
    dataset = restore_names_from_reference(dataset, reference)
    dataset = generate_fallback_names(dataset)

    dataset, rejected = separate_ambiguous_products(dataset)
    rejected["rejection_reason"] = "ambiguous_product_name"

    dataset = standardize_verified_names(dataset, reference)

    dataset, conflicts = resolve_reference_conflicts(
        dataset,
        original,
        reference,
    )

    rejected = pd.concat(
        [rejected, conflicts],
        ignore_index=True,
    )

    dataset, conflicts = quarantine_conflicting_products(dataset)

    rejected = pd.concat(
        [rejected, conflicts],
        ignore_index=True,
    )

    dataset, conflicts = resolve_last_product_conflict(dataset)

    rejected = pd.concat(
        [rejected, conflicts],
        ignore_index=True,
    )

    dataset = normalize_product_brands(dataset)
    dataset = normalize_product_asins(dataset)
    dataset = normalize_categories(dataset)

    return dataset, rejected
