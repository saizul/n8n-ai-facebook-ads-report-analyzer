"""Custom web UI for the fork-J project (AI Facebook Ads Report Analyzer).
Served by the n8n main workflow through Respond to Webhook. Apple-like light glass, responsive, no emoji/icons on buttons.
All sample accounts are fictional. No Meta account is connected."""
import json as _json
from ui_b import page

N8N = "https://n8n.saizul.com"
API = N8N + "/webhook/ads-report-analyzer-api"
REPO = "https://github.com/saizul/n8n-ai-facebook-ads-report-analyzer"


def _export(cur, rows, start="2026-12-01", end="2026-12-14", total=True, total_spend_extra=0):
    """rows: (campaign, ad set, ad, spend, reach, impressions, link clicks, landing views, purchases, value). Derived columns are computed."""
    r2 = lambda x: "%.2f" % x
    head = ["Reporting starts", "Reporting ends", "Campaign name", "Ad set name", "Ad name", "Amount spent (%s)" % cur, "Reach", "Impressions", "Frequency",
            "Link clicks", "CTR (link click-through rate)", "CPC (cost per link click) (%s)" % cur, "CPM (cost per 1,000 impressions) (%s)" % cur,
            "Landing page views", "Purchases", "Cost per purchase (%s)" % cur, "Purchases conversion value", "Purchase ROAS (return on ad spend)"]
    out = [",".join('"%s"' % h if "," in h else h for h in head)]

    def line(c, s, a, sp, re, im, cl, lp, pu, va):
        return [start, end, c, s, a, r2(sp), str(re), str(im), r2(im / re) if re else "", str(cl), r2(cl / im * 100), r2(sp / cl), r2(sp / im * 1000), str(lp),
                str(pu) if pu else "", r2(sp / pu) if pu else "", r2(va) if va else "", r2(va / sp) if va else ""]
    for r in rows:
        out.append(",".join(line(*r)))
    if total:
        t = [sum(r[i] for r in rows) for i in range(3, 10)]
        t[0] += total_spend_extra
        out.append(",".join(line("", "", "", t[0], int(t[1] * 0.71), *t[2:])))
    return "\n".join(out)


S_FASHION = _export("BDT", [
    ("Winter sales", "Dhaka women 22-40", "Video - weaving story", 14200, 56000, 118000, 2360, 1890, 104, 154960),
    ("Winter sales", "Dhaka women 22-40", "Carousel - five colours", 9800, 45000, 84000, 1344, 1080, 49, 72520),
    ("Winter sales", "Dhaka women 22-40", "Static - price only", 8600, 51000, 92000, 552, 430, 25, 36250),
    ("Winter sales", "All districts broad", "Reel - unboxing", 7400, 41000, 61000, 1403, 640, 20, 29600),
    ("Winter sales", "All districts broad", "Old Eid banner", 5200, 30000, 48000, 288, 200, 3, 4350),
    ("Winter sales", "All districts broad", "New - customer review", 420, 3500, 3900, 62, 50, 1, 1450),
    ("Retargeting", "Cart visitors 30 days", "Reminder - your cart", 3100, 3300, 14000, 420, 360, 31, 45880),
])
S_USD = _export("USD", [
    ("Prospecting US", "Interest - home decor", "Lamp video 15s", 612.40, 41000, 70200, 1123, 905, 31, 1829.00),
    ("Prospecting US", "Interest - home decor", "Lifestyle photo set", 540.10, 39000, 66800, 401, 318, 9, 531.00),
    ("Prospecting US", "Lookalike 1 percent", "Lamp video 15s", 488.75, 33000, 52100, 938, 770, 27, 1593.00),
    ("Prospecting US", "Lookalike 1 percent", "Founder talks", 365.20, 25000, 39400, 670, 522, 13, 767.00),
    ("Retargeting US", "Site visitors 14 days", "Reviews carousel", 148.30, 4200, 9800, 245, 214, 12, 708.00),
], total=True)
S_SMALL = _export("BDT", [
    ("Test campaign", "Chattogram 20-35", "Photo A", 310, 2600, 3100, 40, 31, 1, 900),
    ("Test campaign", "Chattogram 20-35", "Photo B", 295, 2500, 2950, 44, 36, 0, 0),
    ("Test campaign", "Chattogram 20-35", "Short video", 330, 2900, 3400, 61, 47, 2, 1800),
], start="2026-12-19", end="2026-12-21")
S_GAP = _export("BDT", [
    ("Honey shop", "Dhaka and Sylhet", "ভিডিও - মধু সংগ্রহ", 6400, 30000, 52000, 936, 760, 44, 52800),
    ("Honey shop", "Dhaka and Sylhet", "ছবি - বোতল", 5100, 28000, 47000, 235, 190, 12, 14400),
    ("Honey shop", "All districts", "ভিডিও - রেসিপি", 4300, 22000, 35000, 665, 300, 11, 13200),
], total_spend_extra=1850)

SAMPLES = [
    {"label": "Clothing shop, Tk, COD", "shop": "Shitol Pati Fashion (fictional)", "goal": "cpa", "target": "250", "delivered": "78", "language": "English",
     "product": "Women's handloom cotton salwar kameez set, unstitched, in five colours. Price Tk 1,450. Cash on delivery in all districts. Exchange within 3 days.", "csv": S_FASHION},
    {"label": "Lamp store, USD, ROAS", "shop": "Willow & Wick Lamps (fictional)", "goal": "roas", "target": "2.2", "delivered": "", "language": "English",
     "product": "Rechargeable ceramic table lamps with a linen shade. Price $59. Three brightness levels. Ships within the US.", "csv": S_USD},
    {"label": "Too little data", "shop": "Karnaphuli Gifts (fictional)", "goal": "cpa", "target": "300", "delivered": "85", "language": "English",
     "product": "Name-printed wooden photo frames. Price Tk 900. Made to order in 2 days.", "csv": S_SMALL},
    {"label": "Bangla summary, total does not match", "shop": "সুন্দরী মধু ঘর (কাল্পনিক)", "goal": "cpa", "target": "220", "delivered": "82", "language": "Bangla",
     "product": "সুন্দরবনের খলিশা ফুলের মধু, ৫০০ গ্রাম কাচের বোতল। দাম ১,২০০ টাকা। সারা দেশে ক্যাশ অন ডেলিভারি।", "csv": S_GAP},
]

EXTRA_CSS = r"""
#out{min-width:0}.card,.tbl{min-width:0;max-width:100%}
#csv{min-height:190px;font:12px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace;white-space:pre;overflow:auto}
#product{min-height:84px;font-size:14px}.panel .row2{margin-top:14px}#metrics td,#metrics th{padding-left:8px;padding-right:8px}#metrics td:first-child{min-width:112px}
.samples{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 14px}
.fict{margin:0 0 16px;padding:11px 15px;border-radius:14px;background:#eef5ff;border:1px solid #cfe1fb;color:#23436e;font-size:13px;line-height:1.55}
.fb,.warn{margin:0 0 12px;padding:10px 14px;border-radius:14px;font-size:13px;line-height:1.55}
.fb{background:#f1efff;border:1px solid #d9d4fb;color:#3d379b}.warn{background:#fff8e6;border:1px solid #f3d995;color:#6b4e00}
.kpi .v{font-size:22px;white-space:nowrap}
td.n,th.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
td .sub{display:block;font-size:11.5px;color:var(--mute);margin-top:2px}
tr.tot td{font-weight:750;background:#f3f8ff}
.ad{border-top:1px solid #eef2f7;padding:13px 0}.ad:first-of-type{border-top:0;padding-top:2px}
.ad .h{display:flex;justify-content:space-between;gap:10px;align-items:flex-start;flex-wrap:wrap}.ad b{color:var(--ink)}
.ad p{margin:5px 0 0;font-size:13.8px;line-height:1.6}
.chip.stop{background:#fde8e9;color:#a8262b}.chip.creative{background:#fff3dc;color:#8a5a00}.chip.landing{background:#f0eaff;color:#5a34a8}.chip.wait{background:#eef1f6;color:#4d5b70}.chip.scale{background:#dff5e7;color:#13663a}.chip.keep{background:#e4f0ff;color:#0b57ad}
.sh{display:grid;grid-template-columns:minmax(120px,1.3fr) 2fr auto;gap:10px;align-items:center;font-size:13px;padding:7px 0;border-top:1px solid #eef2f7}
.sh .tr{height:9px;border-radius:6px;background:#eef1f6;overflow:hidden;margin:3px 0}.sh .tr i{display:block;height:100%;border-radius:6px}
.sh .n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
@media(max-width:560px){.sh{grid-template-columns:1fr auto}.sh .bars{grid-column:1/-1;grid-row:2}}
.idea{background:#f6f9ff;border:1px solid #dfe8fb;border-radius:14px;padding:12px 14px;margin-top:9px;font-size:13.8px;line-height:1.6;overflow-wrap:anywhere}
.idea .t{display:flex;justify-content:space-between;gap:8px;align-items:center;font-size:12px;color:var(--mute)}
.idea .hl{font-weight:700;color:var(--ink);margin-top:6px}
.hd{display:flex;justify-content:space-between;align-items:center;gap:8px}.hd h3{margin:0}.hd .sm,.idea .sm{flex:none}
"""

BODY = r"""<div class="wrap">
<div class="top"><span class="kick">LIVE n8n DEMO · 5 CONNECTED WORKFLOWS</span><span class="brand">by <a href="https://saizul.com/" target="_blank" rel="noopener">Saizul Amin</a></span></div>
<h1>AI Facebook Ads Report Analyzer</h1>
<p class="lead">Paste the CSV export of your ads report. n8n checks the totals, calculates CTR, CPC, CPA and ROAS in code, corrects them for orders that are not delivered and tells you which ad to stop, fix, leave alone or scale, or that the data is still too small to judge.</p>
<p class="bn">অ্যাড রিপোর্টের CSV দিন: কোন অ্যাড বন্ধ, কোনটা ঠিক করা আর কোনটায় বাজেট বাড়ানো যায় দেখুন। সব হিসাব কোডে হয়, AI শুধু ভাষা লেখে।</p>
<div class="flow"><span>CSV export</span><i>→</i><span>SW1 · Read + reconcile (code)</span><i>→</i><span>SW2 · Metrics, rules, budget (code)</span><i>→</i><span class="ai">SW3 · Summary + ad ideas (AI, checked)</span><i>→</i><span>Action list</span></div>
<div class="fict"><b>No Meta account is connected.</b> This page only reads the text you paste, and all samples are fictional. It is an independent demo, not affiliated with or endorsed by Meta.</div>
<div class="grid">
<div class="glass panel">
<div class="samples" id="samples"></div>
<label for="shop">Shop (fictional)</label><input id="shop" maxlength="60">
<label for="csv">Ads report (CSV with a header row)</label><textarea id="csv" maxlength="60000" spellcheck="false" wrap="off"></textarea>
<div class="hint">Needs a <b>name</b>, <b>Amount spent</b>, <b>Impressions</b>, <b>Link clicks</b> and <b>Purchases</b> or <b>Results</b>. Other columns are optional and may be in any order. Up to 500 rows and 60 ads.</div>
<div class="row2"><div><label for="goal">Judge ads by</label><select id="goal"><option value="cpa">Cost per order</option><option value="roas">Break-even ROAS</option></select></div>
<div><label for="target" id="tl">Target, report currency</label><input id="target" inputmode="decimal" maxlength="12"></div></div>
<div class="row2"><div><label for="delivered">Orders delivered %</label><input id="delivered" inputmode="decimal" maxlength="6" placeholder="100"></div>
<div><label for="language">Summary and ads in</label><select id="language"><option>English</option><option>Bangla</option></select></div></div>
<div class="hint">Cash on delivery shops: enter the share of orders that customers accept. The target is then compared with delivered orders. Leave empty for prepaid shops.</div>
<label for="product">Product facts for new ad ideas</label><textarea id="product" maxlength="600"></textarea>
<div class="btns"><button id="go" class="primary">Analyze report</button><button id="clear">Clear</button></div>
</div>
<div id="out"><div class="glass empty"><b>The action list appears here</b>Pick a sample or paste your own export, then press Analyze report.</div></div>
</div>
__FOOT__
</div>"""

JS = r"""
const API = '__API__';
const SAMPLES = __SAMPLES__;
const F = ['shop', 'csv', 'goal', 'target', 'delivered', 'language', 'product'];
const setGoal = () => { $('#tl').textContent = $('#goal').value === 'roas' ? 'Break-even ROAS' : 'Target, report currency'; };
const load = s => { F.forEach(k => $('#' + k).value = s[k]); setGoal(); };
$('#samples').innerHTML = SAMPLES.map((s, i) => '<button class="sm" data-i="' + i + '">' + esc(s.label) + '</button>').join('');
document.querySelectorAll('#samples button').forEach(b => b.onclick = () => load(SAMPLES[+b.dataset.i]));
load(SAMPLES[0]); $('#goal').onchange = setGoal;
$('#clear').onclick = () => { $('#csv').value = ''; };
$('#go').onclick = async () => {
  const btn = $('#go'); btn.disabled = true; btn.textContent = 'Working…';
  const timer = runSteps(['SW1 · Reading the columns', 'SW1 · Checking the totals', 'SW2 · Calculating metrics', 'SW2 · Applying rules and moving budget', 'SW3 · Writing the summary and ad ideas', 'SW3 · Checking every sentence']);
  try { const b = {}; F.forEach(k => b[k] = $('#' + k).value); const j = await callApi(API, b); clearInterval(timer); render(j.result || j); }
  catch (e) { clearInterval(timer); $('#out').innerHTML = '<div class="err">' + esc(e.message) + '</div>'; }
  btn.disabled = false; btn.textContent = 'Analyze report';
};
function render(r){
  const cur = r.currency, usd = cur === 'USD';
  const m = v => v === null || v === undefined ? '-' : (usd ? '$' + v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : (cur === 'BDT' ? 'Tk ' : cur + ' ') + (v && Math.abs(v) < 20 ? v.toFixed(1) : Math.round(v).toLocaleString('en-IN')));
  const p = v => v === null || v === undefined ? '-' : v.toFixed(2) + '%', x = v => v === null || v === undefined ? '-' : v.toFixed(2), n = v => v === null || v === undefined ? '-' : Math.round(v).toLocaleString(usd ? 'en-US' : 'en-IN');
  const T = r.account, ok = r.goal.type === 'cpa' ? T.cpa_d !== null && T.cpa_d <= r.goal.target : T.roas_d !== null && T.roas_d >= r.goal.target, col = !r.enough ? 'inherit' : ok ? '#1f9d55' : '#d93a3f';
  const chip = a => '<span class="chip ' + a.code + '">' + esc(a.action) + '</span>', cod = r.goal.rate < 100;
  let h = '';
  if (arr(r.fallbacks).length) h += '<div class="fb"><b>Rule-based fallback used.</b> ' + esc(r.fallbacks.join(' · ')) + '</div>';
  h += '<div class="kpis"><div class="kpi"><div class="v">' + m(T.spend) + '</div><div class="l">Spent</div></div><div class="kpi"><div class="v">' + n(T.orders) + '</div><div class="l">' + esc(r.unit_label) + '</div></div>' +
    '<div class="kpi"><div class="v" style="color:' + (r.goal.type === 'cpa' ? col : 'inherit') + '">' + m(T.cpa_d) + '</div><div class="l">Per ' + (cod ? 'delivered ' : '') + esc(r.unit) + '</div></div><div class="kpi"><div class="v" style="color:' + (r.goal.type === 'roas' ? col : 'inherit') + '">' + x(T.roas_d) + '</div><div class="l">' + (cod ? 'Delivered ' : '') + 'ROAS</div></div></div>';
  h += '<div class="card" id="summary"><h3>Summary <small>' + esc(r.shop) + (r.period ? ' · ' + esc(r.period) : '') + '</small></h3><p style="margin:0;line-height:1.65"><b>' + esc(r.lead) + '</b> ' + esc(r.summary) + '</p>' + (r.checks.length ? '<ul class="clean">' + r.checks.map(c => '<li>' + esc(c) + '</li>').join('') + '</ul>' : '') + '</div>';
  h += '<div class="card" id="actions"><h3>What to do with each ad <small>rules in code, not AI</small></h3>' + r.ads.map(a => '<div class="ad"><div class="h"><span><b>' + esc(a.name) + '</b>' + (a.parent ? '<br><span class="small muted">' + esc(a.parent) + '</span>' : '') + '</span>' + chip(a) + '</div><p>' + esc(a.why) + '</p>' + (a.next ? '<p class="muted">' + esc(a.next) + '</p>' : '') + '</div>').join('') + '</div>';
  h += '<div class="card" id="metrics"><h3>Metrics <small>re-calculated from the raw columns</small></h3><div class="tbl"><table><tr><th>Ad</th><th class="n">Spent</th><th class="n">CTR</th><th class="n">CPC</th><th class="n">CPM</th><th class="n">CVR</th><th class="n">' + esc(r.unit_label) + '</th><th class="n">CPA' + (cod ? '<br>delivered' : '') + '</th><th class="n">ROAS' + (cod ? '<br>delivered' : '') + '</th></tr>' +
    r.ads.concat([{ ...T, name: 'All ads', tot: 1 }]).map(a => '<tr' + (a.tot ? ' class="tot"' : '') + '><td>' + esc(a.name) + (a.tot ? '' : '<span class="sub">' + esc(a.action) + '</span>') + '</td><td class="n">' + m(a.spend) + '</td><td class="n">' + p(a.ctr) + '</td><td class="n">' + m(a.cpc) + '</td><td class="n">' + m(a.cpm) + '</td><td class="n">' + p(a.cvr) + '</td><td class="n">' + n(a.orders) + '</td><td class="n">' + m(a.cpa) + (cod ? '<span class="sub">' + m(a.cpa_d) + '</span>' : '') + '</td><td class="n">' + x(a.roas) + (cod ? '<span class="sub">' + x(a.roas_d) + '</span>' : '') + '</td></tr>').join('') + '</table></div>' +
    '<p class="small muted" style="margin:10px 0 0">CTR and CPC use ' + esc(r.click_basis) + '. CVR is ' + esc(r.unit_label.toLowerCase()) + ' per click.' + (cod ? ' The second line under CPA and ROAS counts delivered orders only and assumes the same ' + r.goal.rate + '% delivery rate for every ad.' : '') + '</p></div>';
  const S = r.shift, mx = Math.max(1, ...S.rows.map(q => Math.max(q.now, q.next)));
  h += '<div class="card" id="shift"><h3>Budget shift plan <small>same total, period spend used as the budget</small></h3>' + (S.moved ? S.rows.map(q => '<div class="sh"><span>' + esc(q.name) + '</span><span class="bars"><span class="tr" style="display:block"><i style="width:' + (q.now / mx * 100) + '%;background:#c3ccda"></i></span><span class="tr" style="display:block"><i style="width:' + (q.next / mx * 100) + '%;background:' + (q.change > 0 ? '#22a45d' : q.change < 0 ? '#e0484e' : '#0a84ff') + '"></i></span></span><span class="n">' + m(q.now) + ' to <b>' + m(q.next) + '</b></span></div>').join('') +
    '<div class="sh"><span><b>Total</b></span><span class="bars small muted">grey: now, colour: plan</span><span class="n">' + m(S.total_now) + ' to <b>' + m(S.total_next) + '</b></span></div>' : '') + '<p class="small" style="margin:10px 0 0">' + esc(S.note) + '</p></div>';
  if (r.ideas.length) h += '<div class="card" id="ideas"><h3>New ad ideas <small>written by AI, checked by code, for you to approve</small></h3>' + r.ideas.map((d, i) => '<div class="idea"><div class="t"><span>To replace: ' + esc(d.ad) + (d.by === 'code' ? ' · code draft' : '') + '</span><button class="sm" data-c="' + i + '">Copy</button></div><div class="hl">' + esc(d.headline) + '</div><div>' + esc(d.primary_text) + '</div></div>').join('') + (r.guard.removed ? '<p class="small muted" style="margin:10px 0 0">The guard rejected ' + r.guard.removed + ' AI text' + (r.guard.removed > 1 ? 's' : '') + ': ' + esc(r.guard.why.join(', ')) + '.</p>' : '') + '</div>';
  const c = r.recon;
  h += '<div class="card" id="recon"><h3>Report check</h3>' + (c.bad ? '<div class="warn"><b>The total row does not match the ads.</b> The export may be filtered or a row is missing. Check this before you act.</div>' : '') +
    (c.totals.length ? '<div class="tbl"><table><tr><th>Column</th><th class="n">Sum of ads</th><th class="n">Total row</th><th class="n">Difference</th></tr>' + c.totals.map(t => '<tr><td>' + esc(t.col) + '</td><td class="n">' + n(t.sum) + '</td><td class="n">' + n(t.printed) + '</td><td class="n">' + (t.ok ? 'OK' : '<b style="color:#d93a3f">' + n(t.diff) + '</b>') + '</td></tr>').join('') + '</table></div>' : '<p class="small" style="margin:0">The export has no total row, so only the calculated columns were checked.</p>') +
    '<p class="small muted" style="margin:10px 0 0">' + esc(c.notes.join(' ')) + '</p></div>';
  h += '<p class="small muted">Engine: ' + esc(arr(r.models).join(', ') || 'rules only') + ' · processed in ' + esc(r.seconds) + ' s. Purchases are the ones your report attributes to ads; your order list may show a different number.</p>';
  $('#out').innerHTML = h;
  document.querySelectorAll('[data-c]').forEach(b => b.onclick = () => { const d = r.ideas[+b.dataset.c]; copyText(d.headline + '\n\n' + d.primary_text, b); });
}
"""


def page_html(api=API, repo=REPO):
    js = JS.replace("__API__", api).replace("__SAMPLES__", _json.dumps(SAMPLES, ensure_ascii=False).replace("</", "<\\/"))
    return page("AI Facebook Ads Report Analyzer · live n8n demo · Saizul Amin",
                "Live n8n demo: paste an ads report CSV and see which ads to stop, fix, wait for or scale, with CPA and ROAS corrected for delivered orders. Fictional sample data.",
                EXTRA_CSS, BODY, js, repo).replace("(4 connected workflows)", "(5 connected workflows)").replace("Running 4 connected workflows", "Running the connected workflows")
