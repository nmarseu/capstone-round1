// Error path: one row for the 'error_log' tab, so nothing gets lost and the team sees why.
const d = $('Draft ready').item.json;
const what = {
  missing_info: 'AI draft asks the customer for: ' + d.missing_info + ' (front desk checks before sending)',
  input_problem: 'No AI call. Front desk asks the customer what they need',
  ai_failed: 'No AI draft. Front desk answers by hand; check the OpenAI key / status',
}[d.error_type] ?? 'Front desk checks';
return { json: {
  logged_at: d.received_at, message_id: d.message_id, channel: d.channel, error_type: d.error_type,
  details: d.error_type === 'missing_info' ? 'missing: ' + d.missing_info : d.check_notes,
  message: d.message, contact: d.contact, what_happens: what,
}};
