#!/usr/bin/env python3
"""Fork-J project for saizul.com (FREE models only, fictional sample accounts only, no Meta account connected):
  ads = AI Facebook Ads Report Analyzer (main + 3 subs + form entry)
Entry points: n8n Form (separate small workflow), GET webhook (custom web UI) and POST webhook (JSON API for the UI).
Usage: SZ_OUT=outdir python3 projects_j.py [ads]
"""
import sys
from szlib import *
from projects_a import multi_main, form_entry, arch_note
import ui_j

UTIL_JS = r"""
const BN2 = s => String(s ?? '').replace(/[০-৯]/g, c => '০১২৩৪৫৬৭৮৯'.indexOf(c));
const round = (v, d = 2) => v === null || !isFinite(v) ? null : Math.round(v * 10 ** d) / 10 ** d;
const div = (a, b) => b > 0 && a !== null ? a / b : null;
const bnMode = ctx.language === 'Bangla';
const L = (en, bn) => bnMode ? bn : en;
const toBn = s => String(s).replace(/\d/g, d => '০১২৩৪৫৬৭৮৯'[d]);
const N = v => bnMode ? toBn(v) : String(v);
const money = v => { const c = ctx.currency; if (c === 'USD') return '$' + v.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const s = Math.round(v).toLocaleString('en-IN'); return c === 'BDT' ? (bnMode ? toBn(s) + ' টাকা' : 'Tk ' + s) : c + ' ' + s; };
"""
GUARD = "if (!ctx || !ctx.shop) throw new Error('Skipped because an earlier step failed.');\n"
LLM = "Free LLM (Groq gpt-oss → OpenRouter :free)"


def sub(wid, name, note, steps, h=300):
    """steps: (kind, node_name, js). kind = code | brief (defines gbody) | llm | parse (ai is null when both free models fail)."""
    wf = WF(name, wid)
    wf.note(note, [-460, -h - 40], 440, h)
    wf.sub_trigger([0, 0])
    names, x, brief = ["Called by parent workflow"], 0, None
    for kind, nm, js in steps:
        x += 220
        if kind in ("code", "brief"):
            brief = nm if kind == "brief" else brief
            wf.code(nm, "const ctx = $input.first().json.ctx;\n" + GUARD + UTIL_JS + js + "\nreturn [{ json: { ctx%s } }];" % (", gbody" if kind == "brief" else ""), [x, 0])
        elif kind == "llm":
            wf.llm(nm, [x, 0])
            for n in wf.nodes:
                if n["name"] == nm:
                    n["maxTries"], n["waitBetweenTries"] = 3, 5000
                if n["name"] == nm + " · fallback":
                    n["onError"] = "continueRegularOutput"
        else:
            wf.code(nm, "const ctx = $('%s').first().json.ctx; const r = $input.first().json;\n" % brief
                    + "let ai = null; try { ai = gjson(r); ctx.models = (ctx.models || []).concat(String(r.model || 'free model').replace(/^.*\\//, '')); } catch (e) { ai = null; }\n"
                    + UTIL_JS + js + "\nreturn [{ json: { ctx } }];", [x, 0])
        names.append(nm)
    wf.chain(*names)
    return wf.dump()


# ============================================================================================
# SW1 · Read + reconcile (code only)
# ============================================================================================
def sw1():
    sub("szCsAdsRRead0001", "CS-ADS · Ads report · 1 Read + reconcile (code only)",
        "## Sub-workflow 1 · Read + reconcile\nNo AI. Finds the header row and the separator, recognises the usual Ads Manager column names in any order, reads the currency from the header and accepts Bangla digits and lakh commas.\n\n"
        "Rows of the same ad (for example a daily breakdown) are added up. Exact duplicate rows are left out. The total row is compared with the sum of the ads, and reported CTR, CPC, CPM, cost per result and ROAS are compared with a fresh calculation. Reach is never summed, because the same person can be in two rows.",
        [("code", "Find header + map columns", r"""
const lines = ctx.csv.split('\n').filter(l => l.trim());
const split = (l, d) => { const out = []; let c = '', q = false; for (let i = 0; i < l.length; i++) { const ch = l[i]; if (q) { if (ch === '"' && l[i + 1] === '"') { c += '"'; i++; } else if (ch === '"') q = false; else c += ch; } else if (ch === '"' && !c.trim()) { q = true; c = ''; } else if (ch === d) { out.push(c.trim()); c = ''; } else c += ch; } out.push(c.trim()); return out; };
const HEAD = { ad: /^ads?( name)?$|^অ্যাড$/, adset: /^ad ?set( name)?$/, campaign: /^campaign( name)?$/, start: /^(reporting starts?|day|date|week|month)$/, end: /^reporting ends?$/,
  spend: /^(amount |total )?(spent|spend)$|^ad spend$|^cost$|^খরচ$/, impressions: /^impr(essions?|\.)?$/, reach: /^reach$/, frequency: /^frequency$/, clicks: /^link clicks?$/, clicks_all: /^clicks?( \(all\))?$/, lpv: /^(website )?landing page views?$/,
  purchases: /^(website |meta |total )?purchases?$|^orders?$|^অর্ডার$/, results: /^results?$/, indicator: /^result (indicator|type)$/, value: /^(website )?purchases? conversion value$|^(total )?conversion value$|^purchase value$|^revenue$/,
  r_ctr: /^ctr( \(link click-through rate\))?$/, r_cpc: /^cpc( \(cost per link click\))?$/, r_cpm: /^cpm( \(cost per 1,?000 impressions\))?$/, r_cpr: /^cost per (results?|(website )?purchases?)$/, r_roas: /^((website )?purchase )?roas( \(return on ad spend\))?$/ };
let hi = -1, delim = ',', map = null, currency = '', heads = [];
for (let i = 0; i < Math.min(15, lines.length) && hi < 0; i++) for (const d of [',', '\t', ';', '|']) {
  const raw = split(lines[i], d), m = {}; let cur = '';
  raw.forEach((c, k) => { let h = c.replace(/^\ufeff/, '').replace(/[_]/g, ' ').replace(/\s+/g, ' ').trim().toLowerCase(); const cm = h.match(/\s*\((?!all\))([a-z]{3})\)$/); if (cm) { h = h.slice(0, cm.index).trim(); }
    for (const [n, re] of Object.entries(HEAD)) if (m[n] === undefined && re.test(h)) { m[n] = k; if (n === 'spend' && cm) cur = cm[1].toUpperCase(); break; } });
  if (m.spend !== undefined && m.impressions !== undefined) { hi = i; delim = d; map = m; currency = cur; heads = raw; break; } }
if (hi < 0) throw new Error('No header row was found. The export needs at least the columns Ad name, Amount spent, Impressions, Link clicks and Purchases or Results.');
const missing = [];
if (map.ad === undefined && map.adset === undefined && map.campaign === undefined) missing.push('Ad name (or Ad set name, Campaign name)');
if (map.clicks === undefined && map.clicks_all === undefined) missing.push('Link clicks');
if (map.purchases === undefined && map.results === undefined) missing.push('Purchases (or Results)');
if (missing.length) throw new Error('These columns are missing in the export: ' + missing.join('; ') + '. Add them in the report and export again.');
if (ctx.goal.type === 'roas' && map.value === undefined) throw new Error('Break-even ROAS needs the column Purchases conversion value. Add it to the export, or judge the ads by target cost per order.');
ctx.currency = currency || 'BDT'; ctx.currency_assumed = !currency; ctx.map = map; ctx.head_line = hi + 1;
ctx.rows = lines.slice(hi + 1).map((l, i) => ({ line: hi + 2 + i, c: split(l, delim) })); ctx.truncated = ctx.rows.length > 500; ctx.rows = ctx.rows.slice(0, 500);
delete ctx.csv;"""),
         ("code", "Add up ads + check totals", r"""
const M = ctx.map, notes = [];
const num = s => { let v = BN2(s).replace(/BDT|USD|Tk\.?|৳|\$|%|\s/gi, ''); if (!v || /^(-|—|–|n\/a)$/i.test(v)) return null; v = v.replace(/,/g, ''); return isFinite(+v) ? +v : NaN; };
const mask = s => String(s ?? '').replace(/\S+@\S+\.\S+/g, '[email]').replace(/https?:\/\/\S+/g, '[link]').replace(/(?:\+?88)?01[3-9]\d{2}[-\s]?\d{6}/g, '[phone]').replace(/\s+/g, ' ').trim().slice(0, 70);
const g = (r, k) => M[k] === undefined ? '' : r.c[M[k]] ?? '';
const usePurch = M.purchases !== undefined, clickKey = M.clicks !== undefined ? 'clicks' : 'clicks_all';
const NUMS = { spend: 'spend', impressions: 'impressions', clicks: clickKey, lpv: 'lpv', orders: usePurch ? 'purchases' : 'results', value: 'value' };
const ads = {}, seen = new Set(), totals = [], badCells = [], neg = []; let dup = 0, checked = 0; const off = {}; let start = '', end = '';
const iso = s => { const m = BN2(s).match(/^(\d{4})-(\d{2})-(\d{2})/); return m ? m[0] : ''; };
for (const r of ctx.rows) {
  const v = {}; let filled = 0;
  for (const [k, col] of Object.entries(NUMS)) { const x = num(g(r, col)); if (Number.isNaN(x)) { badCells.push('line ' + r.line); v[k] = 0; } else { v[k] = x || 0; if (x !== null) filled++; } if (v[k] < 0) { neg.push(r.line); v[k] = 0; } }
  if (!filled) continue;
  const nm = ['ad', 'adset', 'campaign'].map(k => mask(g(r, k))); const label = nm.find(Boolean) || '';
  if (!label || /^(total|totals|overall|results from \d+|all (ads|campaigns)|মোট)\b/i.test(label)) { totals.push(v); continue; }
  const key = r.c.join('|').toLowerCase(); if (seen.has(key)) { dup++; continue; } seen.add(key);
  const s = iso(g(r, 'start')), e = iso(g(r, 'end')) || s; if (s && (!start || s < start)) start = s; if (e && e > end) end = e;
  // reported ratios against a fresh calculation, 2% or rounding tolerance
  const cmp = (k, want) => { const got = num(g(r, k)); if (got === null || Number.isNaN(got) || want === null) return; checked++; if (Math.abs(got - want) > Math.max(0.02, Math.abs(want) * 0.02) && !(k === 'r_ctr' && Math.abs(got * 100 - want) <= 0.02 * want + 0.02)) (off[k] = off[k] || []).push(r.line); };
  if (clickKey === 'clicks') { cmp('r_ctr', div(v.clicks * 100, v.impressions)); cmp('r_cpc', div(v.spend, v.clicks)); } cmp('r_cpm', div(v.spend * 1000, v.impressions)); cmp('r_cpr', div(v.spend, v.orders)); if (v.value) cmp('r_roas', div(v.value, v.spend));
  const id = nm.join('|'); const a = ads[id] = ads[id] || { name: label, parent: nm.filter(x => x && x !== label).reverse().join(' · '), rows: 0, spend: 0, impressions: 0, clicks: 0, lpv: 0, orders: 0, value: 0, reach: 0, freq: null, kind: String(g(r, 'indicator')).trim().toLowerCase() };
  a.rows++; for (const k of Object.keys(NUMS)) a[k] += v[k]; const fr = num(g(r, 'frequency')), re = num(g(r, 'reach')); a.freq = a.rows > 1 ? null : fr || (re ? v.impressions / re : null);
}
let list = Object.values(ads);
for (const a of list) if (list.filter(b => b.name === a.name || b.name0 === a.name).length > 1) a.name0 = a.name; list.forEach(a => { if (a.name0 && a.parent) a.name = a.name0 + ' (' + a.parent.split(' · ').pop() + ')'; });
if (!list.length) throw new Error('No ad rows with numbers were found under the header.');
if (neg.length) throw new Error('Negative numbers were found on line ' + neg.slice(0, 5).join(', ') + '. Please check the export.');
if (list.length > 60) throw new Error('The demo compares up to 60 ads at once. This export has ' + list.length + '. Please filter the report.');
if (!list.some(a => a.spend > 0)) throw new Error('No ad in this export has any spend, so there is nothing to compare.');
const wrong = list.find(a => a.clicks > a.impressions || (a.orders > a.clicks * 3 && a.orders > 20)); if (wrong) notes.push('"' + wrong.name + '" has unusual numbers (more clicks than impressions, or far more orders than clicks). Check the columns.');
if (clickKey === 'clicks_all') notes.push('The export has no Link clicks column, so Clicks (all) is used. It also counts likes and profile taps, so CTR looks higher.');
// Results can mean different things per campaign
if (!usePurch) { const kinds = {}; list.forEach(a => { if (a.kind && a.orders) kinds[a.kind] = (kinds[a.kind] || 0) + a.orders; }); const ks = Object.keys(kinds);
  if (ks.length > 1) { const main = ks.find(k => /purchase/.test(k)) || ks.sort((x, y) => kinds[y] - kinds[x])[0]; list.forEach(a => { if (a.kind && a.kind !== main) a.other_result = true; }); notes.push('The Results column mixes different result types. Only "' + main.replace(/^.*[.:]/, '').replace(/_/g, ' ') + '" is compared with the target.'); } }
const sum = k => round(list.reduce((s, a) => s + a[k], 0)); const COLS = [['spend', 'Amount spent'], ['impressions', 'Impressions'], ['clicks', clickKey === 'clicks' ? 'Link clicks' : 'Clicks (all)'], ['orders', usePurch ? 'Purchases' : 'Results'], ['value', 'Conversion value']];
const T = totals.length === 1 ? totals[0] : null; if (totals.length > 1) notes.push('Several total rows were found, so none was used.');
const rec = T ? COLS.filter(([k]) => T[k] || sum(k)).map(([k, col]) => { const d = round(T[k] - sum(k)); return { col, sum: sum(k), printed: T[k], diff: d, ok: Math.abs(d) <= Math.max(0.05, list.length * 0.01) }; }) : [];
const NM = { r_ctr: 'CTR', r_cpc: 'CPC', r_cpm: 'CPM', r_cpr: 'cost per result', r_roas: 'ROAS' };
if (checked) notes.push(Object.keys(off).length ? 'Reported values that differ from the calculation: ' + Object.entries(off).map(([k, l]) => NM[k] + ' on line ' + l.slice(0, 4).join(', ')).join('; ') + '. The calculated values are used.' : checked + ' reported ratios were re-calculated and all match.');
if (dup) notes.push(dup + ' exact duplicate row' + (dup > 1 ? 's were' : ' was') + ' left out.');
if (list.some(a => a.rows > 1)) notes.push('Rows of the same ad were added up. Reach and frequency are not shown for them, because reach cannot be summed.');
if (badCells.length) notes.push('Cells that are not numbers were read as zero: ' + [...new Set(badCells)].slice(0, 5).join(', ') + '.');
if (ctx.currency_assumed) notes.push('The header does not name a currency, so BDT is assumed.');
if (ctx.truncated) notes.push('Only the first 500 rows were read.');
const days = start && end ? Math.round((Date.parse(end) - Date.parse(start)) / 864e5) + 1 : 0; const MN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']; const dl = s => Number(s.slice(8)) + ' ' + MN[+s.slice(5, 7) - 1] + ' ' + s.slice(0, 4);
ctx.ads = list; ctx.period = days ? dl(start) + ' to ' + dl(end) + ', ' + days + ' day' + (days > 1 ? 's' : '') : ''; ctx.has_value = M.value !== undefined; ctx.has_lpv = M.lpv !== undefined; ctx.unit = usePurch ? 'order' : 'result'; ctx.click_basis = clickKey === 'clicks' ? 'link clicks' : 'all clicks';
ctx.recon = { totals: rec, bad: rec.some(x => !x.ok), notes }; delete ctx.rows; delete ctx.map;""")], h=360)


# ============================================================================================
# SW2 · Metrics + rules + budget shift (code only)
# ============================================================================================
def sw2():
    sub("szCsAdsRRule0002", "CS-ADS · Ads report · 2 Metrics, rules, budget shift (code only)",
        "## Sub-workflow 2 · Metrics, rules, budget shift\nNo AI. Every ratio is calculated from the raw columns. With a delivery rate, the target is compared with **delivered** orders.\n\n"
        "**Is the data big enough?** Spend divided by the allowed cost per order gives the orders an on-target ad would have brought. A Poisson check then asks how often chance alone would give a result this bad (or this good). Above 10% the rule says wait.\n\n"
        "**Weak ads** go to Stop, Fix creative (low CTR) or Fix landing page (clicks do not buy), always compared with the other ads in the same export. **The budget plan** moves money inside the same total, to the last taka or cent.",
        [("code", "Calculate metrics", r"""
const G = ctx.goal, q = G.rate / 100;
const met = a => { const o = a.orders; return { ...a, ctr: div(a.clicks * 100, a.impressions), cpc: div(a.spend, a.clicks), cpm: div(a.spend * 1000, a.impressions), cvr: div(o * 100, a.clicks), lp_rate: ctx.has_lpv ? div(a.lpv * 100, a.clicks) : null, cpa: div(a.spend, o), cpa_d: div(a.spend, o * q), roas: ctx.has_value ? div(a.value, a.spend) : null, roas_d: ctx.has_value ? div(a.value * q, a.spend) : null }; };
const add = l => l.reduce((s, a) => { for (const k of ['spend', 'impressions', 'clicks', 'lpv', 'orders', 'value']) s[k] += a[k]; return s; }, { spend: 0, impressions: 0, clicks: 0, lpv: 0, orders: 0, value: 0 });
const same = ctx.ads.filter(a => !a.other_result);
ctx.account = met(add(ctx.ads)); if (same.length < ctx.ads.length) { const s = met(add(same)); for (const k of ['cpa', 'cpa_d', 'cvr', 'roas', 'roas_d', 'orders']) ctx.account[k] = s[k]; }
// what one placed order may cost: target x delivery rate, or (order value x delivery rate) / break-even ROAS
const aov = div(ctx.account.value, ctx.account.orders);
if (G.type === 'roas' && !aov) throw new Error('No order value was found in this export, so ROAS cannot be judged yet. Use a target cost per order instead.');
G.allowed = G.type === 'cpa' ? G.target * q : aov * q / G.target;
ctx.ads = ctx.ads.map(a => { const o = same.filter(x => x !== a), rest = o.length ? met(add(o)) : null; return { ...met(a), rest_ctr: rest ? rest.ctr : null, rest_cvr: rest ? rest.cvr : null, rest_lp: rest ? rest.lp_rate : null, rest_cpm: rest ? rest.cpm : null }; });"""),
         ("code", "Apply the rules", r"""
const G = ctx.goal, T = G.allowed;
// chance of n or fewer events when E are expected (Poisson), in logs so large numbers are safe
const cdf = (n, E) => { if (n < 0) return 0; let lg = -E, s = Math.exp(lg); for (let i = 1; i <= n; i++) { lg += Math.log(E / i); s += Math.exp(lg); } return Math.min(1, s); };
const LABEL = { stop: ['Stop', 'বন্ধ করুন'], creative: ['Fix creative', 'ক্রিয়েটিভ বদলান'], landing: ['Fix landing page', 'ল্যান্ডিং পেজ ঠিক করুন'], wait: ['Wait for more data', 'আরও ডেটার অপেক্ষা'], scale: ['Scale', 'বাজেট বাড়ান'], keep: ['Keep running', 'চালু রাখুন'] };
const pct = v => N(v.toFixed(2)) + '%', one = v => N(v < 10 ? v.toFixed(1) : Math.round(v)); const unit = ctx.unit, U = n => unit + (n === 1 ? '' : 's');
const chance = p => p < 0.01 ? L('less than 1%', N(1) + '% এরও কম') : N(Math.round(p * 100)) + '%';
for (const a of ctx.ads) {
  const n = Math.round(a.orders), E = a.spend / T; a.expected = round(E, 1); let code, why, next = '';
  const pLow = cdf(n, E), pHigh = 1 - cdf(n - 1, E), ratio = G.type === 'cpa' ? (n ? a.cpa / T : Infinity) : (a.roas_d ? G.target / a.roas_d : Infinity);
  const lowCtr = a.rest_ctr && a.impressions >= 2000 && a.ctr < 0.7 * a.rest_ctr, lowCvr = a.rest_cvr && a.clicks >= 100 && a.cvr < 0.6 * a.rest_cvr;
  const base = L('On target, this spend should bring about ' + one(E) + ' ' + U(E) + '. It brought ' + n + '.', 'টার্গেট অনুযায়ী এই খরচে প্রায় ' + one(E) + 'টি অর্ডার আসার কথা, এসেছে ' + N(n) + 'টি।');
  const ctrTxt = lowCtr ? L('CTR is ' + pct(a.ctr) + ' against ' + pct(a.rest_ctr) + ' for the other ads.', 'CTR ' + pct(a.ctr) + ', অন্য অ্যাডগুলোর ' + pct(a.rest_ctr) + '।') : '';
  const lpBad = a.lp_rate !== null && a.rest_lp && a.lp_rate < 0.75 * a.rest_lp;
  const cvrTxt = lowCvr ? L('Only ' + pct(a.cvr) + ' of clicks buy, against ' + pct(a.rest_cvr) + ' for the other ads.', 'ক্লিকের মাত্র ' + pct(a.cvr) + ' অর্ডার করে, অন্য অ্যাডে ' + pct(a.rest_cvr) + '।') + (lpBad ? ' ' + L('Only ' + one(a.lp_rate) + '% of clicks reach the page, against ' + one(a.rest_lp) + '%.', 'ক্লিকের ' + one(a.lp_rate) + '% পেজ পর্যন্ত পৌঁছায়, অন্যগুলোর ' + one(a.rest_lp) + '%।') : '') : '';
  if (!a.spend) { code = 'wait'; why = L('No spend in this period.', 'এই সময়ে কোনো খরচ হয়নি।'); }
  else if (a.other_result) { code = 'wait'; why = L('This ad counts a different result type, so it is not compared with the target.', 'এই অ্যাডের ফলাফলের ধরন আলাদা, তাই টার্গেটের সাথে তুলনা করা হয়নি।'); }
  else if (E >= 3 && pLow <= 0.10 && ratio > 1) {
    why = base + ' ' + L('Chance alone would give a result this low in ' + chance(pLow) + ' of cases.', 'শুধু ভাগ্যের কারণে এত কম হওয়ার সম্ভাবনা ' + chance(pLow) + '।') + (ctrTxt ? ' ' + ctrTxt : '') + (cvrTxt ? ' ' + cvrTxt : '');
    if (ratio >= 3 || (lowCtr && lowCvr)) { code = 'stop'; next = L('Turn it off. If the offer still matters, start again with a new ad.', 'বন্ধ করুন। অফারটা দরকার হলে নতুন অ্যাড দিয়ে শুরু করুন।'); }
    else if (lowCtr) { code = 'creative'; next = L('People who click do buy. Test a new image, video or first line on the same audience.', 'যারা ক্লিক করে তারা কেনে। একই অডিয়েন্সে নতুন ছবি, ভিডিও বা প্রথম লাইন টেস্ট করুন।'); }
    else if (lowCvr) { code = 'landing'; next = lpBad ? L('The ad gets clicks but many never see the page. Check loading speed on mobile data first, then price, stock and the order form.', 'ক্লিক আসে, কিন্তু অনেকে পেজই দেখে না। আগে মোবাইল ডেটায় লোডিং স্পিড, তারপর দাম, স্টক ও অর্ডার ফর্ম দেখুন।') : L('The ad gets clicks. Check that the page shows the same product, price and offer, and test the order form on a phone.', 'অ্যাডে ক্লিক আসে। পেজে একই পণ্য, দাম ও অফার আছে কি না দেখুন, আর ফোনে অর্ডার ফর্ম টেস্ট করুন।'); }
    else { code = 'stop'; next = a.rest_cpm && a.cpm > 1.3 * a.rest_cpm ? L('Neither the ad nor the page stands out as the problem; the impressions are expensive (high CPM). Stop it or try another audience.', 'অ্যাড বা পেজ আলাদা করে দুর্বল নয়; ইমপ্রেশনের দাম বেশি (CPM)। বন্ধ করুন বা অন্য অডিয়েন্স দেখুন।') : L('No single cause stands out in this export, so stopping it is the safe choice.', 'এই রিপোর্টে একক কোনো কারণ স্পষ্ট নয়, তাই বন্ধ করাই নিরাপদ।'); }
  }
  else if (E < 3 && a.impressions >= 5000 && a.rest_ctr && a.ctr < 0.5 * a.rest_ctr) { code = 'creative'; why = L('Too few ' + unit + 's to judge the cost, but the click rate is already clear.', 'খরচ বিচার করার মতো অর্ডার হয়নি, তবে ক্লিকের হার স্পষ্ট।') + ' ' + ctrTxt; next = L('Change the creative before spending more.', 'আরও খরচের আগে ক্রিয়েটিভ বদলান।'); }
  else if (n >= 8 && ratio <= 0.8 && pHigh <= 0.10) {
    why = base + ' ' + L('Chance alone would give a result this good in ' + chance(pHigh) + ' of cases.', 'শুধু ভাগ্যে এত ভালো হওয়ার সম্ভাবনা ' + chance(pHigh) + '।');
    if (a.freq && a.freq > 3.5) { code = 'keep'; next = L('Good, but each person has already seen it ' + one(a.freq) + ' times on average. The audience is small, so more budget may only repeat the ad.', 'ভালো, তবে একজন মানুষ গড়ে ' + one(a.freq) + ' বার দেখেছে। অডিয়েন্স ছোট, বাজেট বাড়ালে একই মানুষ বারবার দেখবে।'); }
    else { code = 'scale'; next = L('Raise the budget in small steps and check the cost per ' + unit + ' again after each step.', 'বাজেট ধাপে ধাপে বাড়ান, প্রতি ধাপের পর অর্ডার প্রতি খরচ আবার দেখুন।'); }
  }
  else if (E < 3) { code = 'wait'; why = base + ' ' + L('That is too little to judge.', 'বিচার করার জন্য এটা যথেষ্ট নয়।'); next = L('Decide after about ' + money(3 * T - a.spend) + ' more spend, when an on-target ad should have about 3 ' + unit + 's.', 'আরও প্রায় ' + money(3 * T - a.spend) + ' খরচের পর সিদ্ধান্ত নিন, তখন টার্গেট অনুযায়ী প্রায় ' + N(3) + 'টি অর্ডার থাকার কথা।'); }
  else if (ratio <= 1) { code = 'keep'; why = base + ' ' + L('That meets the target.', 'টার্গেট পূরণ হচ্ছে।'); next = L('The margin is not yet large or certain enough to add budget.', 'বাজেট বাড়ানোর মতো ব্যবধান এখনো বড় বা নিশ্চিত নয়।'); }
  else { code = 'wait'; why = base + ' ' + L('It is above the allowed cost, but chance alone would give this in ' + chance(pLow) + ' of cases.', 'খরচ টার্গেটের একটু বেশি, তবে শুধু ভাগ্যেও এমন হতে পারে ' + chance(pLow) + ' ক্ষেত্রে।'); next = L('Leave it as it is and look again with more data.', 'এখন বদলাবেন না, আরও ডেটা নিয়ে আবার দেখুন।'); }
  a.code = code; a.action = LABEL[code][bnMode ? 1 : 0]; a.why = why; a.next = next; a.low_ctr = !!lowCtr; a.low_cvr = !!lowCvr;
}
const ORD = ['stop', 'creative', 'landing', 'scale', 'keep', 'wait']; ctx.ads.sort((x, y) => ORD.indexOf(x.code) - ORD.indexOf(y.code) || y.spend - x.spend);"""),
         ("code", "Plan the budget shift", r"""
// work in whole taka (or cents), so the plan adds up exactly
const k = ctx.currency === 'BDT' ? 1 : 100; const A = ctx.ads.filter(a => a.spend > 0);
const total = Math.round(A.reduce((s, a) => s + a.spend, 0) * k);
const share = (amount, w) => { const W = w.reduce((s, x) => s + x, 0); const raw = w.map(x => W ? amount * x / W : 0), out = raw.map(Math.floor); let left = amount - out.reduce((s, x) => s + x, 0); raw.map((x, i) => [x - Math.floor(x), i]).sort((x, y) => y[0] - x[0]).slice(0, left).forEach(([, i]) => out[i]++); return out; };
const now = share(total, A.map(a => a.spend)); const CUT = { stop: 1, creative: 0.3, landing: 0.3 }, UP = 0.2;
const next = now.map((v, i) => v - Math.round(v * (CUT[A[i].code] || 0))); const freed = total - next.reduce((s, x) => s + x, 0);
const ups = A.map((a, i) => i).filter(i => A[i].code === 'scale'), caps = ups.map(i => Math.floor(now[i] * UP)), room = caps.reduce((s, x) => s + x, 0); const give = Math.min(freed, room);
const got = share(give, caps); ups.forEach((i, j) => { next[i] += got[j]; }); const hold = freed - give;
const rows = A.map((a, i) => ({ name: a.name, now: now[i] / k, next: next[i] / k, change: (next[i] - now[i]) / k })); if (hold) rows.push({ name: L('Held back for a new test ad', 'নতুন টেস্ট অ্যাডের জন্য রাখা'), now: 0, next: hold / k, change: hold / k, hold: true });
const sum = rows.reduce((s, r) => s + Math.round(r.next * k), 0); if (sum !== total) throw new Error('The budget plan does not add up.');
ctx.shift = { moved: freed / k, given: give / k, hold: hold / k, total_now: total / k, total_next: sum / k, rows,
  note: !freed ? L('No ad qualifies for a cut, so no budget is moved.', 'কোনো অ্যাডের বাজেট কমানোর মতো প্রমাণ নেই, তাই বাজেট সরানো হয়নি।')
    : L('Sample rules: Stop frees all of the spend, a fix frees 30%, and a Scale ad gets at most 20% more. ' + (hold ? money(hold / k) + ' is held back for a new test ad.' : 'Everything freed goes to the Scale ads.'), 'নমুনা নিয়ম: বন্ধ করলে পুরো খরচ, ঠিক করতে হলে ' + N(30) + '% কমে, আর ভালো অ্যাড সর্বোচ্চ ' + N(20) + '% বেশি পায়। ' + (hold ? money(hold / k) + ' নতুন টেস্ট অ্যাডের জন্য রাখা হয়েছে।' : 'কমানো পুরো টাকা ভালো অ্যাডে গেছে।')) };""")], h=400)


# ============================================================================================
# SW3 · Summary + ad ideas (AI) with a code guard
# ============================================================================================
def sw3():
    sub("szCsAdsRText0003", "CS-ADS · Ads report · 3 Summary + ad ideas (AI) with a code guard",
        "## Sub-workflow 3 · Words\nThe free LLM gets the decision and the reason per ad as words. It gets **no amounts, rates or budget**. It writes a short summary and two new texts for ads that need a new creative.\n\n"
        "**Guard in code:** a summary sentence with a digit, or one that gives an ad a different action than the rules, is removed. An ad text is rejected if it has a number that is not in the product facts, an offer or claim that is not in the facts, or speaks about the reader's personal traits. If too little is left, code writes the text and says so.",
        [("brief", "Build the writing prompt", r"""
const W = { stop: 'stop it', creative: 'needs a new creative', landing: 'the landing page needs work, not the ad', wait: 'wait, not enough evidence yet', scale: 'works well, raise the budget in small steps', keep: 'keep running without changes' };
const WB = { stop: 'বন্ধ করতে হবে', creative: 'নতুন ছবি বা ভিডিও দরকার', landing: 'অ্যাড ঠিক আছে, পণ্যের পেজ ঠিক করতে হবে', wait: 'এখনো সিদ্ধান্ত নেওয়ার মতো ডেটা নেই', scale: 'সবচেয়ে ভালো চলছে, বাজেট ধাপে ধাপে বাড়ানো যায়', keep: 'ভালো চলছে, যেমন আছে তেমন চলুক' };
const facts = ctx.ads.slice(0, 20).map(a => ({ ad: a.name, decision: bnMode ? WB[a.code] : W[a.code], reason: [a.low_ctr ? L('few people click', 'কম মানুষ ক্লিক করে') : '', a.low_cvr ? L('people click but few buy', 'মানুষ ক্লিক করে কিন্তু কম কেনে') : '', a.code === 'wait' ? (a.expected < 3 ? L('very little data', 'ডেটা খুব কম') : L('close to the target, the result could still go either way', 'টার্গেটের কাছাকাছি, ফল এখনো যেকোনো দিকে যেতে পারে')) : ''].filter(Boolean).join('; ') }));
const win = ctx.ads.filter(a => a.code === 'scale' || a.code === 'keep').sort((x, y) => (x.cpa || 1e9) - (y.cpa || 1e9)).map(a => a.name);
ctx.need = ctx.product ? ctx.ads.filter(a => a.code === 'creative' || a.code === 'stop').slice(0, 3).map((a, i) => ({ ref: 'W' + (i + 1), ad: a.name })) : [];
const overall = !ctx.ads.some(a => a.expected >= 3) ? 'too early to say, the data is too small' : ctx.goal.type === 'cpa' ? (ctx.account.cpa_d !== null && ctx.account.cpa_d <= ctx.goal.target ? 'the account as a whole meets its target' : 'the account as a whole misses its target') : (ctx.account.roas_d >= ctx.goal.target ? 'the account as a whole is above break-even' : 'the account as a whole is below break-even');
""" + gbody(
            "`You help a small online shop read its ads report. The decisions below were made by code and are final. LANGUAGE for all text: ${bnMode ? 'natural Bangla in Bengali script' : 'simple English'}.\nOVERALL: ${overall}${ctx.goal.rate < 100 ? ', after removing orders that were not delivered' : ''}\nDECISIONS: ${JSON.stringify(facts)}\nADS THAT DO WELL: ${win.length ? win.join('; ') : 'none proven yet'}\nPRODUCT FACTS (the only facts you may use in ads): <<<${ctx.product || 'none'}>>>\nADS THAT NEED NEW TEXT: ${JSON.stringify(ctx.need)}\n"
            "Return summary (3 to 4 short sentences for the owner: which ads do well, taken only from ADS THAT DO WELL; what goes wrong with each weak ad and what the decision is; which ads are still undecided and the reason given for each; use the exact ad names; never contradict a decision; no digits, amounts or percentages; everyday words; there are no other ads than the ones listed${bnMode ? ', সহজ চলিত বাংলা, অনুবাদের মতো শোনাবে না' : ''}), ideas (exactly 2 for each ref in ADS THAT NEED NEW TEXT, or an empty list when there are none; the 2 must use different angles, such as the material, the use, the occasion or the way of ordering).\n"
            "Each idea: ref, primary_text (2 to 3 short complete sentences, starts with something concrete about the product), headline (3 to 6 words). Use only the product facts. Do not invent a discount, free or fast delivery, deadline, rating, number of customers, award, guarantee, health effect, or a quality word such as premium, fresh, soft, vibrant, affordable or durable. Do not describe or guess the reader's age, body, health, religion or money. A price may appear only exactly as written in the facts.`",
            schema=S({"summary": STR, "ideas": LIST({"ref": STR, "primary_text": STR, "headline": STR})}), temp=0.4, max_tokens=3000)),
         ("llm", LLM, ""),
         ("parse", "Guard every sentence (code)", r"""
if (!ai) ctx.fallbacks.push(L('Summary and ad ideas: written by code (free AI busy)', 'সারাংশ ও অ্যাডের লেখা কোডে তৈরি (ফ্রি AI ব্যস্ত)'));
const A = ctx.ads, lc = s => String(s ?? '').toLowerCase(), clean = s => String(s ?? '').replace(/[*_#`]/g, '').replace(/[\u2010\u2011]/g, '-').replace(/[\u2013\u2014]/g, ', ').replace(/\s+,/g, ',').replace(/\s+/g, ' ').trim();
const why = []; let removed = 0, cut = 0; const no = w => { removed++; if (!why.includes(w)) why.push(w); };
const flat = t => lc(t).replace(/\s*-\s*/g, '-').replace(/["“”‘’']/g, '');
const names = A.map(a => ({ n: flat(a.name), c: a.code })).sort((x, y) => y.n.length - x.n.length);
const GOODW = /\b(best|winner|strong(est)?|(works?|performs?|performing|doing|does) (very )?well|successful)\b|সবচেয়ে ভালো|সবচেয়ে ভালো|ভালো (কাজ|চলছে|করছে|ফল)|সেরা|সফল/i, UPW = /\b(scal(e|ing)|increas\w*|rais(e|ing)|more budget|add budget)\b|বাড়া|বাড়া/i, OFF = /\b(stop\w*|paus(e|ed|ing)|turn(ed)? off|switch(ed)? off)\b|বন্ধ/i, NOT = /\b(not|never|no|before|don't|avoid|until)\b|না\b|নয়|নয়|আগে/i;
const sentOk = s => { let t = flat(s); const hit = []; for (const x of names) if (x.n.length > 2 && t.includes(x.n)) { hit.push(x.c); t = t.split(x.n).join(' '); } if (/[0-9০-৯]|%|৳/.test(t)) return false; if (/\b(guarantee\w*|definitely|certainly)\b|নিশ্চিতভাবে|গ্যারান্টি/i.test(t)) return false;
  if (/earlier list|(the|these|all) decisions (match|follow)|অনির্ধারিত/i.test(t)) return false;
  if (hit.length && GOODW.test(t) && !NOT.test(t) && !hit.some(c => c === 'scale' || c === 'keep')) return false; if (hit.length && UPW.test(t) && !NOT.test(t) && !hit.includes('scale')) return false; if (hit.length && OFF.test(t) && !NOT.test(t) && !hit.includes('stop')) return false; return true; };
const sents = clean((ai || {}).summary).match(/[^.!?।]+[.!?।]+/g) || []; const good = sents.map(s => s.trim()).filter(s => { const k = sentOk(s); if (!k) cut++; return k; }).slice(0, 5);
const by = c => A.filter(a => a.code === c).map(a => a.name), j = l => l.slice(0, 4).join(', ');
const fb = [by('scale').length ? L('Works well: ' + j(by('scale')) + '.', 'ভালো চলছে: ' + j(by('scale')) + '।') : '', by('stop').length ? L('To stop: ' + j(by('stop')) + '.', 'বন্ধ করার মতো: ' + j(by('stop')) + '।') : '', by('creative').length ? L('Needs a new creative: ' + j(by('creative')) + '.', 'নতুন ক্রিয়েটিভ দরকার: ' + j(by('creative')) + '।') : '', by('landing').length ? L('Gets clicks but the page does not sell: ' + j(by('landing')) + '.', 'ক্লিক আসে কিন্তু পেজে বিক্রি হয় না: ' + j(by('landing')) + '।') : '', by('wait').length ? L('Not decided yet: ' + j(by('wait')) + '.', 'এখনো সিদ্ধান্ত নেওয়া যায় না: ' + j(by('wait')) + '।') : ''].filter(Boolean).join(' ');
ctx.summary = good.length >= 2 ? good.join(' ') : fb; if (ai && good.length < 2) ctx.fallbacks.push(L('Summary: written by code (AI text did not pass the check)', 'সারাংশ কোডে লেখা (AI-এর লেখা যাচাইয়ে টেকেনি)')); ctx.summary_cut = cut;
const T = ctx.account, G = ctx.goal, cod = G.rate < 100, big = A.filter(a => a.expected >= 3).length;
const val = G.type === 'cpa' ? (T.cpa_d === null ? null : money(T.cpa_d)) : N(T.roas_d.toFixed(2));
ctx.lead = !big ? L('No ad has enough data for a decision yet.', 'এখনো কোনো অ্যাডের সিদ্ধান্ত নেওয়ার মতো ডেটা নেই।') : val === null ? L('There are no ' + ctx.unit + 's yet.', 'এখনো কোনো অর্ডার আসেনি।')
  : G.type === 'cpa' ? L('One ' + (cod ? 'delivered ' : '') + ctx.unit + ' costs ' + val + ' against a target of ' + money(G.target) + '.', 'প্রতি ' + (cod ? 'ডেলিভার হওয়া ' : '') + 'অর্ডারে খরচ ' + val + ', টার্গেট ' + money(G.target) + '।') : L((cod ? 'Delivered ROAS' : 'ROAS') + ' is ' + val + ' against a break-even of ' + N(G.target) + '.', (cod ? 'ডেলিভার হওয়া অর্ডারে ' : '') + 'ROAS ' + val + ', ব্রেক-ইভেন ' + N(G.target) + '।');
const own = []; if (ctx.recon.bad) own.push(L('The total row does not match the sum of the ads. Export the report again without filters.', 'মোটের সারির সাথে অ্যাডগুলোর যোগফল মেলে না। ফিল্টার ছাড়া আবার এক্সপোর্ট করুন।'));
const first = c => A.find(a => a.code === c); const q = n => '"' + n + '"';
if (first('landing')) own.push(L('Open the page behind ' + q(first('landing').name) + ' on a phone with mobile data and place a test order.', q(first('landing').name) + ' অ্যাডের পেজ ফোনে মোবাইল ডেটা দিয়ে খুলুন আর একটি টেস্ট অর্ডার করুন।'));
if (first('stop')) own.push(L('Before you switch off ' + q(first('stop').name) + ', check that the pixel or shop was not missing orders in this period.', q(first('stop').name) + ' বন্ধ করার আগে দেখুন এই সময়ে পিক্সেল বা শপ থেকে অর্ডার বাদ পড়েনি।'));
own.push(L('Compare the ' + ctx.unit + 's in this report with your own order list for the same days.', 'একই দিনের নিজের অর্ডার তালিকার সাথে রিপোর্টের অর্ডার মিলিয়ে দেখুন।'));
if (cod) own.push(L('The ' + G.rate + '% delivery rate is used for every ad. If one ad brings more refused orders, its real cost is higher.', N(G.rate) + '% ডেলিভারির হার সব অ্যাডে ধরা হয়েছে। কোনো অ্যাডে ফেরত বেশি হলে তার আসল খরচও বেশি।'));
ctx.checks = own.slice(0, 4); ctx.enough = big > 0;
// ---- ad ideas
const PF = lc(BN2(ctx.product)), nums = s => (BN2(s).match(/\d+(?:[.,]\d+)*/g) || []).map(x => x.replace(/,/g, '')), okN = new Set(nums(PF));
const CLAIM = [[/\b(discount|sale|off\b|offer|save|cheapest|lowest price)|ছাড়|ছাড়|অফার|ডিসকাউন্ট|সবচেয়ে কম/i, 'an offer that is not in the facts'], [/free (delivery|shipping|gift)|ফ্রি|বিনামূল্যে/i, 'something free that is not in the facts'], [/\b(only today|today only|last chance|limited|hurry|ends (soon|today)|few left|selling fast)\b|শেষ সুযোগ|সীমিত|আজই শেষ|স্টক শেষ/i, 'false urgency'],
  [/\b(guarantee\w*|no\.? ?1|number one|best|#1|perfect|award\w*|certified|trusted by|thousands|customers love|top.rated)\b|গ্যারান্টি|সেরা|এক নম্বর|হাজারো|শতভাগ|১০০%/i, 'a claim that is not in the facts'], [/\b(cure\w*|heal\w*|healthy|immunity|weight loss|doctor|organic|pure)\b|রোগ|নিরাময়|নিরাময়|রোগ প্রতিরোধ|ওজন কমা|স্বাস্থ্য|খাঁটি|বিশুদ্ধ/i, 'a health or purity claim'],
  [/\b(quick\w*|fast\w*|same.day|instant\w*|affordable|cheap\w*|premium|luxur\w*|high.quality|quality|vibrant|fresh\w*|soft\w*|durable|long.lasting|authentic|natural\w*|hand ?made|woven with|exclusive|comfort\w*|popular|hassle\w*|feels?|on the skin|ready to ship|in stock|perfect\w*|stunning|safe\w*)\b|তাজা|দ্রুত|প্রিমিয়াম|প্রিমিয়াম|সাশ্রয়ী|সাশ্রয়ী|সস্তা|দীর্ঘস্থায়ী|দীর্ঘস্থায়ী|প্রাকৃতিক|আসল|মানসম্মত|উন্নত|পুষ্টি|আরামদায়ক|আরামদায়ক/i, 'a quality word that is not in the facts'],
  [/\b(are you (over|under|fat|single|sick|poor|muslim|hindu|christian|diabetic|pregnant)|your (age|weight|disease|religion|debt)|other (muslims|hindus|singles))\b|আপনার (বয়স|ওজন|রোগ|ধর্ম|ঋণ)|আপনি কি (অসুস্থ|মোটা|মুসলিম|হিন্দু)/i, 'a personal trait of the reader'], [/https?:|www\.|\[(?:phone|email|link)\]|01\d{9}/i, 'a link or phone number']];
const okAd = d => { const t = clean(d.primary_text) + ' ' + clean(d.headline); if (clean(d.primary_text).length < 30 || clean(d.headline).length < 4) return 'an incomplete text'; if (nums(t).some(x => !okN.has(x))) return 'a number that is not in the facts';
  const NW = { two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10 }; for (const [w, n] of Object.entries(NW)) if (new RegExp('\\b' + w + '\\b', 'i').test(t) && !PF.includes(w) && !okN.has(String(n))) return 'a number that is not in the facts';
  for (const [re, w] of CLAIM) { const m = lc(t).match(re); if (m && !PF.includes(lc(BN2(m[0])))) return w; } if (bnMode && !/[ঀ-৿]/.test(t)) return 'the wrong language'; return ''; };
ctx.ideas = [];
for (const w of ctx.need) { const mine = arr((ai || {}).ideas).filter(d => String((d || {}).ref).toUpperCase().trim() === w.ref).slice(0, 3); const ok = []; for (const d of mine) { const bad = okAd(d); if (bad) no(bad); else if (ok.length < 2) ok.push({ ad: w.ad, headline: clean(d.headline).slice(0, 70), primary_text: clean(d.primary_text).slice(0, 420), by: 'ai' }); }
  if (!ok.length) { const s = ctx.product.split(/(?<=[^\d][.!?।])\s+/); ok.push({ ad: w.ad, headline: (s[0] || '').split(/[,.।]/)[0].split(' ').slice(0, 7).join(' ').replace(/(\s+(with|and|of|in|for|a|an|the|to|on))+$/i, ''), primary_text: ctx.product + ' ' + L('Send us a message to order.', 'অর্ডার করতে মেসেজ দিন।'), by: 'code' }); }
  ctx.ideas.push(...ok); }
ctx.guard = { removed, why };""")], h=340)


# ============================================================================================
# Main workflow + form entry
# ============================================================================================
def ads():
    sw1(); sw2(); sw3()
    wf = WF("CASE · AI Facebook Ads Report Analyzer (public demo · main)", "szCsAdsRMain0001")
    arch_note(wf, "## AI Facebook Ads Report Analyzer\nEntry points: n8n form `/form/demo-ads-report-analyzer`, custom web UI `GET /webhook/ads-report-analyzer` and its JSON API `POST /webhook/ads-report-analyzer-api`.\n\n"
              "Start (check input, rate limit) → **SW1** read the export and reconcile totals (code) → **SW2** metrics, delivered-order correction, rules with a minimum-data check, budget shift (code) → **SW3** summary and new ad texts (AI) with a guard in code → action list.\n\n"
              "No Meta account is connected: the demo reads only pasted text. Not affiliated with Meta. Fictional samples · free models (Groq gpt-oss, OpenRouter :free) with a labelled rule-based fallback. Production: scheduled report import, order status from the shop system, a person approves every change.", h=420)
    multi_main(wf, "ads-report-analyzer", "ads-report-analyzer-api", ui_j.page_html(), r"""
const bnD = s => String(s ?? '').replace(/[০-৯]/g, c => '০১২৩৪৫৬৭৮৯'.indexOf(c));
const csv = String(pick(f, 'csv', 'Ads report (CSV with a header row)') || '').replace(/\r\n?/g, '\n').trim();
if (csv.length < 40 || !csv.includes('\n')) throw new Error('Please paste the CSV export with its header row and at least one ad. / হেডারসহ CSV রিপোর্ট পেস্ট করুন।');
if (csv.length > 60000) throw new Error('This export is too large for the demo (60,000 characters). Please filter the report. / রিপোর্টটি ডেমোর জন্য বড়।');
const type = /roas/i.test(String(pick(f, 'goal', 'Judge ads by'))) ? 'roas' : 'cpa';
const n = v => { const s = bnD(v).replace(/[,\s%৳$]|tk\.?|bdt|usd/gi, ''); return s === '' ? null : Number(s); };
const target = n(pick(f, 'target', 'Target cost per order, or break-even ROAS'));
if (target === null || !isFinite(target) || target <= 0) throw new Error(type === 'roas' ? 'Please enter your break-even ROAS, for example 2.2. / ব্রেক-ইভেন ROAS লিখুন, যেমন 2.2।' : 'Please enter the most you can pay for one order, in the currency of the report. / একটি অর্ডারে সর্বোচ্চ কত খরচ করতে পারেন লিখুন।');
if (type === 'roas' && target > 50) throw new Error('A break-even ROAS above 50 looks like a cost. Choose "Target cost per order" for an amount of money.');
let rate = n(pick(f, 'delivered', 'Orders delivered %')); if (rate === null) rate = 100;
if (!isFinite(rate) || rate < 1 || rate > 100) throw new Error('Orders delivered must be between 1 and 100 percent. / ডেলিভারির হার ১ থেকে ১০০ এর মধ্যে দিন।');
const mask = s => String(s).replace(/\S+@\S+\.\S+/g, '[email]').replace(/https?:\/\/\S+/g, '[link]').replace(/(?:\+?88)?01[3-9]\d{2}[-\s]?\d{6}/g, '[phone]');
const shop = clip(mask(String(pick(f, 'shop', 'Shop (fictional)') || 'Demo shop (fictional)').trim()), 60), product = clip(mask(String(pick(f, 'product', 'Product facts for new ad ideas') || '').replace(/\s+/g, ' ').trim()), 600);
const language = /bang|বাং/i.test(String(pick(f, 'language', 'Summary and ads in'))) ? 'Bangla' : 'English';
return [{ json: { ctx: { via, t0, csv, shop, product, language, goal: { type, target, rate }, fallbacks: [], models: [] } } }];""",
               [("SW1 · Read + reconcile (code)", "szCsAdsRRead0001", False),
                ("SW2 · Metrics, rules, budget (code)", "szCsAdsRRule0002", False),
                ("SW3 · Summary + ad ideas (AI + guard)", "szCsAdsRText0003", False)],
               r"""
const R = (v, d = 2) => v === null || v === undefined || !isFinite(v) ? null : Math.round(v * 10 ** d) / 10 ** d;
const K = ['spend', 'impressions', 'clicks', 'lpv', 'orders', 'value', 'ctr', 'cpc', 'cpm', 'cvr', 'cpa', 'cpa_d', 'roas', 'roas_d'], slim = a => Object.fromEntries(K.map(k => [k, R(a[k])]));
const u = ctx.unit, result = { seconds: Math.round((Date.now() - ctx.t0) / 1000), models: [...new Set(ctx.models)], fallbacks: ctx.fallbacks, shop: ctx.shop, language: ctx.language, currency: ctx.currency, period: ctx.period, unit: u, unit_label: u === 'order' ? 'Orders' : 'Results', click_basis: ctx.click_basis,
  goal: { type: ctx.goal.type, target: ctx.goal.target, rate: ctx.goal.rate, allowed_per_placed_order: R(ctx.goal.allowed) }, enough: ctx.enough, lead: ctx.lead, summary: ctx.summary, checks: ctx.checks, account: slim(ctx.account),
  ads: ctx.ads.map(a => ({ name: a.name, parent: a.parent, code: a.code, action: a.action, why: a.why, next: a.next, expected: a.expected, frequency: R(a.freq), ...slim(a) })), shift: ctx.shift, ideas: ctx.ideas, guard: ctx.guard, summary_sentences_removed: ctx.summary_cut, recon: ctx.recon,
  notice: 'No Meta account is connected. Samples are fictional. Independent demo, not affiliated with Meta.' };
const m = v => v === null || v === undefined ? '-' : (ctx.currency === 'USD' ? '$' + v.toFixed(2) : (ctx.currency === 'BDT' ? 'Tk ' : ctx.currency + ' ') + Math.round(v).toLocaleString('en-IN'));
const COL = { stop: '#d93a3f', creative: '#c27c0e', landing: '#7a4bd0', scale: '#1f9d55', keep: '#0a84ff', wait: '#5b6b80' };
const html = '<div style="text-align:center">' + BADGE(m(result.account.spend) + ' spent', '#0a84ff') + ' ' + BADGE(result.account.orders + ' ' + u + 's', '#5e5ce6') + '</div>' +
  P('<small>No Meta account is connected. This demo reads only the pasted text and is not affiliated with Meta.</small>') + (ctx.fallbacks.length ? P('<b>' + esc(ctx.fallbacks.join(' · ')) + '</b>') : '') +
  '<div ' + CARD + '><b>Summary · ' + esc(ctx.shop) + '</b>' + P('<b>' + esc(ctx.lead) + '</b> ' + esc(ctx.summary)) + UL(ctx.checks) + '</div>' +
  '<div ' + CARD + '><b>What to do with each ad</b>' + result.ads.map(a => '<div style="border-top:1px solid #eef2f7;padding:10px 0;margin-top:8px"><b>' + esc(a.name) + '</b> ' + BADGE(a.action, COL[a.code]) + P(esc(a.why) + (a.next ? ' <span style="color:#5b6b80">' + esc(a.next) + '</span>' : '')) + '</div>').join('') + '</div>' +
  '<div ' + CARD + '><b>Budget shift plan</b>' + (ctx.shift.moved ? GRID(['Ad', 'Now', 'Plan'], ctx.shift.rows.map(r => [esc(r.name), m(r.now), '<b>' + m(r.next) + '</b>']).concat([['<b>Total</b>', m(ctx.shift.total_now), '<b>' + m(ctx.shift.total_next) + '</b>']])) : '') + P(esc(ctx.shift.note)) + '</div>' +
  (ctx.ideas.length ? '<div ' + CARD + '><b>New ad ideas</b>' + ctx.ideas.map(d => P('<b>' + esc(d.headline) + '</b><br>' + esc(d.primary_text) + '<br><small>To replace: ' + esc(d.ad) + (d.by === 'code' ? ' · code draft' : '') + '</small>')).join('') + '</div>' : '') +
  '<div ' + CARD + '><b>Report check</b>' + (ctx.recon.bad ? P('<b style="color:#d93a3f">The total row does not match the ads.</b>') : '') + P(esc(ctx.recon.notes.join(' '))) + '</div>' +
  P('<small>All metrics: <a href="https://n8n.saizul.com/webhook/ads-report-analyzer">open the web version</a>.</small>') + FOOT;""",
               "Ads report analyzed", rate=(20, 80))
    wf.dump()
    s = ui_j.SAMPLES[0]
    form_entry("szCsAdsRForm0001", "CS-ADS · Ads report · Form entry (public n8n form)", "szCsAdsRMain0001", "AI Facebook Ads Report Analyzer · live demo",
               "Paste the CSV export of an ads report. Connected n8n workflows check the totals, calculate CPA and ROAS, correct them for delivered orders and say which ad to stop, fix, wait for or scale. No Meta account is connected and the sample is fictional. Independent demo, not affiliated with Meta.\n\nWeb version with all metrics: https://n8n.saizul.com/webhook/ads-report-analyzer",
               "demo-ads-report-analyzer", [
                   field("Shop (fictional)", "shop", extra={"defaultValue": s["shop"]}),
                   field("Ads report (CSV with a header row)", "csv", "textarea", required=True, extra={"defaultValue": s["csv"]}),
                   field("Judge ads by", "goal", "dropdown", options=["Target cost per order", "Break-even ROAS"]),
                   field("Target cost per order, or break-even ROAS", "target", required=True, extra={"defaultValue": s["target"]}),
                   field("Orders delivered %", "delivered", extra={"defaultValue": s["delivered"]}),
                   field("Product facts for new ad ideas", "product", "textarea", extra={"defaultValue": s["product"]}),
                   field("Summary and ads in", "language", "dropdown", options=["English", "Bangla"]),
               ], "Analyze report", "Ads report analyzed")
    return wf.id


ALL = {"ads": ads}

if __name__ == "__main__":
    for k in sys.argv[1:] or list(ALL):
        ALL[k]()
    print("built", sys.argv[1:] or list(ALL), "into", OUT)
