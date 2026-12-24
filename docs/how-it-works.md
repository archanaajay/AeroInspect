# How AeroInspect works

## 1. How RAG is applied

**RAG (retrieval-augmented generation)** means the system first *looks up* relevant pages in trusted documents, and the language model is only allowed to write from those pages.

### Building the library (notebook 01)
1. **Source documents:** two official FAA handbooks, *Airframe* (FAA-H-8083-31B, 1,052 pages) and *General* (FAA-H-8083-30B, 677 pages), 1,729 pages in total.
2. **Chunking with page numbers:** the PDFs are read with PyMuPDF and cut into **9,072 chunks**. Each chunk keeps the handbook's printed page label (for example `4-101`), which is what makes exact citations possible.
3. **Embeddings:** each chunk is turned into a vector with **bge-small-en-v1.5**, a small model that runs locally.
4. **Vector store:** the vectors are saved in **Chroma** and backed up to Google Drive (`vectordb_backup.zip`), so they never need rebuilding after a Colab reset.

### Finding the right pages (`core.Handbook`)
5. **Hybrid search:** for each finding, a query such as *"inspection of cracks in aircraft skin, stop-drilling and repair"* is run two ways:
   - **dense search** (meaning) through the vector store
   - **BM25** (exact keywords such as "stop-drill" or "#40 drill")
6. **Reranking:** the top 30 candidates are re-read by **bge-reranker-base**, which scores each passage from 0 to 1 for how well it answers the query:
   - **≥ 0.7** is shown as *cited*
   - **0.3–0.7** is *related*
   - **< 0.3** is *not found* and never shown to the language model

### Writing from those pages (`llm.py`)
7. Only passages scoring ≥ 0.3 are given to the local model, Qwen2.5-7B, labelled `S1`, `S2` and so on.
8. The model must return 2–4 short points, each naming **one** source, plus its own judgement of which sources are relevant.
9. **Code then verifies everything:**
   - every point cites a source the model judged relevant
   - every number in the text appears in the cited passage
   - airworthiness or sign-off wording is blocked ("airworthy", "within limits", "no action required" and similar)
   - if anything fails: *"Refer to the aircraft SRM"*

**Lesson learned:** one off-topic passage scored 0.775, so a score alone is not enough. That is why the model also judges relevance, and why the code checks its work.

## 2. How aircraft surface inspection is done today

- A licensed engineer inspects the aircraft **visually**, during walk-arounds or scheduled checks, often with a torch and magnifier, and uses ladders or lifts for high areas.
- For each finding, they **look up the manuals by hand**: the AMM (Aircraft Maintenance Manual) and the SRM (Structural Repair Manual) for allowable limits.
- The report is **written manually** on a task card or in the maintenance system, with photos taken and filed separately.
- Results depend on the individual, the lighting, fatigue and time pressure. Small cracks and early corrosion are easy to miss.
- Drone and AI inspection is being trialled in the industry but is not yet standard. That gap is where AeroInspect fits.

## 3. How AeroInspect saves resources

| Resource | Today | With AeroInspect |
|---|---|---|
| Time to a first look | Every area inspected by eye | Detector screens a photo in ~8 ms |
| Finding guidance | Manual search through manuals | Relevant handbook pages appear with the finding |
| Writing the report | Written from scratch | Draft in ~3 s; engineer edits and approves |
| Consistency | Varies by person and shift | Same structure, priorities and citations every time |
| Trend spotting | Buried in paper or free text | Repeat damage by aircraft and zone on the history page |
| Accountability | Paper trail | Digital audit log of every action |
| Computing cost | — | Small model (19 MB), local LLM on one GPU or a laptop, free tools, no paid AI service |
| Data risk | — | Photos never leave the machine |

Why it matters: every hour an aircraft spends on the ground costs the airline money, and catching corrosion early means a smaller, cheaper repair.

**Honest note:** these savings are expected, not yet measured. A user study with licensed engineers, measuring time saved per report, is the planned next step.
