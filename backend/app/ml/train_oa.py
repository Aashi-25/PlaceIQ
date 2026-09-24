"""
train_oa.py — Gate 2 OA Machine Learning Training Pipeline

Enforces:
1. Strict provenance: 'institutional' (default) vs 'demo' mode. Never silently mixes data.
2. Model Validity Gate: Verifies minimum row counts and class presence before training.
3. Grouped split + GroupKFold CV within train split for model selection.
4. Final untouched test set used strictly for single final evaluation (never for model selection).
5. Evaluation with class imbalance handling: Macro F1, Recall, Precision, ROC-AUC, and PR-AUC.
6. SHAP background generation: Saved strictly from training distribution (oa_shap_background.joblib).
7. Artifact isolation: Separate directories for demo and institutional models.
"""
from __future__ import annotations
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit, GroupKFold
from xgboost import XGBClassifier

from app.db import SessionLocal
from app.ml.dataset import build_oa_dataset, get_dataset_diagnostics
from app.ml.preprocessing import build_preprocessor, extract_features
from app.ml.evaluate import evaluate_model

BASE_MODEL_DIR = Path(__file__).resolve().parent.parent.parent / "ml_models"

# Model validity gates
MIN_INSTITUTIONAL_ROWS = 100
MIN_INSTITUTIONAL_POSITIVES = 20
MIN_INSTITUTIONAL_NEGATIVES = 20

MIN_DEMO_ROWS = 20
MIN_DEMO_POSITIVES = 5
MIN_DEMO_NEGATIVES = 5


def train_and_select_oa_model(
    df: pd.DataFrame | None = None,
    mode: str = "institutional",
) -> dict:
    """Execute training pipeline on database or provided dataframe.
    
    Parameters
    ----------
    df : pd.DataFrame | None
        Training dataframe. If None, loaded from database using mode.
    mode : str
        'institutional' (default) or 'demo'.
    """
    mode = mode.lower().strip()
    is_demo = mode == "demo"
    dataset_mode = "SYNTHETIC_DEMO" if is_demo else "INSTITUTIONAL"

    target_dir = BASE_MODEL_DIR / ("demo" if is_demo else "institutional")
    target_dir.mkdir(parents=True, exist_ok=True)
    BASE_MODEL_DIR.mkdir(parents=True, exist_ok=True)

    if df is None or df.empty:
        db = SessionLocal()
        try:
            df = build_oa_dataset(db, dataset_mode=dataset_mode)
        finally:
            db.close()

    diagnostics = get_dataset_diagnostics(df)
    total_rows = len(df)

    # 1. Model Validity Gate Check
    if not is_demo:
        # Strict institutional gates
        if total_rows < MIN_INSTITUTIONAL_ROWS:
            raise ValueError(
                f"[Validity Gate Failed] Insufficient institutional records for training. "
                f"Found {total_rows} institutional rows (minimum {MIN_INSTITUTIONAL_ROWS} required). "
                f"Please import real recruitment round results before training the institutional model."
            )
        pos_count = int(df["oa_cleared"].sum()) if "oa_cleared" in df else 0
        neg_count = total_rows - pos_count
        if pos_count < MIN_INSTITUTIONAL_POSITIVES or neg_count < MIN_INSTITUTIONAL_NEGATIVES:
            raise ValueError(
                f"[Validity Gate Failed] Institutional class imbalance too extreme. "
                f"Positives={pos_count} (min {MIN_INSTITUTIONAL_POSITIVES}), "
                f"Negatives={neg_count} (min {MIN_INSTITUTIONAL_NEGATIVES})."
            )
    else:
        # Demo mode gates
        if total_rows < MIN_DEMO_ROWS:
            raise ValueError(
                f"[Validity Gate Failed] Insufficient demo records for training. "
                f"Found {total_rows} demo rows (minimum {MIN_DEMO_ROWS} required). "
                f"Run backend/app/ml/seed_historical_recruitment.py first to populate demo records."
            )
        pos_count = int(df["oa_cleared"].sum()) if "oa_cleared" in df else 0
        neg_count = total_rows - pos_count
        if pos_count < MIN_DEMO_POSITIVES or neg_count < MIN_DEMO_NEGATIVES:
            raise ValueError(
                f"[Validity Gate Failed] Demo class imbalance too severe: Pos={pos_count}, Neg={neg_count}."
            )

    # 2. Extract Features, Label, and Groups
    X, y, groups = extract_features(df)

    # 3. Grouped train/test split (by student_id)
    # 20% untouched held-out student cohort
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.20, random_state=42)
    train_idx, test_idx = next(splitter.split(X, y, groups=groups))

    X_train_df, X_test_df = X.iloc[train_idx], X.iloc[test_idx]
    y_train, y_test = y.iloc[train_idx], y.iloc[test_idx]
    groups_train = groups.iloc[train_idx].reset_index(drop=True)

    # Verify no student overlap
    train_students = set(groups.iloc[train_idx])
    test_students = set(groups.iloc[test_idx])
    overlap = train_students.intersection(test_students)
    assert not overlap, f"Group contamination detected! Overlapping students: {len(overlap)}"

    # 4. Fit Preprocessor STRICTLY on training split
    preprocessor = build_preprocessor()
    X_train_trans = preprocessor.fit_transform(X_train_df)
    X_test_trans = preprocessor.transform(X_test_df)
    feature_names = preprocessor.get_feature_names_out().tolist()

    # 5. Model Selection via GroupKFold Cross-Validation ONLY within training set
    unique_train_groups = len(set(groups_train))
    n_splits = min(5, max(2, unique_train_groups // 4))
    gkf = GroupKFold(n_splits=n_splits)

    # Candidates considering class imbalance
    train_pos = int(y_train.sum())
    train_neg = len(y_train) - train_pos
    pos_weight = float(train_neg / max(1, train_pos))

    candidates = {
        "LogisticRegression_standard": LogisticRegression(
            C=0.8, penalty="l2", solver="lbfgs", max_iter=1000, random_state=42
        ),
        "LogisticRegression_balanced": LogisticRegression(
            C=0.8, penalty="l2", solver="lbfgs", max_iter=1000, class_weight="balanced", random_state=42
        ),
        "XGBoost_standard": XGBClassifier(
            n_estimators=100, max_depth=3, learning_rate=0.08, subsample=0.85,
            colsample_bytree=0.85, eval_metric="logloss", random_state=42
        ),
        "XGBoost_scaled": XGBClassifier(
            n_estimators=100, max_depth=3, learning_rate=0.08, subsample=0.85,
            colsample_bytree=0.85, scale_pos_weight=pos_weight, eval_metric="logloss", random_state=42
        ),
    }

    y_train_arr = y_train.to_numpy()
    cv_scores = {}

    for cand_name, cand_model in candidates.items():
        fold_f1s = []
        fold_pr_aucs = []
        for cv_train_idx, cv_val_idx in gkf.split(X_train_trans, y_train_arr, groups=groups_train):
            X_tr, y_tr = X_train_trans[cv_train_idx], y_train_arr[cv_train_idx]
            X_val, y_val = X_train_trans[cv_val_idx], y_train_arr[cv_val_idx]
            
            # Train candidate on CV training fold
            cand_model.fit(X_tr, y_tr)
            metrics = evaluate_model(cand_model, X_val, y_val)
            fold_f1s.append(metrics["macro_f1"] or 0)
            fold_pr_aucs.append(metrics["pr_auc"] or 0)

        mean_f1 = float(np.mean(fold_f1s))
        mean_pr_auc = float(np.mean(fold_pr_aucs))
        combined_score = mean_f1 * 0.6 + mean_pr_auc * 0.4
        cv_scores[cand_name] = {
            "mean_macro_f1": round(mean_f1, 4),
            "mean_pr_auc": round(mean_pr_auc, 4),
            "combined_selection_score": round(combined_score, 4),
        }

    # Pick winning candidate based on cross-validation performance within training split
    winning_name = max(cv_scores, key=lambda k: cv_scores[k]["combined_selection_score"])
    selected_model = candidates[winning_name]
    best_cv_metrics = cv_scores[winning_name]

    # 6. Fit selected model on ENTIRE training split
    selected_model.fit(X_train_trans, y_train_arr)

    # 7. Evaluate ONCE on untouched held-out test split
    test_metrics = evaluate_model(selected_model, X_test_trans, y_test.to_numpy())

    # 8. Extract Representative Background strictly from training data for SHAP
    # Sample up to 100 instances from X_train_trans to represent training distribution
    sample_size = min(100, X_train_trans.shape[0])
    rng = np.random.default_rng(42)
    bg_indices = rng.choice(X_train_trans.shape[0], size=sample_size, replace=False)
    shap_background = X_train_trans[bg_indices]

    # 9. Formulate Provenance Metadata
    version = f"oa_{'demo' if is_demo else 'inst'}_v1_{datetime.now(timezone.utc).strftime('%Y%m%d')}"
    base_model_type = "LogisticRegression" if "LogisticRegression" in winning_name else "XGBClassifier"

    status = "DEMO_MODEL" if is_demo else "MODEL"
    rationale = (
        f"Selected {winning_name} via {n_splits}-fold GroupKFold cross-validation within training split "
        f"(CV Macro F1={best_cv_metrics['mean_macro_f1']}, CV PR-AUC={best_cv_metrics['mean_pr_auc']}). "
        f"Untouched test evaluation: Macro F1={test_metrics['macro_f1']}, ROC-AUC={test_metrics['roc_auc']}, "
        f"PR-AUC={test_metrics['pr_auc']}, Brier={test_metrics['brier_score']}."
    )

    metadata = {
        "model_name": base_model_type,
        "selected_configuration": winning_name,
        "model_version": version,
        "status": status,
        "dataset_type": dataset_mode,
        "dataset_source": "seed_historical_recruitment.py" if is_demo else "uploaded_recruitment_round_results",
        "is_synthetic": is_demo,
        "training_environment": "PlaceIQ ML Gateway",
        "training_date": datetime.now(timezone.utc).isoformat(),
        "training_rows": total_rows,
        "train_set_size": len(train_idx),
        "test_set_size": len(test_idx),
        "unique_students": len(set(groups)),
        "positive_count": pos_count,
        "negative_count": neg_count,
        "positive_class_ratio": round(pos_count / total_rows, 4),
        "split_strategy": "GroupShuffleSplit(test_size=0.20, groups=student_id)",
        "validation_strategy": f"GroupKFold(n_splits={n_splits}) on train split only",
        "cross_validation_results": cv_scores,
        "feature_names": feature_names,
        "metrics": {
            "selected_model": test_metrics,
            "cv_validation": best_cv_metrics,
        },
        "diagnostics": diagnostics,
        "selection_rationale": rationale,
        "threshold": 0.50,
        "dataset_version": "synthetic_recruitment_v1" if is_demo else "institutional_recruitment_v1",
        "probability_semantic": "Estimated OA clearance probability (empirical classifier output, uncalibrated)",
    }

    # 10. Persist artifacts to isolated target_dir and root ml_models
    for folder in [target_dir, BASE_MODEL_DIR]:
        joblib.dump(selected_model, folder / "oa_model.joblib")
        joblib.dump(preprocessor, folder / "oa_preprocessor.joblib")
        joblib.dump(shap_background, folder / "oa_shap_background.joblib")
        with open(folder / "oa_metadata.json", "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2)

    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train PlaceIQ Gate 2 OA Machine Learning Model")
    parser.add_argument(
        "--mode",
        choices=["institutional", "demo"],
        default="institutional",
        help="Training mode: 'institutional' (default) enforces validity gate on real records; 'demo' trains on synthetic data."
    )
    args = parser.parse_args()

    try:
        meta = train_and_select_oa_model(mode=args.mode)
        print(f"\nTraining Complete [{args.mode.upper()}]!")
        print(json.dumps(meta, indent=2))
    except ValueError as e:
        print(f"\n[TRAINING REFUSED]: {e}", file=sys.stderr)
        sys.exit(1)
