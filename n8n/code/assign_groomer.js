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
