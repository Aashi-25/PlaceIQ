"""
evaluate.py — Evaluation and Metric Calculation for OA Prediction Models
"""
from __future__ import annotations
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
)


def evaluate_model(model, X_test, y_test) -> dict:
    """Evaluate classification model performance on test set with comprehensive metrics."""
    y_pred = model.predict(X_test)
    
    # Probabilities for ranking and calibration metrics
    if hasattr(model, "predict_proba"):
        y_proba = model.predict_proba(X_test)[:, 1]
    else:
        y_proba = y_pred.astype(float)

    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, zero_division=0))
    rec = float(recall_score(y_test, y_pred, zero_division=0))
    f1 = float(f1_score(y_test, y_pred, zero_division=0))
    macro_f1 = float(f1_score(y_test, y_pred, average="macro", zero_division=0))

    # ROC-AUC
    try:
        roc_auc = float(roc_auc_score(y_test, y_proba)) if len(np.unique(y_test)) > 1 else None
    except ValueError:
        roc_auc = None

    # PR-AUC (Average Precision Score) for imbalanced classification
    try:
        pr_auc = float(average_precision_score(y_test, y_proba)) if len(np.unique(y_test)) > 1 else None
    except ValueError:
        pr_auc = None

    brier = float(brier_score_loss(y_test, y_proba))
    cm = confusion_matrix(y_test, y_pred).tolist()

    return {
        "accuracy": round(acc, 4),
        "precision": round(prec, 4),
        "recall": round(rec, 4),
        "f1": round(f1, 4),
        "macro_f1": round(macro_f1, 4),
        "roc_auc": round(roc_auc, 4) if roc_auc is not None else None,
        "pr_auc": round(pr_auc, 4) if pr_auc is not None else None,
        "brier_score": round(brier, 4),
        "confusion_matrix": cm,
    }
