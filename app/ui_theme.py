"""WealthNest-aligned 3D UI theme, hero verification stage, and batch vault components."""
from __future__ import annotations

import html
import streamlit as st

from statement_guard.models import Status

_CSS = """<style>
:root{
  --wn-obsidian:#140C08;
  --wn-espresso:#24150E;
  --wn-gold:#D4A853;
  --wn-gold-soft:#F3D89B;
  --wn-ivory:#FAF8F4;
  --wn-border:#E6E0D4;
  --wn-emerald:#12805C;
  --wn-crimson:#B42318;
  --wn-amber:#B56B00;
}
.stApp{background:radial-gradient(1200px 520px at 78% -8%,rgba(212,168,83,0.10),transparent 65%),var(--wn-ivory);}
[data-testid="stSidebar"]{
  background:linear-gradient(180deg,#120B07 0%,#1E120B 100%) !important;
  border-right:1px solid rgba(212,168,83,0.22);
}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2,[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] label,[data-testid="stSidebar"] p,[data-testid="stSidebar"] span{
  color:#F4EFE6 !important;
}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{color:#C8BCA8 !important;}
[data-testid="stSidebar"] button[kind="secondary"]{
  background:rgba(255,255,255,0.05) !important;
  border:1px solid rgba(212,168,83,0.28) !important;
  color:#F5EFE4 !important;
  border-radius:10px !important;
  transition:transform .22s cubic-bezier(.22,1,.36,1),border-color .22s ease,background .22s ease !important;
}
[data-testid="stSidebar"] button[kind="secondary"]:hover{
  transform:translateX(3px);
  border-color:var(--wn-gold) !important;
  background:rgba(212,168,83,0.14) !important;
}
[data-testid="stSidebar"] button[kind="primary"]{
  background:linear-gradient(135deg,#D4A853 0%,#B8842E 100%) !important;
  color:#140C08 !important;
  border:none !important;
  font-weight:700 !important;
  border-radius:10px !important;
  box-shadow:0 6px 18px rgba(212,168,83,0.28) !important;
  transition:transform .22s cubic-bezier(.22,1,.36,1),box-shadow .22s ease !important;
}
[data-testid="stSidebar"] button[kind="primary"] p{color:#140C08 !important;font-weight:700 !important;}
[data-testid="stSidebar"] button[kind="primary"]:hover{
  transform:translateY(-2px);
  box-shadow:0 10px 24px rgba(212,168,83,0.40) !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] > div{
  background:#FFFFFF !important;
  border-color:rgba(212,168,83,0.45) !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] span,
[data-testid="stSidebar"] [data-baseweb="select"] div{
  color:#140C08 !important;
}
[data-testid="stSidebar"] [data-testid="stTooltipHoverTarget"] svg,
[data-testid="stSidebar"] [data-testid="stTooltipIcon"] svg{
  fill:#D4A853 !important;stroke:#D4A853 !important;color:#D4A853 !important;opacity:0.9 !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]{
  background:rgba(255,255,255,0.06) !important;
  border:1px dashed rgba(212,168,83,0.48) !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] small,
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] span{
  color:#DDD2C0 !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button,
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button span,
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button p,
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button div,
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button svg{
  color:#140C08 !important;fill:#140C08 !important;stroke:#140C08 !important;font-weight:700 !important;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button{
  background:linear-gradient(135deg,#F3D89B 0%,#D4A853 100%) !important;border:none !important;
}
[data-testid="stMetric"]{
  background:#FFFFFF;
  border:1px solid var(--wn-border);
  border-radius:14px;
  padding:14px 16px;
  box-shadow:0 4px 14px rgba(20,12,8,0.04);
  transform-style:preserve-3d;
  transition:transform .28s cubic-bezier(.22,1,.36,1),box-shadow .28s ease,border-color .28s ease;
}
[data-testid="stMetric"]:hover{
  transform:perspective(900px) translateY(-3px) rotateX(2deg);
  box-shadow:0 12px 26px rgba(20,12,8,0.09);
  border-color:rgba(212,168,83,0.65);
}
[data-testid="stMetricValue"]{font-size:1.52rem !important;font-variant-numeric:tabular-nums;font-weight:750;}
[data-testid="stVerticalBlockBorderWrapper"]{
  background:#FFFFFF;
  border-radius:14px !important;
  border-color:var(--wn-border) !important;
  box-shadow:0 6px 20px rgba(20,12,8,0.05);
  transition:transform .28s cubic-bezier(.22,1,.36,1),box-shadow .28s ease;
}
[data-testid="stVerticalBlockBorderWrapper"]:hover{
  box-shadow:0 12px 28px rgba(20,12,8,0.09);
}
[data-testid="stTabs"] [role="tablist"]{gap:8px;}
[data-testid="stTabs"] button[role="tab"]{
  border-radius:10px 10px 0 0;
  padding:8px 16px;
  font-weight:600;
}
.sg-hero{
  position:relative;
  overflow:hidden;
  border-radius:18px;
  padding:26px 28px;
  margin:4px 0 18px;
  background:radial-gradient(640px 260px at 88% 18%,rgba(212,168,83,0.22),transparent 65%),
             linear-gradient(135deg,#130B07 0%,#26160E 65%,#170D08 100%);
  border:1px solid rgba(212,168,83,0.34);
  box-shadow:0 20px 44px rgba(20,12,8,0.18);
  color:#F8F4EC;
  perspective:1100px;
}
.sg-hero-grid{display:flex;align-items:center;justify-content:space-between;gap:26px;flex-wrap:wrap;}
.sg-hero-copy{flex:1.45;min-width:290px;}
.sg-kicker{font-size:11.5px;letter-spacing:1.8px;text-transform:uppercase;color:var(--wn-gold-soft);font-weight:700;margin-bottom:8px;}
.sg-title{font-size:28px;line-height:1.18;font-weight:780;margin:0 0 10px;color:#FFFFFF;}
.sg-sub{font-size:15px;line-height:1.5;color:#DDD2C0;margin:0 0 16px;max-width:620px;}
.sg-pills{display:flex;flex-wrap:wrap;gap:8px;}
.sg-pill{
  font-size:12.5px;font-weight:650;padding:5px 11px;border-radius:999px;
  background:rgba(212,168,83,0.14);border:1px solid rgba(212,168,83,0.38);color:var(--wn-gold-soft);
}
.sg-stage3d{
  flex:1;min-width:280px;display:flex;justify-content:center;align-items:center;perspective:1000px;
}
.sg-card3d{
  width:100%;max-width:340px;padding:18px 18px 16px;border-radius:16px;
  background:linear-gradient(160deg,rgba(255,255,255,0.11),rgba(255,255,255,0.03));
  border:1px solid rgba(243,216,155,0.32);
  box-shadow:0 24px 40px rgba(0,0,0,0.38),inset 0 1px 0 rgba(255,255,255,0.18);
  backdrop-filter:blur(8px);
  transform-style:preserve-3d;
  animation:sgFloat3d 6s ease-in-out infinite;
}
@keyframes sgFloat3d{
  0%,100%{transform:rotateY(-8deg) rotateX(5deg) translateY(0px);}
  50%{transform:rotateY(6deg) rotateX(-3deg) translateY(-6px);}
}
.sg-card3d-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;transform:translateZ(18px);}
.sg-badge-live{font-size:11px;font-weight:700;padding:3px 9px;border-radius:999px;background:rgba(18,128,92,0.28);border:1px solid #35C48B;color:#9CF2CB;}
.sg-node-row{display:flex;flex-direction:column;gap:8px;transform:translateZ(12px);}
.sg-node{
  display:flex;justify-content:space-between;align-items:center;padding:8px 11px;border-radius:10px;
  background:rgba(16,10,7,0.68);border:1px solid rgba(255,255,255,0.10);font-size:12.5px;
}
.sg-node strong{color:#FFF;}
.sg-node span{color:#D4A853;font-family:Consolas,monospace;font-size:11.5px;}
.sg-pulse-bar{height:3px;border-radius:999px;background:rgba(255,255,255,0.10);overflow:hidden;margin-top:12px;}
.sg-pulse-bar i{
  display:block;height:100%;width:45%;
  background:linear-gradient(90deg,transparent,var(--wn-gold-soft),transparent);
  animation:sgScan 2.2s linear infinite;
}
@keyframes sgScan{0%{transform:translateX(-110%);}100%{transform:translateX(260%);}}
.sg-strip{
  display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:10px 0 14px;perspective:900px;
}
.sg-step{
  padding:10px 12px;border-radius:12px;background:#FFFFFF;border:1px solid var(--wn-border);
  box-shadow:0 4px 12px rgba(20,12,8,0.04);
  transition:transform .24s cubic-bezier(.22,1,.36,1),box-shadow .24s ease;
}
.sg-step:hover{transform:translateY(-2px) rotateX(2deg);box-shadow:0 8px 18px rgba(20,12,8,0.08);}
.sg-step.ok{border-color:#84D3B4;background:linear-gradient(180deg,#F5FBF8,#FFFFFF);}
.sg-step.warn{border-color:#F0C36D;background:linear-gradient(180deg,#FFFBF2,#FFFFFF);}
.sg-step.bad{border-color:#F09A94;background:linear-gradient(180deg,#FFF5F4,#FFFFFF);}
.sg-step.muted{opacity:0.72;background:#F7F5F0;}
.sg-step-k{font-size:11px;text-transform:uppercase;letter-spacing:0.9px;color:#6E675C;font-weight:700;}
.sg-step-v{font-size:13.5px;font-weight:700;color:#140C08;margin-top:2px;}
.sg-vault{
  border-radius:16px;padding:18px 22px;margin:6px 0 14px;
  background:linear-gradient(135deg,#140C08 0%,#24150E 100%);
  border:1px solid rgba(212,168,83,0.35);color:#FAF6EE;
  box-shadow:0 14px 30px rgba(20,12,8,0.14);
}
.sg-vault-top{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:12px;}
.sg-vault-title{font-size:13px;text-transform:uppercase;letter-spacing:1.3px;color:var(--wn-gold-soft);font-weight:700;}
.sg-vault-note{font-size:13px;color:#D6CBB8;}
@media (max-width:860px){.sg-strip{grid-template-columns:repeat(2,minmax(0,1fr));}}
</style>"""


def inject_theme() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def render_landing_hero() -> None:
    html_block = (
        '<div class="sg-hero">'
        '<div class="sg-hero-grid">'
        '<div class="sg-hero-copy">'
        '<div class="sg-kicker">Student prototype for the WealthNest case challenge · not a WealthNest product</div>'
        '<div class="sg-title">Balancing is not the same as being right.</div>'
        '<p class="sg-sub">Statement Guard compares a bank statement&rsquo;s amounts and balances with its own arithmetic before anything is imported. When they disagree, it holds the file, shows the line and never picks the answer. Some errors, such as a wrong date that stays in order, it cannot see.</p>'
        '<div class="sg-pills">'
        '<span class="sg-pill">Synthetic files only</span>'
        '<span class="sg-pill">Checks held 68 of 68 wrong readings</span>'
        '<span class="sg-pill">87 / 100 read correctly in the locked test</span>'
        '</div>'
        '</div>'
        '<div class="sg-stage3d">'
        '<div class="sg-card3d">'
        '<div class="sg-card3d-head">'
        '<span style="font-size:12px;font-weight:700;letter-spacing:1px;color:#F3D89B;">STATEMENT GUARD GATE</span>'
        '<span class="sg-badge-live">ACTIVE</span>'
        '</div>'
        '<div class="sg-node-row">'
        '<div class="sg-node"><strong>1 · PDF Geometry</strong><span>PyMuPDF coords</span></div>'
        '<div class="sg-node"><strong>2 · Balance Chain</strong><span>Decimal exact</span></div>'
        '<div class="sg-node"><strong>3 · Evidence Repair</strong><span>2-sided confirm</span></div>'
        '<div class="sg-node"><strong>4 · Record Gate</strong><span>Ready / Held</span></div>'
        '</div>'
        '<div class="sg-pulse-bar"><i></i></div>'
        '</div>'
        '</div>'
        '</div>'
        '</div>'
    )
    st.markdown(html_block, unsafe_allow_html=True)


def render_stage_strip(stmt) -> None:
    unchecked = stmt.mode in ("baseline", "naive")
    if stmt.status == Status.UNSUPPORTED:
        steps = [
            ("1 · Read", "Failed safe", "bad"),
            ("2 · Check", "Skipped (scan/corrupt)", "muted"),
            ("3 · Repair", "No guessing", "muted"),
            ("4 · Gate", "UNSUPPORTED", "bad"),
        ]
    elif unchecked:
        steps = [
            ("1 · Read", f"{len(stmt.txns)} rows parsed", "warn"),
            ("2 · Check", "Bypassed", "bad"),
            ("3 · Repair", "None", "muted"),
            ("4 · Gate", "Unverified import", "warn"),
        ]
    else:
        n_err = len(stmt.errors())
        s2_cls = "ok" if n_err == 0 else "bad"
        s2_val = f"All passed ({stmt.verification_level})" if n_err == 0 else f"{n_err} check(s) failed"
        if stmt.repairs:
            s3_cls, s3_val = "warn", f"{len(stmt.repairs)} confirmed repair(s)"
        elif stmt.reviewer_edits:
            s3_cls, s3_val = "ok", "Record-verified edit"
        else:
            s3_cls, s3_val = "ok", "No repair needed"
        if stmt.importable:
            s4_cls, s4_val = ("ok" if stmt.status == Status.READY else "warn"), stmt.status.value
        else:
            s4_cls, s4_val = "bad", "HELD (blocked)"
        steps = [
            ("1 · Read", f"{len(stmt.txns)} rows · {stmt.runtime_ms:.0f} ms", "ok"),
            ("2 · Check", s2_val, s2_cls),
            ("3 · Repair", s3_val, s3_cls),
            ("4 · Gate", s4_val, s4_cls),
        ]

    cells = "".join(
        f'<div class="sg-step {cls}"><div class="sg-step-k">{html.escape(k)}</div>'
        f'<div class="sg-step-v">{html.escape(v)}</div></div>'
        for k, v, cls in steps
    )
    st.markdown(f'<div class="sg-strip">{cells}</div>', unsafe_allow_html=True)


def render_batch_vault_header(ready_count: int, total_count: int) -> None:
    st.markdown(
        '<div class="sg-vault">'
        '<div class="sg-vault-top">'
        '<div class="sg-vault-title">Family Net Worth Protection Vault</div>'
        f'<div class="sg-vault-note">{ready_count} of {total_count} statements verified ready · held statements are quarantined from Family Net Worth</div>'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )
