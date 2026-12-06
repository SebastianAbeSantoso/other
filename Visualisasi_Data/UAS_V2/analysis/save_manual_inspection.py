import os
import pandas as pd

UAS_DIR = r"F:\Github\other\Visualisasi_Data\UAS_V2"
OUT_DIR = os.path.join(UAS_DIR, "analysis")

fe = pd.read_csv(os.path.join(UAS_DIR, "full_evaluation.csv"))
res = pd.read_excel(os.path.join(UAS_DIR, "results.xlsx"))
df = res.merge(fe[["record_id", "quality_score", "accepted", "evaluation_reason"]], on="record_id")

cases = [
    ("experiment_E03_deepseek_deepseek-v4-flash-0731_run-1_1790305864133", "empty_response (reasoning)", 0, "Empty output akibat reasoning tokens (2.208) menghabiskan batas max_tokens."),
    ("experiment_A01_openai_gpt-6-luna_run-2_1790313910654", "empty_response (API)", 0, "Respons kosong tanpa konten (token/biaya not_available)."),
    ("experiment_C02_qwen_qwen3.8-27b_run-1_1790309380245", "truncated (awal)", 0, "Terpotong setelah judul/1 baris karena batas max_tokens 2.048."),
    ("experiment_R05_qwen_qwen3.8-27b_run-1_1790310339957", "truncated (akhir, skor tinggi)", 0, "Terpotong sebelum membahas keterbatasan isolasi eksperimen & uji berulang."),
    ("experiment_E08_deepseek_deepseek-v4-flash-0731_run-2_1790306120678", "truncated (minor, diterima)", 1, "Terpotong hanya di kalimat penutup; seluruh kriteria inti terpenuhi."),
    ("experiment_S04_meta-llama_llama-4-maverick_run-1_1790312474515", "complete (pelanggaran antarmuka)", 0, "Logika benar, tetapi mengubah nama fungsi filter_numbers menjadi filter_positive_numbers."),
    ("experiment_P02_perplexity_sonar_run-1_1790315291743", "complete (kontradiksi logis)", 0, "Pelabelan akhir pada cabang apel saling berkontradiksi."),
    ("experiment_E05_amazon_nova-micro-v1_run-1_1790313185412", "complete (kesalahan keselamatan)", 0, "Menyarankan rendaman pemutih setelah pembersih amonia (risiko gas kloramin) & tes microwave."),
    ("experiment_E05_amazon_nova-micro-v1_run-2_1790313188093", "complete (kesalahan keselamatan)", 0, "Menyarankan bilasan cuka (risiko campuran kimia) & pemanasan microwave."),
    ("experiment_E09_qwen_qwen3-coder-30b-a3b-instruct_run-2_1790311146753", "complete (borderline, tidak setuju)", 0, "Memecah 8 telur tetapi hanya memasak 4; susu dipakai untuk cuci wajan; hitungan waktu meleset."),
    ("experiment_A01_openai_gpt-6-luna_run-1_1790313909350", "complete (skor tinggi, ditolak)", 0, "Analogi baik, tetapi tidak menyatakan bahwa inferensi tidak mengubah bobot model."),
    ("experiment_A05_xiaomi_mimo-v2.6-flash_run-1_1790319284185", "complete (skor tinggi, ditolak)", 0, "Metrik kualitas & biaya lengkap, tetapi melewatkan pencatatan versi model & konfigurasi."),
    ("experiment_S11_xiaomi_mimo-v2.6-flash_run-1_1790317844584", "complete (borderline, ragu)", "ragu", "Potongan kode JS rusak/korup yang kemungkinan berasal dari artefak penyandian saat pengumpulan data."),
    ("experiment_P06_xiaomi_mimo-v2.6-flash_run-2_1790319902747", "complete (borderline, tidak setuju)", 0, "Keliru menyebut n + n^2/1000 sebagai O(n) dan terdapat artefak mojibake."),
    ("experiment_R03_google_gemini-3.1-flash-lite_run-2_1790315641053", "complete (borderline, diterima)", 1, "Menjelaskan 9 bar vs 15-20 bar, PID, dan grinder; agak kurang pada perawatan/boiler."),
]

rows = []
for rid, stratum, manual_acc, note in cases:
    r = df[df["record_id"] == rid].iloc[0]
    agree = "" if manual_acc == "ragu" else int(int(r["accepted"]) == int(manual_acc))
    rows.append({
        "record_id": rid,
        "model_name": r["model_name"],
        "prompt_id": r["prompt_id"],
        "run_id": r["run_id"],
        "stratum": stratum,
        "completion_status": r["completion_status"],
        "judge_score": int(r["quality_score"]),
        "judge_accepted": int(r["accepted"]),
        "manual_accepted": manual_acc,
        "agree": agree,
        "note": note,
    })

mi_df = pd.DataFrame(rows)
mi_df.to_csv(os.path.join(OUT_DIR, "manual_inspection.csv"), index=False)
decided = mi_df[mi_df["manual_accepted"] != "ragu"]
agr_sum = int(pd.to_numeric(decided["agree"]).sum())
print(f"Saved {len(mi_df)} cases. Agreement (excl. ragu): {agr_sum}/{len(decided)} ({agr_sum/len(decided)*100:.1f}%)")
print(mi_df[["model_name", "prompt_id", "run_id", "judge_score", "judge_accepted", "manual_accepted", "agree"]].to_string(index=False))

# Check also category-level and mojibake-level extras
print("\n=== CATEGORY METRICS ===")
cat_df = pd.read_csv(os.path.join(OUT_DIR, "metrics_by_category.csv"))
print(cat_df.to_string(index=False))

print("\n=== MOJIBAKE BY MODEL ===")
moj_df = pd.read_csv(os.path.join(OUT_DIR, "metrics_mojibake_by_model.csv"))
print(moj_df.sort_values("has_mojibake", ascending=False).to_string(index=False))
