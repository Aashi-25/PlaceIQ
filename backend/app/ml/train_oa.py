"""
train_oa.py — Gate 2 OA Machine Learning Training Pipeline

Trains:
1. Baseline Logistic Regression model with standard regularization.
2. XGBoost Gradient Boosting Classifier.
Evaluates both using GroupShuffleSplit (by student_id) to eliminate student data leakage.
Selects the superior model based on test macro F1 / ROC-AUC, documenting the selection rationale.
Saves model, preprocessor, and metadata to backend/ml_models/.
"""
from __future__ import annotations
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
from xgboost import XGBClassifier

from app.db import SessionLocal
from app.ml.dataset import build_oa_dataset
from app.ml.preprocessing import build_preprocessor, extract_features
from app.ml.evaluate import evaluate_model

MODEL_DIR = Path(__file__).resolve().parent.parent.parent / "ml_models"


def train_and_select_oa_model(df: pd.DataFrame | None = None) -> dict:
    """Execute training pipeline on database or provided dataframe."""
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    if df is None or df.empty:
        db = SessionLocal()
        try:
            df = build_oa_dataset(db)
        finally:
            db.close()

    if df.empty or len(df) < 20:
        raise ValueError(
            f"Insufficient historical OA records for training. Found {len(df)} records (minimum 20 required)."
        )

    # 1. Feature and label extraction
    X, y, groups = extract_features(df)
    total_rows = len(df)
    pos_count = int(y.sum())
    neg_count = total_rows - pos_count

    # 2. Group-aware train/test split (by student_id)
    # Prevents student contamination across train and evaluation folds
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=42)
    train_idx, test_idx = next(splitter.split(X, y, groups=groups))

    X_train_df, X_test_df = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]

    # Verify no group overlap
    train_students = set(groups.iloc[train_idx])
    test_students = set(groups.iloc[test_idx])
    overlap = train_students.intersection(test_students)
    assert not overlap, f"Group leakage detected! Overlapping students: {len(overlap)}"

    # 3. Fit Preprocessor strictly on training data
    preprocessor = build_preprocessor()
    X_train = preprocessor.fit_transform(X_train_df)
    X_test = preprocessor.transform(X_test_df)

    # Get transformed feature names
    feature_names = preprocessor.get_feature_names_out().tolist()

    # 4. Model 1: Baseline Logistic Regression
    lr_model = LogisticRegression(
        C=0.8,
        penalty="l2",
        solver="lbfgs",
        max_iter=1000,
        random_state=42,
    )
    lr_model.fit(X_train, y_train)
    lr_metrics = evaluate_model(lr_model, X_test, y_test)

    # 5. Model 2: XGBoost Classifier
    xgb_model = XGBClassifier(
        n_estimators=100,
        max_depth=3,
        learning_rate=0.08,
        subsample=0.85,
        colsample_bytree=0.85,
        eval_metric="logloss",
        random_state=42,
    )
    xgb_model.fit(X_train, y_train)
    xgb_metrics = evaluate_model(xgb_model, X_test, y_test)

    # 6. Model Selection based on documented validation metrics
    # Compare Macro F1 and ROC-AUC
    lr_score = (lr_metrics["macro_f1"] or 0) + (lr_metrics["roc_auc"] or 0)
    xgb_score = (xgb_metrics["macro_f1"] or 0) + (xgb_metrics["roc_auc"] or 0)

    if xgb_score >= lr_score:
        selected_model = xgb_model
        selected_name = "XGBoostClassifier"
        selected_metrics = xgb_metrics
        rationale = (
            f"XGBoost achieved higher combined performance (Macro F1={xgb_metrics['macro_f1']}, "
            f"ROC-AUC={xgb_metrics['roc_auc']}) vs Logistic Regression "
            f"(Macro F1={lr_metrics['macro_f1']}, ROC-AUC={lr_metrics['roc_auc']}) on unseen student cohorts."
        )
    else:
        selected_model = lr_model
        selected_name = "LogisticRegression"
        selected_metrics = lr_metrics
        rationale = (
            f"Logistic Regression achieved better generalization/calibration (Macro F1={lr_metrics['macro_f1']}, "
            f"ROC-AUC={lr_metrics['roc_auc']}) vs XGBoost "
            f"(Macro F1={xgb_metrics['macro_f1']}, ROC-AUC={xgb_metrics['roc_auc']}) on the student cohort split."
        )

    # 7. Metadata construction
    version = f"oa_v1_{datetime.now(timezone.utc).strftime('%Y%m%d')}"
    metadata = {
        "model_name": selected_name,
        "model_version": version,
        "training_date": datetime.now(timezone.utc).isoformat(),
        "training_rows": total_rows,
        "train_set_size": len(train_idx),
        "test_set_size": len(test_idx),
        "unique_students": len(set(groups)),
        "positive_count": pos_count,
        "negative_count": neg_count,
        "positive_class_ratio": round(pos_count / total_rows, 4),
        "split_strategy": "GroupShuffleSplit(test_size=0.25, groups=student_id)",
        "feature_names": feature_names,
        "metrics": {
            "selected_model": selected_metrics,
            "logistic_regression": lr_metrics,
            "xgboost": xgb_metrics,
        },
        "selection_rationale": rationale,
        "threshold": 0.50,
        "dataset_version": "institutional_recruitment_v1",
    }

    # 8. Persist artifacts
    model_path = MODEL_DIR / "oa_model.joblib"
    preprocessor_path = MODEL_DIR / "oa_preprocessor.joblib"
    meta_path = MODEL_DIR / "oa_metadata.json"

    joblib.dump(selected_model, model_path)
    joblib.dump(preprocessor, preprocessor_path)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    return metadata


if __name__ == "__main__":
    meta = train_and_select_oa_model()
    print("Training Complete!")
    print(json.dumps(meta, indent=2))
