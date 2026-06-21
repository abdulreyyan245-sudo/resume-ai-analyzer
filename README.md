# ResumeIQ — AI Resume Analyzer (Premium Edition)

One file. One command. Premium SaaS UI with charts, AI rewrites, history tracking.

## What's new vs the basic version

- **Premium glassmorphism UI** — gradient backgrounds, glass cards, Space Grotesk + Inter typography
- **Interactive Plotly charts** — animated score gauge, breakdown bar chart, skill-gap radar
- **AI Bullet Rewrites** — Claude finds your weakest resume lines and rewrites them stronger
- **Resume vs JD side-by-side comparison** — expandable panel to read both at once
- **Scan history** — every diagnostic you run this session is saved; see a score trend
  line chart and compare any two scans head-to-head
- **Export improved resume as DOCX** — after running AI Rewrite, download a new DOCX
  with the weak lines replaced by the AI's stronger versions
- **PDF diagnostic report** — same as before, clean exportable report
- **LinkedIn share** — button + ready-to-paste caption with your score

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

(Windows PowerShell, if `streamlit` isn't recognized: use `python -m streamlit run app.py`)

Browser opens automatically at `http://localhost:8501`.

## How to use

1. **Sidebar** — paste your Claude API key (from console.anthropic.com/settings/keys)
   to unlock AI review + AI rewrites. Without it, you still get the full ATS score.
2. Go to the **🩺 Run Diagnostic** tab.
3. Upload a resume (PDF/DOCX/TXT) or paste text.
4. (Optional) Paste a job description for JD match scoring + skill-gap radar.
5. Click **✨ Run Diagnostic** — see your score, charts, breakdown, AI summary.
6. Click **✍️ AI Rewrite Bullets** — Claude rewrites your weakest lines.
7. Download the **PDF report** and/or the **improved DOCX resume**.
8. Switch to the **📊 History** tab to see your score trend across multiple scans
   and compare any two side by side.

## Notes

- History is stored in the Streamlit session only — it resets when you close the
  app or refresh with a new session. (It's not saved to a database.)
- AI Rewrite requires an API key — it's a separate Claude call from the main review,
  so you can run it any time after a diagnostic.
- The DOCX export only replaces lines that were flagged and rewritten by AI Rewrite;
  everything else stays as in your original resume.
- Scanned/image-only PDFs won't extract text (no OCR) — use paste-text for those.
