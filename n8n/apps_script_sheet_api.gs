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
 *   POST {action: "import_csv", tab, file}           -> refills 'dogs' or 'employees' from this project's public GitHub CSV;
 *                                                       'bookings' only once, while it is still empty (existing appointments)
 *   POST {action: "book", booking: {...}}            -> books a free slot: picks the groomer from the rota, adds the row to
 *                                                       'bookings' and deletes the slot from 'free_slots' (slot gone: error_log)
 *   POST {action: "cancel", slot, dog_name}           -> marks that booking cancelled and puts the slot back in 'free_slots'
 */
const READ_TABS = ['free_slots', 'weekday_load', 'waitlist', 'recent_demand', 'dogs', 'employees', 'bookings'];
const WRITE_TABS = ['drafts', 'waitlist_offers', 'staffing_plan', 'rota', 'reminders', 'error_log', 'bookings'];
const BOOKING_COLS = ['booking_id', 'slot', 'salon_id', 'date', 'weekday', 'start', 'groomer', 'groomer_id', 'dog_name', 'breed',
  'dog_size', 'service', 'customer', 'contact', 'status', 'booked_at', 'message_id', 'data_label'];
const TEXT_TABS = ['bookings', 'free_slots'];  // dates and times stay text (2026-12-04, 13:30), so lookups match
const IMPORT_TABS = ['dogs', 'employees', 'bookings'];
const REPO_RAW = 'https://raw.githubusercontent.com/nmarseu/capstone-round1/';

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function doGet(e) {
  const p = e.parameter || {};
  if (READ_TABS.indexOf(p.tab) < 0) return json_({ error: 'unknown tab' });
  let rows = table_(p.tab).rows;
  const header = table_(p.tab).header;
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
    return locked_(() => { appendRows_(body.tab, rows); return json_({ ok: true, tab: body.tab, rows: rows.length }); });
  }
  if (body.action === 'book') return locked_(() => json_(book_(body.booking || {})));
  if (body.action === 'cancel') return locked_(() => json_(cancel_(String(body.slot || ''), String(body.dog_name || ''))));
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
    if (body.tab === 'bookings' && sheet.getLastRow() > 1) return json_({ error: 'bookings already loaded: the schedule is never overwritten' });
    sheet.clearContents();
    if (body.tab === 'bookings') { sheet.getRange(1, 1, 1, csv[0].length).setFontWeight('bold'); sheet.setFrozenRows(1); }
    sheet.getRange(1, 1, csv.length, csv[0].length).setNumberFormat('@').setValues(csv);
    return json_({ ok: true, tab: body.tab, rows: csv.length - 1 });
  }
  return json_({ error: 'unknown action' });
}

// ---- helpers -----------------------------------------------------------------------------------
function locked_(fn) {
  const lock = LockService.getScriptLock();
  lock.waitLock(30000);  // parallel calls wait their turn instead of being dropped
  try { return fn(); } finally { lock.releaseLock(); }
}

function table_(name) {
  const sheet = SpreadsheetApp.getActive().getSheetByName(name);
  if (!sheet || sheet.getLastRow() < 1) return { sheet: sheet, header: [], rows: [] };
  const values = sheet.getDataRange().getDisplayValues();
  const header = values.shift();
  return { sheet: sheet, header: header,
           rows: values.map((r, i) => Object.assign(Object.fromEntries(header.map((h, j) => [h, r[j]])), { _row: i + 2 })) };
}

function appendRows_(tab, rows) {
  const ss = SpreadsheetApp.getActive();
  let sheet = ss.getSheetByName(tab);
  if (!sheet && tab === 'bookings') {  // first booking: create the schedule tab with its header
    sheet = ss.insertSheet('bookings');
    sheet.getRange(1, 1, 1, BOOKING_COLS.length).setValues([BOOKING_COLS]).setFontWeight('bold');
    sheet.setFrozenRows(1);
  }
  const header = sheet.getRange(1, 1, 1, sheet.getLastColumn()).getValues()[0];
  const values = rows.map(r => header.map(h => safe_(r[h])));
  if (!values.length) return;
  const range = sheet.getRange(sheet.getLastRow() + 1, 1, values.length, header.length);
  if (TEXT_TABS.indexOf(tab) >= 0) range.setNumberFormat('@');
  range.setValues(values);
}

// ---- bookings ------------------------------------------------------------------------------------
function book_(b) {
  const free = table_('free_slots');
  const slot = free.rows.find(s => s.salon_id === b.salon_id && s.date === b.date && s.start === b.start);
  if (!slot) {  // someone else took it in the meantime: the front desk offers another time
    appendRows_('error_log', [{ logged_at: new Date().toISOString(), message_id: b.message_id, channel: 'landing_page',
      error_type: 'slot_taken', details: 'slot no longer free: ' + b.salon_id + ' ' + b.date + ' ' + b.start,
      message: '', contact: b.contact, what_happens: 'Front desk offers the customer another time; do not send the confirmation draft' }]);
    return { ok: false, reason: 'slot no longer free' };
  }
  const weekday = b.weekday || slot.weekday;
  const g = assignGroomer(table_('rota').rows, table_('bookings').rows, b.salon_id, b.date, b.start, weekday, b.dog_size);
  const row = Object.assign({}, b, g, { weekday: weekday, booking_id: b.salon_id + ' ' + b.date + ' ' + b.start + ' ' + (g.groomer_id || 'OPEN'),
                                         slot: b.salon_id + ' ' + b.date + ' ' + b.start });
  appendRows_('bookings', [row]);
  free.sheet.deleteRow(slot._row);  // the slot is gone from the calendar and from the booking page
  return { ok: true, booking: row };
}

function cancel_(slotKey, dogName) {
  const bk = table_('bookings');
  let hits = bk.rows.filter(r => r.slot === slotKey && !/cancel/i.test(r.status));
  if (dogName && hits.length > 1) hits = hits.filter(r => r.dog_name.toLowerCase() === dogName.toLowerCase());
  if (hits.length !== 1) return { ok: true, note: hits.length ? 'several bookings at that time: front desk picks' : 'no booking found for ' + slotKey };
  const b = hits[0];
  bk.sheet.getRange(b._row, bk.header.indexOf('status') + 1).setValue('CANCELLED - slot back in free_slots');
  const big = table_('rota').rows.some(r => r.employee_id === b.groomer_id && String(r.skills).indexOf('large dogs') >= 0);
  appendRows_('free_slots', [{ salon_id: b.salon_id, date: b.date, weekday: b.weekday, start: b.start,
                              max_dog_size: big ? 'L' : 'M', data_label: 'freed by cancellation' }]);
  return { ok: true, cancelled: b.booking_id };
}

// >>> assign_groomer (same as n8n/code/assign_groomer.js)
// Pick the groomer for a newly booked slot from the latest rota (the Monday run):
// works at that salon on that weekday and has no dog at that time yet; a large dog goes to someone
// with the "large dogs" skill if possible; fewest dogs that day first (tie: name).
// The same function is in n8n/apps_script_sheet_api.gs (scripts/build_n8n_workflow.py checks they match).
function assignGroomer(rotaRows, bookingRows, salon, date, start, weekday, dogSize) {
  const latest = {};  // the rota tab grows every Monday: keep each groomer's newest row
  for (const r of rotaRows) {
    if (r.salon_id === salon && r.employee_id && r.employee_id !== 'OPEN') latest[r.employee_id] = r;
  }
  const busyNow = {}, load = {};
  for (const b of bookingRows) {
    if (b.salon_id !== salon || b.date !== date || /cancel/i.test(String(b.status))) continue;
    load[b.groomer_id] = (load[b.groomer_id] || 0) + 1;
    if (b.start === start) busyNow[b.groomer_id] = true;
  }
  let team = Object.values(latest).filter(r => Number(r[weekday]) > 0 && !busyNow[r.employee_id]);
  if (dogSize === 'L') {
    const big = team.filter(r => String(r.skills).indexOf('large dogs') >= 0);
    if (big.length) team = big;
  }
  if (!team.length) return { groomer: 'open - manager assigns', groomer_id: '' };
  team.sort((a, b) => (load[a.employee_id] || 0) - (load[b.employee_id] || 0) || String(a.name).localeCompare(String(b.name)));
  return { groomer: team[0].name, groomer_id: team[0].employee_id };
}
// <<< assign_groomer
