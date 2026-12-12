# Reopen & Discount Review — Weekly Update Guide (for Claude Code)

You are updating Fernando's live Reopen & Discount Review app. Read this whole file before acting. Fernando supervises the first runs; show him a summary before every push.

## The app

- Repo: `fernandojrmonterrosa-wq/ihop-evaluation` (this repo). Push to `main` auto-deploys to Firebase Hosting (~30–60s).
- Live: https://ihop-stores-evalautions.web.app/reopen-review.html
- File: `reopen-review.html` (single file, ~1.4 MB). Data lives in two embedded blocks:
  - `window.REPORTS = [ ... ]` — weekly Tray datasets, newest logic sorts by `id`.
  - `window.SNAPSHOT_DB = {responses, reviews, inbox}` — seed snapshot ONLY. **Never edit SNAPSHOT_DB.** Live GM answers/reviews live in Firebase RTDB `/reopen/db/...` and are merged over the seeds by the page's bridge script at runtime.
- **Never modify**: the Firebase bridge script, the red "Need Help?" button block, the AI bubble block (ids prefixed `aib-`), the PIN/gate code, or `forms/` files that already exist. Your edit is limited to inserting ONE new report object into `window.REPORTS` (or replacing the newest one — see "Replacing the newest week" below) and adding NEW follow-up PDFs under `forms/`.

## Replacing the newest week

You MAY replace the newest week's report object (the one with the latest `id`) when that week was pulled partially or was still in progress when it was added (e.g. its commit or `sources` says "through Fri ..."). Rules:
- **Only the newest week** may be replaced. Older, completed weeks stay untouched — never edit them.
- Keep the same `id`, and swap the whole object for one built from the full-week pull. Note in `sources` that it replaces the earlier partial pull.
- Report count stays the same (not +1). Diff should show changes only inside that one object, plus new `forms/` files.
- Don't delete or overwrite existing follow-up PDFs from the partial pull. Add new ones for the full week (for example, covering only the newly added days or new items).
- In the summary to Fernando, show what changed from the partial version (new items, changed counts and $).
- Commit message: `Reopen: Week {n} full data ({dates}), replaces partial pull`.

## REPORTS object schema (match existing entries exactly)

```json
{
  "id": "2026-12-07_2026-12-13",
  "label": "Q4 Week 11 · Dec 7–13, 2026",
  "fiscal": "2026-Q4-W11",
  "updated": "2026-12-11T21:10",
  "through": "2026-12-11T16:45",
  "due": "GM explanations due ...",
  "sources": "How the data was pulled (Tray report names, dates, filters).",
  "stores": ["0496", "0580", "...all 14, 4-char strings with leading zeros"],
  "notes": ["short strings"],
  "callouts": [],
  "followups": [{"date": "YYYY-MM-DD", "text": "..."}],
  "reopens":  [{"date","store","time","check","reason","staff","approved_by","self_approved","discount","tip_added","total_change","paid_with","changed_to","risk"}],
  "discounts":[{"date","store","time","check","amount","discount","used_by","approved_by","self_approved","items","risk","finding","questions":[],"added"}],
  "voids":    [{"date","store","time","check","amount","items","reason","voided_by","approved_by","self_approved","drawer","risk","finding","questions":[]}],
  "programs": [{"name","store","date","discount","total","note","checks":[]}],
  "answers": {}
}
```

Field rules:
- `check` is a string (9 digits typical). `store` is a 4-char string — keep leading zeros ("0580", "0496").
- `risk` is "Low" | "Medium" | "High", judged like the existing entries (self-approved, high amounts, repeat staff, gift cards → higher). Items with `risk !== "Low"` in discounts/reopens/voids become follow-ups that need a GM explanation.
- `updated` = when you load the data (Eastern, "YYYY-MM-DDTHH:MM"); `through` = the last Tray time covered (e.g. a partial pull to ~4:45 PM → "T16:45"; a full day → "T23:59"). The highlighted LAST UPDATED banner on the page reads these from the newest report — set both on every update (also when replacing the newest week).
- `answers` is always `{}` for a new week. GM answers are entered later in the app (they go to Firebase, not this file).
- Thresholds: discounts **over $20** only; all reopens; all voids; Senior Night goes in `programs`.

## Stores (14)

- Jose Monterrosa district: 0496 Leesburg, 0580 Sterling, 2010 Frederick MD, 3129 Ashburn, 3281 Winchester, 3616 Sterling VA, 3929 Mt Jackson.
- Maria Torres district: 3278 Westminster MD, 3384 Frederick MD, 3436 Mount Airy MD, 3463 Bel Air MD, 3535 Halethorpe MD, 3556 Owings Mills MD, 3605 Eldersburg MD.

## Weekly workflow

1. **Confirm the week** with Fernando (date range + fiscal label). Default: the most recent completed Mon–Sun week not already in REPORTS — or, if the newest week in REPORTS was a partial/in-progress pull and is now complete, re-pull that week and replace it (see "Replacing the newest week").
2. **Pull Tray data** for all 14 stores for that range. Use Fernando's signed-in Chrome session (Tray HQ, account kmgracva@outlook.com — he signs in himself; never ask for or store the password). Pull the check-level detail behind: Reopened checks, Discounts, Voids. If browser control is unavailable, STOP and ask Fernando to export the Tray reports — do not invent data.
3. **Build the new report object** following the schema. Cross-check totals against Tray's own summary numbers (counts and $ per category per district) and state them in your summary.
4. **Follow-up PDFs**: for each store with follow-ups, generate the follow-up form PDF and save it as `forms/IHOP_{store}_{Mon}-{Day}_Follow-up.pdf` following the naming/shape of the existing files in `forms/` (open one and mirror it).
5. **Insert** the new object (or replace the newest one, if allowed above) into `window.REPORTS` (keep the JSON valid; the block is one big literal — insert carefully and re-parse the whole array to prove validity before committing).
6. **Verify locally**: parse `window.REPORTS` and `window.SNAPSHOT_DB` from the edited file; confirm report count grew by 1 (or stayed the same when replacing the newest week, with only that object changed), SNAPSHOT_DB is byte-identical to before, and the bridge/Help/AI-bubble blocks are untouched (diff the file: changes only inside the REPORTS array + new forms/ files).
7. **Summarize to Fernando** (per district: reopens/discounts/voids counts + $, Senior Night total, follow-ups per store) and wait for his go-ahead.
8. **On his go-ahead**: commit (`Reopen: Week {n} data ({dates})`) and push to `main`. Wait ~60s, open the live page, select the new week, and confirm the counts match your summary. Report the live result.

## Hard stops

- Tray login fails or data looks incomplete → stop, show Fernando exactly what you got.
- Any temptation to "fix" other parts of the file → don't. Report it instead.
- Never read, move, or delete anything in Firebase RTDB. This workflow only edits the REPORTS data in the HTML file and adds forms/ PDFs.
