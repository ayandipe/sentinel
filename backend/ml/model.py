"""
SentinelAML — Model Definitions
================================

Contains the Autoencoder architecture and a helper for loading trained
weights from disk.

This module has NO training logic. It can be safely imported by the API
and by SHAP without triggering data generation, feature engineering, or
any other training-time work.

Public API:
    - Autoencoder                  : the nn.Module class
    - load_autoencoder(...)        : loads a saved state_dict into a model
    - get_device()                 : returns 'cuda' if available, else 'cpu'

Feature count:
    As of v1.3.0, the model consumes 20 curated features (down from 30).
    Any new feature-engineering change MUST retrain and update FEATURE_DIM
    in ml/feature_engineering.py.
"""

from pathlib import Path
from typing import List, Optional

import torch
import torch.nn as nn


# ============================================================
# CONFIGURATION
# ============================================================

# Must match the output of ml/feature_engineering.py:FEATURE_DIM
DEFAULT_INPUT_DIM = 20

# Must match the architecture used in ml/train_anomaly.py
DEFAULT_ENCODING_DIMS: List[int] = [128, 64, 32, 16, 8]

DEFAULT_DROPOUT = 0.10


# ============================================================
# AUTOENCODER
# ============================================================

class Autoencoder(nn.Module):
    """
    Deep Autoencoder for unsupervised anomaly detection.

    Architecture (default):
        input_dim → 128 → 64 → 32 → 16 → 8 → 16 → 32 → 64 → 128 → input_dim

    Training objective:
        Minimize mean squared reconstruction error on NORMAL transactions.

    Anomaly score:
        Per-sample mean squared reconstruction error. Higher = more anomalous.

    Note:
        The architecture must stay IDENTICAL to what was used during training.
        If you change encoding_dims here, you must retrain.
    """

    def __init__(
        self,
        input_dim: int = DEFAULT_INPUT_DIM,
        encoding_dims: Optional[List[int]] = None,
        dropout: float = DEFAULT_DROPOUT,
    ):
        super().__init__()

        if encoding_dims is None:
            encoding_dims = list(DEFAULT_ENCODING_DIMS)

        self.input_dim = int(input_dim)
        self.encoding_dims = list(encoding_dims)
        self.dropout = float(dropout)

        # ---- Encoder ----
        encoder_layers = []
        prev_dim = self.input_dim
        for dim in self.encoding_dims:
            encoder_layers.extend([
                nn.Linear(prev_dim, dim),
                nn.ReLU(),
                nn.Dropout(self.dropout),
            ])
            prev_dim = dim
        self.encoder = nn.Sequential(*encoder_layers)

        # ---- Decoder (mirror of encoder) ----
        decoder_layers = []
        for dim in reversed(self.encoding_dims[:-1]):
            decoder_layers.extend([
                nn.Linear(prev_dim, dim),
                nn.ReLU(),
                nn.Dropout(self.dropout),
            ])
            prev_dim = dim
        decoder_layers.append(nn.Linear(prev_dim, self.input_dim))
        self.decoder = nn.Sequential(*decoder_layers)

    # ---------------------------------------------------------
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Encode → decode. Returns the reconstruction."""
        z = self.encoder(x)
        return self.decoder(z)

    # ---------------------------------------------------------
    def encode(self, x: torch.Tensor) -> torch.Tensor:
        """Return the latent representation (useful for visualization)."""
        return self.encoder(x)

    # ---------------------------------------------------------
    def reconstruction_error(self, x: torch.Tensor) -> torch.Tensor:
        """
        Per-sample mean squared reconstruction error.

        Args:
            x: FloatTensor of shape (batch, input_dim)

        Returns:
            FloatTensor of shape (batch,), one score per sample.
            Higher score = more anomalous.
        """
        with torch.no_grad():
            reconstructed = self.forward(x)
            error = torch.mean((x - reconstructed) ** 2, dim=1)
        return error

    # ---------------------------------------------------------
    def reconstruction_error_numpy(self, x) -> "np.ndarray":
        """Same as reconstruction_error but accepts/returns numpy arrays."""
        import numpy as np  # local import to keep the module's top clean
        was_1d = x.ndim == 1
        if was_1d:
            x = x.reshape(1, -1)
        x_t = torch.as_tensor(x, dtype=torch.float32, device=next(self.parameters()).device)
        err = self.reconstruction_error(x_t).detach().cpu().numpy()
        return err[0] if was_1d else err

    # ---------------------------------------------------------
    def __repr__(self) -> str:
        n_params = sum(p.numel() for p in self.parameters())
        return (
            f"Autoencoder(input_dim={self.input_dim}, "
            f"encoding_dims={self.encoding_dims}, "
            f"dropout={self.dropout}, "
            f"params={n_params:,})"
        )


# ============================================================
# LOADING HELPER
# ============================================================

def get_device(prefer_cuda: bool = True) -> torch.device:
    """Return cuda device if available and requested, else cpu."""
    if prefer_cuda and torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def load_autoencoder(
    weights_path: Path,
    input_dim: int = DEFAULT_INPUT_DIM,
    encoding_dims: Optional[List[int]] = None,
    dropout: float = DEFAULT_DROPOUT,
    device: Optional[torch.device] = None,
) -> Autoencoder:
    """
    Load a trained Autoencoder from a saved state_dict.

    Args:
        weights_path: Path to the .pt file saved by `torch.save(model.state_dict(), ...)`
        input_dim:    Number of input features. Must match training (default 20).
        encoding_dims: Architecture. Must match training (default [128,64,32,16,8]).
        dropout:      Must match training (default 0.10).
        device:       torch.device or None. If None, auto-selects cuda/cpu.

    Returns:
        Autoencoder on `device`, in eval() mode.

    Raises:
        FileNotFoundError: if weights_path does not exist.
        RuntimeError: if the state_dict shape does not match the architecture.
    """
    weights_path = Path(weights_path)
    if not weights_path.exists():
        raise FileNotFoundError(f"Autoencoder weights not found: {weights_path}")

    if device is None:
        device = get_device()

    model = Autoencoder(
        input_dim=input_dim,
        encoding_dims=encoding_dims,
        dropout=dropout,
    )

    # Load state dict — map to the requested device directly
    try:
        state = torch.load(weights_path, map_location=device, weights_only=True)
    except TypeError:
        # Older torch versions don't support weights_only
        state = torch.load(weights_path, map_location=device)

    try:
        model.load_state_dict(state)
    except RuntimeError as e:
        raise RuntimeError(
            f"Failed to load autoencoder weights from {weights_path.name}. "
            f"Architecture mismatch? "
            f"Expected input_dim={input_dim}, encoding_dims={encoding_dims}. "
            f"Underlying error: {e}"
        ) from e

    model.to(device)
    model.eval()

    n_params = sum(p.numel() for p in model.parameters())
    print(
        f"✅ Autoencoder loaded: {weights_path.name} "
        f"({n_params:,} params, device={device})"
    )
    return model


# ============================================================
# SELF-TEST (run with: python -m ml.model)
# ============================================================

if __name__ == "__main__":
    import sys
    from pathlib import Path

    # Locate the models directory relative to this file
    backend_root = Path(__file__).resolve().parent.parent
    model_path = backend_root / "models" / "autoencoder_v1.3.0.pt"

    print("=" * 60)
    print("Autoencoder self-test")
    print("=" * 60)
    print(f"Expected weights: {model_path}")

    if not model_path.exists():
        print(f"❌ Weights not found. Train first:")
        print(f"   python -m ml.train_anomaly")
        sys.exit(1)

    # Instantiate empty model
    ae = Autoencoder(input_dim=DEFAULT_INPUT_DIM)
    print(f"✅ Model constructed: {ae}")

    # Load weights
    ae = load_autoencoder(model_path, input_dim=DEFAULT_INPUT_DIM)

    # Forward pass with random input
    import numpy as np
    x = np.random.randn(4, DEFAULT_INPUT_DIM).astype(np.float32)
    err = ae.reconstruction_error_numpy(x)
    print(f"✅ Forward pass OK. Reconstruction errors: {err}")

    print()
    print("🎉 ml/model.py is working correctly.")