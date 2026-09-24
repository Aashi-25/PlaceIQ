"""
preprocessing.py — Feature Transformation Pipeline for Gate 2 OA Model

Builds a reproducible scikit-learn ColumnTransformer that:
- Imputes missing numerical values with median and scales with StandardScaler.
- Imputes missing categoricals with constant 'UNKNOWN' and encodes with OneHotEncoder.
- Provides consistent feature vectors for inference, SHAP, and counterfactuals.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder

from app.ml.dataset import (
    FEATURE_COLUMNS_NUMERIC,
    FEATURE_COLUMNS_CATEGORICAL,
    LABEL_COLUMN,
)


def build_preprocessor() -> ColumnTransformer:
    """Create ColumnTransformer for tabular pre-OA features."""
    num_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    cat_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="constant", fill_value="UNKNOWN")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", num_pipeline, FEATURE_COLUMNS_NUMERIC),
            ("cat", cat_pipeline, FEATURE_COLUMNS_CATEGORICAL),
        ],
        remainder="drop",
        verbose_feature_names_out=False,
    )
    return preprocessor


def extract_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series | None, pd.Series]:
    """Separate features X, label y (if present), and groups (student_id)."""
    feature_cols = FEATURE_COLUMNS_NUMERIC + FEATURE_COLUMNS_CATEGORICAL
    X = df[feature_cols].copy()
    y = df[LABEL_COLUMN].copy() if LABEL_COLUMN in df.columns else None
    groups = df["student_id"].copy() if "student_id" in df.columns else pd.Series(range(len(df)))
    return X, y, groups
