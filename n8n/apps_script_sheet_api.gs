/**
 * Fellwerk sheet API: lets n8n use Google Sheets and Gmail without "Sign in with Google" in n8n.
 * Used by n8n/workflow_appsscript.json (e.g. on the bootcamp n8n server).
 *
 * Set-up (once, about 3 minutes):
 *   1. Open the Google Sheet (tabs free_slots, weekday_load, waitlist, recent_demand, drafts, waitlist_offers, staffing_plan).
 *   2. Extensions > Apps Script. Delete what is there, paste this file, click Save.
 *   3. Deploy > New deployment > type "Web app". Execute as: Me. Who has access: Anyone. Deploy.
 *   4. Authorize access (your Google account; "Advanced > Go to project" if Google warns that the app is unverified).
 *   5. Copy the Web app URL into the "Settings" node of the n8n workflow.
 *
 * What it can do, and nothing else:
 *   GET  ?tab=free_slots|weekday_load|waitlist|recent_demand-> { rows: [ {header: value, ...}, ... ] }
 *   POST {action: "append", tab: "drafts"|"waitlist_offers"|"staffing_plan", row: {...}}-> appends one row (columns by header)
 *   POST {action: "alert", subject, body}           -> Gmail message to the sheet owner only
 */
const READ_TABS = ['free_slots', 'weekday_load', 'waitlist', 'recent_demand'];
const WRITE_TABS = ['drafts', 'waitlist_offers', 'staffing_plan'];

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function doGet(e) {
  const tab = (e.parameter || {}).tab;
  if (READ_TABS.indexOf(tab) < 0) return json_({ error: 'unknown tab' });
  const values = SpreadsheetApp.getActive().getSheetByName(tab).getDataRange().getDisplayValues();
  const header = values.shift();
  return json_({ rows: values.map(r => Object.fromEntries(header.map((h, i) => [h, r[i]]))) });
}

function safe_(v) {
  let s = v === undefined || v === null ? '' : String(v).slice(0, 5000);
  return /^[=+\-@]/.test(s) ? "'" + s : s;  // never let a customer message become a formula
}

function doPost(e) {
  const body = JSON.parse(e.postData.contents);
  if (body.action === 'append') {
    if (WRITE_TABS.indexOf(body.tab) < 0) return json_({ error: 'unknown tab' });
    const sheet = SpreadsheetApp.getActive().getSheetByName(body.tab);
    const header = sheet.getRange(1, 1, 1, sheet.getLastColumn()).getValues()[0];
    sheet.appendRow(header.map(h => safe_((body.row || {})[h])));
    return json_({ ok: true, tab: body.tab });
  }
  if (body.action === 'alert') {
    GmailApp.sendEmail(Session.getEffectiveUser().getEmail(),
      String(body.subject || 'Fellwerk alert').slice(0, 200), String(body.body || '').slice(0, 5000));
    return json_({ ok: true, sent_to: 'sheet owner (salon manager in production)' });
  }
  return json_({ error: 'unknown action' });
}
