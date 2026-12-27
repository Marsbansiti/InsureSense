"""Select F1 cutoffs on validation and measure performance on the later test split."""

import numpy as np
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    brier_score_loss,
    precision_recall_curve,
    confusion_matrix,
)


def evaluate(frame, target, probabilities):
    valid = (frame.split == "validation").to_numpy()
    test = (frame.split == "test").to_numpy()
    y = frame[target].to_numpy()
    # Tune only on the validation cohort. Resolve ties towards higher precision.
    p, r, cut = precision_recall_curve(y[valid], probabilities[valid])
    f1 = 2 * p[:-1] * r[:-1] / (p[:-1] + r[:-1] + 1e-15)
    threshold = float(cut[np.flatnonzero(f1 == f1.max())[-1]])
    truth, scores = y[test], probabilities[test]
    tn, fp, fn, tp = confusion_matrix(truth, scores >= threshold, labels=[0, 1]).ravel()
    calibration = []
    for i in range(10):
        group = np.minimum((scores * 10).astype(int), 9) == i
        if group.any():
            calibration.append(
                [int(group.sum()), float(scores[group].mean()), float(truth[group].mean())]
            )
    train_rate = float(frame[frame.split == "train"][target].mean())
    metrics = dict(
        threshold=threshold,
        train=int((frame.split == "train").sum()),
        validation=int(valid.sum()),
        test=int(test.sum()),
        positives=int(truth.sum()),
        baseline=float(truth.mean()),
        auc=float(roc_auc_score(truth, scores)),
        ap=float(average_precision_score(truth, scores)),
        brier=float(brier_score_loss(truth, scores)),
        baseline_brier=float(np.mean((truth - train_rate) ** 2)),
        precision=float(tp / max(1, tp + fp)),
        recall=float(tp / max(1, tp + fn)),
        f1=float(2 * tp / max(1, 2 * tp + fp + fn)),
        calibration=calibration,
        tp=int(tp),
        tn=int(tn),
        fp=int(fp),
        fn=int(fn),
    )
    return threshold, metrics
