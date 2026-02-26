"""
╔══════════════════════════════════════════════════════════╗
║     IssueAI Classifier — Advanced Professional UI       ║
║  pip install gradio requests pandas                      ║
║  Free API: console.groq.com → API Keys → Create         ║
║  Run: python issue_classifier_app.py                     ║
╚══════════════════════════════════════════════════════════╝
"""

import json, re, time, tempfile
from datetime import datetime
import requests, pandas as pd
import gradio as gr

# ── CONFIG ────────────────────────────────────────────────
GROQ_API_KEY = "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"  # ← paste key here OR use UI field

SYSTEM_PROMPT = """You are an expert HR analyst AI. Classify each employee issue. Return ONLY a valid JSON array, no markdown.

Each object:
{
  "cue": "Workplace Conflict | Compensation & Pay | Mental Health | Technical Issue | Policy Grievance | Harassment | Workload & Burnout | Career Growth | Benefits | Management | Communication | Safety | Work-Life Balance | Other",
  "sub_cue": "specific sub-category (be precise)",
  "issue_intent": "Immediate Resolution | Acknowledgement | Information | Escalation | Management Action | Emotional Support | Policy Change | Career Guidance | Technical Support | Compensation Review",
  "priority": "HIGH | MEDIUM | LOW",
  "sentiment": "Very Negative | Negative | Neutral | Positive",
  "department": "Engineering | Sales | HR | Operations | Finance | Marketing | General",
  "actionables": ["concrete HR action 1", "concrete HR action 2", "concrete HR action 3"],
  "summary": "2-sentence professional summary.",
  "escalation": true or false
}
Return ONLY the JSON array."""

# ── LLM ───────────────────────────────────────────────────
def call_groq(text, api_key):
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": "llama-3.3-70b-versatile",
              "messages": [{"role":"system","content":SYSTEM_PROMPT},
                           {"role":"user","content":f"Classify these issues:\n\n{text}"}],
              "temperature": 0.1, "max_tokens": 4096},
        timeout=60
    )
    r.raise_for_status()
    raw = re.sub(r"json|","", r.json()["choices"][0]["message"]["content"]).strip()
    parsed = json.loads(raw)
    if isinstance(parsed, list): return parsed
    for k in ["issues","results","data"]:
        if k in parsed and isinstance(parsed[k], list): return parsed[k]
    return [parsed] if isinstance(parsed, dict) else []

def classify_all(issues, api_key):
    out = []
    for i in range(0, len(issues), 8):
        chunk = issues[i:i+8]
        text  = "\n\n".join(f"Issue {j+1}: {t}" for j,t in enumerate(chunk))
        res   = call_groq(text, api_key)
        blank = {"cue":"Other","sub_cue":"Unclassified","issue_intent":"Information",
                 "priority":"MEDIUM","sentiment":"Neutral","department":"General",
                 "actionables":["Review manually"],"summary":"Could not classify.","escalation":False}
        while len(res) < len(chunk): res.append(blank)
        out.extend(res[:len(chunk)]); time.sleep(0.3)
    return out

# ── HTML CARD OUTPUT (replaces broken dataframe) ──────────
PRIORITY_META = {
    "HIGH":   {"color":"#ef4444","bg":"rgba(239,68,68,0.12)","border":"rgba(239,68,68,0.35)","icon":"🔴"},
    "MEDIUM": {"color":"#f59e0b","bg":"rgba(245,158,11,0.12)","border":"rgba(245,158,11,0.35)","icon":"🟡"},
    "LOW":    {"color":"#10b981","bg":"rgba(16,185,129,0.12)","border":"rgba(16,185,129,0.35)","icon":"🟢"},
}
SENTIMENT_COLOR = {
    "Very Negative":"#ef4444","Negative":"#f97316","Neutral":"#94a3b8","Positive":"#10b981"
}

def render_cards(issues, results):
    if not results: return ""
    cards = []
    for i, (iss, r) in enumerate(zip(issues, results)):
        p    = str(r.get("priority","MEDIUM")).upper()
        pm   = PRIORITY_META.get(p, PRIORITY_META["MEDIUM"])
        sc   = SENTIMENT_COLOR.get(r.get("sentiment","Neutral"), "#94a3b8")
        esc  = r.get("escalation", False)
        acts = r.get("actionables", [])

        esc_badge = f'<span style="background:rgba(239,68,68,0.15);border:1px solid rgba(239,68,68,0.4);color:#ef4444;padding:3px 10px;border-radius:99px;font-size:10px;font-weight:700;letter-spacing:0.5px">🚨 ESCALATE</span>' if esc else ""

        actionables_html = "".join(
            f'<div style="display:flex;align-items:flex-start;gap:10px;padding:8px 12px;background:rgba(99,102,241,0.06);border-radius:8px;margin-bottom:6px">'
            f'<span style="color:#6366f1;font-weight:700;flex-shrink:0;font-size:13px">→</span>'
            f'<span style="font-size:13px;color:#cbd5e1;line-height:1.4">{a}</span></div>'
            for a in acts
        )

        card = f"""
        <div style="background:#0f172a;border:1px solid #1e293b;border-radius:16px;padding:22px;margin-bottom:14px;
                    transition:border-color 0.2s;font-family:'Inter',sans-serif"
             onmouseover="this.style.borderColor='rgba(99,102,241,0.4)'"
             onmouseout="this.style.borderColor='#1e293b'">

          <!-- Header row -->
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;flex-wrap:wrap;gap:8px">
            <div style="display:flex;align-items:center;gap:10px">
              <span style="font-family:monospace;font-size:11px;color:#6366f1;background:rgba(99,102,241,0.15);
                           padding:3px 10px;border-radius:6px;font-weight:600">#{i+1}</span>
              <span style="font-size:12px;color:#475569">{r.get('department','General')}</span>
            </div>
            <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">
              <span style="background:{pm['bg']};border:1px solid {pm['border']};color:{pm['color']};
                           padding:4px 12px;border-radius:99px;font-size:11px;font-weight:700;letter-spacing:0.5px">
                {pm['icon']} {p}
              </span>
              <span style="background:rgba(148,163,184,0.08);border:1px solid rgba(148,163,184,0.15);
                           color:{sc};padding:4px 12px;border-radius:99px;font-size:11px;font-weight:600">
                {r.get('sentiment','Neutral')}
              </span>
              {esc_badge}
            </div>
          </div>

          <!-- Issue text -->
          <div style="background:rgba(255,255,255,0.03);border-left:3px solid #334155;border-radius:0 8px 8px 0;
                      padding:10px 14px;margin-bottom:16px;font-size:13px;color:#94a3b8;
                      line-height:1.6;font-family:monospace">
            {iss}
          </div>

          <!-- Chips -->
          <div style="display:flex;flex-wrap:wrap;gap:7px;margin-bottom:16px">
            <span style="background:rgba(99,102,241,0.12);border:1px solid rgba(99,102,241,0.3);
                         color:#a5b4fc;padding:4px 12px;border-radius:99px;font-size:11px;font-weight:600">
              🏷 {r.get('cue','')}
            </span>
            <span style="background:rgba(6,182,212,0.1);border:1px solid rgba(6,182,212,0.3);
                         color:#67e8f9;padding:4px 12px;border-radius:99px;font-size:11px;font-weight:600">
              ◈ {r.get('sub_cue','')}
            </span>
            <span style="background:rgba(139,92,246,0.1);border:1px solid rgba(139,92,246,0.3);
                         color:#c4b5fd;padding:4px 12px;border-radius:99px;font-size:11px;font-weight:600">
              ⚡ {r.get('issue_intent','')}
            </span>
          </div>

          <!-- 2-col grid -->
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px">
            <div style="background:rgba(255,255,255,0.02);border:1px solid #1e293b;border-radius:10px;padding:12px">
              <div style="font-size:9px;color:#475569;letter-spacing:1px;text-transform:uppercase;
                          margin-bottom:5px;font-weight:600">CUE</div>
              <div style="font-size:13px;color:#e2e8f0">{r.get('cue','')}</div>
            </div>
            <div style="background:rgba(255,255,255,0.02);border:1px solid #1e293b;border-radius:10px;padding:12px">
              <div style="font-size:9px;color:#475569;letter-spacing:1px;text-transform:uppercase;
                          margin-bottom:5px;font-weight:600">SUB CUE</div>
              <div style="font-size:13px;color:#e2e8f0">{r.get('sub_cue','')}</div>
            </div>
            <div style="background:rgba(255,255,255,0.02);border:1px solid #1e293b;border-radius:10px;padding:12px">
              <div style="font-size:9px;color:#475569;letter-spacing:1px;text-transform:uppercase;
                          margin-bottom:5px;font-weight:600">INTENT</div>
              <div style="font-size:13px;color:#e2e8f0">{r.get('issue_intent','')}</div>
            </div>
            <div style="background:rgba(255,255,255,0.02);border:1px solid #1e293b;border-radius:10px;padding:12px">
              <div style="font-size:9px;color:#475569;letter-spacing:1px;text-transform:uppercase;
                          margin-bottom:5px;font-weight:600">DEPARTMENT</div>
              <div style="font-size:13px;color:#e2e8f0">{r.get('department','')}</div>
            </div>
          </div>

          <!-- Actionables -->
          <div style="margin-bottom:14px">
            <div style="font-size:9px;color:#475569;letter-spacing:1px;text-transform:uppercase;
                        margin-bottom:8px;font-weight:600">RECOMMENDED ACTIONS</div>
            {actionables_html}
          </div>

          <!-- Summary -->
          <div style="background:linear-gradient(135deg,rgba(99,102,241,0.08),rgba(6,182,212,0.05));
                      border:1px solid rgba(99,102,241,0.15);border-radius:10px;padding:13px 15px">
            <div style="font-size:9px;color:#6366f1;letter-spacing:1px;text-transform:uppercase;
                        margin-bottom:6px;font-weight:600">SUMMARY</div>
            <div style="font-size:13px;color:#cbd5e1;line-height:1.6">{r.get('summary','')}</div>
          </div>
        </div>"""
        cards.append(card)

    return "\n".join(cards)


def render_report(issues, results):
    if not results:
        return "<p style='color:#475569;text-align:center;padding:60px;font-size:14px;font-family:Inter,sans-serif'>Run classification first.</p>"

    total = len(results)
    high  = sum(1 for r in results if r.get("priority","").upper()=="HIGH")
    med   = sum(1 for r in results if r.get("priority","").upper()=="MEDIUM")
    low   = sum(1 for r in results if r.get("priority","").upper()=="LOW")
    esc   = sum(1 for r in results if r.get("escalation"))

    from collections import Counter
    cue_counts = Counter(r.get("cue","Other") for r in results).most_common(7)
    mx = cue_counts[0][1] if cue_counts else 1

    bars = "".join(f"""
      <div style="margin-bottom:13px">
        <div style="display:flex;justify-content:space-between;margin-bottom:5px">
          <span style="font-size:12px;color:#cbd5e1">{c}</span>
          <span style="font-size:11px;color:#475569;font-family:monospace">{n}</span>
        </div>
        <div style="background:#1e293b;border-radius:99px;height:7px;overflow:hidden">
          <div style="width:{int(n/mx*100)}%;height:100%;border-radius:99px;
                      background:linear-gradient(90deg,#6366f1,#06b6d4);
                      transition:width 0.8s ease"></div>
        </div>
      </div>""" for c, n in cue_counts)

    stat_cards = "".join(
        f'<div style="background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:16px;text-align:center">'
        f'<div style="font-size:26px;font-weight:700;color:{col};font-family:Inter,sans-serif">{n}</div>'
        f'<div style="font-size:10px;color:#475569;margin-top:4px;text-transform:uppercase;letter-spacing:0.5px">{lbl}</div></div>'
        for n,col,lbl in [
            (total,"#06b6d4","Total"),
            (high,"#ef4444","High"),
            (med,"#f59e0b","Medium"),
            (low,"#10b981","Low"),
            (esc,"#ef4444","Escalations")
        ]
    )

    cards_html = render_cards(issues, results)

    return f"""
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
    <div style="font-family:'Inter',sans-serif;color:#e2e8f0;padding:4px 0">
      <!-- Banner -->
      <div style="display:flex;justify-content:space-between;align-items:center;
                  margin-bottom:22px;flex-wrap:wrap;gap:10px">
        <div>
          <div style="font-size:20px;font-weight:700;color:#f1f5f9">📊 Management Report</div>
          <div style="font-size:12px;color:#475569;margin-top:3px">
            Generated {datetime.now().strftime('%d %b %Y · %H:%M')} · Read-only view
          </div>
        </div>
        <div style="background:rgba(239,68,68,0.1);border:1px solid rgba(239,68,68,0.3);
                    border-radius:10px;padding:8px 16px;font-size:12px;color:#ef4444;font-weight:600">
          🚨 {esc} Escalation{'s' if esc!=1 else ''} Required
        </div>
      </div>

      <!-- Stats -->
      <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(100px,1fr));gap:10px;margin-bottom:22px">
        {stat_cards}
      </div>

      <!-- Cue chart -->
      <div style="background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:20px;margin-bottom:22px">
        <div style="font-size:11px;font-weight:600;color:#06b6d4;letter-spacing:1px;
                    text-transform:uppercase;margin-bottom:16px">Issue Category Breakdown</div>
        {bars}
      </div>

      <!-- All cards -->
      <div style="font-size:13px;font-weight:600;color:#64748b;letter-spacing:0.5px;
                  text-transform:uppercase;margin-bottom:14px">All Classified Issues</div>
      {cards_html}
    </div>"""


# ── CSV helpers ───────────────────────────────────────────
def to_df(issues, results):
    rows = []
    for i,(iss,r) in enumerate(zip(issues,results)):
        a = r.get("actionables",[])
        rows.append({"#":i+1,"Issue":iss,"CUE":r.get("cue",""),"SUB CUE":r.get("sub_cue",""),
                     "Intent":r.get("issue_intent",""),"Priority":r.get("priority",""),
                     "Sentiment":r.get("sentiment",""),"Department":r.get("department",""),
                     "Escalation":"YES" if r.get("escalation") else "No",
                     "Action 1":a[0] if len(a)>0 else "","Action 2":a[1] if len(a)>1 else "",
                     "Action 3":a[2] if len(a)>2 else "","Summary":r.get("summary","")})
    return pd.DataFrame(rows)

def save_csv(df):
    if df is None or df.empty: return None
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".csv", mode="w", encoding="utf-8")
    df.to_csv(tmp.name, index=False); return tmp.name


# ── HANDLERS ──────────────────────────────────────────────
def run_manual(text, key):
    key = (key or "").strip() or GROQ_API_KEY
    if not key or key == "YOUR_GROQ_API_KEY_HERE":
        return "", '<div class="st-err">❌ Enter your Groq API key above — free at console.groq.com</div>', None, []
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    if not lines:
        return "", '<div class="st-err">❌ Please enter at least one issue.</div>', None, []
    try:
        results = classify_all(lines, key)
        cards   = render_cards(lines, results)
        df      = to_df(lines, results)
        status  = f'<div class="st-ok">✅ {len(lines)} issue(s) classified successfully!</div>'
        return cards, status, df, results
    except Exception as e:
        return "", f'<div class="st-err">❌ {e}</div>', None, []

def run_csv(file, col, key):
    key = (key or "").strip() or GROQ_API_KEY
    if not key or key == "YOUR_GROQ_API_KEY_HERE":
        return "", '<div class="st-err">❌ Enter your Groq API key above.</div>', None, None, []
    if file is None:
        return "", '<div class="st-err">❌ Upload a CSV file first.</div>', None, None, []
    try:
        df_in = pd.read_csv(file, encoding="utf-8", errors="replace")
    except:
        return "", '<div class="st-err">❌ Could not read CSV.</div>', None, None, []
    if col not in df_in.columns: col = df_in.columns[0]
    issues = [s.strip() for s in df_in[col].dropna().astype(str).tolist() if s.strip() and s.lower()!="nan"]
    if not issues:
        return "", f'<div class="st-err">❌ No text in column "{col}".</div>', None, None, []
    try:
        results = classify_all(issues, key)
        cards   = render_cards(issues, results)
        df      = to_df(issues, results)
        path    = save_csv(df)
        status  = f'<div class="st-ok">✅ {len(issues)} rows classified!</div>'
        return cards, status, path, df, results
    except Exception as e:
        return "", f'<div class="st-err">❌ {e}</div>', None, None, []

def update_cols(file):
    if file is None: return gr.Dropdown(choices=[], value=None)
    try:
        cols = pd.read_csv(file, nrows=0).columns.tolist()
        return gr.Dropdown(choices=cols, value=cols[0] if cols else None)
    except:
        return gr.Dropdown(choices=[], value=None)

def do_report(issues_state, results_state):
    return render_report(issues_state or [], results_state or [])

def do_export(df):
    return save_csv(df)


# ── CSS ───────────────────────────────────────────────────
CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

/* ── Reset & base ── */
*, *::before, *::after { box-sizing: border-box; }
html, body { background: #020617 !important; }

.gradio-container {
    background: #020617 !important;
    color: #e2e8f0 !important;
    font-family: 'Inter', sans-serif !important;
    max-width: 980px !important;
    margin: 0 auto !important;
}

/* ── Animated background gradient ── */
.gradio-container::before {
    content: '';
    position: fixed; inset: 0; z-index: -1;
    background:
        radial-gradient(ellipse 80% 50% at 10% 20%, rgba(99,102,241,0.07) 0%, transparent 60%),
        radial-gradient(ellipse 60% 40% at 90% 80%, rgba(6,182,212,0.05) 0%, transparent 60%),
        #020617;
}

/* ── Tabs ── */
.tab-nav {
    background: #0f172a !important;
    border: 1px solid #1e293b !important;
    border-radius: 14px !important;
    padding: 5px !important;
    gap: 3px !important;
}
.tab-nav button {
    border-radius: 9px !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 500 !important;
    font-size: 13px !important;
    color: #64748b !important;
    border: none !important;
    background: transparent !important;
    padding: 10px 18px !important;
    transition: all 0.2s ease !important;
    letter-spacing: 0.1px !important;
}
.tab-nav button.selected {
    background: #6366f1 !important;
    color: #ffffff !important;
    font-weight: 600 !important;
    box-shadow: 0 2px 14px rgba(99,102,241,0.4) !important;
}
.tab-nav button:hover:not(.selected) {
    background: #1e293b !important;
    color: #e2e8f0 !important;
}

/* ── ALL text inputs — force dark + bright text ── */
.gr-textbox textarea,
.gr-textbox input,
textarea, input[type=text], input[type=password] {
    background: #0f172a !important;
    background-color: #0f172a !important;
    border: 1px solid #334155 !important;
    border-radius: 10px !important;
    color: #f1f5f9 !important;
    -webkit-text-fill-color: #f1f5f9 !important;
    caret-color: #6366f1 !important;
    font-family: 'Inter', sans-serif !important;
    font-size: 14px !important;
    line-height: 1.7 !important;
    padding: 12px 14px !important;
    transition: border-color 0.2s, box-shadow 0.2s !important;
}
textarea:focus, input:focus {
    border-color: #6366f1 !important;
    box-shadow: 0 0 0 3px rgba(99,102,241,0.15) !important;
    outline: none !important;
}
textarea::placeholder, input::placeholder {
    color: #334155 !important;
    -webkit-text-fill-color: #334155 !important;
}

/* ── Labels ── */
label span, .block > label > span, .gr-form label > span {
    color: #64748b !important;
    font-size: 11px !important;
    font-weight: 600 !important;
    letter-spacing: 0.6px !important;
    text-transform: uppercase !important;
    font-family: 'Inter', sans-serif !important;
}

/* ── Buttons ── */
.btn-main {
    background: linear-gradient(135deg, #6366f1, #4f46e5) !important;
    border: none !important;
    border-radius: 11px !important;
    color: #ffffff !important;
    font-weight: 600 !important;
    font-size: 14px !important;
    letter-spacing: 0.2px !important;
    box-shadow: 0 4px 20px rgba(99,102,241,0.35) !important;
    transition: all 0.25s ease !important;
    width: 100% !important;
    padding: 13px !important;
}
.btn-main:hover:not(:disabled) {
    background: linear-gradient(135deg, #4f46e5, #4338ca) !important;
    box-shadow: 0 6px 28px rgba(99,102,241,0.5) !important;
    transform: translateY(-2px) !important;
}
.btn-main:active { transform: translateY(0) !important; }

.btn-sec {
    background: #0f172a !important;
    border: 1px solid #334155 !important;
    border-radius: 10px !important;
    color: #94a3b8 !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    transition: all 0.2s !important;
}
.btn-sec:hover { border-color: #6366f1 !important; color: #a5b4fc !important; background: rgba(99,102,241,0.06) !important; }

.btn-green {
    background: linear-gradient(135deg, #059669, #047857) !important;
    border: none !important;
    border-radius: 10px !important;
    color: #fff !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    box-shadow: 0 4px 16px rgba(5,150,105,0.3) !important;
    transition: all 0.2s !important;
}
.btn-green:hover { transform: translateY(-1px) !important; box-shadow: 0 6px 20px rgba(5,150,105,0.4) !important; }

/* ── Status messages ── */
.st-ok {
    background: rgba(16,185,129,0.1) !important;
    border: 1px solid rgba(16,185,129,0.3) !important;
    border-radius: 10px !important;
    color: #34d399 !important;
    padding: 11px 16px !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    font-family: 'Inter', sans-serif !important;
}
.st-err {
    background: rgba(239,68,68,0.1) !important;
    border: 1px solid rgba(239,68,68,0.3) !important;
    border-radius: 10px !important;
    color: #f87171 !important;
    padding: 11px 16px !important;
    font-size: 13px !important;
    font-family: 'Inter', sans-serif !important;
}

/* ── Cards output area ── */
.cards-out { background: transparent !important; border: none !important; }
.cards-out > div { background: transparent !important; }

/* ── Accordion ── */
details, .gr-accordion {
    background: #0f172a !important;
    border: 1px solid #1e293b !important;
    border-radius: 12px !important;
    overflow: hidden !important;
    margin-bottom: 18px !important;
}
details summary {
    color: #94a3b8 !important;
    font-size: 13px !important;
    font-weight: 600 !important;
    padding: 14px 18px !important;
    cursor: pointer !important;
    font-family: 'Inter', sans-serif !important;
    letter-spacing: 0.2px !important;
    list-style: none !important;
}

/* ── File upload ── */
.gr-file-upload, .upload-button, [data-testid="file-upload"] {
    background: #0f172a !important;
    border: 2px dashed #334155 !important;
    border-radius: 12px !important;
    color: #64748b !important;
    transition: all 0.2s !important;
}
.gr-file-upload:hover { border-color: #6366f1 !important; background: rgba(99,102,241,0.04) !important; }

/* ── Dropdown ── */
select {
    background: #0f172a !important;
    border: 1px solid #334155 !important;
    border-radius: 10px !important;
    color: #f1f5f9 !important;
    font-size: 13px !important;
    font-family: 'Inter', sans-serif !important;
    padding: 10px 12px !important;
}

/* ── Info / helper text ── */
.gr-info, span.info { color: #475569 !important; font-size: 11px !important; }

/* ── Scrollbar ── */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: #0f172a; }
::-webkit-scrollbar-thumb { background: #334155; border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: #6366f1; }

/* ── Section separators ── */
.section-gap { height: 10px; }
"""

HEADER = """
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<div style="
  text-align:center;
  padding:44px 20px 32px;
  margin-bottom:24px;
  background:linear-gradient(180deg,rgba(99,102,241,0.06) 0%,transparent 100%);
  border-bottom:1px solid #1e293b;
  font-family:'Inter',sans-serif;
  position:relative;
  overflow:hidden;
">
  <!-- Subtle grid lines -->
  <div style="position:absolute;inset:0;background-image:linear-gradient(rgba(99,102,241,0.04) 1px,transparent 1px),linear-gradient(90deg,rgba(99,102,241,0.04) 1px,transparent 1px);background-size:40px 40px;pointer-events:none"></div>

  <div style="position:relative">
    <div style="display:inline-flex;align-items:center;gap:8px;
                background:rgba(99,102,241,0.1);border:1px solid rgba(99,102,241,0.25);
                border-radius:99px;padding:5px 16px;font-size:11px;font-weight:600;
                color:#a5b4fc;letter-spacing:1.2px;margin-bottom:20px">
      ⚡ LLAMA-3.3-70B &nbsp;·&nbsp; GPT-4 LEVEL &nbsp;·&nbsp; FREE API
    </div>
    <h1 style="font-size:clamp(24px,4.5vw,40px);font-weight:800;color:#f1f5f9;
               letter-spacing:-0.8px;line-height:1.1;margin:0 0 12px 0">
      Employee Issue Classifier <span style="background:linear-gradient(135deg,#6366f1,#06b6d4);-webkit-background-clip:text;-webkit-text-fill-color:transparent">AI</span>
    </h1>
    <p style="color:#64748b;font-size:14px;max-width:500px;margin:0 auto;line-height:1.6">
      Automatically classify CUE &nbsp;·&nbsp; SUB CUE &nbsp;·&nbsp; Intent &nbsp;·&nbsp; Priority &nbsp;·&nbsp; Actionables &nbsp;·&nbsp; Summary
    </p>
  </div>
</div>
"""

KEY_HTML = """
<div style="font-family:'Inter',sans-serif;padding:6px 4px 10px">
  <div style="font-size:13px;color:#64748b;line-height:1.8;margin-bottom:10px">
    1. Go to <a href="https://console.groq.com" target="_blank"
       style="color:#6366f1;font-weight:600;text-decoration:none">console.groq.com</a>
    &nbsp;→ Sign Up (free) → <strong style="color:#94a3b8">API Keys</strong>
    → <strong style="color:#94a3b8">Create API Key</strong> → Copy
    &nbsp;&nbsp;|&nbsp;&nbsp;
    Uses <strong style="color:#e2e8f0">Llama-3.3-70b</strong> — equals GPT-4, no credit card needed
  </div>
</div>
"""

SHARE_HTML = """
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<div style="font-family:'Inter',sans-serif;padding:4px 0;display:flex;flex-direction:column;gap:12px">

  <div style="background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:22px">
    <div style="font-size:10px;font-weight:700;color:#6366f1;text-transform:uppercase;letter-spacing:1px;margin-bottom:10px">Method 1 — Auto Live Link (72 hours)</div>
    <div style="font-size:13px;color:#94a3b8;line-height:1.9">
      When you run the app, your terminal prints a public link:<br>
      <code style="color:#a5b4fc;background:rgba(99,102,241,0.1);padding:3px 9px;border-radius:5px;font-size:12px">
        Running on public URL: https://xxxxxxxx.gradio.live
      </code><br>
      Copy and send to management via email / WhatsApp / Slack.
    </div>
  </div>

  <div style="background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:22px">
    <div style="font-size:10px;font-weight:700;color:#6366f1;text-transform:uppercase;letter-spacing:1px;margin-bottom:10px">Method 2 — Download CSV → Send by Email</div>
    <div style="font-size:13px;color:#94a3b8;line-height:1.8">
      Classify issues → click <strong style="color:#e2e8f0">Download CSV</strong>
      → open in Excel or Google Sheets → share via email
    </div>
  </div>

  <div style="background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:22px">
    <div style="font-size:10px;font-weight:700;color:#6366f1;text-transform:uppercase;letter-spacing:1px;margin-bottom:10px">Method 3 — Permanent URL on Hugging Face (Free)</div>
    <div style="font-size:13px;color:#94a3b8;line-height:2">
      1. <a href="https://huggingface.co/new-space" target="_blank"
            style="color:#6366f1;font-weight:600;text-decoration:none">huggingface.co/new-space</a>
         → SDK: Gradio<br>
      2. Upload this file as <code style="color:#a5b4fc">app.py</code><br>
      3. Add <code style="color:#a5b4fc">GROQ_API_KEY</code> as a Space Secret<br>
      4. Permanent URL: <code style="color:#a5b4fc">username.hf.space/your-space-name</code>
    </div>
  </div>
</div>
"""

# ── GRADIO APP ────────────────────────────────────────────
def create_app():
    with gr.Blocks(
        css=CSS,
        title="IssueAI Classifier",
        theme=gr.themes.Base(
            primary_hue="indigo",
            neutral_hue="slate",
            font=[gr.themes.GoogleFont("Inter"), "sans-serif"]
        )
    ) as demo:

        # State
        issues_state  = gr.State([])
        results_state = gr.State([])
        df_state      = gr.State(None)

        gr.HTML(HEADER)

        # API key
        with gr.Accordion("🔑  API Key Setup", open=True):
            gr.HTML(KEY_HTML)
            api_key = gr.Textbox(
                show_label=False, container=False,
                placeholder="Paste your Groq API key here — gsk_xxxxxxxxxxxxxxxxxxxx",
                type="password"
            )

        # Tabs
        with gr.Tabs(elem_classes="tab-nav"):

            # ── Manual Entry ──
            with gr.Tab("✏️  Manual Entry"):
                gr.HTML('<div class="section-gap"></div>')
                issues_box = gr.Textbox(
                    label="Employee Issues — one issue per line",
                    placeholder="My manager takes credit for my work and dismisses my ideas in meetings.\nI haven't received my salary hike for 6 months despite follow-ups.\nOffice AC broken for 3 weeks, HR not responding.\nI feel completely burned out working 70-hour weeks with no support.",
                    lines=8,
                )
                classify_btn = gr.Button("⚡  Classify Issues with AI", elem_classes="btn-main", size="lg")
                status1 = gr.HTML()
                gr.HTML('<div class="section-gap"></div>')

                # Results as HTML cards (not dataframe — avoids white table bug)
                cards1 = gr.HTML(elem_classes="cards-out")

                with gr.Row():
                    dl1_btn  = gr.Button("⬇  Download Results as CSV", elem_classes="btn-green", size="sm")
                dl1_file = gr.File(label="CSV Download")

            # ── CSV Upload ──
            with gr.Tab("📂  CSV Upload"):
                gr.HTML('<div class="section-gap"></div>')
                with gr.Row(equal_height=True):
                    with gr.Column(scale=2):
                        csv_upload = gr.File(label="Upload your CSV file", file_types=[".csv"], type="filepath")
                    with gr.Column(scale=1):
                        col_drop = gr.Dropdown(label="Issue Column", choices=[], interactive=True,
                                               info="Select the column that contains issue descriptions")
                csv_btn = gr.Button("⚡  Classify All Rows with AI", elem_classes="btn-main", size="lg")
                status2 = gr.HTML()
                gr.HTML('<div class="section-gap"></div>')
                cards2   = gr.HTML(elem_classes="cards-out")
                dl2_file = gr.File(label="⬇  Download Classified CSV")

            # ── Management Report ──
            with gr.Tab("📊  Management Report"):
                gr.HTML('<div class="section-gap"></div>')
                refresh_btn = gr.Button("🔄  Generate / Refresh Report", elem_classes="btn-sec", size="sm")
                gr.HTML('<div class="section-gap"></div>')
                report_out = gr.HTML(
                    '<p style="color:#475569;text-align:center;padding:60px;font-size:14px;font-family:Inter,sans-serif">'
                    'Run a classification first, then click Generate Report.</p>'
                )

            # ── Share ──
            with gr.Tab("🔗  Share with Management"):
                gr.HTML(SHARE_HTML)

        # ── Events ──

        def handle_manual(text, key):
            cards, status, df, results = run_manual(text, key)
            issues = [l.strip() for l in text.strip().splitlines() if l.strip()]
            return cards, status, df, issues, results

        classify_btn.click(
            fn=handle_manual,
            inputs=[issues_box, api_key],
            outputs=[cards1, status1, df_state, issues_state, results_state]
        )
        dl1_btn.click(fn=do_export, inputs=[df_state], outputs=[dl1_file])

        csv_upload.change(fn=update_cols, inputs=[csv_upload], outputs=[col_drop])

        def handle_csv(file, col, key):
            cards, status, path, df, results = run_csv(file, col, key)
            issues = []
            if file and col:
                try:
                    df_in = pd.read_csv(file, nrows=0)
                    if col in df_in.columns:
                        issues = pd.read_csv(file)[col].dropna().astype(str).str.strip().tolist()
                except: pass
            return cards, status, path, df, issues, results

        csv_btn.click(
            fn=handle_csv,
            inputs=[csv_upload, col_drop, api_key],
            outputs=[cards2, status2, dl2_file, df_state, issues_state, results_state]
        )

        refresh_btn.click(
            fn=do_report,
            inputs=[issues_state, results_state],
            outputs=[report_out]
        )

    return demo


if __name__ == "__main__":
    print("\n" + "─"*52)
    print("  🚀  IssueAI Classifier — Starting up...")
    print("  📍  Local:   http://localhost:7860")
    print("  🌐  Public:  printed below  ← share this with management")
    print("─"*52 + "\n")
    create_app().launch(share=True, server_name="0.0.0.0", server_port=7860, inbrowser=True)