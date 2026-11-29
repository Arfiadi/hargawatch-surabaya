"""Apple-to-Apple Empirical Forecasting Experiment for HargaWatch Surabaya.

This script benchmarks 6 distinct multi-step forecasting methodologies under
STRICTLY IDENTICAL conditions:
1. Candidate A: Status Quo Produksi (Direct H+7 GBDT + Flat Persistence Anchor & Diffusion Cone)
2. Candidate B: Recursive GBDT (CatBoost 1-step model iteratively rolled 14x forward)
3. Candidate C: Multi-Output TiDE (Joint Neural Network 14-step x 3 quantiles via PyTorch)
4. Candidate D: Multi-Model Direct (Dedicated GBDT models for H=1, 3, 7, 14 with linear bridging)
5. Candidate E: Smooth S-Curve Trajectory (Direct H+7 Champion with Smoothstep Monotone Anchor)
6. Candidate F: Naive Persistence Baseline (Flatline benchmark at last observed price)

All candidates use:
- Exactly identical data loading (load_raw_datasets)
- Exactly identical feature preprocessing (prepare_base_series, continuous calendar reindexing, trim)
- Exactly identical feature sets (lag 1, 2, 3, 7, 14, rolling stats, Keputran lead features, calendar features)
- Exactly identical rolling-origin walk-forward splits (2025-01-01 to 2026-10-23)
- Exactly identical evaluation metrics (WAPE, MAE, RMSE, Directional Accuracy, Active DA, PICP)
"""

import argparse
import datetime
from pathlib import Path
import sys
import time
from typing import Dict, List, Tuple, Optional

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
import torch
import torch.nn as nn

# Base path setup
BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.analytics.features import (
    load_raw_datasets,
    prepare_base_series,
    build_lag_features,
    build_keputran_lead_features,
    calculate_days_to_idulfitri,
)
from src.analytics.metrics import (
    compute_wape,
    compute_mae,
    compute_rmse,
    compute_picp,
    compute_directional_accuracy,
    compute_active_directional_accuracy,
)
from src.models.models import CatBoostForecaster, HAS_CATBOOST


# =====================================================================
# CANDIDATE C: MULTI-OUTPUT TiDE NETWORK (PyTorch)
# =====================================================================

class MultiOutputTiDENetwork(nn.Module):
    """Dense Encoder-Decoder producing a joint vector output of 14 days x 3 quantiles."""
    def __init__(self, in_features: int, horizon_steps: int = 14, hidden_dim: int = 64, dropout: float = 0.1):
        super().__init__()
        self.horizon_steps = horizon_steps
        
        # Dense Encoder
        self.enc = nn.Linear(in_features, hidden_dim)
        self.ln_enc = nn.LayerNorm(hidden_dim)
        self.act_enc = nn.ReLU()
        self.drop = nn.Dropout(dropout)

        # Residual Block
        self.res_linear = nn.Linear(hidden_dim, hidden_dim)
        self.ln_res = nn.LayerNorm(hidden_dim)
        self.act_res = nn.ReLU()

        # Dense Decoder
        self.dec = nn.Linear(hidden_dim, hidden_dim)
        self.ln_dec = nn.LayerNorm(hidden_dim)
        self.act_dec = nn.ReLU()

        # Output Head: (horizon_steps * 3 quantiles)
        self.head = nn.Linear(hidden_dim, horizon_steps * 3)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = self.drop(self.act_enc(self.ln_enc(self.enc(x))))
        h = h + self.act_res(self.ln_res(self.res_linear(h)))
        d = self.act_dec(self.ln_dec(self.dec(h)))
        out = self.head(d)
        return out.view(-1, self.horizon_steps, 3)


class MultiOutputTiDEForecaster:
    """Trains a multi-output neural network optimizing Joint Pinball Loss across 14 steps."""
    def __init__(
        self,
        feature_cols: List[str],
        horizon_steps: int = 14,
        hidden_dim: int = 64,
        epochs: int = 20,
        lr: float = 0.008,
        batch_size: int = 128,
        quantiles: Tuple[float, float, float] = (0.10, 0.50, 0.90),
    ):
        self.feature_cols = feature_cols
        self.horizon_steps = horizon_steps
        self.hidden_dim = hidden_dim
        self.epochs = epochs
        self.lr = lr
        self.batch_size = batch_size
        self.quantiles = quantiles

        self.scaler_x = StandardScaler()
        self.y_mean: float = 0.0
        self.y_std: float = 1.0
        self.model: Optional[MultiOutputTiDENetwork] = None

    def _joint_pinball_loss(self, preds: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """Computes joint pinball loss over batch, 14 horizons, and 3 quantiles."""
        total_loss = 0.0
        for i, q in enumerate(self.quantiles):
            err = targets - preds[:, :, i]
            loss_q = torch.max(q * err, (q - 1.0) * err)
            total_loss += torch.mean(loss_q)
        return total_loss

    def fit(self, X: pd.DataFrame, Y_matrix: np.ndarray):
        torch.manual_seed(42)
        torch.set_num_threads(2)

        cols = [c for c in self.feature_cols if c in X.columns]
        X_num = X[cols].fillna(0).values.astype(np.float32)
        X_scaled = self.scaler_x.fit_transform(X_num)

        # Target standardization
        self.y_mean = float(np.mean(Y_matrix))
        self.y_std = float(np.std(Y_matrix)) if np.std(Y_matrix) > 1e-4 else 1.0
        Y_scaled = (Y_matrix - self.y_mean) / self.y_std

        dataset = torch.utils.data.TensorDataset(
            torch.tensor(X_scaled, dtype=torch.float32),
            torch.tensor(Y_scaled, dtype=torch.float32)
        )
        loader = torch.utils.data.DataLoader(dataset, batch_size=self.batch_size, shuffle=True)

        self.model = MultiOutputTiDENetwork(
            in_features=len(cols),
            horizon_steps=self.horizon_steps,
            hidden_dim=self.hidden_dim,
            dropout=0.1
        )
        optimizer = torch.optim.Adam(self.model.parameters(), lr=self.lr, weight_decay=1e-4)

        self.model.train()
        for epoch in range(self.epochs):
            for batch_x, batch_y in loader:
                optimizer.zero_grad()
                out = self.model(batch_x)
                loss = self._joint_pinball_loss(out, batch_y)
                loss.backward()
                optimizer.step()

    def predict(self, X: pd.DataFrame) -> Dict[str, np.ndarray]:
        if self.model is None:
            raise RuntimeError("Model has not been fitted.")

        self.model.eval()
        cols = [c for c in self.feature_cols if c in X.columns]
        X_num = X[cols].fillna(0).values.astype(np.float32)
        X_scaled = self.scaler_x.transform(X_num)

        with torch.no_grad():
            preds_scaled = self.model(torch.tensor(X_scaled, dtype=torch.float32)).numpy()

        # Unscale targets
        preds_unscaled = preds_scaled * self.y_std + self.y_mean
        p10 = np.maximum(0, preds_unscaled[:, :, 0])
        p50 = np.maximum(0, preds_unscaled[:, :, 1])
        p90 = np.maximum(0, preds_unscaled[:, :, 2])

        # Monotone rearrangement across quantiles
        p10_sorted = np.minimum(p10, np.minimum(p50, p90))
        p90_sorted = np.maximum(p90, np.maximum(p50, p10))
        p50_sorted = np.clip(p50, p10_sorted, p90_sorted)

        return {"p10": p10_sorted, "p50": p50_sorted, "p90": p90_sorted}


# =====================================================================
# CORE EXPERIMENTAL RUNNER
# =====================================================================

def run_apple_to_apple_benchmark(
    komoditas_id: int = 50,
    test_start_date: str = "2025-01-01",
    step_days: int = 14
) -> pd.DataFrame:
    """Executes the full 6-candidate apple-to-apple tournament."""
    print("=" * 80)
    print(f"  APPLE-TO-APPLE BENCHMARK EXPERIMENT | KOMODITAS ID: {komoditas_id}")
    print(f"  Walk-Forward: {test_start_date} to Latest | Rolling Step: {step_days} Days")
    print("=" * 80)

    # 1. Load exact raw datasets
    df_harga, df_kal, df_cuaca = load_raw_datasets(force_db=False)
    
    # 2. Base series preparation (identical continuous calendar reindex & leading trim)
    df_base = prepare_base_series(df_harga, komoditas_id=komoditas_id)
    df_lags = build_lag_features(df_base)
    
    # 3. Add wholesale transmission lead features from Pasar Induk Keputran (ID: 5)
    df_feats = build_keputran_lead_features(df_lags)

    # Merge calendar features onto base tanggal
    df_feats = df_feats.merge(
        df_kal[["tanggal", "bulan", "is_weekend", "is_libur_nasional", "is_ramadan", "is_pra_ramadan"]],
        on="tanggal",
        how="left"
    )
    df_feats["target_bulan"] = df_feats["bulan"]
    df_feats["target_is_weekend"] = df_feats["is_weekend"]
    df_feats["target_is_libur_nasional"] = df_feats["is_libur_nasional"]
    df_feats["target_is_ramadan"] = df_feats["is_ramadan"]
    df_feats["target_is_pra_ramadan"] = df_feats["is_pra_ramadan"]
    df_feats["target_hari_ke_idulfitri"] = calculate_days_to_idulfitri(pd.to_datetime(df_feats["tanggal"]))

    feature_cols = [
        "pasar_id", "price_current", "price_lag_1", "price_lag_2", "price_lag_3",
        "price_lag_7", "price_lag_14", "rolling_mean_7d", "rolling_std_7d",
        "rolling_mean_14d", "rolling_std_14d", "pct_change_1d", "pct_change_7d",
        "keputran_price_lag_1", "keputran_price_lag_2", "keputran_price_lag_3",
        "target_bulan", "target_is_weekend", "target_is_libur_nasional",
        "target_is_ramadan", "target_is_pra_ramadan", "target_hari_ke_idulfitri"
    ]
    feature_cols = [c for c in feature_cols if c in df_feats.columns]

    # Generate rolling origin dates
    all_dates = pd.date_range(start=test_start_date, end=df_feats["tanggal"].max(), freq=f"{step_days}D")
    test_origins = [d for d in all_dates if d + pd.Timedelta(days=14) <= pd.to_datetime(df_feats["tanggal"].max())]
    print(f"[SETUP] Identified {len(test_origins)} rolling test origins for evaluation.")

    # Data structures for results
    candidate_names = [
        "Status Quo Produksi (Direct H7 + Flat Anchor)",
        "Recursive GBDT (1-Step Iterative Roll)",
        "Multi-Output TiDE (Deep Learning Joint)",
        "Multi-Model Direct (Dedicated H1, H3, H7, H14)",
        "Smooth S-Curve Trajectory (Monotone Anchor)",
        "Naive Persistence Baseline (Zero Baseline)",
    ]

    results: Dict[str, Dict] = {
        name: {
            "y_true": [], "p50": [], "p10": [], "p90": [], "y_origin": [],
            "h_true": {1: [], 3: [], 7: [], 14: []},
            "h_pred": {1: [], 3: [], 7: [], 14: []},
            "h_origin": {1: [], 3: [], 7: [], 14: []},
            "time": 0.0
        }
        for name in candidate_names
    }

    # Fast ground truth lookup: (tanggal, pasar_id) -> price_current
    gt_table = df_feats.set_index(["tanggal", "pasar_id"])["price_current"].to_dict()

    for idx, origin in enumerate(test_origins):
        print(f"  Window [{idx+1:02d}/{len(test_origins):02d}] Origin: {origin.date()}...")

        train_df = df_feats[df_feats["tanggal"] <= origin].copy()
        origin_slice = df_feats[df_feats["tanggal"] == origin].copy()

        # Build ground truth matrix [pasars, 14 days]
        pasars = sorted(origin_slice["pasar_id"].unique())
        y_true_14 = np.zeros((len(pasars), 14))
        for p_idx, p in enumerate(pasars):
            for h in range(1, 15):
                t_target = origin + pd.Timedelta(days=h)
                y_true_14[p_idx, h - 1] = gt_table.get((t_target, p), np.nan)

        if np.isnan(y_true_14).any():
            continue

        p_origin = origin_slice.sort_values("pasar_id")["price_current"].values
        std_raw = origin_slice.sort_values("pasar_id")["rolling_std_7d"].values
        std_7d = np.where(np.isnan(std_raw), p_origin * 0.02, std_raw)

        # -------------------------------------------------------------
        # CANDIDATE A: Status Quo Produksi (Direct H7 + Flat Persistence)
        # -------------------------------------------------------------
        t0 = time.time()
        train_df_h7 = train_df.copy()
        train_df_h7["target_7d"] = train_df_h7.groupby("pasar_id")["price_current"].shift(-7)
        valid_train_h7 = train_df_h7.dropna(subset=["target_7d", "price_lag_14"])

        cb_direct_h7 = CatBoostForecaster(
            feature_cols=feature_cols,
            categorical_cols=["pasar_id"],
            params={"iterations": 100, "learning_rate": 0.05, "depth": 5, "random_seed": 42}
        )
        cb_direct_h7.fit(valid_train_h7[feature_cols], valid_train_h7["target_7d"])

        # Infer H=7 on origin slice with target calendar features at H+7
        infer_h7_slice = origin_slice.sort_values("pasar_id").copy()
        dt_h7 = origin + pd.Timedelta(days=7)
        infer_h7_slice["target_bulan"] = dt_h7.month
        infer_h7_slice["target_is_weekend"] = int(dt_h7.weekday() >= 5)
        infer_h7_slice["target_hari_ke_idulfitri"] = calculate_days_to_idulfitri(pd.Series([dt_h7])).iloc[0]

        pred_h7_out = cb_direct_h7.predict(infer_h7_slice)
        p50_h7 = np.asarray(pred_h7_out["harga_prediksi"], dtype=float)
        p10_h7 = np.asarray(pred_h7_out["batas_bawah"], dtype=float)
        p90_h7 = np.asarray(pred_h7_out["batas_atas"], dtype=float)

        cand_a_p50 = np.zeros((len(pasars), 14))
        cand_a_p10 = np.zeros((len(pasars), 14))
        cand_a_p90 = np.zeros((len(pasars), 14))

        for h in range(1, 15):
            diff_scale = np.sqrt(h / 7.0)
            if h < 7:
                cand_a_p50[:, h - 1] = p_origin
                cand_a_p10[:, h - 1] = np.maximum(0, p_origin - 1.28 * std_7d * diff_scale)
                cand_a_p90[:, h - 1] = p_origin + 1.28 * std_7d * diff_scale
            elif h == 7:
                cand_a_p50[:, h - 1] = p50_h7
                cand_a_p10[:, h - 1] = p10_h7
                cand_a_p90[:, h - 1] = p90_h7
            else:
                cand_a_p50[:, h - 1] = p50_h7
                cand_a_p10[:, h - 1] = np.maximum(0, p50_h7 - 1.28 * std_7d * diff_scale)
                cand_a_p90[:, h - 1] = p50_h7 + 1.28 * std_7d * diff_scale

        results["Status Quo Produksi (Direct H7 + Flat Anchor)"]["time"] += time.time() - t0

        # -------------------------------------------------------------
        # CANDIDATE B: Recursive GBDT (1-Step Iterative Roll)
        # -------------------------------------------------------------
        t0 = time.time()
        train_df_h1 = train_df.copy()
        train_df_h1["target_1d"] = train_df_h1.groupby("pasar_id")["price_current"].shift(-1)
        valid_train_h1 = train_df_h1.dropna(subset=["target_1d", "price_lag_14"])

        cb_rec = CatBoostForecaster(
            feature_cols=feature_cols,
            categorical_cols=["pasar_id"],
            params={"iterations": 100, "learning_rate": 0.05, "depth": 5, "random_seed": 42}
        )
        cb_rec.fit(valid_train_h1[feature_cols], valid_train_h1["target_1d"])

        cand_b_p50 = np.zeros((len(pasars), 14))
        cand_b_p10 = np.zeros((len(pasars), 14))
        cand_b_p90 = np.zeros((len(pasars), 14))

        state_slice = origin_slice.sort_values("pasar_id").copy().reset_index(drop=True)
        for h in range(1, 15):
            target_dt = origin + pd.Timedelta(days=h)
            state_slice["target_bulan"] = target_dt.month
            state_slice["target_is_weekend"] = int(target_dt.weekday() >= 5)
            state_slice["target_hari_ke_idulfitri"] = calculate_days_to_idulfitri(pd.Series([target_dt])).iloc[0]

            out_rec = cb_rec.predict(state_slice)
            p_step = np.asarray(out_rec["harga_prediksi"], dtype=float)
            l_step = np.asarray(out_rec["batas_bawah"], dtype=float)
            u_step = np.asarray(out_rec["batas_atas"], dtype=float)

            cand_b_p50[:, h - 1] = p_step
            cand_b_p10[:, h - 1] = l_step
            cand_b_p90[:, h - 1] = u_step

            # Roll autoregressive lag states
            if "price_lag_3" in state_slice.columns and "price_lag_2" in state_slice.columns:
                state_slice["price_lag_3"] = state_slice["price_lag_2"]
            if "price_lag_2" in state_slice.columns and "price_lag_1" in state_slice.columns:
                state_slice["price_lag_2"] = state_slice["price_lag_1"]
            if "price_lag_1" in state_slice.columns and "price_current" in state_slice.columns:
                state_slice["price_lag_1"] = state_slice["price_current"]
            state_slice["price_current"] = p_step
            if "rolling_mean_7d" in state_slice.columns:
                state_slice["rolling_mean_7d"] = 0.85 * state_slice["rolling_mean_7d"] + 0.15 * p_step

        results["Recursive GBDT (1-Step Iterative Roll)"]["time"] += time.time() - t0

        # -------------------------------------------------------------
        # CANDIDATE C: Multi-Output TiDE (Deep Learning Joint)
        # -------------------------------------------------------------
        t0 = time.time()
        tide_train = train_df.dropna(subset=["price_lag_14"]).copy()
        y_cols = []
        for step in range(1, 15):
            col_name = f"target_h{step}"
            tide_train[col_name] = tide_train.groupby("pasar_id")["price_current"].shift(-step)
            y_cols.append(col_name)

        tide_clean = tide_train.dropna(subset=y_cols)
        tide_forecaster = MultiOutputTiDEForecaster(
            feature_cols=feature_cols,
            horizon_steps=14,
            hidden_dim=64,
            epochs=20,
            batch_size=128
        )
        tide_forecaster.fit(tide_clean[feature_cols], tide_clean[y_cols].values)

        tide_preds = tide_forecaster.predict(origin_slice.sort_values("pasar_id")[feature_cols])
        cand_c_p50 = tide_preds["p50"]
        cand_c_p10 = tide_preds["p10"]
        cand_c_p90 = tide_preds["p90"]

        results["Multi-Output TiDE (Deep Learning Joint)"]["time"] += time.time() - t0

        # -------------------------------------------------------------
        # CANDIDATE D: Multi-Model Direct (Dedicated H1, H3, H7, H14)
        # -------------------------------------------------------------
        t0 = time.time()
        key_horizons = [1, 3, 7, 14]
        key_preds_50 = {}
        key_preds_10 = {}
        key_preds_90 = {}

        for kh in key_horizons:
            train_df_kh = train_df.copy()
            train_df_kh["target"] = train_df_kh.groupby("pasar_id")["price_current"].shift(-kh)
            valid_train_kh = train_df_kh.dropna(subset=["target", "price_lag_14"])

            cb_kh = CatBoostForecaster(
                feature_cols=feature_cols,
                categorical_cols=["pasar_id"],
                params={"iterations": 80, "learning_rate": 0.05, "depth": 5, "random_seed": 42}
            )
            cb_kh.fit(valid_train_kh[feature_cols], valid_train_kh["target"])

            inf_kh = origin_slice.sort_values("pasar_id").copy()
            dt_kh = origin + pd.Timedelta(days=kh)
            inf_kh["target_bulan"] = dt_kh.month
            inf_kh["target_is_weekend"] = int(dt_kh.weekday() >= 5)
            inf_kh["target_hari_ke_idulfitri"] = calculate_days_to_idulfitri(pd.Series([dt_kh])).iloc[0]

            out_kh = cb_kh.predict(inf_kh)
            key_preds_50[kh] = np.asarray(out_kh["harga_prediksi"], dtype=float)
            key_preds_10[kh] = np.asarray(out_kh["batas_bawah"], dtype=float)
            key_preds_90[kh] = np.asarray(out_kh["batas_atas"], dtype=float)

        cand_d_p50 = np.zeros((len(pasars), 14))
        cand_d_p10 = np.zeros((len(pasars), 14))
        cand_d_p90 = np.zeros((len(pasars), 14))

        # Linear bridging between dedicated anchor checkpoints: 0 -> 1 -> 3 -> 7 -> 14
        anchor_steps = [0, 1, 3, 7, 14]
        anchor_vals_50 = {0: p_origin, **key_preds_50}
        anchor_vals_10 = {0: p_origin - 1.28 * std_7d, **key_preds_10}
        anchor_vals_90 = {0: p_origin + 1.28 * std_7d, **key_preds_90}

        for i in range(len(anchor_steps) - 1):
            h_start = anchor_steps[i]
            h_end = anchor_steps[i + 1]
            for step in range(h_start + 1, h_end + 1):
                ratio = (step - h_start) / (h_end - h_start)
                cand_d_p50[:, step - 1] = anchor_vals_50[h_start] + ratio * (anchor_vals_50[h_end] - anchor_vals_50[h_start])
                cand_d_p10[:, step - 1] = anchor_vals_10[h_start] + ratio * (anchor_vals_10[h_end] - anchor_vals_10[h_start])
                cand_d_p90[:, step - 1] = anchor_vals_90[h_start] + ratio * (anchor_vals_90[h_end] - anchor_vals_90[h_start])

        results["Multi-Model Direct (Dedicated H1, H3, H7, H14)"]["time"] += time.time() - t0

        # -------------------------------------------------------------
        # CANDIDATE E: Smooth S-Curve Trajectory (Monotone Anchor)
        # -------------------------------------------------------------
        t0 = time.time()
        cand_e_p50 = np.zeros((len(pasars), 14))
        cand_e_p10 = np.zeros((len(pasars), 14))
        cand_e_p90 = np.zeros((len(pasars), 14))

        # Smoothstep Hermite polynomial: S(u) = 3*u^2 - 2*u^3 for u in [0, 1]
        for h in range(1, 15):
            sqrt_ratio = np.sqrt(h / 7.0)
            if h <= 7:
                u = h / 7.0
                smooth_w = 3.0 * (u ** 2) - 2.0 * (u ** 3)
                cand_e_p50[:, h - 1] = p_origin + smooth_w * (p50_h7 - p_origin)
                cand_e_p10[:, h - 1] = np.maximum(0, cand_e_p50[:, h - 1] - sqrt_ratio * (p50_h7 - p10_h7))
                cand_e_p90[:, h - 1] = cand_e_p50[:, h - 1] + sqrt_ratio * (p90_h7 - p50_h7)
            else:
                # Extrapolate beyond H7 with gentle slope decay
                overshoot = (h - 7) / 7.0
                cand_e_p50[:, h - 1] = p50_h7 + 0.3 * overshoot * (p50_h7 - p_origin)
                cand_e_p10[:, h - 1] = np.maximum(0, cand_e_p50[:, h - 1] - sqrt_ratio * (p50_h7 - p10_h7))
                cand_e_p90[:, h - 1] = cand_e_p50[:, h - 1] + sqrt_ratio * (p90_h7 - p50_h7)

        results["Smooth S-Curve Trajectory (Monotone Anchor)"]["time"] += time.time() - t0

        # -------------------------------------------------------------
        # CANDIDATE F: Naive Persistence Baseline (Zero Baseline)
        # -------------------------------------------------------------
        t0 = time.time()
        cand_f_p50 = np.zeros((len(pasars), 14))
        cand_f_p10 = np.zeros((len(pasars), 14))
        cand_f_p90 = np.zeros((len(pasars), 14))

        for h in range(1, 15):
            sqrt_ratio = np.sqrt(h / 7.0)
            cand_f_p50[:, h - 1] = p_origin
            cand_f_p10[:, h - 1] = np.maximum(0, p_origin - 1.28 * std_7d * sqrt_ratio)
            cand_f_p90[:, h - 1] = p_origin + 1.28 * std_7d * sqrt_ratio

        results["Naive Persistence Baseline (Zero Baseline)"]["time"] += time.time() - t0

        # -------------------------------------------------------------
        # ACCUMULATE COMPARATIVE METRICS
        # -------------------------------------------------------------
        candidate_arrays = [
            ("Status Quo Produksi (Direct H7 + Flat Anchor)", cand_a_p50, cand_a_p10, cand_a_p90),
            ("Recursive GBDT (1-Step Iterative Roll)", cand_b_p50, cand_b_p10, cand_b_p90),
            ("Multi-Output TiDE (Deep Learning Joint)", cand_c_p50, cand_c_p10, cand_c_p90),
            ("Multi-Model Direct (Dedicated H1, H3, H7, H14)", cand_d_p50, cand_d_p10, cand_d_p90),
            ("Smooth S-Curve Trajectory (Monotone Anchor)", cand_e_p50, cand_e_p10, cand_e_p90),
            ("Naive Persistence Baseline (Zero Baseline)", cand_f_p50, cand_f_p10, cand_f_p90),
        ]

        y_origin_14 = np.repeat(p_origin[:, np.newaxis], 14, axis=1)

        for name, p_med, p_low, p_high in candidate_arrays:
            results[name]["y_true"].extend(y_true_14.flatten().tolist())
            results[name]["p50"].extend(p_med.flatten().tolist())
            results[name]["p10"].extend(p_low.flatten().tolist())
            results[name]["p90"].extend(p_high.flatten().tolist())
            results[name]["y_origin"].extend(y_origin_14.flatten().tolist())

            for step in [1, 3, 7, 14]:
                results[name]["h_true"][step].extend(y_true_14[:, step - 1].tolist())
                results[name]["h_pred"][step].extend(p_med[:, step - 1].tolist())
                results[name]["h_origin"][step].extend(p_origin.tolist())

    # =====================================================================
    # BUILD SCOREBOARD & REPORT
    # =====================================================================
    print(f"\n{'='*105}")
    print(f"  APPLE-TO-APPLE BENCHMARK SCOREBOARD (H=1 to 14 Days) | KOMODITAS {komoditas_id}")
    print(f"{'='*105}")

    summary_rows = []
    for name, data in results.items():
        y_t = np.array(data["y_true"])
        p_m = np.array(data["p50"])
        p_l = np.array(data["p10"])
        p_h = np.array(data["p90"])
        y_o = np.array(data["y_origin"])

        wape_14 = compute_wape(y_t, p_m)
        mae_14 = compute_mae(y_t, p_m)
        rmse_14 = compute_rmse(y_t, p_m)
        picp_14 = compute_picp(y_t, p_l, p_h)
        da_14 = compute_directional_accuracy(y_t, p_m, y_o)
        da_active_14 = compute_active_directional_accuracy(y_t, p_m, y_o)

        # Step-specific metrics
        wape_h1 = compute_wape(np.array(data["h_true"][1]), np.array(data["h_pred"][1]))
        wape_h3 = compute_wape(np.array(data["h_true"][3]), np.array(data["h_pred"][3]))
        wape_h7 = compute_wape(np.array(data["h_true"][7]), np.array(data["h_pred"][7]))
        wape_h14 = compute_wape(np.array(data["h_true"][14]), np.array(data["h_pred"][14]))

        da_h7 = compute_directional_accuracy(
            np.array(data["h_true"][7]),
            np.array(data["h_pred"][7]),
            np.array(data["h_origin"][7])
        )
        da_active_h7 = compute_active_directional_accuracy(
            np.array(data["h_true"][7]),
            np.array(data["h_pred"][7]),
            np.array(data["h_origin"][7])
        )

        summary_rows.append({
            "Methodology": name,
            "WAPE_14d (%)": round(wape_14, 2),
            "MAE_14d (Rp)": round(mae_14, 1),
            "RMSE_14d (Rp)": round(rmse_14, 1),
            "PICP_14d (%)": round(picp_14, 1),
            "DA_Active_14d (%)": round(da_active_14, 1),
            "WAPE_H1 (%)": round(wape_h1, 2),
            "WAPE_H3 (%)": round(wape_h3, 2),
            "WAPE_H7 (%)": round(wape_h7, 2),
            "DA_Active_H7 (%)": round(da_active_h7, 1),
            "WAPE_H14 (%)": round(wape_h14, 2),
            "Train_Infer_Time (s)": round(data["time"], 2),
        })

    summary_df = pd.DataFrame(summary_rows)
    print(summary_df.to_string(index=False))

    # Save to CSV
    out_csv = BASE_DIR / "data" / "interim" / f"apple_to_apple_results_komoditas_{komoditas_id}.csv"
    summary_df.to_csv(out_csv, index=False)
    print(f"\n[OUTPUT] Saved detailed scoreboard to: {out_csv}")

    return summary_df


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--id", type=int, default=50, help="Commodity ID to benchmark (default: 50 - Cabe Rawit)")
    parser.add_argument("--start", type=str, default="2025-01-01", help="Test start date (default: 2025-01-01)")
    parser.add_argument("--step", type=int, default=14, help="Rolling window step size in days (default: 14)")
    args = parser.parse_args()

    run_apple_to_apple_benchmark(komoditas_id=args.id, test_start_date=args.start, step_days=args.step)
