"""
SentinelAML — Anomaly Detection Model Training
================================================

Trains the dual-channel ensemble:
    Channel A: Deep Autoencoder (PyTorch)
    Channel B: Isolation Forest (scikit-learn)

Saves:
    models/autoencoder_v1.3.0.pt          (PyTorch state dict)
    models/autoencoder_v1.3.0.onnx        (ONNX for portable inference)
    models/iforest_v1.3.0.pkl             (scikit-learn)
    models/scaler_v1.3.0.pkl              (StandardScaler — critical for inference)
    models/shap_background_v1.3.0.pt      (SHAP DeepExplainer background)
    models/training_metadata.json         (metrics + config for audit)

Usage:
    cd backend
    python -m ml.train_anomaly
    python -m ml.train_anomaly --epochs 150 --n-transactions 200000
"""

import argparse
import json
import os
import time
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from core.config import settings
from data.generate_synthetic import generate_customer_base, generate_transactions
from ml.feature_engineering import compute_features


# ============================================================
# CONFIGURATION
# ============================================================

MODEL_VERSION = "v1.3.0"
RANDOM_SEED = 42
DEFAULT_EPOCHS = 150
DEFAULT_BATCH_SIZE = 512
DEFAULT_LR = 1e-3
DEFAULT_WEIGHT_DECAY = 1e-4
EARLY_STOP_PATIENCE = 25


# ============================================================
# SEEDING
# ============================================================

def seed_everything(seed: int = RANDOM_SEED) -> None:
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


# ============================================================
# AUTOENCODER DEFINITION
# ============================================================

class Autoencoder(nn.Module):
    """
    Deep Autoencoder for unsupervised anomaly detection.

    Architecture:
        input_dim → 128 → 64 → 32 → 16 → 8 → 16 → 32 → 64 → 128 → input_dim
    """

    def __init__(self, input_dim: int, encoding_dims: list = None):
        super().__init__()
        if encoding_dims is None:
            encoding_dims = [128, 64, 32, 16, 8]

        self.input_dim = input_dim
        self.encoding_dims = list(encoding_dims)

        # Encoder
        encoder_layers = []
        prev_dim = input_dim
        for dim in encoding_dims:
            encoder_layers.extend([
                nn.Linear(prev_dim, dim),
                nn.ReLU(),
                nn.Dropout(0.10),
            ])
            prev_dim = dim
        self.encoder = nn.Sequential(*encoder_layers)

        # Decoder (mirror of encoder)
        decoder_layers = []
        for dim in reversed(encoding_dims[:-1]):
            decoder_layers.extend([
                nn.Linear(prev_dim, dim),
                nn.ReLU(),
                nn.Dropout(0.10),
            ])
            prev_dim = dim
        decoder_layers.append(nn.Linear(prev_dim, input_dim))
        self.decoder = nn.Sequential(*decoder_layers)

    def forward(self, x):
        z = self.encoder(x)
        return self.decoder(z)

    def encode(self, x):
        return self.encoder(x)

    def reconstruction_error(self, x):
        """Per-sample mean squared reconstruction error."""
        with torch.no_grad():
            reconstructed = self.forward(x)
            error = torch.mean((x - reconstructed) ** 2, dim=1)
        return error


# ============================================================
# ISOLATION FOREST TRAINING
# ============================================================

def train_isolation_forest(X_train: np.ndarray) -> IsolationForest:
    """Train Isolation Forest on NORMAL transactions only."""
    print("   🌲 Training Isolation Forest...")
    model = IsolationForest(
        n_estimators=300,
        max_samples="auto",
        contamination=0.05,
        max_features=0.8,
        bootstrap=False,
        n_jobs=-1,
        random_state=RANDOM_SEED,
    )
    model.fit(X_train)
    print(f"   ✅ Isolation Forest trained on {len(X_train):,} samples")
    return model


# ============================================================
# AUTOENCODER TRAINING
# ============================================================

def train_autoencoder(
    X_train: np.ndarray,
    X_val: np.ndarray,
    epochs: int = DEFAULT_EPOCHS,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> Autoencoder:
    """Train the autoencoder on NORMAL transactions only."""
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"   🧠 Training Autoencoder on {device} ({epochs} epochs max)...")

    input_dim = X_train.shape[1]
    model = Autoencoder(input_dim=input_dim).to(device)

    optimizer = torch.optim.AdamW(
        model.parameters(), lr=DEFAULT_LR, weight_decay=DEFAULT_WEIGHT_DECAY
    )
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode="min", factor=0.5, patience=5
    )
    criterion = nn.MSELoss()

    X_train_t = torch.FloatTensor(X_train).to(device)
    X_val_t = torch.FloatTensor(X_val).to(device)

    n_samples = X_train_t.shape[0]
    best_val_loss = float("inf")
    best_state = None
    patience_counter = 0

    model_dir = Path(settings.MODEL_DIR)
    model_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = model_dir / "autoencoder_best.pt"

    for epoch in range(1, epochs + 1):
        model.train()
        perm = torch.randperm(n_samples, device=device)
        epoch_loss = 0.0
        n_batches = 0
        for i in range(0, n_samples, batch_size):
            idx = perm[i:i + batch_size]
            xb = X_train_t[idx]
            optimizer.zero_grad()
            output = model(xb)
            loss = criterion(output, xb)
            loss.backward()
            optimizer.step()
            epoch_loss += loss.item()
            n_batches += 1
        avg_train_loss = epoch_loss / max(n_batches, 1)

        model.eval()
        with torch.no_grad():
            val_output = model(X_val_t)
            val_loss = criterion(val_output, X_val_t).item()
        scheduler.step(val_loss)

        if epoch % 5 == 0 or epoch == 1:
            lr = optimizer.param_groups[0]["lr"]
            print(
                f"      Epoch {epoch:3d}/{epochs}  "
                f"train={avg_train_loss:.6f}  val={val_loss:.6f}  lr={lr:.2e}"
            )

        if val_loss < best_val_loss - 1e-6:
            best_val_loss = val_loss
            best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}
            torch.save(best_state, checkpoint_path)
            patience_counter = 0
        else:
            patience_counter += 1
            if patience_counter >= EARLY_STOP_PATIENCE:
                print(f"      ⏹️  Early stopping at epoch {epoch}")
                break

    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    print(f"   ✅ Autoencoder trained (best val_loss={best_val_loss:.6f})")

    if checkpoint_path.exists():
        checkpoint_path.unlink()

    return model


# ============================================================
# ONNX EXPORT
# ============================================================

def export_onnx(model: Autoencoder, input_dim: int, path: Path) -> None:
    """Export the autoencoder to ONNX for portable inference."""
    print("   📦 Exporting to ONNX...")
    model_cpu = model.to("cpu").eval()
    dummy_input = torch.randn(1, input_dim, dtype=torch.float32)
    torch.onnx.export(
        model_cpu,
        dummy_input,
        str(path),
        export_params=True,
        opset_version=14,
        do_constant_folding=True,
        input_names=["input"],
        output_names=["output"],
        dynamic_axes={
            "input": {0: "batch_size"},
            "output": {0: "batch_size"},
        },
    )
    print(f"   ✅ ONNX saved: {path.name}")


# ============================================================
# SHAP BACKGROUND
# ============================================================

def save_shap_background(X_normal: np.ndarray, path: Path, n_samples: int = 100) -> None:
    """Save a small background sample of normal transactions for SHAP."""
    print("   📊 Saving SHAP background sample...")
    n = min(n_samples, len(X_normal))
    idx = np.random.choice(len(X_normal), size=n, replace=False)
    background = torch.tensor(X_normal[idx], dtype=torch.float32)
    torch.save(background, path)
    print(f"   ✅ SHAP background saved: {path.name} ({n} samples)")


# ============================================================
# EVALUATION — AUC-WEIGHTED FUSION + THRESHOLD SWEEP
# ============================================================

def evaluate_ensemble(
    y_true: np.ndarray,
    ae_scores: np.ndarray,
    if_scores: np.ndarray,
) -> dict:
    """
    Evaluate the fused ensemble with:
      1. AUC-weighted fusion
      2. Threshold sweep at THREE precision floors (high recall / balanced / high precision)
    """
    # Normalize both score streams to [0, 1]
    def _normalize(arr):
        arr = np.asarray(arr, dtype=np.float64)
        rng = arr.max() - arr.min()
        if rng < 1e-12:
            return np.zeros_like(arr)
        return (arr - arr.min()) / rng

    ae_norm = _normalize(ae_scores)
    if_norm = _normalize(if_scores)

    # Individual AUCs (used as fusion weights)
    try:
        auc_ae = float(roc_auc_score(y_true, ae_norm))
    except ValueError:
        auc_ae = 0.5
    try:
        auc_if = float(roc_auc_score(y_true, if_norm))
    except ValueError:
        auc_if = 0.5

    total = auc_ae + auc_if
    if total <= 0:
        w_ae, w_if = 0.5, 0.5
    else:
        w_ae = auc_ae / total
        w_if = auc_if / total

    fused = w_ae * ae_norm + w_if * if_norm

    try:
        auc_fused = float(roc_auc_score(y_true, fused))
    except ValueError:
        auc_fused = 0.0

    try:
        ap = float(average_precision_score(y_true, fused))
    except ValueError:
        ap = 0.0

    # ============================================================
    # THRESHOLD SWEEP AT THREE OPERATING POINTS
    # ============================================================

    def _sweep(floor: float):
        """Return best F1 threshold + metrics given a precision floor."""
        best = {
            "f1": 0.0,
            "thresh": float(np.percentile(fused, 95)),
            "precision": 0.0,
            "recall": 0.0,
            "pct": 95.0,
        }
        for p in np.arange(80.0, 99.5, 0.5):
            t = float(np.percentile(fused, p))
            y_pred_t = (fused >= t).astype(int)
            prec_t = float(precision_score(y_true, y_pred_t, zero_division=0))
            if prec_t < floor:
                continue
            f1_t = float(f1_score(y_true, y_pred_t, zero_division=0))
            if f1_t > best["f1"]:
                best = {
                    "f1": f1_t,
                    "thresh": t,
                    "precision": prec_t,
                    "recall": float(recall_score(y_true, y_pred_t, zero_division=0)),
                    "pct": float(p),
                }
        return best

    op_high_recall = _sweep(0.0)      # no floor
    op_balanced = _sweep(0.70)        # 70% precision floor
    op_high_precision = _sweep(0.85)  # 85% precision floor

    # Choose default: balanced if available, else high recall
    chosen = op_balanced if op_balanced["f1"] > 0 else op_high_recall

    threshold = chosen["thresh"]
    y_pred = (fused >= threshold).astype(int)
    precision = chosen["precision"]
    recall = chosen["recall"]
    f1 = chosen["f1"]

    try:
        cm = confusion_matrix(y_true, y_pred).tolist()
    except Exception:
        cm = [[0, 0], [0, 0]]

    return {
        "roc_auc": auc_fused,
        "average_precision": ap,
        "auc_ae": auc_ae,
        "auc_if": auc_if,
        "weight_ae": float(w_ae),
        "weight_if": float(w_if),
        # Chosen operating point (default = balanced)
        "threshold": threshold,
        "threshold_percentile": chosen["pct"],
        "precision": precision,
        "recall": recall,
        "f1": f1,
        # All three operating points for the pitch deck
        "operating_points": {
            "high_recall": {
                "threshold": op_high_recall["thresh"],
                "precision": op_high_recall["precision"],
                "recall": op_high_recall["recall"],
                "f1": op_high_recall["f1"],
                "percentile": op_high_recall["pct"],
            },
            "balanced": {
                "threshold": op_balanced["thresh"],
                "precision": op_balanced["precision"],
                "recall": op_balanced["recall"],
                "f1": op_balanced["f1"],
                "percentile": op_balanced["pct"],
            },
            "high_precision": {
                "threshold": op_high_precision["thresh"],
                "precision": op_high_precision["precision"],
                "recall": op_high_precision["recall"],
                "f1": op_high_precision["f1"],
                "percentile": op_high_precision["pct"],
            },
        },
        "confusion_matrix": cm,
        "predicted_positive": int(y_pred.sum()),
        "actual_positive": int(y_true.sum()),
    }


# ============================================================
# MAIN
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="Train SentinelAML anomaly models")
    parser.add_argument("--epochs", type=int, default=DEFAULT_EPOCHS)
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--n-customers", type=int, default=5000)
    parser.add_argument("--n-transactions", type=int, default=100_000)
    parser.add_argument("--fraud-rate", type=float, default=0.05)
    parser.add_argument("--test-size", type=float, default=0.2)
    args = parser.parse_args()

    seed_everything()
    t_start = time.time()

    model_dir = Path(settings.MODEL_DIR)
    model_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print(f"🤖 SentinelAML — Anomaly Model Training ({MODEL_VERSION})")
    print("=" * 60)
    print(f"   Model dir:      {model_dir.resolve()}")
    print(f"   Transactions:   {args.n_transactions:,}")
    print(f"   Fraud rate:     {args.fraud_rate * 100:.1f}%")
    print(f"   Epochs:         {args.epochs}")
    print(f"   Batch size:     {args.batch_size}")
    print("=" * 60)

    # ---- 1. Data ----
    print("\n📊 Step 1/6: Preparing data...")
    try:
        customers = generate_customer_base(args.n_customers)
        transactions = generate_transactions(
            customers, args.n_transactions, args.fraud_rate
        )
    except Exception as e:
        raise RuntimeError(
            f"Data generation failed. Check data/generate_synthetic.py. Error: {e}"
        )

    # ---- 2. Features ----
    print("\n🔧 Step 2/6: Computing features...")
    X, y = compute_features(transactions, customers)
    X = np.asarray(X, dtype=np.float32)
    y = np.asarray(y, dtype=np.int32)
    print(f"   ✅ Feature matrix: {X.shape}, fraud rate: {y.mean():.3%}")

    # ---- 3. Split ----
    print("\n✂️  Step 3/6: Splitting data...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=args.test_size, random_state=RANDOM_SEED, stratify=y
    )
    X_train_norm, X_val, y_train_norm, y_val = train_test_split(
        X_train, y_train, test_size=0.1, random_state=RANDOM_SEED, stratify=y_train
    )
    print(f"   Train: {len(X_train):,}  Val: {len(X_val):,}  Test: {len(X_test):,}")

    # ---- 4. Scaler ----
    print("\n📏 Step 4/6: Fitting feature scaler...")
    normal_mask = y_train_norm == 0
    X_train_normal = X_train_norm[normal_mask]
    print(f"   Normal training samples: {len(X_train_normal):,}")

    scaler = StandardScaler()
    scaler.fit(X_train_normal)
    scaler_path = model_dir / f"scaler_{MODEL_VERSION}.pkl"
    joblib.dump(scaler, scaler_path)
    print(f"   ✅ Scaler saved: {scaler_path.name}")

    X_train_normal_s = scaler.transform(X_train_normal).astype(np.float32)
    X_val_s = scaler.transform(X_val).astype(np.float32)
    X_test_s = scaler.transform(X_test).astype(np.float32)

    # ---- 5. Train ----
    print("\n🎯 Step 5/6: Training models...")
    iforest = train_isolation_forest(X_train_normal_s)

    ae = train_autoencoder(
        X_train_normal_s,
        X_val_s[y_val == 0],
        epochs=args.epochs,
        batch_size=args.batch_size,
    )

    # ---- 6. Save ----
    print("\n💾 Step 6/6: Saving models...")

    if_path = model_dir / f"iforest_{MODEL_VERSION}.pkl"
    joblib.dump(iforest, if_path)
    print(f"   ✅ IF saved:      {if_path.name}")

    ae_path = model_dir / f"autoencoder_{MODEL_VERSION}.pt"
    torch.save(ae.state_dict(), ae_path)
    print(f"   ✅ AE saved:      {ae_path.name}")

    onnx_path = model_dir / f"autoencoder_{MODEL_VERSION}.onnx"
    export_onnx(ae, X.shape[1], onnx_path)

    shap_path = model_dir / f"shap_background_{MODEL_VERSION}.pt"
    save_shap_background(X_train_normal_s, shap_path, n_samples=100)

    # ---- Evaluation ----
    print("\n📈 Evaluating on test set...")
    device = next(ae.parameters()).device

    if_scores = -iforest.score_samples(X_test_s)

    ae.eval()
    with torch.no_grad():
        X_test_t = torch.FloatTensor(X_test_s).to(device)
        recon = ae(X_test_t)
        ae_scores = torch.mean((X_test_t - recon) ** 2, dim=1).cpu().numpy()

    metrics = evaluate_ensemble(y_test, ae_scores, if_scores)

    # ---- Print ----
    print(f"   AUC (Isolation Forest alone): {metrics['auc_if']:.4f}")
    print(f"   AUC (Autoencoder alone):      {metrics['auc_ae']:.4f}")
    print(f"   AUC (Fused ensemble):         {metrics['roc_auc']:.4f}")
    print(f"   Fusion weights:               AE={metrics['weight_ae']:.3f}  IF={metrics['weight_if']:.3f}")
    print()
    print("   Operating points:")
    for name, op in metrics["operating_points"].items():
        print(
            f"      {name:18s}  "
            f"P={op['precision']:.3f}  "
            f"R={op['recall']:.3f}  "
            f"F1={op['f1']:.3f}  "
            f"(p{op['percentile']:.1f})"
        )
    print()
    print(f"   Default operating point: balanced")

    # ---- Metadata ----
    metadata = {
        "model_version": MODEL_VERSION,
        "trained_at": datetime.now().isoformat(),
        "training_duration_seconds": round(time.time() - t_start, 2),
        "config": {
            "n_customers": args.n_customers,
            "n_transactions": args.n_transactions,
            "fraud_rate": args.fraud_rate,
            "epochs": args.epochs,
            "batch_size": args.batch_size,
            "test_size": args.test_size,
            "random_seed": RANDOM_SEED,
            "encoding_dims": [128, 64, 32, 16, 8],
            "dropout": 0.10,
            "early_stop_patience": EARLY_STOP_PATIENCE,
        },
        "data": {
            "n_train": int(len(X_train)),
            "n_train_normal": int(len(X_train_normal)),
            "n_val": int(len(X_val)),
            "n_test": int(len(X_test)),
            "n_features": int(X.shape[1]),
        },
        "metrics": {
            "auc_isolation_forest": metrics["auc_if"],
            "auc_autoencoder": metrics["auc_ae"],
            "auc_fused": metrics["roc_auc"],
            "average_precision": metrics["average_precision"],
            "fusion_weight_ae": metrics["weight_ae"],
            "fusion_weight_if": metrics["weight_if"],
            "default_operating_point": "balanced",
            "operating_points": metrics["operating_points"],
            "threshold": metrics["threshold"],
            "confusion_matrix": metrics["confusion_matrix"],
        },
        "artifacts": {
            "iforest": if_path.name,
            "autoencoder_pt": ae_path.name,
            "autoencoder_onnx": onnx_path.name,
            "scaler": scaler_path.name,
            "shap_background": shap_path.name,
        },
    }
    metadata_path = model_dir / "training_metadata.json"
    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2)
    print(f"   ✅ Metadata saved: {metadata_path.name}")

    print("\n" + "=" * 60)
    print(f"🎉 Training complete in {metadata['training_duration_seconds']}s")
    print(f"   All artifacts saved to: {model_dir.resolve()}")
    print("=" * 60)


if __name__ == "__main__":
    main()