import os
import re
import numpy as np
import pandas as pd

UAS_DIR = r"F:\Github\other\Visualisasi_Data\UAS_V2"
OUT_DIR = os.path.join(UAS_DIR, "analysis")
os.makedirs(OUT_DIR, exist_ok=True)

USD_TO_IDR = 17874

fe = pd.read_csv(os.path.join(UAS_DIR, "full_evaluation.csv"))
res = pd.read_excel(os.path.join(UAS_DIR, "results.xlsx"))
pr = pd.read_excel(os.path.join(UAS_DIR, "prompts.xlsx"))
gt = pd.read_excel(os.path.join(UAS_DIR, "ground_truths.xlsx"))

assert len(fe) == 1200 and fe["record_id"].nunique() == 1200
assert len(res) == 1200 and res["record_id"].nunique() == 1200

df = res.merge(
    fe[["record_id", "quality_score", "accepted", "evaluation_reason", "judge_model", "error"]],
    on="record_id",
    how="inner",
)
assert len(df) == 1200

df = df.merge(
    pr[["prompt_id", "category", "difficulty", "task_type", "expected_answer_type"]],
    on="prompt_id",
    how="left",
)
assert df["category"].isna().sum() == 0

num_cols = [
    "latency_ms",
    "time_to_first_token_ms",
    "input_tokens",
    "output_tokens",
    "reasoning_tokens",
    "cached_input_tokens",
    "actual_cost_usd",
]
for c in num_cols:
    df[c + "_num"] = pd.to_numeric(df[c], errors="coerce")

df["latency_s"] = df["latency_ms_num"] / 1000.0
df["cost_idr"] = df["actual_cost_usd_num"] * USD_TO_IDR
df["is_complete"] = (df["completion_status"] == "complete").astype(int)
df["is_empty"] = (df["completion_status"] == "empty_response").astype(int)
df["is_truncated"] = (df["completion_status"] == "truncated").astype(int)
df["is_non_empty"] = (df["completion_status"] != "empty_response").astype(int)

# 1 & 2 & 3: Per-model comprehensive metrics
rows = []
for model, g in df.groupby("model_name"):
    n = len(g)
    n_comp = int(g["is_complete"].sum())
    n_empty = int(g["is_empty"].sum())
    n_trunc = int(g["is_truncated"].sum())
    n_ne = int(g["is_non_empty"].sum())
    n_acc = int(g["accepted"].sum())

    mean_q_all = g["quality_score"].mean()
    mean_q_ne = g.loc[g["is_non_empty"] == 1, "quality_score"].mean()
    med_q_all = g["quality_score"].median()

    acc_rate_all = g["accepted"].mean() * 100.0
    acc_rate_ne = g.loc[g["is_non_empty"] == 1, "accepted"].mean() * 100.0

    total_cost_usd = g["actual_cost_usd_num"].sum(skipna=True)
    total_cost_idr = g["cost_idr"].sum(skipna=True)
    n_cost_avail = int(g["cost_idr"].notna().sum())
    mean_cost_idr_billed = g["cost_idr"].mean(skipna=True)
    mean_cost_idr_all_zero = g["cost_idr"].fillna(0).mean()
    cost_per_acc_idr = total_cost_idr / n_acc if n_acc > 0 else np.nan
    qual_per_idr = mean_q_all / mean_cost_idr_billed if mean_cost_idr_billed > 0 else np.nan

    mean_in_tok = g["input_tokens_num"].mean(skipna=True)
    mean_out_tok = g["output_tokens_num"].mean(skipna=True)
    mean_reas_tok = g["reasoning_tokens_num"].mean(skipna=True)
    med_lat_s = g["latency_s"].median()
    mean_lat_s = g["latency_s"].mean()

    r1_mean = g.loc[g["run_id"] == "run-1", "quality_score"].mean()
    r2_mean = g.loc[g["run_id"] == "run-2", "quality_score"].mean()

    # Prompt-level run1 vs run2
    p1 = g[g["run_id"] == "run-1"].set_index("prompt_id")
    p2 = g[g["run_id"] == "run-2"].set_index("prompt_id")
    abs_diff = (p1["quality_score"] - p2["quality_score"]).abs()
    mean_abs_diff = abs_diff.mean()
    max_abs_diff = abs_diff.max()
    acc_match = (p1["accepted"] == p2["accepted"]).mean() * 100.0
    stat_match = (p1["completion_status"] == p2["completion_status"]).mean() * 100.0

    rows.append({
        "model_name": model,
        "model_provider": g["model_provider"].iloc[0],
        "weight_type": g["weight_type"].iloc[0],
        "n_records": n,
        "complete_n": n_comp,
        "empty_n": n_empty,
        "truncated_n": n_trunc,
        "complete_pct": round(n_comp / n * 100, 2),
        "empty_pct": round(n_empty / n * 100, 2),
        "truncated_pct": round(n_trunc / n * 100, 2),
        "accepted_n": n_acc,
        "acceptance_rate_pct": round(acc_rate_all, 2),
        "acceptance_rate_non_empty_pct": round(acc_rate_ne, 2),
        "mean_quality_all": round(mean_q_all, 2),
        "mean_quality_non_empty": round(mean_q_ne, 2),
        "median_quality_all": round(med_q_all, 2),
        "n_cost_billed": n_cost_avail,
        "total_cost_usd": round(total_cost_usd, 6),
        "total_cost_idr": round(total_cost_idr, 2),
        "mean_cost_per_billed_req_idr": round(mean_cost_idr_billed, 2),
        "mean_cost_per_all_req_idr": round(mean_cost_idr_all_zero, 2),
        "cost_per_accepted_idr": round(cost_per_acc_idr, 2),
        "quality_per_idr_ratio": round(qual_per_idr, 2),
        "mean_input_tokens": round(mean_in_tok, 1),
        "mean_output_tokens": round(mean_out_tok, 1),
        "mean_reasoning_tokens": round(mean_reas_tok, 1),
        "median_latency_s": round(med_lat_s, 2),
        "mean_latency_s": round(mean_lat_s, 2),
        "run1_mean_quality": round(r1_mean, 2),
        "run2_mean_quality": round(r2_mean, 2),
        "abs_diff_of_run_means": round(abs(r1_mean - r2_mean), 2),
        "mean_prompt_abs_diff": round(mean_abs_diff, 2),
        "max_prompt_abs_diff": round(max_abs_diff, 2),
        "accepted_agreement_pct": round(acc_match, 1),
        "status_agreement_pct": round(stat_match, 1),
    })

model_df = pd.DataFrame(rows).sort_values("acceptance_rate_pct", ascending=False)
model_df.to_csv(os.path.join(OUT_DIR, "metrics_by_model.csv"), index=False)

# 2b: Cost & Quality by Category
cat_rows = []
for cat, g in df.groupby("category"):
    n = len(g)
    n_acc = int(g["accepted"].sum())
    tot_idr = g["cost_idr"].sum(skipna=True)
    cat_rows.append({
        "category": cat,
        "n_prompts": g["prompt_id"].nunique(),
        "n_records": n,
        "complete_pct": round(g["is_complete"].mean() * 100, 2),
        "empty_pct": round(g["is_empty"].mean() * 100, 2),
        "truncated_pct": round(g["is_truncated"].mean() * 100, 2),
        "acceptance_rate_pct": round(g["accepted"].mean() * 100, 2),
        "mean_quality_all": round(g["quality_score"].mean(), 2),
        "mean_quality_non_empty": round(g.loc[g["is_non_empty"] == 1, "quality_score"].mean(), 2),
        "mean_cost_per_billed_req_idr": round(g["cost_idr"].mean(skipna=True), 2),
        "total_cost_idr": round(tot_idr, 2),
        "cost_per_accepted_idr": round(tot_idr / n_acc, 2),
        "mean_output_tokens": round(g["output_tokens_num"].mean(skipna=True), 1),
        "median_latency_s": round(g["latency_s"].median(), 2),
    })
cat_df = pd.DataFrame(cat_rows).sort_values("mean_quality_all", ascending=False)
cat_df.to_csv(os.path.join(OUT_DIR, "metrics_by_category.csv"), index=False)

# 4: Model x Category
mc_rows = []
for (cat, model), g in df.groupby(["category", "model_name"]):
    n = len(g)
    n_acc = int(g["accepted"].sum())
    tot_idr = g["cost_idr"].sum(skipna=True)
    mean_q = g["quality_score"].mean()
    mean_c = g["cost_idr"].mean(skipna=True)
    mc_rows.append({
        "category": cat,
        "model_name": model,
        "n_records": n,
        "accepted_n": n_acc,
        "acceptance_rate_pct": round(g["accepted"].mean() * 100, 2),
        "mean_quality_all": round(mean_q, 2),
        "mean_quality_non_empty": round(g.loc[g["is_non_empty"] == 1, "quality_score"].mean(), 2) if g["is_non_empty"].sum() > 0 else np.nan,
        "mean_cost_per_billed_req_idr": round(mean_c, 2),
        "cost_per_accepted_idr": round(tot_idr / n_acc, 2) if n_acc > 0 else np.nan,
        "quality_per_idr": round(mean_q / mean_c, 2) if mean_c and mean_c > 0 else np.nan,
        "accepted_per_1000_idr": round((n_acc / tot_idr) * 1000, 2) if tot_idr and tot_idr > 0 else np.nan,
    })
mc_df = pd.DataFrame(mc_rows)
mc_df.to_csv(os.path.join(OUT_DIR, "metrics_model_by_category.csv"), index=False)

# Best per category summary
best_rows = []
for cat, g in mc_df.groupby("category"):
    top_q = g.sort_values(["mean_quality_all", "acceptance_rate_pct"], ascending=[False, False]).iloc[0]
    top_acc = g.sort_values(["acceptance_rate_pct", "mean_quality_all"], ascending=[False, False]).iloc[0]
    # Best value: lowest cost_per_accepted_idr among models with acceptance >= 70% (and also unrestricted lowest cost_per_accepted)
    reliable = g[g["acceptance_rate_pct"] >= 70.0]
    best_val_rel = reliable.sort_values("cost_per_accepted_idr", ascending=True).iloc[0] if len(reliable) > 0 else g.sort_values("cost_per_accepted_idr", ascending=True).iloc[0]
    best_val_abs = g.sort_values("cost_per_accepted_idr", ascending=True).iloc[0]
    best_rows.append({
        "category": cat,
        "best_quality_model": top_q["model_name"],
        "best_quality_score": top_q["mean_quality_all"],
        "best_quality_acc_pct": top_q["acceptance_rate_pct"],
        "best_acceptance_model": top_acc["model_name"],
        "best_acceptance_pct": top_acc["acceptance_rate_pct"],
        "best_value_reliable_model": best_val_rel["model_name"],
        "best_value_reliable_cost_per_acc_idr": best_val_rel["cost_per_accepted_idr"],
        "best_value_reliable_quality": best_val_rel["mean_quality_all"],
        "best_value_reliable_acc_pct": best_val_rel["acceptance_rate_pct"],
        "lowest_cost_per_acc_model": best_val_abs["model_name"],
        "lowest_cost_per_acc_idr": best_val_abs["cost_per_accepted_idr"],
        "lowest_cost_per_acc_pct": best_val_abs["acceptance_rate_pct"],
    })
pd.DataFrame(best_rows).to_csv(os.path.join(OUT_DIR, "metrics_best_per_category.csv"), index=False)

# 3: Correlations (Spearman)
corr_rows = []
rec_valid = df.dropna(subset=["output_tokens_num", "quality_score"])
rec_ne = df[df["is_non_empty"] == 1].dropna(subset=["output_tokens_num", "quality_score"])
rec_comp = df[df["is_complete"] == 1].dropna(subset=["output_tokens_num", "quality_score"])

def add_corr(scope, x_name, y_name, x_s, y_s):
    r_s = x_s.corr(y_s, method="spearman")
    r_p = x_s.corr(y_s, method="pearson")
    corr_rows.append({"scope": scope, "x": x_name, "y": y_name, "n": len(x_s), "spearman_rho": round(r_s, 4), "pearson_r": round(r_p, 4)})

add_corr("record_numeric_tokens", "output_tokens", "quality_score", rec_valid["output_tokens_num"], rec_valid["quality_score"])
add_corr("record_non_empty", "output_tokens", "quality_score", rec_ne["output_tokens_num"], rec_ne["quality_score"])
add_corr("record_complete_only", "output_tokens", "quality_score", rec_comp["output_tokens_num"], rec_comp["quality_score"])
add_corr("record_numeric_tokens", "output_tokens", "latency_s", rec_valid["output_tokens_num"], rec_valid["latency_s"])
add_corr("record_non_empty", "reasoning_tokens", "quality_score", rec_ne["reasoning_tokens_num"], rec_ne["quality_score"])
add_corr("model_level", "mean_output_tokens", "mean_quality_all", model_df["mean_output_tokens"], model_df["mean_quality_all"])
add_corr("model_level", "mean_output_tokens", "mean_quality_non_empty", model_df["mean_output_tokens"], model_df["mean_quality_non_empty"])
add_corr("model_level", "mean_reasoning_tokens", "mean_quality_all", model_df["mean_reasoning_tokens"], model_df["mean_quality_all"])
add_corr("model_level", "mean_cost_per_billed_req_idr", "mean_quality_all", model_df["mean_cost_per_billed_req_idr"], model_df["mean_quality_all"])
add_corr("model_level", "cost_per_accepted_idr", "acceptance_rate_pct", model_df["cost_per_accepted_idr"], model_df["acceptance_rate_pct"])
pd.DataFrame(corr_rows).to_csv(os.path.join(OUT_DIR, "metrics_correlations.csv"), index=False)

# 7: Data Quality checks
def has_mojibake(val):
    if not isinstance(val, str):
        return False
    return bool(
        re.search(
            r"[\u00c2-\u00df][\u0080-\u00bf]|[\u00e0-\u00ef][\u0080-\u00bf]{2}|[\u00f0-\u00f4][\u0080-\u00bf]{3}|[\u0080-\u009f]|\ufffd|Ã[\x80-\xbf©·±×§]|â€[™œ”˜“–—]|Â[\xa0°±²³·]|ðŸ",
            val,
        )
    )

df["has_mojibake"] = df["response"].apply(has_mojibake)
dq = {
    "total_records": len(df),
    "unique_record_id": df["record_id"].nunique(),
    "complete_count": int(df["is_complete"].sum()),
    "empty_response_count": int(df["is_empty"].sum()),
    "empty_response_score_zero_count": int(((df["is_empty"] == 1) & (df["quality_score"] == 0)).sum()),
    "truncated_count": int(df["is_truncated"].sum()),
    "finish_reason_length_count": int((df["finish_reason"] == "length").sum()),
    "truncated_with_max_tokens_2048": int(((df["is_truncated"] == 1) & (df["max_tokens"] == 2048)).sum()),
    "non_empty_error_count": int(df["error"].notna().sum()),
    "not_available_cost_tokens_count": int(df["actual_cost_usd_num"].isna().sum()),
    "not_available_ttft_count": int(df["time_to_first_token_ms_num"].isna().sum()),
    "mojibake_response_count": int(df["has_mojibake"].sum()),
    "overall_accepted_count": int(df["accepted"].sum()),
    "overall_acceptance_rate_pct": round(df["accepted"].mean() * 100, 2),
    "overall_mean_quality_all": round(df["quality_score"].mean(), 2),
    "overall_mean_quality_non_empty": round(df.loc[df["is_non_empty"] == 1, "quality_score"].mean(), 2),
    "overall_total_cost_usd": round(df["actual_cost_usd_num"].sum(skipna=True), 6),
    "overall_total_cost_idr": round(df["cost_idr"].sum(skipna=True), 2),
    "overall_cost_per_accepted_idr": round(df["cost_idr"].sum(skipna=True) / df["accepted"].sum(), 2),
}
pd.DataFrame([dq]).to_csv(os.path.join(OUT_DIR, "metrics_data_quality.csv"), index=False)

# Export interesting mojibake and truncation breakdowns
df.groupby("model_name")["has_mojibake"].sum().reset_index().to_csv(os.path.join(OUT_DIR, "metrics_mojibake_by_model.csv"), index=False)
print("Analysis CSVs saved to:", OUT_DIR)
print(pd.DataFrame([dq]).T)
print("\n=== MODEL METRICS ===")
print(model_df[["model_name", "complete_pct", "empty_pct", "truncated_pct", "acceptance_rate_pct", "mean_quality_all", "mean_quality_non_empty", "mean_cost_per_billed_req_idr", "cost_per_accepted_idr", "mean_output_tokens", "median_latency_s", "mean_prompt_abs_diff", "accepted_agreement_pct"]].to_string(index=False))
print("\n=== BEST PER CATEGORY ===")
print(pd.DataFrame(best_rows).to_string(index=False))
print("\n=== CORRELATIONS ===")
print(pd.DataFrame(corr_rows).to_string(index=False))
