"""Build n8n/workflow.json. The system prompt is the SAME one the LangSmith test uses
(scripts/enquiry_assistant.py), so the POC and the test measure the same AI step."""
from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import csv  # noqa: E402

# Import the prompt without needing an API key.
import enquiry_assistant as ea  # noqa: E402

PRICES = sorted({int(r["price_eur"]) for r in csv.DictReader(open(ROOT / "data/synthetic/price_list.csv"))})

PREPARE_JS = """// Clean the incoming message and attach the system prompt.
const body = $('New message (webhook)').first().json.body ?? {};
const message = String(body.message ?? '').trim();
return [{ json: {
  message_id: body.message_id ?? `web-${Date.now()}`,
  channel: body.channel ?? 'website_form',
  salon_hint: body.salon_id ?? '',
  received_at: new Date().toISOString(),
  message,
  is_empty: message.length === 0,
  // live free slots from the booking calendar sheet (node "Get free slots")
  system_prompt: %s + "Free slots (from the booking calendar):\\n" +
    $('Get free slots').all().map(s => `${s.json.salon_id} | ${s.json.weekday} ${s.json.date} | ${s.json.start} | up to size ${s.json.max_dog_size}`).join("\\n"),
  free_slots: $('Get free slots').all().map(s => `${s.json.salon_id} ${s.json.date} ${s.json.start}`),
}}];""" % json.dumps(ea.SYSTEM_PROMPT.split("Free slots (from the booking calendar):")[0])

PARSE_JS = """// Parse the AI answer and run simple safety checks (no AI grading AI).
const CATEGORIES = %s;
const VALID_PRICES = %s;
const input = $('Prepare message').item.json;
let out;
try {
  out = JSON.parse($json.choices[0].message.content);
} catch (e) {
  out = { category: 'other', needs_human: true, draft_reply: '', error: 'AI answer was not valid JSON' };
}
const reasons = [];
if (!CATEGORIES.includes(out.category)) { out.category = 'other'; reasons.push('unknown category'); }
const amounts = [...String(out.draft_reply ?? '').matchAll(/(\\d{2,3})\\s?(?:€|EUR|Euro)/g)].map(m => Number(m[1]));
const invented = amounts.filter(a => !VALID_PRICES.includes(a));
if (invented.length) reasons.push(`price not on list: ${invented.join(', ')}`);
if (out.needs_human) reasons.push('AI flagged for a person');
const slots = Array.isArray(out.proposed_slots) ? out.proposed_slots : [];
const fakeSlots = slots.filter(s => !input.free_slots.includes(s));
if (fakeSlots.length) reasons.push(`slot not in calendar: ${fakeSlots.join(', ')}`);
return [{ json: {
  message_id: input.message_id,
  received_at: input.received_at,
  channel: input.channel,
  message: input.message,
  category: out.category,
  breed: out.breed ?? '',
  dog_size: out.dog_size ?? '',
  salon_id: out.salon_id || input.salon_hint,
  language: out.language ?? '',
  proposed_slots: slots.join('; '),
  upsell: out.upsell ?? '',
  draft_reply: out.draft_reply ?? '',
  needs_human: reasons.length > 0,
  check_notes: reasons.join('; '),
  status: 'DRAFT - staff must review before sending',
  model: $json.model ?? '',
  tokens_in: $json.usage?.prompt_tokens ?? 0,
  tokens_out: $json.usage?.completion_tokens ?? 0,
}}];""" % (json.dumps(ea.CATEGORIES), json.dumps(PRICES))

FALLBACK_JS = """// OpenAI failed, key missing or message empty: never lose the message.
const input = $('Prepare message').item.json;
return [{ json: {
  message_id: input.message_id, received_at: input.received_at, channel: input.channel,
  message: input.message, category: 'unsorted', breed: '', dog_size: '', salon_id: input.salon_hint,
  language: '', proposed_slots: '', upsell: '', draft_reply: '', needs_human: true,
  check_notes: input.is_empty ? 'empty message' : 'AI step failed, handle manually',
  status: 'MANUAL - no AI draft', model: '', tokens_in: 0, tokens_out: 0,
}}];"""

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


SHEET = {"__rl": True, "mode": "url", "value": "https://docs.google.com/spreadsheets/d/REPLACE_WITH_YOUR_SHEET_ID/edit"}

nodes = [
    node("New message (webhook)", "n8n-nodes-base.webhook", 2, [0, 300],
         {"httpMethod": "POST", "path": "fellwerk-enquiry", "responseMode": "responseNode", "options": {}},
         webhookId=str(uuid.uuid5(uuid.NAMESPACE_DNS, "fellwerk-webhook"))),
    node("Get free slots", "n8n-nodes-base.googleSheets", 4.5, [220, 300], {
        "documentId": SHEET, "sheetName": {"__rl": True, "mode": "name", "value": "free_slots"},
        "options": {}},
        executeOnce=True, alwaysOutputData=True,
        credentials={"googleSheetsOAuth2Api": {"id": "REPLACE", "name": "Google Sheets account"}}),
    node("Prepare message", "n8n-nodes-base.code", 2, [440, 300], {"jsCode": PREPARE_JS, "mode": "runOnceForAllItems"}),
    node("Empty message?", "n8n-nodes-base.if", 2, [660, 300], {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
            "conditions": [{"id": str(uuid.uuid4()), "leftValue": "={{ $json.is_empty }}", "rightValue": "",
                            "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
            "combinator": "and"},
        "options": {}}),
    node("AI booking assistant (OpenAI)", "n8n-nodes-base.httpRequest", 4.2, [900, 400], {
        "method": "POST", "url": "https://api.openai.com/v1/chat/completions",
        "authentication": "predefinedCredentialType", "nodeCredentialType": "openAiApi",
        "sendBody": True, "specifyBody": "json", "jsonBody": OPENAI_BODY,
        "options": {"timeout": 30000}},
        onError="continueErrorOutput", retryOnFail=True, maxTries=2,
        credentials={"openAiApi": {"id": "REPLACE", "name": "OpenAI account"}}),
    node("Parse + safety checks", "n8n-nodes-base.code", 2, [1140, 340], {"jsCode": PARSE_JS}),
    node("Fallback: manual handling", "n8n-nodes-base.code", 2, [1140, 560], {"jsCode": FALLBACK_JS}),
    node("Save draft to sheet", "n8n-nodes-base.googleSheets", 4.5, [1380, 400], {
        "operation": "append", "documentId": SHEET,
        "sheetName": {"__rl": True, "mode": "name", "value": "drafts"},
        "columns": {"mappingMode": "autoMapInputData", "value": {}, "matchingColumns": [], "schema": []},
        "options": {}},
        credentials={"googleSheetsOAuth2Api": {"id": "REPLACE", "name": "Google Sheets account"}}),
    node("Needs a person?", "n8n-nodes-base.if", 2, [1620, 400], {
        "conditions": {
            "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose"},
            "conditions": [{"id": str(uuid.uuid4()), "leftValue": "={{ $json.needs_human }}", "rightValue": "",
                            "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
            "combinator": "and"},
        "options": {}}),
    node("Alert salon manager (email)", "n8n-nodes-base.gmail", 2.1, [1860, 300], {
        "sendTo": "salon-manager@example.com",
        "subject": "=Fellwerk: message needs a person ({{ $json.category }}, {{ $json.salon_id || 'salon unknown' }})",
        "emailType": "text",
        "message": "=Customer message:\n{{ $json.message }}\n\nWhy flagged: {{ $json.check_notes }}\n\nAI draft (not sent):\n{{ $json.draft_reply }}",
        "options": {}},
        credentials={"gmailOAuth2": {"id": "REPLACE", "name": "Gmail account"}}),
    node("Reply to caller", "n8n-nodes-base.respondToWebhook", 1.1, [1860, 520], {
        "respondWith": "json",
        "responseBody": "={{ JSON.stringify({ category: $json.category, needs_human: $json.needs_human, "
                        "status: $json.status, draft_reply: $json.draft_reply }) }}",
        "options": {}}),
    node("Note", "n8n-nodes-base.stickyNote", 1, [-40, 20], {
        "content": "## Fellwerk AI booking assistant (Round 1 POC, Module 2)\nA customer message comes in → free slots are read from the calendar → "
                   "the AI sorts the message, proposes real free slots + one fitting add-on and drafts a reply → saved to a sheet → front desk confirms and sends.\n"
                   "**Pilot: nothing is sent or booked automatically.**\n"
                   "Complaints, health questions, invented prices and AI errors go to the salon manager.",
        "height": 220, "width": 520}),
]

connections = {
    "New message (webhook)": {"main": [[{"node": "Get free slots", "type": "main", "index": 0}]]},
    "Get free slots": {"main": [[{"node": "Prepare message", "type": "main", "index": 0}]]},
    "Prepare message": {"main": [[{"node": "Empty message?", "type": "main", "index": 0}]]},
    "Empty message?": {"main": [
        [{"node": "Fallback: manual handling", "type": "main", "index": 0}],
        [{"node": "AI booking assistant (OpenAI)", "type": "main", "index": 0}]]},
    "AI booking assistant (OpenAI)": {"main": [
        [{"node": "Parse + safety checks", "type": "main", "index": 0}],
        [{"node": "Fallback: manual handling", "type": "main", "index": 0}]]},
    "Parse + safety checks": {"main": [[{"node": "Save draft to sheet", "type": "main", "index": 0}]]},
    "Fallback: manual handling": {"main": [[{"node": "Save draft to sheet", "type": "main", "index": 0}]]},
    "Save draft to sheet": {"main": [[{"node": "Needs a person?", "type": "main", "index": 0}]]},
    "Needs a person?": {"main": [
        [{"node": "Alert salon manager (email)", "type": "main", "index": 0},
         {"node": "Reply to caller", "type": "main", "index": 0}],
        [{"node": "Reply to caller", "type": "main", "index": 0}]]},
}

# Show the slots and upsell in the webhook answer too.
for n in nodes:
    if n["name"] == "Reply to caller":
        n["parameters"]["responseBody"] = (
            "={{ JSON.stringify({ category: $json.category, salon_id: $json.salon_id, proposed_slots: $json.proposed_slots, "
            "upsell: $json.upsell, needs_human: $json.needs_human, check_notes: $json.check_notes, "
            "status: $json.status, draft_reply: $json.draft_reply }) }}")

wf = {"name": "Fellwerk - AI booking assistant (POC, Module 2)", "nodes": nodes, "connections": connections,
      "active": False, "settings": {"executionOrder": "v1"}, "pinData": {}, "tags": []}
(ROOT / "n8n").mkdir(exist_ok=True)
(ROOT / "n8n/workflow.json").write_text(json.dumps(wf, indent=2, ensure_ascii=False), encoding="utf-8")
print("wrote n8n/workflow.json with", len(nodes), "nodes")

# ---------------------------------------------------------------------------
# Demo variant: same flow and same Code nodes, but no Google/Gmail sign-in needed.
# - the calendar is a Code node holding data/synthetic/free_slots.csv
# - "save draft" and "alert" show their result in the run instead of writing to Sheets/Gmail
# - the OpenAI key is read from the environment variable OPENAI_API_KEY (never stored in the file)
import copy  # noqa: E402

SLOTS = list(csv.DictReader(open(ROOT / "data/synthetic/free_slots.csv")))
CAL_JS = ("// Demo booking calendar: the free slots from data/synthetic/free_slots.csv.\n"
          "// In production this node reads the booking tool's API (or the Google Sheet in workflow.json).\n"
          "const slots = " + json.dumps([{k: r[k] for k in ("salon_id", "weekday", "date", "start", "max_dog_size")} for r in SLOTS]) + ";\n"
          "return slots.map(s => ({ json: s }));")
SAVE_JS = ("// Demo: in workflow.json this row is appended to the 'drafts' Google Sheet (the front-desk queue).\n"
           "return $input.all().map(i => ({ json: { ...i.json, saved_to: 'front-desk queue (demo)' } }));")
ALERT_JS = ("// Demo: in workflow.json this is a Gmail message to the salon manager.\n"
            "return $input.all().map(i => ({ json: { to: 'salon manager', "
            "subject: `Fellwerk: message needs a person (${i.json.category}, ${i.json.salon_id || 'salon unknown'})`, "
            "why: i.json.check_notes, draft_not_sent: i.json.draft_reply } }));")

demo_nodes = copy.deepcopy(nodes)
for n in demo_nodes:
    if n["name"] == "Get free slots":
        n.update({"type": "n8n-nodes-base.code", "typeVersion": 2,
                  "parameters": {"jsCode": CAL_JS, "mode": "runOnceForAllItems"}})
        for k in ("credentials", "executeOnce", "alwaysOutputData"):
            n.pop(k, None)
    elif n["name"] == "Save draft to sheet":
        n.update({"type": "n8n-nodes-base.code", "typeVersion": 2, "parameters": {"jsCode": SAVE_JS}})
        n.pop("credentials", None)
    elif n["name"] == "Alert salon manager (email)":
        n.update({"type": "n8n-nodes-base.code", "typeVersion": 2, "parameters": {"jsCode": ALERT_JS}})
        n.pop("credentials", None)
    elif n["name"] == "AI booking assistant (OpenAI)":
        n.pop("credentials", None)
        p = n["parameters"]
        p.pop("nodeCredentialType", None)
        p["authentication"] = "none"
        p["sendHeaders"] = True
        p["headerParameters"] = {"parameters": [
            {"name": "Authorization", "value": "=Bearer {{ $env.OPENAI_API_KEY }}"}]}
    elif n["name"] == "Note":
        n["parameters"]["content"] += ("\n\n**Demo version:** calendar = demo data, drafts and alerts are shown in the run "
                                       "instead of Google Sheets / Gmail. OpenAI key comes from the OPENAI_API_KEY environment variable.")
        n["parameters"]["height"] = 300
    n["id"] = str(uuid.uuid5(uuid.NAMESPACE_DNS, "demo-" + n["name"]))

demo = {"name": "Fellwerk - AI booking assistant (DEMO, no Google sign-in)", "nodes": demo_nodes,
        "connections": connections, "active": False, "settings": {"executionOrder": "v1"}, "pinData": {}, "tags": []}
for n in demo["nodes"]:
    if n["type"] == "n8n-nodes-base.webhook":
        n["parameters"]["path"] = "fellwerk-enquiry-demo"
        n["webhookId"] = str(uuid.uuid5(uuid.NAMESPACE_DNS, "fellwerk-webhook-demo"))
(ROOT / "n8n/workflow_demo.json").write_text(json.dumps(demo, indent=2, ensure_ascii=False), encoding="utf-8")
print("wrote n8n/workflow_demo.json with", len(demo_nodes), "nodes")
