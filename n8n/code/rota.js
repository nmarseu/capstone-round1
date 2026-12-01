// M3 rota by name (weekly): turn the staffing plan into who works which day. Same rule as rota_salon() in
// scripts/staffing_plan.py. 1) head count per day in proportion to the suggested hours (at least the
// full-timers, at most one groomer per table); 2) busiest day first, shifts go to whoever has the most days
// left (part-timers never on their 'never_works' day; ties: a large-dog groomer if the day has none yet);
// 3) hours each = suggested hours / head count; 4) floater hours = open shift on the days with most bookings.
const DAYS = ['Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const rows = n => $(n).all().flatMap(i => i.json.rows ?? [i.json]);
const plan = $('Staffing plan (M3)').all().map(i => i.json);
const emps = rows('Get employees');
const tables = {};
for (const r of rows('Get recent demand')) tables[r.salon_id] = Number(r.grooming_tables);
const weekOf = plan[0].week_of;
const idn = e => Number(String(e.employee_id).slice(1));
const out = [], lines = [];
for (const sid of [...new Set(plan.map(p => p.salon_id))].sort()) {
  const pl = plan.filter(p => p.salon_id === sid);
  const emp = emps.filter(e => e.salon_id === sid);
  const H = Object.fromEntries(pl.map(p => [p.weekday, Number(p.suggested_hours)]));
  const demand = Object.fromEntries(pl.map(p => [p.weekday, Number(p.booked_hours)]));
  const floater = Number(pl[0].floater_needed_hours);
  const P = emp.reduce((a, e) => a + Number(e.days_per_week), 0);
  const lo = Math.max(1, emp.filter(e => Number(e.days_per_week) === 5).length);
  const hi = Math.min(tables[sid], emp.length);
  const sumH = DAYS.reduce((a, d) => a + H[d], 0);
  const ideal = Object.fromEntries(DAYS.map(d => [d, P * H[d] / sumH]));
  const heads = Object.fromEntries(DAYS.map(d => [d, Math.min(Math.max(Math.floor(ideal[d]), lo), hi)]));
  const total = () => DAYS.reduce((a, d) => a + heads[d], 0);
  while (total() < P) {
    const cand = DAYS.filter(d => heads[d] < hi);
    if (!cand.length) break;
    const d = cand.reduce((m, d) => (ideal[d] - heads[d] > ideal[m] - heads[m] || (ideal[d] - heads[d] === ideal[m] - heads[m] && H[d] > H[m])) ? d : m);
    heads[d] += 1;
  }
  while (total() > P) {
    const cand = DAYS.filter(d => heads[d] > lo);
    const d = cand.reduce((m, d) => (ideal[d] - heads[d] < ideal[m] - heads[m] || (ideal[d] - heads[d] === ideal[m] - heads[m] && -H[d] < -H[m])) ? d : m);
    heads[d] -= 1;
  }
  const left = Object.fromEntries(emp.map(e => [e.employee_id, Number(e.days_per_week)]));
  const work = Object.fromEntries(emp.map(e => [e.employee_id, {}]));
  const order = [...DAYS].sort((a, b) => heads[b] - heads[a] || H[b] - H[a] || DAYS.indexOf(a) - DAYS.indexOf(b));
  for (const d of order) {
    const chosen = [];
    for (let k = 0; k < heads[d]; k++) {
      const hasLarge = chosen.some(c => c.skills.includes('large dogs'));
      let pool = emp.filter(e => left[e.employee_id] > 0 && !chosen.includes(e) && e.never_works !== d);
      if (!pool.length) pool = emp.filter(e => left[e.employee_id] > 0 && !chosen.includes(e));
      if (!pool.length) break;
      const key = e => [left[e.employee_id], (!hasLarge && e.skills.includes('large dogs')) ? 1 : 0, -idn(e)];
      const pick = pool.reduce((m, e) => {
        const a = key(e), b = key(m);
        return (a[0] - b[0] || a[1] - b[1] || a[2] - b[2]) > 0 ? e : m;
      });
      chosen.push(pick);
      left[pick.employee_id] -= 1;
    }
    const each = Math.floor(H[d] / Math.max(chosen.length, 1) * 4 + 0.5) / 4;
    for (const c of chosen) work[c.employee_id][d] = each;
  }
  const openH = {};
  let rest = floater;
  for (const d of [...DAYS].sort((a, b) => demand[b] - demand[a] || DAYS.indexOf(a) - DAYS.indexOf(b))) {
    if (rest <= 0) break;
    openH[d] = Math.min(8, rest); rest -= openH[d];
  }
  const cell = v => v ? v : 'off';
  for (const e of emp) {
    const w = work[e.employee_id];
    out.push({ week_of: weekOf, salon_id: sid, employee_id: e.employee_id, name: e.name, role: e.role, skills: e.skills,
      ...Object.fromEntries(DAYS.map(d => [d, cell(w[d])])),
      planned_hours: Math.round(Object.values(w).reduce((a, b) => a + b, 0) * 100) / 100,
      contract_hours: Number(e.contract_hours), status: 'SUGGESTION - salon manager decides' });
  }
  if (Object.keys(openH).length) out.push({ week_of: weekOf, salon_id: sid, employee_id: 'OPEN',
    name: 'Open shift (floater or extra hours)', role: 'to fill', skills: '',
    ...Object.fromEntries(DAYS.map(d => [d, cell(openH[d])])), planned_hours: floater, contract_hours: 0,
    status: 'SUGGESTION - salon manager decides' });
  lines.push(sid);
  for (const d of DAYS) {
    const on = emp.filter(e => d in work[e.employee_id]);
    const large = on.some(e => e.skills.includes('large dogs'));
    lines.push(`  ${d}: ${on.map(e => e.name.split(' ')[0]).join(', ')} (${on.length} x ${on.length ? work[on[0].employee_id][d] : 0} h)` +
      (d in openH ? ` + open shift ${openH[d]} h` : '') + (large ? '' : '  ! no large-dog groomer'));
  }
}
const email = plan[0].email_body + '\n\nROTA BY NAME (suggestion, week of ' + weekOf + ')\n' + lines.join('\n');
return out.map(o => ({ json: { ...o, email_body: email } }));
