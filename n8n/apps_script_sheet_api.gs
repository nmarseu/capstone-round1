/**
 * Fellwerk sheet API: lets n8n use Google Sheets and Gmail without "Sign in with Google" in n8n.
 * Used by n8n/workflow_appsscript.json (e.g. on the bootcamp n8n server).
 *
 * Set-up (once, about 3 minutes):
 *   1. Open the Google Sheet (tabs free_slots, weekday_load, waitlist, recent_demand, dogs, employees,
 *      drafts, waitlist_offers, staffing_plan, rota, reminders, error_log).
 *   2. Extensions > Apps Script. Delete what is there, paste this file, click Save.
 *   3. Deploy > New deployment > type "Web app". Execute as: Me. Who has access: Anyone. Deploy.
 *      (After a code change: Deploy > Manage deployments > edit > Version: New version > Deploy. Same URL.)
 *   4. Authorize access (your Google account; "Advanced > Go to project" if Google warns that the app is unverified).
 *   5. Copy the Web app URL into the "Settings" nodes of the n8n workflow.
 *
 * What it can do, and nothing else:
 *   GET  ?tab=<read tab>[&column=value...]          -> { rows: [ {header: value, ...}, ... ] } (optional filter, e.g. &last_visit=2026-11-03)
 *   POST {action: "append", tab, row: {...}}         -> appends one row to a write tab (columns by header)
 *   POST {action: "append_rows", tab, rows: [...]}   -> appends many rows in one call (staffing plan, rota, reminders)
 *   POST {action: "alert", subject, body}            -> Gmail message to the sheet owner only
 *   POST {action: "import_csv", tab, file}           -> refills 'dogs' or 'employees' from this project's public GitHub CSV
 */
const READ_TABS = ['free_slots', 'weekday_load', 'waitlist', 'recent_demand', 'dogs', 'employees'];
const WRITE_TABS = ['drafts', 'waitlist_offers', 'staffing_plan', 'rota', 'reminders', 'error_log'];
const IMPORT_TABS = ['dogs', 'employees'];
const REPO_RAW = 'https://raw.githubusercontent.com/nmarseu/capstone-round1/';

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function doGet(e) {
  const p = e.parameter || {};
  if (READ_TABS.indexOf(p.tab) < 0) return json_({ error: 'unknown tab' });
  const values = SpreadsheetApp.getActive().getSheetByName(p.tab).getDataRange().getDisplayValues();
  const header = values.shift();
  let rows = values.map(r => Object.fromEntries(header.map((h, i) => [h, r[i]])));
  for (const k of Object.keys(p)) if (k !== 'tab' && header.indexOf(k) >= 0) rows = rows.filter(r => r[k] === p[k]);
  return json_({ rows: rows });
}

function safe_(v) {
  let s = v === undefined || v === null ? '' : String(v).slice(0, 5000);
  return /^[=+\-@]/.test(s) ? "'" + s : s;  // never let a customer message become a formula
}

function doPost(e) {
  const body = JSON.parse(e.postData.contents);
  if (body.action === 'append' || body.action === 'append_rows') {
    if (WRITE_TABS.indexOf(body.tab) < 0) return json_({ error: 'unknown tab' });
    const rows = body.action === 'append' ? [body.row || {}] : (body.rows || []).slice(0, 2000);
    const lock = LockService.getScriptLock();
    lock.waitLock(30000);  // parallel calls wait their turn instead of being dropped
    try {
      const sheet = SpreadsheetApp.getActive().getSheetByName(body.tab);
      const header = sheet.getRange(1, 1, 1, sheet.getLastColumn()).getValues()[0];
      const values = rows.map(r => header.map(h => safe_(r[h])));
      if (values.length) sheet.getRange(sheet.getLastRow() + 1, 1, values.length, header.length).setValues(values);
    } finally { lock.releaseLock(); }
    return json_({ ok: true, tab: body.tab, rows: rows.length });
  }
  if (body.action === 'alert') {
    GmailApp.sendEmail(Session.getEffectiveUser().getEmail(),
      String(body.subject || 'Fellwerk alert').slice(0, 200), String(body.body || '').slice(0, 20000));
    return json_({ ok: true, sent_to: 'sheet owner (salon manager in production)' });
  }
  if (body.action === 'import_csv') {
    if (IMPORT_TABS.indexOf(body.tab) < 0 || !/^[\w\-\/]+\/data\/synthetic\/\w+\.csv$/.test(String(body.file || '')))
      return json_({ error: 'not allowed' });
    const csv = Utilities.parseCsv(UrlFetchApp.fetch(REPO_RAW + body.file).getContentText());
    const sheet = SpreadsheetApp.getActive().getSheetByName(body.tab) || SpreadsheetApp.getActive().insertSheet(body.tab);
    sheet.clearContents();
    sheet.getRange(1, 1, csv.length, csv[0].length).setNumberFormat('@').setValues(csv);
    return json_({ ok: true, tab: body.tab, rows: csv.length - 1 });
  }
  return json_({ error: 'unknown action' });
}
