// M1 rebooking reminders (daily): four weeks after a dog's last visit, invite the owner to book again.
// Same rule as scripts/rebooking_reminders.py. Template text, no AI (no cost, nothing invented).
// Only dogs with reminder consent and no next visit booked. Saved as DRAFTS: the front desk sends them.
const SALONS = __SALONS__;
const SIZE = { S: 1, M: 2, L: 3 };
const DE_DAY = { Tue: 'Di', Wed: 'Mi', Thu: 'Do', Fri: 'Fr', Sat: 'Sa' };
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const rows = n => $(n).all().flatMap(i => i.json.rows ?? [i.json]);
const today = String($('Settings (daily)').first().json.run_date).slice(0, 10);
const dueDay = new Date(Date.parse(today + 'T12:00:00Z') - 28 * 864e5).toISOString().slice(0, 10);
const load = {};
for (const r of rows('Get weekday load (daily)')) load[`${r.salon_id}|${r.weekday}`] = Number(r.booked_pct);
const slots = rows('Get free slots (daily)');
const fmt = (s, lang) => {
  const [, m, d] = s.date.split('-');
  return lang === 'de' ? `${DE_DAY[s.weekday]} ${d}.${m}. um ${s.start}` : `${s.weekday} ${d} ${MON[Number(m) - 1]} at ${s.start}`;
};
const due = rows('Get dogs due').filter(d => d.last_visit === dueDay && String(d.reminder_consent).toLowerCase() === 'true' && !d.next_booking)
  .sort((a, b) => a.dog_id.localeCompare(b.dog_id));
const seen = {};
const out = [];
for (const dog of due) {
  const sid = dog.salon_id;
  const L = s => load[`${sid}|${s.weekday}`] ?? 100;
  const fit = slots.filter(s => s.salon_id === sid && s.date > today && SIZE[s.max_dog_size] >= SIZE[dog.dog_size])
    .sort((a, b) => L(a) - L(b) || a.date.localeCompare(b.date) || a.start.localeCompare(b.start));
  const i = seen[sid] ?? 0; seen[sid] = i + 1;
  const picks = [];
  if (fit.length) {
    picks.push(fit[i % fit.length]);
    const fav = fit.filter(s => s.weekday === dog.preferred_weekday && s !== picks[0]);
    const rest = fit.filter(s => s !== picks[0]);
    const pool = fav.length ? fav : rest;
    if (pool.length) picks.push(pool[i % pool.length]);
  }
  const lang = dog.language, salon = SALONS[sid], weeks = Number(dog.usual_interval_weeks);
  let text;
  if (lang === 'de') {
    const offer = picks.map((s, k) => `(${k + 1}) ${fmt(s, 'de')}`).join(' oder ');
    text = `Hallo ${dog.owner_first_name}, vor vier Wochen war ${dog.dog_name} bei uns in ${salon}. ` +
      `Fuer ${dog.breed} empfehlen wir etwa alle ${weeks} Wochen einen Termin. ` +
      (picks.length ? `Freie Termine: ${offer}. Antworte einfach mit 1 oder 2, wir bestaetigen dann. ` : 'Schreib uns, wann es dir passt. ') +
      'Keine Erinnerungen mehr? Antworte STOPP. Dein Fellwerk-Team';
  } else {
    const offer = picks.map((s, k) => `(${k + 1}) ${fmt(s, 'en')}`).join(' or ');
    text = `Hi ${dog.owner_first_name}, ${dog.dog_name} visited us at ${salon} four weeks ago. ` +
      `For a ${dog.breed} we recommend a groom about every ${weeks} weeks. ` +
      (picks.length ? `Free slots: ${offer}. Just reply 1 or 2 and we'll confirm. ` : 'Tell us when suits you. ') +
      'No more reminders? Reply STOP. Your Fellwerk team';
  }
  out.push({ created_on: today, dog_id: dog.dog_id, dog_name: dog.dog_name, owner_first_name: dog.owner_first_name,
    salon_id: sid, last_visit: dog.last_visit, channel: dog.preferred_channel, language: lang,
    offered_slots: picks.map(s => `${s.salon_id} ${s.date} ${s.start}`).join('; '),
    reminder_draft: text, status: 'DRAFT - front desk sends' });
}
return out.map(o => ({ json: o }));
