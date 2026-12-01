import os
import pandas as pd

UAS_DIR = r"F:\Github\other\Visualisasi_Data\UAS"
OUT_DIR = os.path.join(UAS_DIR, "analysis")

fe = pd.read_csv(os.path.join(UAS_DIR, "full_evaluation.csv"))
res = pd.read_excel(os.path.join(UAS_DIR, "results.xlsx"))
pr = pd.read_excel(os.path.join(UAS_DIR, "prompts.xlsx"))
gt = pd.read_excel(os.path.join(UAS_DIR, "ground_truths.xlsx"))

df = res.merge(fe[["record_id", "quality_score", "accepted", "evaluation_reason", "judge_model", "error"]], on="record_id")
df = df.merge(gt[["prompt_id", "category", "ground_truth", "acceptance_criteria", "critical_errors"]], on="prompt_id", how="left")

print("=== CROSSTAB completion_status x finish_reason ===")
print(pd.crosstab(df["completion_status"], df["finish_reason"], margins=True))

print("\n=== empty_response x actual_cost_usd=='not_available' ===")
df["cost_na"] = pd.to_numeric(df["actual_cost_usd"], errors="coerce").isna()
print(pd.crosstab(df["completion_status"], df["cost_na"], margins=True))

print("\n=== Score vs Accepted overlap / disagreement ===")
print("Accepted=0 max score:", df.loc[df["accepted"] == 0, "quality_score"].max())
print("Accepted=1 min score:", df.loc[df["accepted"] == 1, "quality_score"].min())
print("Accepted=0 with score >= 75:")
print(df[(df["accepted"] == 0) & (df["quality_score"] >= 75)][["record_id", "prompt_id", "model_name", "run_id", "quality_score", "accepted", "completion_status"]].to_string(index=False))
print("\nAccepted=1 with score <= 75:")
print(df[(df["accepted"] == 1) & (df["quality_score"] <= 75)][["record_id", "prompt_id", "model_name", "run_id", "quality_score", "accepted", "completion_status"]].head(20).to_string(index=False))

# Check specific candidates + stratified records
candidates = [
    ("Llama 4 Maverick", "S04", None),
    ("Perplexity Sonar", "P02", "run-1"),
    ("Amazon Nova Micro 1.0", "E05", None),
    ("Qwen3-Coder-30B-A3B-Instruct", "E09", None),
]

print("\n=== SPECIFIC CANDIDATE DETAILS ===")
for m, p, r in candidates:
    sub = df[(df["model_name"] == m) & (df["prompt_id"] == p)]
    if r:
        sub = sub[sub["run_id"] == r]
    for _, row in sub.iterrows():
        print("-" * 80)
        print(f"ID={row['record_id']} | {row['model_name']} | {row['prompt_id']} | {row['run_id']} | status={row['completion_status']} | finish={row['finish_reason']} | score={row['quality_score']} | acc={row['accepted']}")
        print("PROMPT:", str(row["prompt"])[:300])
        print("CRITERIA:", str(row["acceptance_criteria"])[:300])
        print("CRITICAL_ERR:", str(row["critical_errors"])[:300])
        print("RESPONSE:", str(row["response"])[:600])
        print("JUDGE_REASON:", str(row["evaluation_reason"]))

print("\n=== XIAOMI MIMO BORDERLINE / HIGHEST / TRUNCATED / DISAGREEMENTS ===")
mimo = df[df["model_name"] == "Xiaomi MiMo-V2.6-Flash"]
print("MiMo truncated or low or borderline (70-82):")
print(mimo[(mimo["completion_status"] != "complete") | ((mimo["quality_score"] >= 65) & (mimo["quality_score"] <= 82))][["record_id", "prompt_id", "run_id", "completion_status", "quality_score", "accepted", "evaluation_reason"]].to_string(index=False))

print("\n=== SAMPLE EMPTY_RESPONSE WITH FINISH_REASON=='length' ===")
emp_len = df[(df["completion_status"] == "empty_response") & (df["finish_reason"] == "length")].head(5)
print(emp_len[["record_id", "prompt_id", "model_name", "run_id", "output_tokens", "reasoning_tokens", "quality_score", "accepted", "evaluation_reason"]].to_string(index=False))

print("\n=== SAMPLE TRUNCATED ACCEPTED VS REJECTED ===")
trn = df[df["completion_status"] == "truncated"]
print(trn[["record_id", "prompt_id", "model_name", "run_id", "output_tokens", "reasoning_tokens", "quality_score", "accepted"]].to_string(index=False))
