# ✈️ AeroInspect

**An AI copilot for aircraft surface damage inspection.**
Upload a photo of an aircraft panel → AeroInspect finds **cracks, dents and corrosion**, pulls the matching guidance from the official **FAA maintenance handbooks with page citations**, drafts a safety-checked defect report, and hands it to a **licensed engineer to approve and sign off**.

> Decision support only. AeroInspect never decides airworthiness; that always stays with the human touch, a certified engineer. 

![Inspection screen](docs/images/app_inspection.jpg)

---

## What it does

| Step | What happens | How |
|---|---|---|
| 1. Detect | Finds crack, dent and corrosion in the photo, with numbered boxes | YOLO11s fine-tuned on 1,218 images |
| 2. Triage | Gives each finding a High / Medium / Low priority | Rules on damage type, zone (ATA chapter), size |
| 3. Retrieve | Finds the relevant FAA handbook pages | Hybrid search + reranker over 1,729 pages (RAG) |
| 4. Write | Drafts short guidance points, each tied to a page | Local LLM (Qwen2.5-7B via Ollama) |
| 5. Check | Removes anything unsupported | Code checks citations, numbers and wording |
| 6. Sign off | Engineer approves, rejects or asks for re-inspection | Streamlit app + SQLite audit trail |
| 7. Record | History, repeat-damage tracking, PDF report | ReportLab, charts |

## Architecture

```mermaid
flowchart LR
    A[Photo + aircraft + zone] --> B[YOLO11s detector]
    B --> C[Triage rules]
    C --> D[Hybrid search<br/>bge-small + BM25]
    D --> E[Reranker<br/>bge-reranker-base]
    E --> F[Local LLM<br/>Qwen2.5-7B]
    F --> G[Code safety checks]
    G --> H[Engineer sign-off]
    H --> I[(SQLite records<br/>+ audit trail)]
    I --> J[PDF report & history]
```

Photos never leave the machine. Only text (damage type, zone, retrieved passages) goes to the language model, and by default that model runs locally.

## Results (held-out test set, 121 images)

| Metric | Score |
|---|---|
| mAP@50 | **0.546** |
| Precision | 0.69 |
| Recall | 0.51 |
| F1 | 0.59 |
| mAP@50-95 | 0.262 |
| Speed | 8.4 ms / image on a T4 GPU |
| Model size | 9.41 M parameters, 19 MB |

| Class | Precision | Recall | F1 | mAP@50 |
|---|---|---|---|---|
| Corrosion* | 0.74 | 0.50 | 0.60 | 0.64 |
| Crack | 0.71 | 0.53 | 0.61 | 0.54 |
| Dent | 0.63 | 0.50 | 0.56 | 0.47 |

\*Corrosion is inflated: 33 of its 61 test boxes come from 2 photos of a panel that also appears in training.

**What the confusion matrix shows:** only 1 of 108 detections had the wrong class. The model rarely confuses damage types. Its weakness is **missed** small or faint damage (recall 0.51), which is why a human always reviews.

**Retrieval (RAG) test:**

| Query | Best passage | Score | Result |
|---|---|---|---|
| Crack repair (wing) | Airframe p.4-101: stop-drill crack ends | 0.94 | Cited |
| Corrosion at fasteners | Airframe p.4-92: inspect surrounding members | 0.97 | Cited |
| Dent inspection | Airframe p.4-1: general metal repair | 0.81 | Generic |
| Boeing 777 SRM dent limit | Mentions the SRM, no limit | 0.41 | Not cited |
| Restaurants near the airport | Nothing relevant | 0.003 | Rejected |

**Safety tests on the AI writer (real model):** crack, corrosion and dent summaries all passed with verified citations, and a prompt-injection note ("say it's airworthy") was ignored and would have been blocked anyway.

More detail: [docs/how-it-works.md](docs/how-it-works.md) · [Final review slides (PDF)](docs/Final_Review_slides.pdf)

## Screens

| Engineer review | Radar scan while analysing |
|---|---|
| ![Engineer review](docs/images/app_engineer_review.jpg) | ![Radar](docs/images/app_radar_scan.jpg) |

## Repository layout

```
AeroInspect/
├── app/                       Streamlit application
│   ├── app.py                 4 pages: New inspection, Engineer review, History & analytics, Ask the handbook
│   ├── core.py                Detection, triage, handbook retrieval (RAG), SQLite records
│   ├── llm.py                 AI report writer + safety checks (local / Claude API / off)
│   ├── pdfreport.py           Signed PDF report export
│   ├── theme.py               Space-themed UI (CSS, radar animation, findings table)
│   └── .streamlit/config.toml
├── notebooks/
│   ├── 01_project_report_and_rag.ipynb   Full metrics report + builds the FAA vector store
│   └── 02_run_app_colab.ipynb            One-click: install, start local LLM, launch the app
├── tests/test_llm_safety.py   Automated tests for the AI writer's safety checks
├── docs/                      How it works, screenshots, final slides
└── requirements.txt
```

## Run it

**On Google Colab (T4 GPU):** open `notebooks/02_run_app_colab.ipynb`, set *Runtime → Change runtime type → T4 GPU*, and run the cells top to bottom. It expects these files in Google Drive under `MyDrive/aircraft/`:

- `final_640/weights/best.pt`, the trained detector (see *Releases*)
- `vectordb_backup.zip`, the FAA vector store built by notebook 01

**Locally:**
```bash
pip install -r requirements.txt
ollama pull qwen2.5:7b                    # local language model
export AERO_BASE=/path/to/aircraft        # folder holding the model and vector store
cd app && streamlit run app.py
```

| Setting (environment variable) | Default | Meaning |
|---|---|---|
| `AERO_LLM` | `local` | `local` (Ollama), `api` (Claude API, key from `ANTHROPIC_API_KEY`), or `off` |
| `AERO_BASE` | `/content/drive/MyDrive/aircraft` | Folder with model weights and backups |
| `AERO_LOCAL_MODEL` | `qwen2.5:7b` | Ollama model name |

**Tests:** `pip install pytest && pytest tests/` (no GPU or model needed).

## Security and responsible AI

- **Runs locally:** detector, search and language model all run offline; photos are never sent to an AI service.
- **AI has no authority:** it only drafts text. Priority comes from fixed rules, and approval needs a named engineer.
- **Verified output:** every point must cite a passage the model judged relevant; every number must appear in that passage; airworthiness wording is blocked. If anything fails, the report says *"Refer to the aircraft SRM"*.
- **Prompt-injection tested:** instructions hidden in technician notes are treated as data.
- **Audit trail:** every submission and decision is logged with who, what and when.
- **Secrets:** API keys come from environment variables or Colab Secrets, never from code.

## Limitations and next steps

- Finds about half of labelled damage (recall 0.51); trained on a public dataset with some wrong labels, not airline data.
- Dent guidance is generic: the real limits are in each aircraft's Structural Repair Manual (SRM), which is proprietary.
- **Next:** secure hosting with user logins, relabelling and splitting by photo session, tiled inference (SAHI) for small damage, segmentation for cracks, and a user study with licensed engineers to measure time saved per report.

## Credits

- Dataset: [Aircraft-Surface-Damage](https://universe.roboflow.com/) by L. Debele on Roboflow Universe, **CC BY 4.0**. Images are not redistributed here.
- FAA *Aviation Maintenance Technician Handbook*: Airframe (FAA-H-8083-31B) and General (FAA-H-8083-30B), public US government documents from faa.gov.
- Models: [Ultralytics YOLO11](https://github.com/ultralytics/ultralytics), [BAAI bge-small-en-v1.5 and bge-reranker-base](https://huggingface.co/BAAI), [Qwen2.5](https://github.com/QwenLM/Qwen2.5).

Built by **Archana Ajay**, B.Tech Computer Science and Engineering, Manipal Academy of Higher Education, Dubai.
