"""Build an offline landing-page design preview from the merged app stylesheet.

No application JavaScript, network requests, or assessment calls are included.
"""
from pathlib import Path
import re

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "20261130_landing-page-preview"
OUT.mkdir(parents=True, exist_ok=True)
source = BeautifulSoup((ROOT / "index.html").read_text(encoding="utf-8"), "html.parser")


def fragment(html):
    return BeautifulSoup(html, "html.parser")


top = source.select_one(".top-bar")
for node in top.select(".top-bar-wordmark,.top-bar-divider,.top-bar-unit"):
    node.decompose()
top.select_one(".top-bar-left").append(fragment("""
<div class="brand-copy"><h1>FCV <strong>Project Screener</strong></h1>
<p>A product of the WBG FCV Group's Research, Evidence, and Diagnostics (RED) team</p></div>
"""))

hero = source.select_one("#landing-hero")
hero.h1.decompose()
hero.select_one(".hero-top-row > div > p").decompose()
hero.select_one(".hero-sub").string = (
    "The FCV Project Screener reviews WBG appraisal and design-stage documents for fragility, "
    "conflict, and violence (FCV) dynamics. Drawing on core WBG guidance, it offers tailored "
    "recommendations to strengthen FCV sensitivity and responsiveness."
)
hero.select(".hero-trust-item")[-1].select_one("span").string = (
    "LLM-assisted advisory: a first pass for supplementary input only, "
    "not a replacement for expert analysis."
)

main = source.select_one("main")
main.select_one("#analysis-panel").decompose()
scope = main.select_one(".card-scope-bar")
scope.clear()
scope.append(fragment("""
<div class="card-scope-text"><h2>Supported documents</h2>
<p>Appraisal and design-stage documents from both the legacy and new operating-model processes, across World Bank lending instruments (IPF, DPF/DPO, and PforR), including MPA and regional operations. Additional Financing and Restructuring documents are also supported.</p></div>
<span class="card-soon-pill">Mid-term and project-completion assessments coming soon</span>
"""))

zones = main.select_one(".upload-zones")
primary, country, package = zones.select(":scope > .zone-wrap")
zones.clear()
for zone, title, text in [
    (primary, "Primary project document", "Upload one document to anchor the assessment (PCN, PID, PAD, Project Paper, Program Paper, or Program Document). New-model documents may be prepared for Technical Design, Implementation Readiness, or One Review. Maximum 1 document."),
    (package, "Supporting project package", "Upload wider project-package documents to ground the assessment (ESRS, ESCP, SEP, SORT, PPSD, policy or DLI matrix, or technical assessments). Read for key signals, not assessed in full. Up to 10 documents."),
    (country, "Wider country and FCV context", "Where available, upload the latest CPF, RRA, SCD, or other useful background documents. Maximum 3 documents. Web search will gather supplementary information whether or not you upload country documents."),
]:
    label = zone.select_one(".zone-lbl")
    label.clear()
    label.string = title
    zone.select_one(".zone-hint").string = text
    hint = zone.select_one(".zone-hint")
    upload = zone.select_one("input[type=file]")
    upload["aria-label"] = title
    upload["aria-describedby"] = hint["id"]
    zone.select_one(".browse-btn")["aria-label"] = "Browse files for " + title.lower()
    zones.append(zone)

lens = main.select_one("#lens-selector")
lens.attrs.pop("style", None)
lens.clear()
lens.append(fragment("""
<div class="lens-intro"><h2>Sector lens <span>(optional)</span></h2>
<p>Add a dedicated sectoral analysis for a deeper look at a selected sector or theme.</p></div>
<div class="lens-options"><button type="button" class="lens-option" id="climate-lens" aria-pressed="false">Climate &amp; FCV lens</button>
<span class="card-soon-pill">More sector lenses coming soon</span></div>
"""))

# Keep the real optional-settings layout and choices, with local-only controls.
for node in main.select(".info-tip"):
    node.decompose()
for node in main.select(".context-chips,#pq-confirm,#debug-log"):
    node.decompose()
main.select_one(".context-box-hint").string = "Add peer-review comments, an FCV issue to focus on, or recent country developments that should shape the assessment."
main.select_one("#user-context")["placeholder"] = "Add context or questions for the assessment"
main.select_one("#instrument-choice option").string = "Auto-detect from the document"
main.select_one("#start-btn")["disabled"] = ""
main.select_one("#start-btn")["title"] = "Design preview only. Assessment runs are unavailable."
main.select_one(".upload-foot").insert_before(fragment("<p class='file-format-note'>PDF, DOCX, PPTX, TXT, or MD. File limits apply separately to each upload group.</p>"))

footer = source.select_one(".page-footer")
footer.clear()
footer.append(fragment("""
<p><strong>WBG FCV Group</strong> · A product of the Research, Evidence, and Diagnostics (RED) team<br>Internal Use Only · LLM-Assisted Review Pilot</p>
<p>For inquiries, contact <strong>Lindsey Jones</strong>, Senior Climate Change Specialist, WBG FCV Group.<br>
<a href="mailto:ljones12@worldbankgroup.org">ljones12@worldbankgroup.org</a></p>
"""))

css = "\n".join(tag.string or "" for tag in source.find_all("style"))
overrides = """
body{font-family:Arial,sans-serif}h1,h2,h3,.btn,.lens-option{font-family:Arial,sans-serif}
.top-bar{height:auto;min-height:90px;padding:18px 32px;position:relative}
.top-bar-left{min-width:0;gap:16px}.wbg-globe{width:40px;height:40px}
.brand-copy h1{font-size:28px;font-weight:400;color:white;line-height:1.18;letter-spacing:-.02em}
.brand-copy h1 strong{color:#47C4EB;font-weight:600}
.brand-copy p{font-size:12px;color:#d4e8f5;margin-top:5px;line-height:1.5}
.top-bar-badge{flex-shrink:0;margin-left:15px}
.hero{padding:25px 32px 22px}.hero-inner{max-width:1100px}
.hero-top-row{align-items:center;gap:26px}.hero-sub{font-size:15px;line-height:1.65;max-width:780px;color:#edf6fd;margin:0}
.hero-trust-strip{margin-top:18px;padding-top:14px}.hero-trust-item{font-size:12px;color:#e2edf8}
.main{max-width:1150px;padding-top:24px}
.card-scope-bar{display:block;padding:20px 24px;background:#f7fafc}
.card-scope-text{font-size:13px;color:#475569;line-height:1.6;max-width:100%}
.card-scope-text h2{font-size:14px;color:#002244;margin-bottom:5px}
.card-scope-bar>.card-soon-pill{margin-top:12px}
.card-soon-pill{display:inline-flex;font-size:11.5px;line-height:1.5;white-space:normal;color:#854d0e;background:#fff7d6;border:1px solid #eaca72;padding:4px 10px;border-radius:6px}
.upload-zones{grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;padding:20px 24px}
.zone-inner{padding:16px;gap:12px}.zone-head{align-items:flex-start;flex-direction:column;gap:8px}
.zone-lbl{font-size:14px;line-height:1.4}.zone-hint{font-size:12.5px;line-height:1.65;color:#475569}
.zone-status-badge{font-size:10.5px}.drop-zone{padding:18px 12px;margin-top:0}
.drop-zone p{color:#64748b}.browse-btn{font-size:12px}.zone-inner input[type=file]{display:none}
.zone-p .browse-btn{background:#0072aa;border-color:#0072aa}
.main{padding-bottom:24px}.preview-marker{margin:8px 12px 20px}
.lens-selector{display:block;padding:18px 24px}.lens-intro h2{font-size:14px;color:#002244}
.lens-intro h2 span{font-weight:400;color:#64748b}.lens-intro p{font-size:12.5px;color:#475569;margin:4px 0 12px}
.lens-options{align-items:center;gap:10px}.lens-option{padding:7px 13px;font-size:12.5px;min-height:36px}
.file-format-note{padding:10px 24px;font-size:11.5px;color:#64748b;border-bottom:1px solid #eef0f3}
.opt-drawer-btn{flex-wrap:wrap;gap:12px}.upload-foot{flex-wrap:wrap;gap:16px}.upload-foot-right{margin-left:auto}
.page-footer{background:#002244;color:#e4eff8;font-size:12.5px;line-height:1.75;padding:24px;margin-top:28px;border-top:3px solid #009fda}
.page-footer p+p{margin-top:10px}.page-footer strong{color:white}.page-footer a{color:#88def6;text-decoration:underline;text-underline-offset:3px}
.preview-marker{font-size:11px;color:#475569;text-align:center;margin:14px 12px}
button:focus-visible,a:focus-visible,select:focus-visible,textarea:focus-visible{outline:3px solid #009fda;outline-offset:3px}
button:disabled{opacity:.55;cursor:not-allowed}.selected{box-shadow:none}
.preview-dialog{border:1px solid #cbd5e1;border-radius:12px;max-width:620px;width:calc(100% - 32px);padding:28px;color:#334155;margin:auto}
.preview-dialog::backdrop{background:#00224499}.preview-dialog h2{font-size:22px;color:#002244;margin-bottom:16px}
.preview-dialog p{margin:12px 0;font-size:14px}.preview-dialog button{margin-top:12px}
@media(max-width:860px){.upload-zones{grid-template-columns:1fr}.zone-head{flex-direction:row}.zone-inner{gap:10px}.hero-top-row{align-items:flex-start}.hero-hiw-btn{align-self:flex-start}.hero-sub{max-width:none}.brand-copy h1{font-size:25px}}
@media(max-width:600px){.top-bar{padding:16px;align-items:flex-start}.wbg-globe{width:30px;height:30px;margin-top:3px}.top-bar-left{gap:10px}.brand-copy h1{font-size:23px}.brand-copy p{font-size:11px}.top-bar-badge{font-size:9px;margin-left:8px}.hero{padding:22px 20px}.hero-top-row{flex-direction:column;gap:16px}.hero-trust-strip{align-items:flex-start}.main{padding:18px 12px 0}.card-scope-bar{padding:18px}.upload-zones{padding:18px;gap:14px}.lens-selector{padding:18px}.zone-head{flex-direction:column}.upload-foot{padding:18px}.upload-foot-right{width:100%;margin:0}.upload-foot-right .btn{width:100%}.mode-inline{flex-wrap:wrap}.opt-drawer-btn{padding:16px 18px}.opt-summary-chips{flex-wrap:wrap}.opt-drawer-left{font-size:12px}.page-footer{padding:22px 20px;font-size:12px}.page-footer a{overflow-wrap:anywhere}}
"""

dialog = """
<dialog id="how-it-works" class="preview-dialog" aria-labelledby="how-title">
<h2 id="how-title">How this tool works</h2>
<p><strong>1. Context and extraction.</strong> Read the primary document, extract signals from the supporting package, and gather country and FCV context.</p>
<p><strong>2. FCV assessment.</strong> Assess sensitivity to FCV risks and opportunities to adapt project design to the context.</p>
<p><strong>3. Recommendations.</strong> Provide priorities and suggested text for professional review.</p>
<p>The preview shows the proposed landing page. It does not upload files or run an assessment.</p>
<button type="button" class="btn btn-primary" onclick="document.getElementById('how-it-works').close()">Close</button>
</dialog>
"""
script = """
document.querySelector('.hero-hiw-btn').onclick=()=>document.getElementById('how-it-works').showModal();
document.getElementById('optional-settings-toggle').onclick=function(){const b=document.getElementById('optional-settings-body');b.hidden=!b.hidden;this.setAttribute('aria-expanded',String(!b.hidden));};
document.getElementById('context-toggle').onclick=function(){const b=document.getElementById('context-box-body');b.hidden=!b.hidden;this.setAttribute('aria-expanded',String(!b.hidden));};
document.getElementById('climate-lens').onclick=function(){const on=this.getAttribute('aria-pressed')!=='true';this.setAttribute('aria-pressed',String(on));this.classList.toggle('selected',on);};
for(const id of ['mode-express','mode-stepbystep'])document.getElementById(id).onclick=function(){for(const el of document.querySelectorAll('.mode-seg-opt')){el.classList.toggle('selected',el===this);el.setAttribute('aria-checked',String(el===this));el.tabIndex=el===this?0:-1;}const express=id==='mode-express';document.getElementById('start-btn').firstChild.textContent=express?'Begin Express Analysis':'Begin Step-by-Step Analysis';document.getElementById('mode-eta').textContent=express?'~10–12 min · Runs all stages automatically':'Review and refine after each stage';};
document.getElementById('mode-stepbystep').tabIndex=-1;
document.querySelector('[role=radiogroup]').addEventListener('keydown',e=>{if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End'].includes(e.key)){e.preventDefault();const id=e.key==='Home'?'mode-express':e.key==='End'?'mode-stepbystep':document.activeElement.id==='mode-express'?'mode-stepbystep':'mode-express';const b=document.getElementById(id);b.click();b.focus();}});
for(const zone of document.querySelectorAll('.drop-zone')){zone.addEventListener('dragover',e=>e.preventDefault());zone.addEventListener('drop',e=>{e.preventDefault();const input=zone.querySelector('input');const limit=input.id==='ip'?1:input.id==='ipack'?10:3;const files=Array.from(e.dataTransfer.files).slice(0,limit);const dt=new DataTransfer();files.forEach(f=>dt.items.add(f));input.files=dt.files;input.dispatchEvent(new Event('change'));});}
for(const input of document.querySelectorAll('input[type=file]'))input.addEventListener('change',()=>{const old=input.closest('.zone-inner').querySelector('.preview-files');if(old)old.remove();const p=document.createElement('p');p.className='preview-files zone-hint';p.textContent=Array.from(input.files).map(f=>f.name).join(', ');input.closest('.zone-inner').append(p);});
"""

# Remove all inherited handlers; retain only safe local file pickers.
for node in main.find_all(True):
    for key in list(node.attrs):
        if key.startswith("on") and not (key == "onclick" and node.get("class") and "browse-btn" in node["class"]):
            del node[key]

html = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FCV Project Screener | Landing page preview</title><style>{css}\n{overrides}</style></head><body><a class="skip" href="#main">Skip to main content</a>{top}{hero}{main}<p class="preview-marker">Design preview · 30 November 2026 · Files stay on your device; assessment runs are disabled.</p>{footer}{dialog}<script>{script}</script></body></html>'''
# BeautifulSoup lowercases SVG viewBox attributes; restore their XML spelling.
html = html.replace("viewbox=", "viewBox=")
html = html.replace("—", ", ")
destination = OUT / "20261130_fcv-landing-page-preview.html"
destination.write_text(html, encoding="utf-8")
print(destination)
print("Rendered body words:", len(re.findall(r"\S+", BeautifulSoup(html, "html.parser").body.get_text(" ", strip=True))))
