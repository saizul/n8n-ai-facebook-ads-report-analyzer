# AI Facebook Ads Report Analyzer

Paste the CSV export of a Facebook and Instagram ads report with a target cost per order or a break-even ROAS. Five connected n8n workflows check the totals, calculate CTR, CPC, CPM, CPA and ROAS in code, correct them for cash on delivery orders that customers refuse, and give every ad one decision: stop, fix the creative, fix the landing page, wait, keep or scale. AI writes only the plain summary and new ad texts, and code checks them. Samples are fictional, no Meta account is connected, and the demo is not affiliated with Meta.

**Live web UI:** https://n8n.saizul.com/webhook/ads-report-analyzer  
**n8n form version:** https://n8n.saizul.com/form/demo-ads-report-analyzer  
**Case study:** https://saizul.com/project/?id=ai-ads-report-analyzer

![A decision for each ad with the reason: expected orders against real orders, and the weak point (fictional clothing shop)](screenshots/ui-actions.webp)

> **Note:** This public demo runs on free AI models (Groq gpt-oss and OpenRouter free models), so accuracy is limited. With paid, better models the output is much better.
>
> **নোট:** এই ডেমোতে ফ্রি AI মডেল ব্যবহার করা হয়েছে, তাই নির্ভুলতা সীমিত। পেইড ও উন্নত মডেল ব্যবহার করলে আউটপুট অনেক ভালো হবে।

## The problem

Small shops look at an ads report and see twenty columns but no answer. An ad with one lucky order looks like a winner, a new ad is switched off after a few hundred taka, and the ROAS in the report counts cash on delivery orders that later come back. A general chatbot can talk about the report, but it can also add up numbers wrongly or invent a reason. The shop owner needs three plain things: is there enough data to judge this ad, what is the weak point, and where should the money go.

## Architecture

```mermaid
flowchart LR
  S0["Report CSV in<br/><small>any column order · Tk or USD</small>"]
  S1["Check + rate limit<br/><small>target · delivery rate</small>"]
  S2["SW1 · Read + reconcile<br/><small>code · total row · duplicates</small>"]
  S3["SW2 · Metrics<br/><small>code · CPA · delivered ROAS</small>"]
  S4["Rules<br/><small>code · enough data? weak point?</small>"]
  S5["Budget shift<br/><small>code · adds up exactly</small>"]
  S6["SW3 · Summary + ad texts<br/><small>AI · sees no amounts</small>"]
  S7["Guard<br/><small>code · numbers · claims · decisions</small>"]
  S8["Action list<br/><small>web UI · JSON · form</small>"]
  S0 --> S1
  S1 --> S2
  S2 --> S3
  S3 --> S4
  S4 --> S5
  S5 --> S6
  S6 --> S7
  S7 --> S8
  classDef ai fill:#eef0ff,stroke:#5e5ce6
  class S6 ai
```

| Entry point | URL | Returns |
|---|---|---|
| Custom web UI | `GET /webhook/ads-report-analyzer` | HTML page (`ui/index.html`), served by a Respond to Webhook node |
| JSON API | `POST /webhook/ads-report-analyzer-api` | JSON used by the web UI (CORS enabled, errors returned as `{ok:false,error}`) |
| n8n form | `/form/demo-ads-report-analyzer` | Server-rendered result page (separate small workflow that calls the main one) |

### Example API call

```bash
curl -s -X POST https://n8n.saizul.com/webhook/ads-report-analyzer-api -H 'Content-Type: application/json' \
  -d '{"shop":"Demo shop","goal":"cpa","target":250,"delivered":78,"language":"English","product":"","csv":"Ad name,Amount spent (BDT),Impressions,Link clicks,Purchases\nVideo A,14200,118000,2360,104\nBanner B,5200,48000,288,3"}'
```

## Workflows (5)

| File | Workflow | What it does |
|---|---|---|
| `workflows/sub1-read.json` | CS-ADS · Ads report · 1 Read + reconcile (code only) | No AI. Finds the header row and the separator, recognises the usual Ads Manager column names in any order and reads the currency from the header. Daily rows of the same ad are added up and exact duplicates are left out. The total row is compared with the sum of the ads, and the reported CTR, CPC, CPM, cost per result and ROAS are compared with a fresh calculation. Different result types are never mixed. |
| `workflows/sub2-rules.json` | CS-ADS · Ads report · 2 Metrics, rules, budget shift (code only) | No AI. Calculates every ratio from the raw columns and corrects cost and ROAS for the share of orders that are delivered. A Poisson check compares the orders an on-target ad should have brought with the orders it did bring, so an ad is judged only when chance is an unlikely explanation. Weak ads are sorted by cause: low CTR means the creative, clicks that do not buy mean the landing page. The budget plan moves money inside the same total and is verified to the last taka or cent. |
| `workflows/sub3-text.json` | CS-ADS · Ads report · 3 Summary + ad ideas (AI) with a code guard | The free LLM receives the decision and the reason per ad as words, never the amounts. It writes a short summary in English or Bangla and two new texts for ads that need a new creative, using only the product facts from the form. A guard in code removes summary sentences with digits or with a different decision, and rejects ad texts with a number, offer, urgency or claim that is not in the facts, or that speak about personal traits of the reader. |
| `workflows/main.json` | CASE · AI Facebook Ads Report Analyzer (public demo · main) | Serves the custom web UI (GET) and its JSON API (POST) from one workflow, and is also called by the form entry workflow. Checks the target and the delivery rate, masks phone numbers, emails and links in the free text, applies an hourly and daily rate limit, calls the three sub-workflows and turns a failed step into a friendly message. |
| `workflows/form-entry.json` | CS-ADS · Ads report · Form entry (public n8n form) | A small public n8n form workflow that sends the report to the main workflow and shows the result page. It is separate because n8n does not allow a Form Trigger and Respond to Webhook nodes in one workflow. |

## What code decides (not the AI)

| Step | Rule in code |
|---|---|
| Columns | Header row found in the first 15 lines; comma, tab, semicolon or pipe; Ads Manager names in any order; currency from `Amount spent (BDT)` |
| Rows | Daily rows of one ad are added up, exact duplicates left out, reach never summed, different result types never mixed |
| Reconcile | Total row against the sum of the ads; reported CTR, CPC, CPM, cost per result and ROAS against a fresh calculation |
| Allowed cost per placed order | `target CPA x delivery rate`, or `order value x delivery rate / break-even ROAS` |
| Expected orders | `spend / allowed cost per placed order` |
| Weak ad | At least 3 expected orders, cost above target, and a Poisson chance of 10% or less for so few orders |
| Stop | Weak and 3 times the allowed cost or more, or low CTR and low conversion together, or no single cause |
| Fix creative | Weak and link CTR below 70% of the other ads (2,000+ impressions); or too few orders but CTR below half (5,000+ impressions) |
| Fix landing page | Weak and conversion per click below 60% of the other ads (100+ clicks) |
| Scale | 8+ orders, cost 20% or more below target, chance 10% or less; frequency above 3.5 becomes Keep running |
| Wait | Fewer than 3 expected orders, or a result that chance can explain |
| Budget plan | Stop frees 100%, a fix 30%, Scale gets at most +20%, the rest is held back; whole taka or cents, the total is verified |
| Text guard | Removes digits and contradicting decisions from the summary; rejects ad texts with numbers, offers, urgency, claims or personal traits that are not in the product facts |

The thresholds are **sample rules** chosen for this demo, not Meta recommendations. Change them in `generator/projects_j.py`.

No Meta account is connected. This is an independent project, not affiliated with or endorsed by Meta. Facebook and Instagram are trademarks of Meta Platforms, Inc.

### Workflow diagrams (rendered from the workflow JSON)

**Main workflow, diagram rendered from the workflow JSON: web UI and JSON API entry points, rate limit and three sub-workflow calls**

![Main workflow, diagram rendered from the workflow JSON: web UI and JSON API entry points, rate limit and three sub-workflow calls](screenshots/wf-main.webp)

**Sub-workflow 1, diagram rendered from the workflow JSON: code maps the columns, adds up the ads and checks the totals**

![Sub-workflow 1, diagram rendered from the workflow JSON: code maps the columns, adds up the ads and checks the totals](screenshots/wf-sub1-read.webp)

**Sub-workflow 2, diagram rendered from the workflow JSON: metrics, rules and budget shift, all in code**

![Sub-workflow 2, diagram rendered from the workflow JSON: metrics, rules and budget shift, all in code](screenshots/wf-sub2-rules.webp)

**Sub-workflow 3, diagram rendered from the workflow JSON: AI writes the summary and ad texts, code guards them**

![Sub-workflow 3, diagram rendered from the workflow JSON: AI writes the summary and ad texts, code guards them](screenshots/wf-sub3-text.webp)

**Form entry workflow, diagram rendered from the workflow JSON: public n8n form that calls the main pipeline**

![Form entry workflow, diagram rendered from the workflow JSON: public n8n form that calls the main pipeline](screenshots/wf-form.webp)

### More screenshots

**Spend, orders, cost per delivered order and delivered ROAS above a plain summary written by AI and checked by code**

![Spend, orders, cost per delivered order and delivered ROAS above a plain summary written by AI and checked by code](screenshots/ui-summary.webp)

**Metrics re-calculated from the raw columns, with CPA and ROAS before and after the delivery rate**

![Metrics re-calculated from the raw columns, with CPA and ROAS before and after the delivery rate](screenshots/ui-metrics.webp)

**Budget shift plan inside the same total, with money held back for a new test ad**

![Budget shift plan inside the same total, with money held back for a new test ad](screenshots/ui-budget.webp)

**New ad texts that use only the product facts from the form, for a person to approve**

![New ad texts that use only the product facts from the form, for a person to approve](screenshots/ui-ideas.webp)

**Lamp store sample in US dollars, judged by break-even ROAS**

![Lamp store sample in US dollars, judged by break-even ROAS](screenshots/ui-usd.webp)

**A report with too little data: every ad says wait, and no budget is moved**

![A report with too little data: every ad says wait, and no budget is moved](screenshots/ui-small.webp)

**Bangla summary for a fictional honey shop**

![Bangla summary for a fictional honey shop](screenshots/ui-bangla.webp)

**Report check: the total row does not match the sum of the ads**

![Report check: the total row does not match the sum of the ads](screenshots/ui-mismatch.webp)

**Custom web UI served by the n8n workflow itself, with the notice that no Meta account is connected**

![Custom web UI served by the n8n workflow itself, with the notice that no Meta account is connected](screenshots/ui-input.webp)

## Try the demo

1. Open the analyzer. The fictional clothing shop sample is already filled in; there is also a USD lamp store, a report with too little data and a Bangla example whose total row does not match.
2. Press Analyze report. In my tests most runs took 2 to 8 seconds, and one took 49 seconds while the free models were busy.
3. Read the decision for each ad: how many orders an on-target ad should have brought, how many came, and the weak point.
4. Change the delivered orders percentage and see how cost per order and ROAS move.
5. Check the budget shift plan and the report check, then copy an ad idea and edit it before use.

## What it changes

- Every ad gets one decision with the numbers behind it, or a clear "wait for more data"
- Cash on delivery shops see cost and ROAS per delivered order, not per placed order
- A total row that does not match the ads is shown before anyone acts on the report
- The budget plan always adds up to the same total, because code checks it
- In production: a scheduled report import, order status from the shop system or courier, and a person who approves every change

## Run it on your own n8n

1. Create two credentials in n8n: **Groq** (free key from console.groq.com) and **OpenRouter** (free key from openrouter.ai). Only free models are used: Groq `openai/gpt-oss-120b` and `openai/gpt-oss-20b`, with OpenRouter `:free` NVIDIA Nemotron as the automatic fallback.
2. Import the JSON files from `workflows/` in this order:
   - `workflows/sub1-read.json` — CS-ADS · Ads report · 1 Read + reconcile (code only)
   - `workflows/sub2-rules.json` — CS-ADS · Ads report · 2 Metrics, rules, budget shift (code only)
   - `workflows/sub3-text.json` — CS-ADS · Ads report · 3 Summary + ad ideas (AI) with a code guard
   - `workflows/main.json` — CASE · AI Facebook Ads Report Analyzer (public demo · main)
   - `workflows/form-entry.json` — CS-ADS · Ads report · Form entry (public n8n form)
3. Open every HTTP Request node and select your Groq or OpenRouter credential (the files contain placeholders, never keys).
4. In the main workflow point each *Execute Workflow* node to the imported sub-workflow, and in the form entry point it to the main workflow (n8n gives imported workflows new ids).
5. In the *Serve the web UI* node change the `API` constant inside the HTML to your own `/webhook/ads-report-analyzer-api` address (or regenerate from `generator/`).
6. Publish the sub-workflows, then the main workflow and the form entry, and open `https://YOUR-N8N/webhook/ads-report-analyzer`.

For production, replace the pasted CSV with a scheduled report import, take the delivery rate per ad from your order system, and keep a person approving every change to a live ad.

Every public entry point has an hourly and daily rate limit, validates its input and masks phone numbers, emails and links in free text before any AI call. All shops and ad accounts in the samples are fictional.

## FAQ

**Does the demo connect to my Meta ad account?**  
No. It reads only the text you paste, does not ask for a login and cannot change an ad. The samples are fictional, and the project is independent and not affiliated with Meta.

**Which columns does the export need?**  
A name (ad, ad set or campaign), Amount spent, Impressions, Link clicks and Purchases or Results. Purchases conversion value is needed for ROAS. Landing page views, frequency and a total row make the reading better but are optional.

**Does the AI decide which ad to stop?**  
No. Rules in code decide, and the page shows the reason with the numbers. The AI only explains the decisions and suggests new ad texts. A sentence that contradicts a decision is removed.

**How does it know that the data is too small?**  
It divides the spend by the cost you allow per order. If an on-target ad would have brought fewer than 3 orders, or if chance alone could explain the result in more than 10% of cases, the ad is not called weak.

**What does delivered ROAS mean?**  
It is ROAS after removing the share of orders that customers do not accept. If 78% of cash on delivery orders are delivered, the demo counts 78% of the purchase value. It uses one rate for all ads.

**What happens when the free AI models are busy?**  
The workflow retries, then switches to a second free provider. If both fail, code writes the summary and a simple ad draft and labels them. The metrics, decisions and budget plan do not need AI.

## Built by

Saizul Amin — AI agent and automation developer, Dhaka, Bangladesh. Want this connected to your real systems? https://saizul.com/ai-automation-services/ · https://saizul.com/contact/

More live demos: https://saizul.com/ai-automation-projects/

License: MIT
