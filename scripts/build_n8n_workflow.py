"""Build n8n/workflow.json (production: Google Sheets + Gmail) and n8n/workflow_demo.json
(only an OpenAI credential needed).

Round 2: one workflow for the whole AI operations layer.
- M2 booking assistant: real free slots + one add-on + draft reply (as in Round 1)
- M3 staffing: slots ranked quietest weekday first; flexible customers get Tue/Wed before Saturday;
  every requested weekday is logged as a demand signal
- M1 waitlist: a cancellation frees the slot and drafts an offer to the first matching waitlist customer

The prompt and the rules are the SAME as scripts/enquiry_assistant.py, so the LangSmith test measures
exactly what n8n runs.
"""
from __future__ import annotations

import copy
import csv
import json
import os
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import enquiry_assistant as ea  # noqa: E402  (no API key needed to import)

PREPARE_JS = """// Find the salon, rank its free slots quietest day first (M3) and build the system prompt.
const body = $('New message (webhook)').first().json.body ?? {};
const message = String(body.message ?? '').trim();
const SALON_WORDS = %(salon_words)s;
const DAYS = ['Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const rows = n => $(n).all().flatMap(i => i.json.rows ?? [i.json]);  // Sheets rows or the Apps Script {rows: [...]}
const today = new Date().toISOString().slice(0, 10);
const allSlots = rows('Get free slots');
const slots = allSlots.filter(s => String(s.date) >= today);  // past days are not bookable
const load = {};
for (const r of rows('Get weekday load')) load[`${r.salon_id}|${r.weekday}`] = Number(r.booked_pct);
// salon: from the customer record (WhatsApp number -> salon) or from words in the message
let salon = String(body.salon_id ?? '');
if (!salon) {
  const t = message.toLowerCase();
  for (const [sid, words] of Object.entries(SALON_WORDS)) { if (words.some(w => t.includes(w))) { salon = sid; break; } }
}
// error path: problems we can see before calling the AI
const words = message.split(/\\s+/).filter(Boolean);
const input_problem = message.length === 0 ? 'empty message'
  : (words.length < 2 && message.length < 12) ? 'message too short to understand'
  : allSlots.length === 0 ? 'free-slot calendar not reachable' : '';
const L = s => load[`${salon}|${s.weekday}`] ?? 100;
const ranked = slots.filter(s => s.salon_id === salon)
  .sort((a, b) => L(a) - L(b) || a.date.localeCompare(b.date) || a.start.localeCompare(b.start));
const avg = DAYS.reduce((t, d) => t + (load[`${salon}|${d}`] ?? 0), 0) / DAYS.length;
const section = !salon
  ? 'Free slots: salon not known yet, so no slots are listed. Ask which salon the customer prefers.\\n'
  : `Free slots at ${salon}, QUIETEST DAYS FIRST:\\n` + ranked.map(s =>
      `${s.salon_id} ${s.date} ${s.start} | ${s.weekday} | up to size ${s.max_dog_size} | ${L(s) < avg ? 'quiet day' : 'busy day'} (${Math.round(L(s))}%% booked)`
    ).join('\\n') + '\\n';
return [{ json: {
  message_id: body.message_id ?? `web-${Date.now()}`,
  channel: body.channel ?? 'website_form',
  salon_hint: salon,
  received_at: new Date().toISOString(),
  message,
  contact: String(body.contact ?? body.customer_phone ?? ''),
  customer_name: String(body.customer_name ?? ''),
  form: body.form ?? null,  // landing page: dog, breed, size, service and the slot the customer picked
  is_empty: message.length === 0,
  input_problem,
  system_prompt: %(base_prompt)s + section,
  slot_weekday: Object.fromEntries(slots.map(s => [`${s.salon_id} ${s.date} ${s.start}`, s.weekday])),
  salon_slot_count: ranked.length,
  load,
}}];"""

PARSE_JS = """// Parse the AI answer, then deterministic rules (no AI grading AI):
// safety checks (M2), quietest-day-first for flexible customers (M3), freed slot -> waitlist offer (M1).
const CATEGORIES = %(categories)s;
const VALID_PRICES = %(prices)s;
const SALON_NAMES = %(salon_names)s;
const CONFIRM = new RegExp(%(confirm)s, 'i');
const NO_SLOTS = new RegExp(%(no_slots)s, 'i');
const VET = new RegExp(%(vet)s, 'i');
const HEALTH = new RegExp(%(health)s, 'i');
const input = $('Prepare message').item.json;
let out;
try { out = JSON.parse($json.choices[0].message.content); }
catch (e) { out = { category: 'other', needs_human: true, draft_reply: '', error: 'AI answer was not valid JSON' }; }
const notes = [];
if (!CATEGORIES.includes(out.category)) { out.category = 'other'; notes.push('unknown category'); }
const salon = out.salon_id || input.salon_hint;
let reply = String(out.draft_reply ?? '');
const amounts = [...reply.matchAll(/(\\d{2,3})\\s?(?:€|EUR|Euro)/g)].map(m => Number(m[1]));
const invented = amounts.filter(a => !VALID_PRICES.includes(a));
if (invented.length) notes.push(`price not on list: ${invented.join(', ')}`);
let slots = Array.isArray(out.proposed_slots) ? out.proposed_slots.map(String) : [];
const fake = slots.filter(s => !(s in input.slot_weekday));
if (fake.length) notes.push(`slot not in calendar: ${fake.join(', ')}`);
// M3: a flexible customer always sees the quietest day first, whatever order the AI chose
if (out.requested_day === 'flexible' && slots.length) {
  const L = s => input.load[`${salon}|${input.slot_weekday[s] ?? 'Sat'}`] ?? 100;
  slots = [...slots].sort((a, b) => L(a) - L(b) || a.localeCompare(b));
}
// The draft must show the proposed times. If the AI only wrote "tell us which slot suits you" without the
// times, add them (real slots from the calendar, already in quiet-day order) before that sentence.
const DE = { Tue: 'Di', Wed: 'Mi', Thu: 'Do', Fri: 'Fr', Sat: 'Sa' };
const realSlots = slots.filter(x => x in input.slot_weekday);
if (realSlots.length && !realSlots.some(x => reply.includes(x.split(' ')[2]))) {
  const de = (out.language || '') === 'de' || /Fellwerk-Team/.test(reply);
  const list = realSlots.map(x => {
    const [, d, t] = x.split(' '), wd = input.slot_weekday[x];
    return de ? `${DE[wd]} ${d.slice(8)}.${d.slice(5, 7)}. um ${t}` : `${wd} ${Number(d.slice(8))} ${['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][Number(d.slice(5, 7)) - 1]} at ${t}`;
  }).join(', ');
  const line = de ? `Freie Termine: ${list}. ` : `Free slots: ${list}. `;
  const at = reply.search(/Sag uns kurz|Tell us which|Ihr Fellwerk-Team|Your Fellwerk team/);
  reply = at >= 0 ? reply.slice(0, at) + line + reply.slice(at) : reply + ' ' + line;
}
// Landing page: the customer already picked a real free slot and the page already told them we got the request.
// So the slot is booked right away (branch "Book the slot?") and the draft is the CONFIRMATION the front desk sends.
const form = input.form || {};
const picked = String(form.preferred_slot ?? '');
let confirmation = false;  // true = a booking confirmation the front desk sends after booking the slot
if (input.channel === 'landing_page' && picked && !picked.startsWith('any')) {
  if (picked in input.slot_weekday) {
    const [, date, time] = picked.split(' ');
    const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    const when = `${input.slot_weekday[picked]} ${Number(date.slice(8))} ${MON[Number(date.slice(5, 7)) - 1]} at ${time}`;
    slots = [picked];
    out.requested_day = input.slot_weekday[picked];
    out.category = 'booking_request';
    out.language = 'en';
    reply = `Hi ${input.customer_name || 'there'}, you're booked: ${form.service || 'a groom'} for ` +
      `${form.dog_name || 'your dog'} at ${SALON_NAMES[salon] || 'Fellwerk'} on ${when}. See you then! ` +
      `If you need to change it, just reply to this message. Your Fellwerk team`;
    confirmation = true;
  } else {
    notes.push(`picked slot no longer free: ${picked}`);
  }
}
if (!confirmation && CONFIRM.test(reply)) notes.push('draft says booked/confirmed/cancelled');
if (NO_SLOTS.test(reply) && input.salon_slot_count > 0) notes.push('draft says no slots, calendar has some');
if (VET.test(reply) && !HEALTH.test(input.message)) notes.push('vet mentioned without a health reason');
if (out.needs_human) notes.push('AI flagged for a person');
// error path: a booking request without the key facts -> logged; the draft must ask for them
const missing = [];
if (out.category === 'booking_request') {
  if (!salon) missing.push('salon');
  if (!out.breed && !out.dog_size) missing.push('dog breed or size');
}
if (missing.length && !reply.includes('?')) notes.push('draft does not ask for the missing info');
// M1: a cancellation with a known time frees the slot -> first matching waitlist customer (oldest first)
let freed = '', wl = { status: '', waitlist_id: '', customer: '', dog: '', offer_draft: '' };
if (out.category === 'reschedule_cancel' && out.cancelled_date && out.cancelled_time) {
  freed = `${salon || '?'} ${out.cancelled_date} ${out.cancelled_time}`;
  const wd = new Date(out.cancelled_date + 'T12:00:00Z').toLocaleDateString('en-US', { weekday: 'short', timeZone: 'UTC' });
  if (!salon) {
    wl.status = 'FREED - front desk finds the booking, then offers it to the waitlist';
  } else {
    const w = $('Get waitlist').all().flatMap(i => i.json.rows ?? [i.json])
      .filter(w => w.salon_id === salon && (w.preferred_days === 'any' || String(w.preferred_days).includes(wd)))
      .sort((a, b) => String(a.added_at).localeCompare(String(b.added_at)))[0];
    if (!w) wl.status = 'FREED - nobody on the waitlist fits, offer to customers due for a cut';
    else wl = {
      status: 'OFFER DRAFT - send after the cancellation is confirmed', waitlist_id: w.waitlist_id,
      customer: w.customer_first_name, dog: w.dog_name,
      offer_draft: w.language === 'de'
        ? `Hallo ${w.customer_first_name}, bei Fellwerk ist ${wd} ${out.cancelled_date} um ${out.cancelled_time} ein Termin frei geworden. Moechtest du ihn fuer ${w.dog_name}? Antworte einfach mit JA, wir bestaetigen ihn dann. Ihr Fellwerk-Team`
        : `Hi ${w.customer_first_name}, a slot just opened up at Fellwerk: ${wd} ${out.cancelled_date} at ${out.cancelled_time}. Would you like it for ${w.dog_name}? Just reply YES and we'll confirm it. Your Fellwerk team`,
    };
  }
}
return [{ json: {
  message_id: input.message_id,
  received_at: input.received_at,
  channel: input.channel,
  message: input.message,
  contact: input.contact,
  category: out.category,
  breed: out.breed ?? '',
  dog_size: out.dog_size ?? '',
  dog_name: out.dog_name ?? '',
  salon_id: salon,
  language: out.language ?? '',
  requested_day: out.requested_day ?? '',
  proposed_slots: slots.join('; '),
  upsell: out.upsell ?? '',
  draft_reply: reply,
  freed_slot: freed,
  waitlist_status: wl.status,
  waitlist_id: wl.waitlist_id,
  waitlist_customer: wl.customer,
  waitlist_dog: wl.dog,
  waitlist_offer_draft: wl.offer_draft,
  needs_human: notes.length > 0,
  check_notes: notes.join('; '),
  missing_info: missing.join(', '),
  error_type: missing.length ? 'missing_info' : '',
  status: confirmation ? 'CONFIRMATION DRAFT - slot booked (bookings tab), front desk sends this' : 'DRAFT - staff must review before sending',
  model: $json.model ?? '',
  tokens_in: $json.usage?.prompt_tokens ?? 0,
  tokens_out: $json.usage?.completion_tokens ?? 0,
}}];"""

FALLBACK_JS = """// Error path: OpenAI failed, key missing, or the message can't be handled (empty, too short, no calendar).
// Never lose the message: it goes to the drafts queue AND the error_log tab, and the manager is alerted.
// A landing-page booking with a picked free slot needs no AI: it is still booked and confirmed from the form.
const SALON_NAMES = %(salon_names)s;
const input = $('Prepare message').item.json;
const form = input.form || {};
const picked = String(form.preferred_slot ?? '');
const web = input.channel === 'landing_page' && picked in (input.slot_weekday || {});
let reply = '', day = '';
if (web) {
  const [, date, time] = picked.split(' ');
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  day = input.slot_weekday[picked];
  reply = `Hi ${input.customer_name || 'there'}, you're booked: ${form.service || 'a groom'} for ` +
    `${form.dog_name || 'your dog'} at ${SALON_NAMES[input.salon_hint] || 'Fellwerk'} on ${day} ${Number(date.slice(8))} ` +
    `${MON[Number(date.slice(5, 7)) - 1]} at ${time}. See you then! If you need to change it, just reply to this message. Your Fellwerk team`;
}
return [{ json: {
  message_id: input.message_id, received_at: input.received_at, channel: input.channel,
  message: input.message, contact: input.contact, category: web ? 'booking_request' : 'unsorted',
  breed: form.breed || '', dog_size: form.dog_size || '', dog_name: form.dog_name || '', salon_id: input.salon_hint,
  language: web ? 'en' : '', requested_day: day, proposed_slots: web ? picked : '', upsell: '', draft_reply: reply,
  freed_slot: '', waitlist_status: '', waitlist_id: '', waitlist_customer: '', waitlist_dog: '', waitlist_offer_draft: '',
  needs_human: true, check_notes: input.input_problem || (web ? 'AI step failed; booked from the form (no add-on suggested)' : 'AI step failed, handle manually'),
  missing_info: '', error_type: input.input_problem ? 'input_problem' : 'ai_failed',
  status: web ? 'CONFIRMATION DRAFT - slot booked (bookings tab), front desk sends this' : 'MANUAL - no AI draft',
  model: '', tokens_in: 0, tokens_out: 0,
}}];"""

OFFER_ROW_JS = """// M1: one row for the 'waitlist_offers' tab. The front desk confirms the cancellation, then sends the offer.
const d = $('Draft ready').item.json;
return { json: {
  created_at: d.received_at, from_message_id: d.message_id, freed_slot: d.freed_slot,
  waitlist_id: d.waitlist_id, customer: d.waitlist_customer, dog: d.waitlist_dog,
  offer_draft: d.waitlist_offer_draft, status: d.waitlist_status,
}};"""

BOOKING_ROW_JS = """// Landing page with a picked free slot: one row for the 'bookings' tab (the salon's schedule).
// The groomer is added next (rota of the week); the slot is then removed from 'free_slots'.
const d = $('Draft ready').item.json;
const input = $('Prepare message').item.json;
const form = input.form || {};
const key = String(d.proposed_slots).split('; ')[0];
const [salon_id, date, start] = key.split(' ');
const slot = $('Get free slots').all().flatMap(i => i.json.rows ?? [i.json])
  .find(s => s.salon_id === salon_id && s.date === date && s.start === start) || {};
return { json: {
  salon_id, date, weekday: input.slot_weekday[key] || slot.weekday || '', start,
  dog_name: form.dog_name || d.dog_name, breed: form.breed || d.breed, dog_size: form.dog_size || d.dog_size,
  service: form.service || '', customer: input.customer_name, contact: d.contact,
  status: 'BOOKED - confirmation draft in the drafts tab', booked_at: d.received_at, message_id: d.message_id,
  data_label: 'landing page booking', free_slot_row: slot.row_number ?? '',
}};"""

ASSIGN_JS_FN = (ROOT / "n8n/code/assign_groomer.js").read_text(encoding="utf-8")
ASSIGN_JS = ASSIGN_JS_FN + """
const rows = n => $(n).all().flatMap(i => i.json.rows ?? [i.json]);
const b = $('Booking row').item.json;
const g = assignGroomer(rows('Get rota'), rows('Get bookings'), b.salon_id, b.date, b.start, b.weekday, b.dog_size);
const { free_slot_row, ...row } = b;  // free_slot_row is used by "Remove free slot", not saved
return { json: { booking_id: `${b.salon_id} ${b.date} ${b.start} ${g.groomer_id || 'OPEN'}`, slot: `${b.salon_id} ${b.date} ${b.start}`,
  ...row, ...g } };"""

CANCEL_JS = """// M1 cancellation with a known time: find that booking in the schedule (by slot, then dog name).
const d = $('Draft ready').item.json;
let hits = $('Get bookings (cancel)').all().flatMap(i => i.json.rows ?? [i.json])
  .filter(r => r.slot === d.freed_slot && !/cancel/i.test(String(r.status)));
if (d.dog_name && hits.length > 1) hits = hits.filter(r => String(r.dog_name).toLowerCase() === String(d.dog_name).toLowerCase());
if (hits.length !== 1) return [];  // not found (or several): the front desk handles it from the drafts tab
const b = hits[0];
return [{ json: { booking_id: b.booking_id, status: 'CANCELLED - slot back in free_slots',
  free_slot: { salon_id: b.salon_id, date: b.date, weekday: b.weekday, start: b.start,
               max_dog_size: b.dog_size === 'L' ? 'L' : 'M', data_label: 'freed by cancellation' } } }];"""

SEED_JS = """// One-time set-up: the existing appointments of the demo week (data/synthetic/bookings.csv, synthetic)
// so the schedule looks like a real salon. Every slot that is still in free_slots is a gap in some groomer's day.
const text = String($input.first().json.data ?? '');
const parse = line => { const out = []; let cur = '', q = false;
  for (const ch of line) { if (ch === '"') q = !q; else if (ch === ',' && !q) { out.push(cur); cur = ''; } else cur += ch; }
  out.push(cur); return out; };
const [head, ...lines] = text.trim().split(/\\r?\\n/);
const cols = parse(head);
return lines.map(l => { const v = parse(l); return { json: Object.fromEntries(cols.map((c, i) => [c, v[i] ?? ''])) }; });"""

STAFFING_JS = """// M3 Smart staffing: weekly shift suggestion per salon from our own bookings (same rule as scripts/staffing_plan.py).
// Keep each salon's paid hours, spread them by demand (whole hours, min 7.5 h, max tables x 10 h a day).
// Managers build the final rota; this is a suggestion only.
const DAYS = ['Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const H_FTE = 7.5, H_TABLE_MAX = 10, TARGET = 0.85;
const R = x => Math.floor(x + 0.5);
const rows = $input.all().flatMap(i => i.json.rows ?? [i.json]);
const bySalon = {};
for (const r of rows) (bySalon[r.salon_id] ??= []).push(r);
const monday = new Date(); monday.setUTCDate(monday.getUTCDate() + ((8 - monday.getUTCDay()) % 7 || 7));
const weekOf = monday.toISOString().slice(0, 10);
const out = [], lines = [];
for (const sid of Object.keys(bySalon).sort()) {
  const rs = bySalon[sid];
  const fte = Number(rs[0].groomers_fte), tables = Number(rs[0].grooming_tables);
  const now = fte * H_FTE, weekly = now * DAYS.length, lo = H_FTE, hi = tables * H_TABLE_MAX;
  const demand = Object.fromEntries(DAYS.map(d => [d, Number((rs.find(r => r.weekday === d) || {}).booked_hours || 0)]));
  const fixed = {}; let share;
  while (true) {
    const free = DAYS.filter(d => !(d in fixed));
    const left = weekly - Object.values(fixed).reduce((a, b) => a + b, 0);
    const tot = free.reduce((a, d) => a + demand[d], 0) || 1;
    share = Object.fromEntries(free.map(d => [d, left * demand[d] / tot]));
    const clip = Object.entries(share).filter(([, v]) => v < lo || v > hi);
    if (!clip.length) break;
    for (const [d, v] of clip) fixed[d] = Math.min(Math.max(v, lo), hi);
  }
  share = { ...fixed, ...share };
  const change = Object.fromEntries(DAYS.map(d => [d, Math.round(share[d] - now)]));
  const gap = -DAYS.reduce((a, d) => a + change[d], 0);
  if (gap) {
    const pick = gap > 0 ? DAYS.reduce((m, d) => demand[d] > demand[m] ? d : m) : DAYS.reduce((m, d) => demand[d] < demand[m] ? d : m);
    change[pick] += gap;
  }
  const give = DAYS.filter(d => change[d] < 0).map(d => [d, -change[d]]).sort((a, b) => b[1] - a[1]);
  const take = DAYS.filter(d => change[d] > 0).map(d => [d, change[d]]).sort((a, b) => b[1] - a[1]);
  const moves = [];
  for (const t of take) while (t[1] > 0.05 && give.length) {
    const g = give[0], h = Math.min(g[1], t[1]);
    moves.push(`${h} h ${g[0]} -> ${t[0]}`); g[1] -= h; t[1] -= h;
    if (g[1] <= 0.05) give.shift();
  }
  const floater = Math.max(0, R(DAYS.reduce((a, d) => a + demand[d], 0) / TARGET - weekly));
  const movesText = moves.join('; ') || 'no change';
  lines.push(`${sid}: ${movesText}` + (floater ? ` | floater groomer +${floater} h/week` : ''));
  for (const d of DAYS) out.push({
    week_of: weekOf, salon_id: sid, weekday: d, booked_hours: demand[d], current_hours: now,
    suggested_hours: now + change[d], change_hours: change[d],
    busy_now_pct: R(100 * demand[d] / now), busy_after_pct: R(100 * demand[d] / (now + change[d])),
    moves: movesText, floater_needed_hours: floater, status: 'SUGGESTION - salon manager decides',
  });
}
const email = `Fellwerk staffing suggestion for the week of ${weekOf} (based on the last 8 weeks of bookings).\\n` +
  `Same paid hours per salon, moved to the days customers book. Managers decide; works council rules apply.\\n\\n` + lines.join("\\n");
return out.map(o => ({ json: { ...o, email_body: email } }));"""

CODE = ROOT / "n8n" / "code"
SALON_NAMES = {r["salon_id"]: r["salon_name"] for r in csv.DictReader(open(ROOT / "data/synthetic/salons.csv", encoding="utf-8"))}
REMINDERS_JS = (CODE / "rebooking_reminders.js").read_text(encoding="utf-8").replace(
    "__SALONS__", json.dumps(SALON_NAMES, ensure_ascii=False))
ROTA_JS = (CODE / "rota.js").read_text(encoding="utf-8")
ERROR_ROW_JS = (CODE / "error_log_row.js").read_text(encoding="utf-8")

STAFF_SUBJECT = "=Fellwerk staffing suggestion, week of {{ $json.week_of }}"

fmt = {
    "salon_words": json.dumps(ea.SALON_WORDS, ensure_ascii=False),
    "base_prompt": json.dumps(ea.BASE_PROMPT, ensure_ascii=False),
    "categories": json.dumps(ea.CATEGORIES),
    "prices": json.dumps(ea.PRICES),
    "salon_names": json.dumps({r["salon_id"]: r["salon_name"] for r in csv.DictReader(open(ROOT / "data/synthetic/salons.csv", encoding="utf-8"))}, ensure_ascii=False),
    "confirm": json.dumps(ea.CONFIRM_WORDS.pattern),
    "no_slots": json.dumps(ea.NO_SLOT_WORDS.pattern, ensure_ascii=False),
    "vet": json.dumps(ea.VET_WORDS.pattern, ensure_ascii=False),
    "health": json.dumps(ea.HEALTH_WORDS.pattern, ensure_ascii=False),
}
PREPARE_JS = PREPARE_JS % fmt
PARSE_JS = PARSE_JS % fmt
FALLBACK_JS = FALLBACK_JS % fmt

OPENAI_BODY = (
    "={{ JSON.stringify({ model: 'gpt-4o-mini', temperature: 0.2, "
    "response_format: { type: 'json_object' }, messages: ["
    "{ role: 'system', content: $json.system_prompt }, "
    "{ role: 'user', content: 'Channel: ' + $json.channel + '\\nMessage:\\n' + $json.message } ] }) }}"
)


def node(name, ntype, version, pos, params, **extra):
    n = {"parameters": params, "id": str(uuid.uuid5(uuid.NAMESPACE_DNS, name)), "name": name,
         "type": ntype, "typeVersion": version, "position": pos}
    n.update(extra)
    return n


def if_true(field, validation="loose"):
    return {"conditions": {
        "options": {"caseSensitive": True, "leftValue": "", "typeValidation": validation},
        "conditions": [{"id": str(uuid.uuid5(uuid.NAMESPACE_DNS, field)), "leftValue": "={{ " + field + " }}",
                        "rightValue": "", "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
        "combinator": "and"}, "options": {}}


# The Fellwerk production sheet used for the Round 2 run (private; to run it yourself, make a copy
# with the same five tabs and put its URL here or in the five Sheets nodes).
SHEET_URL = "https://docs.google.com/spreadsheets/d/1XUuRzXmsikuFYQV5t3tRzbzkUMhbmp9KOR-aAEIAA08/edit"
SHEET = {"__rl": True, "mode": "url", "value": SHEET_URL}
# No credential ids in the file: after import, n8n picks your own Google Sheets / Gmail / OpenAI credential.


D = "$('Draft ready').item.json"
ALERT_SUBJECT = "Fellwerk: message needs a person ({{ %s.category }}, {{ %s.salon_id || 'salon unknown' }})" % (D, D)
ALERT_BODY = ("Customer message:\n{{ %s.message }}\n\nWhy flagged: {{ %s.check_notes }}\n\n"
              "AI draft (not sent):\n{{ %s.draft_reply }}\n\nFreed slot: {{ %s.freed_slot || '-' }}" % (D, D, D, D))


def read_tab(name, tab, pos):
    return node(name, "n8n-nodes-base.googleSheets", 4.5, pos, {
        "documentId": SHEET, "sheetName": {"__rl": True, "mode": "name", "value": tab}, "options": {}},
        executeOnce=True, alwaysOutputData=True, onError="continueRegularOutput")


def append_tab(name, tab, pos):
    return node(name, "n8n-nodes-base.googleSheets", 4.5, pos, {
        "operation": "append", "documentId": SHEET, "sheetName": {"__rl": True, "mode": "name", "value": tab},
        "columns": {"mappingMode": "autoMapInputData", "value": {}, "matchingColumns": [], "schema": []},
        "options": {}})


def set_tab(name, tab, pos, fields, update_on=None):
    """Append (or update by one key column) with the columns written out, so helper fields are not saved."""
    return node(name, "n8n-nodes-base.googleSheets", 4.5, pos, {
        "operation": "update" if update_on else "append", "documentId": SHEET,
        "sheetName": {"__rl": True, "mode": "name", "value": tab},
        "columns": {"mappingMode": "defineBelow", "value": {c: "={{ $json.%s }}" % v for c, v in fields.items()},
                    "matchingColumns": [update_on] if update_on else [],
                    "schema": [{"id": c, "displayName": c, "required": False, "defaultMatch": False, "display": True,
                                "type": "string", "canBeUsedToMatch": True} for c in fields]},
        "options": {}})


BOOKINGS_BRANCH = "claude/project-thread-39pe9n"  # where data/synthetic/bookings.csv is published
SEED_FILE = BOOKINGS_BRANCH + "/data/synthetic/bookings.csv"
SEED_URL = "https://raw.githubusercontent.com/nmarseu/capstone-round1/" + SEED_FILE

nodes = [
    node("New message (webhook)", "n8n-nodes-base.webhook", 2, [0, 300],
         {"httpMethod": "POST", "path": "fellwerk-enquiry", "responseMode": "responseNode", "options": {}},
         webhookId=str(uuid.uuid5(uuid.NAMESPACE_DNS, "fellwerk-webhook"))),
    read_tab("Get free slots", "free_slots", [220, 300]),
    read_tab("Get weekday load", "weekday_load", [440, 300]),
    read_tab("Get waitlist", "waitlist", [660, 300]),
    node("Prepare message", "n8n-nodes-base.code", 2, [880, 300], {"jsCode": PREPARE_JS, "mode": "runOnceForAllItems"}),
    node("Input problem?", "n8n-nodes-base.if", 2, [1100, 300], if_true("Boolean($json.input_problem)")),
    node("AI booking assistant (OpenAI)", "n8n-nodes-base.httpRequest", 4.2, [1340, 400], {
        "method": "POST", "url": "https://api.openai.com/v1/chat/completions",
        "authentication": "predefinedCredentialType", "nodeCredentialType": "openAiApi",
        "sendBody": True, "specifyBody": "json", "jsonBody": OPENAI_BODY,
        "options": {"timeout": 30000}},
        onError="continueErrorOutput", retryOnFail=True, maxTries=2),
    node("Parse + checks + staffing + waitlist", "n8n-nodes-base.code", 2, [1580, 340], {"jsCode": PARSE_JS}),
    node("Fallback: manual handling", "n8n-nodes-base.code", 2, [1580, 560], {"jsCode": FALLBACK_JS}),
    node("Draft ready", "n8n-nodes-base.noOp", 1, [1760, 400], {}),
    append_tab("Save draft to sheet", "drafts", [1960, 400]),
    node("Slot freed?", "n8n-nodes-base.if", 2, [2160, 200], if_true("Boolean($('Draft ready').item.json.freed_slot)")),
    node("Waitlist offer row (M1)", "n8n-nodes-base.code", 2, [2300, 120], {"jsCode": OFFER_ROW_JS, "mode": "runOnceForEachItem"}),
    append_tab("Save waitlist offer", "waitlist_offers", [2540, 120]),
    node("Needs a person?", "n8n-nodes-base.if", 2, [2060, 500], if_true("$('Draft ready').item.json.needs_human")),
    node("Alert salon manager (email)", "n8n-nodes-base.gmail", 2.1, [2300, 420], {
        "sendTo": "salon-manager@example.com",
        "subject": "=" + ALERT_SUBJECT,
        "emailType": "text",
        "message": "=" + ALERT_BODY,
        "options": {}}),
    node("Reply to caller", "n8n-nodes-base.respondToWebhook", 1.1, [2300, 620], {
        "respondWith": "json",
        "responseBody": "={{ JSON.stringify((({ category, salon_id, requested_day, proposed_slots, upsell, freed_slot, "
                        "waitlist_status, waitlist_id, needs_human, check_notes, missing_info, error_type, status, draft_reply }) => ({ category, salon_id, "
                        "requested_day, proposed_slots, upsell, freed_slot, waitlist_status, waitlist_id, needs_human, check_notes, "
                        "missing_info, error_type, status, draft_reply }))($('Draft ready').item.json)) }}",
        "options": {}}),
    node("Every Monday 7:00", "n8n-nodes-base.scheduleTrigger", 1.2, [0, 900], {
        "rule": {"interval": [{"field": "weeks", "triggerAtDay": [1], "triggerAtHour": 7}]}}),
    read_tab("Get recent demand", "recent_demand", [440, 900]),
    node("Staffing plan (M3)", "n8n-nodes-base.code", 2, [880, 900], {"jsCode": STAFFING_JS, "mode": "runOnceForAllItems"}),
    append_tab("Save staffing plan", "staffing_plan", [1340, 820]),
    node("Email staffing plan", "n8n-nodes-base.gmail", 2.1, [1340, 1000], {
        "sendTo": "salon-manager@example.com", "subject": STAFF_SUBJECT, "emailType": "text",
        "message": "={{ $json.email_body }}", "options": {}}, executeOnce=True),
    node("Error or missing info?", "n8n-nodes-base.if", 2, [2160, 780], if_true("Boolean($('Draft ready').item.json.error_type)")),
    node("Error log row", "n8n-nodes-base.code", 2, [2380, 780], {"jsCode": ERROR_ROW_JS, "mode": "runOnceForEachItem"}),
    append_tab("Save to error log", "error_log", [2600, 780]),
    read_tab("Get employees", "employees", [1120, 1000]),
    node("Rota by name (M3)", "n8n-nodes-base.code", 2, [1340, 1080], {"jsCode": ROTA_JS, "mode": "runOnceForAllItems"}),
    append_tab("Save rota", "rota", [1600, 1000]),
    node("Every day 8:00", "n8n-nodes-base.scheduleTrigger", 1.2, [0, 1400], {
        "rule": {"interval": [{"field": "days", "triggerAtHour": 8}]}}),
    node("Settings (daily)", "n8n-nodes-base.set", 3.4, [220, 1400], {
        "assignments": {"assignments": [{"id": str(uuid.uuid5(uuid.NAMESPACE_DNS, "run_date")), "name": "run_date",
                                         "value": "={{ $today.toFormat('yyyy-MM-dd') }}", "type": "string"}]},
        "options": {}}),
    read_tab("Get dogs due", "dogs", [440, 1400]),
    read_tab("Get free slots (daily)", "free_slots", [660, 1400]),
    read_tab("Get weekday load (daily)", "weekday_load", [880, 1400]),
    node("Rebooking reminders (M1)", "n8n-nodes-base.code", 2, [1100, 1400], {"jsCode": REMINDERS_JS, "mode": "runOnceForAllItems"}),
    append_tab("Save reminders", "reminders", [1340, 1400]),
    node("Note reminders", "n8n-nodes-base.stickyNote", 1, [-40, 1220], {
        "content": "## M1 Rebooking reminders (daily)\nDogs whose last visit was 4 weeks ago (with consent, nothing booked yet) "
                   "→ reminder draft with 2 free slots on quiet days, in the owner's language → `reminders` tab. "
                   "**The front desk sends them.**", "height": 160, "width": 560}),
    node("Note errors", "n8n-nodes-base.stickyNote", 1, [2140, 640], {
        "content": "## Error paths\nEmpty / too-short message, calendar not reachable, OpenAI failed, or a booking request "
                   "without salon or dog → row in `error_log` + manager alert. Nothing is lost.", "height": 130, "width": 600}),
    node("Note staffing", "n8n-nodes-base.stickyNote", 1, [-40, 720], {
        "content": "## M3 Smart staffing (weekly)\nEvery Monday: last 8 weeks of bookings per salon and weekday → same paid hours, "
                   "moved to the days customers book (e.g. 3 h Tue → Sat) → rota by name (who works which day) → saved to the sheet and emailed to the managers. "
                   "**Suggestion only: managers build the rota.**", "height": 160, "width": 560}),
    # --- schedule: a landing-page booking takes the slot; a cancellation gives it back -------------------
    node("Book the slot?", "n8n-nodes-base.if", 2, [2160, -300],
         if_true("String($('Draft ready').item.json.status).startsWith('CONFIRMATION')")),
    node("Booking row", "n8n-nodes-base.code", 2, [2380, -300], {"jsCode": BOOKING_ROW_JS, "mode": "runOnceForEachItem"}),
    read_tab("Get rota", "rota", [2600, -300]),
    read_tab("Get bookings", "bookings", [2820, -300]),
    node("Assign groomer", "n8n-nodes-base.code", 2, [3040, -300], {"jsCode": ASSIGN_JS, "mode": "runOnceForEachItem"}),
    append_tab("Save booking", "bookings", [3260, -380]),
    node("Remove free slot", "n8n-nodes-base.googleSheets", 4.5, [3260, -220], {
        "operation": "delete", "documentId": SHEET, "sheetName": {"__rl": True, "mode": "name", "value": "free_slots"},
        "toDelete": "rows", "startIndex": "={{ $('Booking row').item.json.free_slot_row }}", "numberToDelete": 1}),
    read_tab("Get bookings (cancel)", "bookings", [2400, -40]),
    node("Find cancelled booking", "n8n-nodes-base.code", 2, [2620, -40], {"jsCode": CANCEL_JS, "mode": "runOnceForAllItems"}),
    set_tab("Mark booking cancelled", "bookings", [2840, -100], {"booking_id": "booking_id", "status": "status"}, update_on="booking_id"),
    set_tab("Put slot back", "free_slots", [2840, 20], {c: "free_slot." + c for c in
            ["salon_id", "date", "weekday", "start", "max_dog_size", "data_label"]}),
    node("Note schedule", "n8n-nodes-base.stickyNote", 1, [2140, -560], {
        "content": "## Schedule (bookings tab)\nLanding-page booking with a picked slot → groomer from this week's rota "
                   "(works that day, free at that time, large-dog skill for size L, fewest dogs first) → row in `bookings` "
                   "→ slot deleted from `free_slots` (gone from the booking page). A cancellation marks the booking "
                   "CANCELLED and puts the slot back.", "height": 200, "width": 700}),
    node("Load existing bookings (once)", "n8n-nodes-base.manualTrigger", 1, [0, 1720], {}),
    node("Download bookings.csv", "n8n-nodes-base.httpRequest", 4.2, [220, 1720], {
        "url": SEED_URL, "options": {"response": {"response": {"responseFormat": "text"}}, "timeout": 30000}}),
    node("Parse bookings.csv", "n8n-nodes-base.code", 2, [440, 1720], {"jsCode": SEED_JS, "mode": "runOnceForAllItems"}),
    append_tab("Save existing bookings", "bookings", [660, 1720]),
    node("Note seed", "n8n-nodes-base.stickyNote", 1, [-40, 1560], {
        "content": "## Set-up, run once: existing appointments\nCopies the synthetic appointments of the demo week "
                   "(data/synthetic/bookings.csv) into the `bookings` tab, so the schedule looks like a real salon. "
                   "Booked + free slots = each salon's capacity.", "height": 140, "width": 700}),
    node("Note", "n8n-nodes-base.stickyNote", 1, [-40, -40], {
        "content": "## Fellwerk AI operations layer (Round 2)\n"
                   "**M2 booking assistant:** message → real free slots + one add-on → draft reply → front desk confirms.\n"
                   "**M3 staffing:** slots ranked quietest weekday first; flexible customers get Tue/Wed before Saturday; "
                   "requested weekday logged for the staffing forecast.\n"
                   "**M1 waitlist:** a cancellation frees the slot → offer drafted for the first matching waitlist customer.\n"
                   "**Schedule:** a slot picked on the landing page is booked at once (groomer from the rota, slot removed from free_slots); "
                   "a cancellation puts the slot back.\n"
                   "**Pilot: nothing is sent automatically.** Complaints, health, matted coats, "
                   "anxious dogs, invented prices/slots and AI errors go to the salon manager.",
        "height": 300, "width": 640}),
]


DUE = "DateTime.fromISO($('Settings (daily)').first().json.run_date).minus({ days: 28 }).toISODate()"
for n in nodes:  # the dogs tab is big: let Google filter it to the dogs whose last visit was 4 weeks ago
    if n["name"] == "Get dogs due":
        n["parameters"]["filtersUI"] = {"values": [{"lookupColumn": "last_visit", "lookupValue": "={{ " + DUE + " }}"}]}


def link(a, *targets):
    return [{"node": t, "type": "main", "index": 0} for t in targets]


connections = {
    "New message (webhook)": {"main": [link(0, "Get free slots")]},
    "Get free slots": {"main": [link(0, "Get weekday load")]},
    "Get weekday load": {"main": [link(0, "Get waitlist")]},
    "Get waitlist": {"main": [link(0, "Prepare message")]},
    "Prepare message": {"main": [link(0, "Input problem?")]},
    "Input problem?": {"main": [link(0, "Fallback: manual handling"), link(0, "AI booking assistant (OpenAI)")]},
    "AI booking assistant (OpenAI)": {"main": [link(0, "Parse + checks + staffing + waitlist"),
                                               link(0, "Fallback: manual handling")]},
    "Parse + checks + staffing + waitlist": {"main": [link(0, "Draft ready")]},
    "Fallback: manual handling": {"main": [link(0, "Draft ready")]},
    "Draft ready": {"main": [link(0, "Save draft to sheet")]},
    "Save draft to sheet": {"main": [link(0, "Book the slot?", "Slot freed?", "Needs a person?", "Error or missing info?")]},
    "Error or missing info?": {"main": [link(0, "Error log row"), []]},
    "Error log row": {"main": [link(0, "Save to error log")]},
    "Slot freed?": {"main": [link(0, "Waitlist offer row (M1)", "Get bookings (cancel)"), []]},
    "Get bookings (cancel)": {"main": [link(0, "Find cancelled booking")]},
    "Find cancelled booking": {"main": [link(0, "Mark booking cancelled", "Put slot back")]},
    "Book the slot?": {"main": [link(0, "Booking row"), []]},
    "Booking row": {"main": [link(0, "Get rota")]},
    "Get rota": {"main": [link(0, "Get bookings")]},
    "Get bookings": {"main": [link(0, "Assign groomer")]},
    "Assign groomer": {"main": [link(0, "Save booking")]},
    "Save booking": {"main": [link(0, "Remove free slot")]},
    "Load existing bookings (once)": {"main": [link(0, "Download bookings.csv")]},
    "Download bookings.csv": {"main": [link(0, "Parse bookings.csv")]},
    "Parse bookings.csv": {"main": [link(0, "Save existing bookings")]},
    "Waitlist offer row (M1)": {"main": [link(0, "Save waitlist offer")]},
    "Needs a person?": {"main": [link(0, "Alert salon manager (email)", "Reply to caller"), link(0, "Reply to caller")]},
    "Every Monday 7:00": {"main": [link(0, "Get recent demand")]},
    "Get recent demand": {"main": [link(0, "Staffing plan (M3)")]},
    "Staffing plan (M3)": {"main": [link(0, "Save staffing plan", "Get employees")]},
    "Get employees": {"main": [link(0, "Rota by name (M3)")]},
    "Rota by name (M3)": {"main": [link(0, "Save rota", "Email staffing plan")]},
    "Every day 8:00": {"main": [link(0, "Settings (daily)")]},
    "Settings (daily)": {"main": [link(0, "Get dogs due")]},
    "Get dogs due": {"main": [link(0, "Get free slots (daily)")]},
    "Get free slots (daily)": {"main": [link(0, "Get weekday load (daily)")]},
    "Get weekday load (daily)": {"main": [link(0, "Rebooking reminders (M1)")]},
    "Rebooking reminders (M1)": {"main": [link(0, "Save reminders")]},
}

NAME = "Fellwerk - AI operations layer (booking + staffing + waitlist + reminders)"
wf = {"name": NAME, "nodes": nodes, "connections": connections,
      "active": False, "settings": {"executionOrder": "v1", "timezone": "Europe/Berlin"}, "pinData": {}, "tags": []}
(ROOT / "n8n").mkdir(exist_ok=True)
(ROOT / "n8n/workflow.json").write_text(json.dumps(wf, indent=2, ensure_ascii=False), encoding="utf-8")
print("wrote n8n/workflow.json with", len(nodes), "nodes")

# ---------------------------------------------------------------------------
# Demo variant: same flow and same Code nodes, but no Google/Gmail sign-in needed.
def rows(name, cols):
    with open(ROOT / "data/synthetic" / name, encoding="utf-8") as f:
        return [{k: r[k] for k in cols} for r in csv.DictReader(f)]


def data_js(comment, data):
    return f"// {comment}\nconst rows = {json.dumps(data, ensure_ascii=False)};\nreturn rows.map(r => ({{ json: r }}));"


DEMO_CODE = {
    "Get free slots": data_js("Demo booking calendar = data/synthetic/free_slots.csv (production: Google Sheet tab 'free_slots' or the booking tool's API).",
                              rows("free_slots.csv", ["salon_id", "weekday", "date", "start", "max_dog_size"])),
    "Get weekday load": data_js("Demo M3 signal = data/synthetic/weekday_load.csv: % of groomer time booked per salon and weekday (12 months).",
                                rows("weekday_load.csv", ["salon_id", "weekday", "booked_pct"])),
    "Get waitlist": data_js("Demo M1 waitlist = data/synthetic/waitlist.csv (production: Google Sheet tab 'waitlist').",
                            rows("waitlist.csv", ["waitlist_id", "salon_id", "customer_first_name", "dog_name", "dog_size",
                                                  "preferred_days", "language", "added_at"])),
    "Get recent demand": data_js("Demo = data/synthetic/recent_demand.csv: booked groomer hours per salon and weekday, last 8 weeks.",
                                 rows("recent_demand.csv", ["salon_id", "weekday", "booked_hours", "groomers_fte", "grooming_tables"])),
    "Get employees": data_js("Demo = data/synthetic/employees.csv: fictional groomers per salon (days per week, skills).",
                             rows("employees.csv", ["employee_id", "name", "salon_id", "role", "days_per_week",
                                                    "contract_hours", "skills", "never_works"])),
    "Get dogs due": data_js("Demo = data/synthetic/dogs.csv, only dogs last seen 3-7 Nov 2026, so runs on 1-5 Dec find reminders (full table: 7,456 dogs).",
                            [r for r in rows("dogs.csv", ["dog_id", "dog_name", "owner_first_name", "language", "breed", "dog_size",
                                                          "salon_id", "last_visit", "usual_interval_weeks", "preferred_weekday",
                                                          "preferred_channel", "reminder_consent", "next_booking"])
                             if "2026-11-03" <= r["last_visit"] <= "2026-11-07"]),
    "Get free slots (daily)": data_js("Demo booking calendar = data/synthetic/free_slots.csv.",
                                      rows("free_slots.csv", ["salon_id", "weekday", "date", "start", "max_dog_size"])),
    "Get weekday load (daily)": data_js("Demo = data/synthetic/weekday_load.csv.",
                                        rows("weekday_load.csv", ["salon_id", "weekday", "booked_pct"])),
    "Save rota": "// Demo: in workflow.json these rows are appended to the 'rota' Google Sheet.\n"
                 "return $input.all().map(i => ({ json: { ...i.json, saved_to: 'rota (demo)' } }));",
    "Save reminders": "// Demo: in workflow.json these rows are appended to the 'reminders' Google Sheet.\n"
                      "return $input.all().map(i => ({ json: { ...i.json, saved_to: 'reminders (demo)' } }));",
    "Save to error log": "// Demo: in workflow.json this row is appended to the 'error_log' Google Sheet.\n"
                         "return $input.all().map(i => ({ json: { ...i.json, saved_to: 'error log (demo)' } }));",
    "Save staffing plan": "// Demo: in workflow.json these rows are appended to the 'staffing_plan' Google Sheet.\n"
                          "return $input.all().map(i => ({ json: { ...i.json, saved_to: 'staffing plan (demo)' } }));",
    "Email staffing plan": "// Demo: in workflow.json this is one Gmail message to the salon managers.\n"
                           "return [{ json: { to: 'salon managers', body: $input.first().json.email_body } }];",
    "Save draft to sheet": "// Demo: in workflow.json this row is appended to the 'drafts' Google Sheet (the front-desk queue).\n"
                           "return $input.all().map(i => ({ json: { ...i.json, saved_to: 'front-desk queue (demo)' } }));",
    "Save waitlist offer": "// Demo: in workflow.json this row is appended to the 'waitlist_offers' Google Sheet.\n"
                           "return $input.all().map(i => ({ json: { ...i.json, saved_to: 'waitlist offers (demo)' } }));",
    "Get rota": data_js("Demo = data/synthetic/rota.csv: who works which day (production: the 'rota' tab from the Monday run).",
                        rows("rota.csv", ["salon_id", "employee_id", "name", "role", "skills", "Tue", "Wed", "Thu", "Fri", "Sat"])),
    "Get bookings": "// Demo: in workflow.json this reads the 'bookings' tab (the schedule). Here: the demo appointments of that salon and day.\n"
                    "const b = $('Booking row').first().json;\n"
                    "const all = " + json.dumps(rows("bookings.csv", ["salon_id", "date", "start", "groomer_id", "slot", "dog_name", "status"])) + ";\n"
                    "return all.filter(r => r.salon_id === b.salon_id && r.date === b.date).map(r => ({ json: r }));",
    "Save booking": "// Demo: in workflow.json this row is appended to the 'bookings' tab (the schedule).\n"
                    "return $input.all().map(i => ({ json: { ...i.json, saved_to: 'bookings (demo)' } }));",
    "Remove free slot": "// Demo: in workflow.json this deletes the booked row from the 'free_slots' tab.\n"
                        "return [{ json: { removed_from_free_slots: $('Assign groomer').first().json.slot } }];",
    "Get bookings (cancel)": data_js("Demo = data/synthetic/bookings.csv (production: the 'bookings' tab).",
                                     rows("bookings.csv", ["booking_id", "slot", "salon_id", "date", "weekday", "start",
                                                           "dog_name", "dog_size", "status"])),
    "Mark booking cancelled": "// Demo: in workflow.json the booking's status becomes CANCELLED in the 'bookings' tab.\n"
                              "return $input.all().map(i => ({ json: { booking_id: i.json.booking_id, status: i.json.status } }));",
    "Put slot back": "// Demo: in workflow.json the slot is appended to the 'free_slots' tab again.\n"
                     "return $input.all().map(i => ({ json: i.json.free_slot }));",
    "Save existing bookings": "// Demo: in workflow.json these rows are appended to the 'bookings' tab.\n"
                              "return [{ json: { rows: $input.all().length, saved_to: 'bookings (demo)' } }];",
    "Alert salon manager (email)": "// Demo: in workflow.json this is a Gmail message to the salon manager.\n"
                                   "const d = $('Draft ready').first().json;\n"
                                   "return [{ json: { to: 'salon manager', "
                                   "subject: `Fellwerk: message needs a person (${d.category}, ${d.salon_id || 'salon unknown'})`, "
                                   "why: d.check_notes, draft_not_sent: d.draft_reply } }];",
}

demo_nodes = copy.deepcopy(nodes)
for n in demo_nodes:
    if n["name"] in DEMO_CODE:
        n.update({"type": "n8n-nodes-base.code", "typeVersion": 2,
                  "parameters": {"jsCode": DEMO_CODE[n["name"]], "mode": "runOnceForAllItems"}})
        for k in ("credentials", "executeOnce", "alwaysOutputData", "onError"):
            n.pop(k, None)
    elif n["name"] == "Note":
        n["parameters"]["content"] += ("\n\n**Demo version:** calendar, weekday load and waitlist are demo data; drafts, "
                                       "waitlist offers and alerts are shown in the run instead of Google Sheets / Gmail. "
                                       "Only an OpenAI credential is needed.")
        n["parameters"]["height"] = 380
    elif n["type"] == "n8n-nodes-base.webhook":
        n["parameters"]["path"] = "fellwerk-enquiry-demo"
        n["webhookId"] = str(uuid.uuid5(uuid.NAMESPACE_DNS, "fellwerk-webhook-demo"))
    n["id"] = str(uuid.uuid5(uuid.NAMESPACE_DNS, "demo-" + n["name"]))

demo = {"name": NAME + " DEMO", "nodes": demo_nodes, "connections": connections,
        "active": False, "settings": {"executionOrder": "v1", "timezone": "Europe/Berlin"}, "pinData": {}, "tags": []}
(ROOT / "n8n/workflow_demo.json").write_text(json.dumps(demo, indent=2, ensure_ascii=False), encoding="utf-8")
print("wrote n8n/workflow_demo.json with", len(demo_nodes), "nodes")

# ---------------------------------------------------------------------------
# Apps Script variant: for n8n servers where "Sign in with Google" is not available (e.g. the bootcamp
# server). Same flow; the five Google Sheets nodes and the Gmail node become HTTP calls to a small
# Google Apps Script web app bound to the sheet (n8n/apps_script_sheet_api.gs), which reads the tabs,
# appends rows and sends the alert with the owner's Gmail. Paste the web app URL once, in "Settings".
API = "$('Settings').first().json.sheet_api"
API_W = "$('Settings (weekly)').first().json.sheet_api"
API_D = "$('Settings (daily)').first().json.sheet_api"


def http_get(name, tab, pos, api=API, query=""):
    return node(name, "n8n-nodes-base.httpRequest", 4.2, pos, {
        "url": "={{ %s }}?tab=%s%s" % (api, tab, query), "options": {"timeout": 30000}},
        executeOnce=True, retryOnFail=True, maxTries=2, alwaysOutputData=True, onError="continueRegularOutput")


def http_post_rows(name, tab, pos, api, rows="$input.all().map(i => i.json)"):
    """All rows in ONE call (Apps Script append_rows): fast, and nothing is dropped."""
    return node(name, "n8n-nodes-base.httpRequest", 4.2, pos, {
        "method": "POST", "url": "={{ %s }}" % api, "sendBody": True, "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify({ action: 'append_rows', tab: '%s', rows: %s }) }}" % (tab, rows),
        "options": {"timeout": 60000}}, executeOnce=True, retryOnFail=True, maxTries=2)


def http_post(name, body, pos, api=API):
    return node(name, "n8n-nodes-base.httpRequest", 4.2, pos, {
        "method": "POST", "url": "={{ %s }}" % api, "sendBody": True, "specifyBody": "json",
        "jsonBody": "={{ JSON.stringify(" + body + ") }}",
        # one row at a time: Apps Script drops parallel appends (seen in the first staffing run, 12 of 50 rows)
        "options": {"timeout": 30000, "batching": {"batch": {"batchSize": 1, "batchInterval": 300}}}},
        retryOnFail=True, maxTries=2)


AS_NODES = {
    "Get free slots": lambda p: http_get("Get free slots", "free_slots", p),
    "Get weekday load": lambda p: http_get("Get weekday load", "weekday_load", p),
    "Get waitlist": lambda p: http_get("Get waitlist", "waitlist", p),
    "Save draft to sheet": lambda p: http_post("Save draft to sheet", "{ action: 'append', tab: 'drafts', row: $json }", p),
    "Save waitlist offer": lambda p: http_post("Save waitlist offer", "{ action: 'append', tab: 'waitlist_offers', row: $json }", p),
    "Get recent demand": lambda p: http_get("Get recent demand", "recent_demand", p, api=API_W),
    "Save staffing plan": lambda p: http_post_rows("Save staffing plan", "staffing_plan", p, API_W),
    "Get employees": lambda p: http_get("Get employees", "employees", p, api=API_W),
    "Save rota": lambda p: http_post_rows("Save rota", "rota", p, API_W),
    "Get dogs due": lambda p: http_get("Get dogs due", "dogs", p, api=API_D, query="&last_visit={{ " + DUE + " }}"),
    "Get free slots (daily)": lambda p: http_get("Get free slots (daily)", "free_slots", p, api=API_D),
    "Get weekday load (daily)": lambda p: http_get("Get weekday load (daily)", "weekday_load", p, api=API_D),
    "Save reminders": lambda p: http_post_rows("Save reminders", "reminders", p, API_D),
    "Save to error log": lambda p: http_post("Save to error log", "{ action: 'append', tab: 'error_log', row: $json }", p),
    "Email staffing plan": lambda p: {**http_post("Email staffing plan",
        "{ action: 'alert', subject: 'Fellwerk staffing suggestion, week of ' + $json.week_of, body: $json.email_body }",
        p, api=API_W), "executeOnce": True},
    # schedule: one locked Apps Script call each (no double booking when two customers pick the same slot)
    "Get rota": lambda p: http_post("Book slot + assign groomer",
                                    "{ action: 'book', booking: (({ free_slot_row, ...b }) => b)($json) }", p),
    "Get bookings (cancel)": lambda p: http_post("Cancel booking + free the slot",
        "{ action: 'cancel', slot: $('Draft ready').item.json.freed_slot, dog_name: $('Draft ready').item.json.dog_name }", p),
    "Download bookings.csv": lambda p: http_post("Load bookings.csv into the sheet",
        "{ action: 'import_csv', tab: 'bookings', file: '%s' }" % SEED_FILE, p, api="$('Settings (set-up)').first().json.sheet_api"),
    "Alert salon manager (email)": lambda p: http_post(
        "Alert salon manager (email)",
        "(d => ({ action: 'alert', subject: 'Fellwerk: message needs a person (' + d.category + ', ' + "
        "(d.salon_id || 'salon unknown') + ')', body: 'Customer message:\\n' + d.message + '\\n\\nWhy flagged: ' + "
        "d.check_notes + '\\n\\nAI draft (not sent):\\n' + d.draft_reply + '\\n\\nFreed slot: ' + (d.freed_slot || '-') }))"
        "($('Draft ready').item.json)", p),
}
AS_DROP = {"Get bookings", "Assign groomer", "Save booking", "Remove free slot",  # done inside the 'book' call
           "Find cancelled booking", "Mark booking cancelled", "Put slot back",         # done inside the 'cancel' call
           "Parse bookings.csv", "Save existing bookings"}                               # done inside 'import_csv'
as_nodes = []
for n in copy.deepcopy(nodes):
    if n["name"] in AS_DROP:
        continue
    if n["name"] in AS_NODES:
        n = AS_NODES[n["name"]](n["position"])
    elif n["name"] == "Note":
        n["parameters"]["content"] += ("\n\n**Google via Apps Script:** for n8n servers without Google sign-in. "
                                       "Paste the Apps Script web app URL in **Settings**, **Settings (weekly)**, **Settings (daily)** and **Settings (set-up)** (n8n/apps_script_sheet_api.gs).")
        n["parameters"]["height"] = 370
    elif n["type"] == "n8n-nodes-base.webhook":
        n["parameters"]["path"] = "fellwerk-enquiry-gs"
        n["webhookId"] = str(uuid.uuid5(uuid.NAMESPACE_DNS, "fellwerk-webhook-gs"))
    n["id"] = str(uuid.uuid5(uuid.NAMESPACE_DNS, "gs-" + n["name"]))
    as_nodes.append(n)
SHEET_API_URL = os.getenv("FELLWERK_SHEET_API_URL", "PASTE_YOUR_APPS_SCRIPT_WEB_APP_URL")


def settings_node(name, pos):
    return node(name, "n8n-nodes-base.set", 3.4, pos, {
        "assignments": {"assignments": [{"id": str(uuid.uuid5(uuid.NAMESPACE_DNS, name)), "name": "sheet_api",
                                         "value": SHEET_API_URL, "type": "string"}]},
        "options": {}})


as_nodes.insert(1, settings_node("Settings", [110, 480]))
as_nodes.insert(2, settings_node("Settings (weekly)", [220, 900]))
as_nodes.append(settings_node("Settings (set-up)", [220, 1720]))
for n in as_nodes:  # the daily branch needs the URL too (next to its run date)
    if n["name"] == "Settings (daily)":
        n["parameters"]["assignments"]["assignments"].append(
            {"id": str(uuid.uuid5(uuid.NAMESPACE_DNS, "daily-api")), "name": "sheet_api", "value": SHEET_API_URL, "type": "string"})
as_conn = copy.deepcopy(connections)
as_conn["New message (webhook)"] = {"main": [link(0, "Settings")]}
as_conn["Settings"] = {"main": [link(0, "Get free slots")]}
as_conn["Every Monday 7:00"] = {"main": [link(0, "Settings (weekly)")]}
as_conn["Settings (weekly)"] = {"main": [link(0, "Get recent demand")]}
for k in AS_DROP | {"Get rota", "Get bookings (cancel)", "Download bookings.csv"}:
    as_conn.pop(k, None)
as_conn["Booking row"] = {"main": [link(0, "Book slot + assign groomer")]}
as_conn["Slot freed?"] = {"main": [link(0, "Waitlist offer row (M1)", "Cancel booking + free the slot"), []]}
as_conn["Load existing bookings (once)"] = {"main": [link(0, "Settings (set-up)")]}
as_conn["Settings (set-up)"] = {"main": [link(0, "Load bookings.csv into the sheet")]}
_names = {n["name"] for n in as_nodes}
for src, c in as_conn.items():  # every link must point at a node that exists in this variant
    assert src in _names, src
    for out in c["main"]:
        for t in out:
            assert t["node"] in _names, (src, t["node"])
# the groomer rule must be the same in n8n and in the Apps Script
_gs = (ROOT / "n8n/apps_script_sheet_api.gs").read_text(encoding="utf-8")
_fn = _gs.split("// >>> assign_groomer (same as n8n/code/assign_groomer.js)\n")[1].split("// <<< assign_groomer")[0]
assert _fn.strip() == ASSIGN_JS_FN.strip(), "assignGroomer differs between n8n/code/assign_groomer.js and the Apps Script"
wf_as = {"name": NAME + " (Google via Apps Script)", "nodes": as_nodes, "connections": as_conn,
         "active": False, "settings": {"executionOrder": "v1", "timezone": "Europe/Berlin"}, "pinData": {}, "tags": []}
OUT_AS = Path(os.getenv("FELLWERK_OUT", ROOT / "n8n/workflow_appsscript.json"))
OUT_AS.write_text(json.dumps(wf_as, indent=2, ensure_ascii=False), encoding="utf-8")
print("wrote", OUT_AS.name, "with", len(as_nodes), "nodes")
