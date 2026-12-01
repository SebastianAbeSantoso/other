# Plan: Filling `uas.docx` from the UTS report

Plan only. Whoever executes it should follow the steps in order and check every item in section 9 before handing the file back.

## 0. Ground rules (from the user)

1. Edit `src/uas.docx` **in place**. Keep its styles, margins (top 3, left 4, bottom 3, right 3 cm), A4 size, section breaks, cover image and table styles. Only fill in content.
2. Use only the template's existing styles: Heading 1/2/3, Normal, Caption, List Paragraph, Body Text. Do not copy any formatting from `uts.docx`.
3. Where the UTS has nothing to say, write in **formal academic Indonesian**.
4. Never invent numbers. Every figure in Hasil, Pembahasan and Kesimpulan must come from the data files or the final Tableau dashboards.
5. Decisions the user has already made:
   - Cover: change it to **"UJIAN AKHIR SEMESTER"**.
   - Remove **all** template guide text (see section 3).
   - Lembar Konsultasi: leave the table rows **empty** so the user can paste their own. Only fix name and NIM.
   - Leave out the UTS head/tail tables (Tabel 2 to 5). They are too wide for the UAS margins.
6. New title (cover and wherever the title appears):
   **"Analisis Efisiensi Biaya dan Reliabilitas Large Language Models dalam Menyelesaikan Berbagai Kategori Tugas One-Shot"**

## 1. Inputs needed before execution

| Input | Status | Why it's needed |
|---|---|---|
| `src/uas.docx`, `src/uts.docx`, UTS PDF | In workspace | Template and source text |
| `full_evaluation.csv` (record_id, prompt_id, model_name, run_id, quality_score, accepted, evaluation_reason, judge_model, error) | **Pasted in chat only. Must be uploaded to the workspace as a file** | Quality, acceptance, judge reasons |
| Raw experiment dataset (1.200 rows, 30 columns: completion_status, latency_ms, input/output/reasoning tokens, actual_cost_usd, ...) | **Missing** | The evaluation CSV has no cost, token, latency or completion columns. Analyses 1 to 3 cannot be done without it. Join on `record_id`. |
| `prompt.csv` and the ground-truth file (Claude Sonnet 5.5 Medium) | Missing, optional | Methodology description; prompt counts per category |
| USD to IDR rate used in Tableau, plus its date and source | **Ask the user** | Must be stated in the text and kept consistent |
| Final Dashboard 1 and Dashboard 2 PNGs (full resolution) | Dashboards not finished | Gambar in Hasil |
| Individual chart PNGs (optional) | Available as screenshots | Extra figures if needed |

Category mapping from the `prompt_id` prefix. Check it against `prompt.csv`.

| Prefix | Category (as in Tableau) | Prompts |
|---|---|---|
| E | Everyday & Practical | E01–E10 (10) |
| C | Creative | C01–C08 (8) |
| S | Software & Technical | S01–S12 (12) |
| R | Research & Comparison | R01–R08 (8) |
| A | AI & ML | A01–A06 (6) |
| P | Academic & Problem Solving | P01–P06 (6) |

The total is 50 prompts × 12 models × 2 runs = 1.200 records. Confirm the evaluation CSV has exactly 1.200 rows with no duplicate `record_id`.

## 2. Analysis to compute (Python, before writing)

Compute these with pandas from the joined data. Save the results to `analysis/metrics_*.csv` so every number in the report can be traced.

1. **Reliability across models**
   - % complete / empty_response / truncated per model, from `completion_status`.
   - Acceptance rate = mean(`accepted`) per model, overall and excluding empty responses.
   - Mean quality score per model **including** empty responses (they score 0) and **excluding** them. Report both, because empty responses pull the average down for some models (for example GPT-6 Luna, DeepSeek V4 Flash and Qwen3.8 27B).
2. **Cost per accepted response**
   - Total cost (IDR) / number of accepted responses, per model. This matters more than cost per request, because a cheap model with many rejections can end up expensive per useful answer.
   - Also report the mean cost per request (matches the existing scatter plot) and cost per category (matches the existing bar chart).
3. **Token consumption vs quality**
   - Mean output tokens (and reasoning tokens if present) per model vs mean quality score. Add the correlation (Spearman) at record and model level.
   - Relate this to the existing "Average Token Usage by Model" and "Output Tokens vs Response Latency" sheets.
4. **Model suitability by task category**
   - Mean score and acceptance rate per model × category. Give the best model(s) per category, plus the best value (quality per IDR) per category.
5. **Consistency across repeated runs**
   - Per model: mean |score(run-1) − score(run-2)| per prompt, the share of prompts where `accepted` matches across runs, and the share where `completion_status` matches.
   - The dumbbell chart shows only the difference of means. Note in the text that a small mean difference can hide large per-prompt swings.
6. **Manual inspection of selected cases** (supporting methodology)
   - Pick about 12–15 records, stratified: every empty/truncated type, borderline scores (65–80), disagreement between `quality_score` and `accepted` (for example 78 with accepted = 0), and suspected judge errors.
   - Candidates seen in the CSV: Llama 4 Maverick S04 (renamed function, 65 / rejected); Perplexity Sonar P02 run-1 (contradictory labeling); Amazon Nova Micro E05 (vinegar/bleach advice); Qwen3-Coder E09 (one-pan timing); Xiaomi MiMo-V2.6-Flash cases (possible judge self-preference).
   - For each case, record the judge verdict, the manual verdict and whether they agree. Report the agreement rate.
7. **Data-quality checks to report**
   - Mojibake (for example "Ã·", "cafÃ©") appears in many responses. This is an encoding issue in the collection pipeline. The judge mostly ignored it, but the report should mention it.
   - Truncation is linked to `max_tokens = 2048`.
   - Count of `error` values that are not empty.

## 3. Template cleanup (remove guide text, keep structure)

Remove these paragraphs and rows, identified by their text:
- "(Subbab Heading 2)" and "(Heading 3)" inside heading text. Keep the headings themselves: "Urgensi", "Impact".
- All bracketed placeholders `[...]` once they are replaced.
- The "Note: Font TNR Size 11 / ..." row in the Detail Dataset table.
- "(Caption ditulis dengan font TNR Size 10)" inside captions.
- The "Hal-hal yang perlu ditulis:" instruction block under Hasil dan Pembahasan (6 paragraphs).
- "Notes:" and "Caption Gambar ditulis dibagian bawah gambar".
- The whole IEEE guide under DAFTAR PUSTAKA: "Menggunakan format IEEE..." through the end of "Sumber dari Internet", including all its Heading 2 sub-headings and example references.
- "Margins (Top 3, ...)", "Size Paper" and their two images at the end of the document.
- The example "dst" row in the Tools table.

**Do not** remove section breaks (`w:sectPr` inside paragraphs), the TOC `sdt`, or bookmarks.

Formatting rules to follow (these come from the guide text being removed):
- Table caption goes **above** the table. Figure caption goes **below** the figure. Captions use TNR 10.
- Table body uses TNR 11 with **no vertical borders**, and the header row repeats when a table spans pages.
- Citations use IEEE `[n]`, numbered by first use.

## 4. Section-by-section content map

| UAS section | Source | Content |
|---|---|---|
| Cover | — | "UJIAN AKHIR SEMESTER"; new title; NAMA Sebastian Abe Santoso, NIM 2410817210002; 2026 |
| Halaman Persembahan | — | Already identical to the UTS. Leave untouched. |
| Daftar Isi / Gambar / Tabel / Lampiran | Generated | Refresh after content is final (section 7) |
| Urgensi → Impact | UTS 2.1 | Adapt it to the new focus on **cost efficiency + reliability** |
| Urgensi → Masalah | UTS 2.2 | Same base text. Add the problem that a low price per request does not mean a low cost per *usable* answer, and that automated evaluation needs validation. |
| Urgensi → Tujuan | UTS 2.3 | Rewrite as 5 List Paragraph items matching the 5 primary analyses |
| Dataset: nama / sumber / deskripsi | UTS 3 | Name: One-Shot LLM Task Reliability. Source: self-collected via OpenRouter API. Description: 50 prompts, 6 categories, 12 models, 2 runs. Methodology paragraphs: Claude-generated ground truth, MiMo-V2.6-Pro as LLM-as-a-Judge (0–100 score, binary acceptance, reason), and manual inspection. |
| Tabel Detail Dataset | UTS Tabel 1 + evaluation columns | Use the template's 3 columns as **Variabel / Tipe Data / Deskripsi**. Rows: model_name, prompt_id, run_id, category, completion_status, latency_ms, input_tokens, output_tokens, actual_cost_usd (→ IDR), response, quality_score, accepted, evaluation_reason. Copy the existing row XML to keep its formatting. |
| Jumlah Dataset Sementara | UTS 4 | 1.200 records. Period: 25 September 2026 (UTC timestamps). Variables: 30 in the main dataset (43 raw) + 9 in the evaluation file. Verify all three numbers. |
| Rencana Visualisasi | UTS 5 | Keep the HELM and visual-analytics framing. Add the 5 primary analyses and the "cost per accepted response" metric. |
| Tools yang Digunakan + table | UTS 6 | Rows: Microsoft Word (penulisan laporan), Microsoft Excel, Python (VS Code / Kaggle Notebook), OpenRouter API, Claude (ground truth), Xiaomi MiMo-V2.6-Pro (judge), Tableau |
| Rencana Visualisasi yang dapat dibuat + table | UTS 7 + final Tableau sheets | Expand from 5 rows to the final sheet list (see section 5) |
| Hasil | **New** | Data condition (1.200 rows, missing/empty/truncated counts, cleaning, IDR conversion), then results for analyses 1–5 using Heading 3 sub-headings, plus a summary metrics table and the dashboard figures |
| Pembahasan | **New** | Interpretation linked to Masalah and Tujuan; comparison with literature [Chen et al. on cost-quality trade-off, Atil et al. on non-determinism]; manual inspection results; **evaluation limitations** paragraph(s) (section 6) |
| Kesimpulan | **New** | 4–6 sentences answering each Tujuan, using numbers only from Hasil |
| Saran | **New** | Practical advice (model choice per category, look at cost per accepted response rather than price), plus methodological advice (multi-judge, human-labelled subset, more runs, fix the encoding issue, raise max_tokens) |
| Daftar Pustaka | UTS refs | Convert the 6 APA references to IEEE, ordered by first citation. Add any newly cited sources. Keep the template's "DAFTAR PUSTAKA" paragraph style as it is. |
| Lampiran 1 Lembar Konsultasi | Template | Replace "Mohammad Firmansah" / "241081711" with Sebastian Abe Santoso / 2410817210002. Keep Mata Kuliah and Dosen. Leave rows empty. |

Heading 3 sub-headings under Hasil, one per primary analysis, using the existing Heading 3 style:
"Reliabilitas Antar-Model", "Biaya per Respons yang Diterima", "Konsumsi Token terhadap Kualitas", "Kesesuaian Model berdasarkan Kategori Tugas", "Konsistensi Antar-Run". Ask the user if this goes beyond "only filling in".

## 5. Figures and tables in the final document

Tables (caption above, numbered by SEQ field):
1. Detail Dataset
2. Tools yang Digunakan
3. Rencana Visualisasi yang Dibuat
4. Ringkasan Metrik per Model (acceptance %, mean score with and without empty responses, % complete/empty/truncated, cost per request IDR, cost per accepted response IDR, mean output tokens, median latency (s), mean |Δ run|)
5. Model Terbaik per Kategori Tugas (best quality and best value per category)
6. Hasil Inspeksi Manual (case, judge score/verdict, manual verdict, note)

Figures (caption below, width ≤ 14 cm, which is the text width with these margins):
1. Dashboard 1: quality vs cost, top scores, completion status, latency
2. Dashboard 2: run-to-run consistency, quality by category
3. Optional: cost per accepted response, tokens vs quality (if added to Tableau)

Put Dashboard 1 into the existing image placeholder paragraph under "Pembahasan" by replacing the image in the existing drawing, so its formatting is kept. Clone that paragraph for the other figures.

Issues in the current Tableau sheets to raise with the user (they are not in the docx):
- "Top 3 score of all models" shows each model's **maximum** score (96–100). It doesn't separate the models well. Consider replacing it with acceptance rate or cost per accepted response.
- The "Response Latency by Model" x-axis says "Median Latency" but plots individual observations.
- Qwen3.8 27B shows a single dot (74,12) in the dumbbell chart. Check whether both runs really have the same mean.
- The dashboards don't yet cover "cost per accepted response" or "token vs quality", which are two of the five primary analyses.
- Sheet titles are in English and axis labels in Indonesian. Make them consistent if possible.

## 6. Evaluation limitations (must be discussed in Pembahasan)

- The ground truth comes from a single model (Claude Sonnet 5.5 Medium), so its references may carry that model's preferences.
- **Judge self-preference risk:** the judge (Xiaomi MiMo-V2.6-Pro) is from the same family as an evaluated model (Xiaomi MiMo-V2.6-Flash).
- LLM-as-a-Judge bias and variance [Zheng et al.; Liu et al.]. There is one judge and one judging pass.
- `accepted` follows the criteria, not a score threshold. Similar scores (72–80) can get different labels.
- Empty responses get a score of 0, which mixes reliability with quality. That's why both versions of the mean are reported.
- There are only 2 runs per prompt, so consistency estimates are rough. `max_tokens = 2048` causes truncation for verbose or reasoning models.
- The encoding (mojibake) problem in collected responses.
- Prices and model versions are a snapshot from 25 September 2026. The IDR rate is fixed at a single date.
- Manual inspection covers only a small sample.

## 7. Execution steps (technical)

1. Set up: `python3 -m venv .venv` already exists with `python-docx` and `pymupdf`. Download the LibreOffice AppImage (`https://appimages.libreitalia.org/LibreOffice-still.basic-x86_64.AppImage`), run `--appimage-extract`, and use `squashfs-root/AppRun --headless --convert-to pdf`.
2. Render the untouched `uas.docx` to PDF first. This is the baseline for visual comparison.
3. Run the analysis (section 2) and save the metric CSVs.
4. Copy the template to `out/UAS_SebastianAbeSantoso.docx` and edit only the copy.
5. Edit with python-docx and lxml:
   - Replace text run by run, keeping the first run's formatting (rPr).
   - Add table rows by `deepcopy` of an existing body row. Never build tables from scratch.
   - Remove the guide paragraphs (section 3) by removing their elements.
6. Refresh fields: set `<w:updateFields w:val="true"/>` in `settings.xml`, and also let LibreOffice update the TOC and captions during conversion. Then check that Daftar Isi, Daftar Tabel, Daftar Gambar and Daftar Lampiran list the correct entries and page numbers.
7. Render to PDF and compare page by page with the baseline: cover, margins, heading styles, captions, table borders.
8. Write the same content into `out/UAS_SebastianAbeSantoso.pdf` for the user to review.

## 8. Writing style (Indonesian)

- Formal academic register, passive or impersonal voice ("Analisis menunjukkan...", "Hasil ini mengindikasikan...").
- Use the decimal comma (74,12) and thousands dot (1.200), matching the UTS. Write currency as "Rp".
- Every number must be traceable to `analysis/metrics_*.csv` or a dashboard.
- Cite as IEEE `[n]`. Remove all APA-style "(Author, Year)" citations.

## 9. Acceptance checklist

- [ ] Cover says UJIAN AKHIR SEMESTER, shows the new title, and has the correct name, NIM and year
- [ ] No template guide text, placeholder `[...]` or "Note:" row remains
- [ ] Margins, page size, styles and section breaks are unchanged from the template (compare the PDF renders)
- [ ] Table captions are above, figure captions below, no vertical borders, repeat header on
- [ ] All 5 primary analyses appear in Tujuan, Hasil, Pembahasan and Kesimpulan
- [ ] Methodology covers the Claude ground truth, the MiMo judge and manual inspection; the limitations paragraph is present
- [ ] Every number matches the metric CSVs; the IDR rate and date are stated
- [ ] TOC and the figure, table and appendix lists are updated and correct
- [ ] Citations are IEEE and numbered by first use; the reference list matches the in-text citations
- [ ] Lembar Konsultasi shows the correct identity, with empty rows
- [ ] The final `.docx` and `.pdf` are in `out/`
