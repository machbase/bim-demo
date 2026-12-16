function windowValues(samples, start) {
  const slots = samples.filter(
    (r) => r[0] >= start && r[0] < start + 8 * 3600000,
  );
  if (
    slots.length !== 8 ||
    slots.some((p, i) => p[0] !== start + i * 3600000 || p[2] !== 60)
  )
    return null;
  return slots.map((p) => p[1]);
}
function evaluate(v, occ, prior, water, rules) {
  const mean = (a) => a.reduce((s, x) => s + x, 0) / a.length;
  const baseline =
    water || prior.length !== 7 || prior.includes(null)
      ? null
      : mean(prior.map(mean));
  const threshold = water
    ? rules.minLitresPerHour / 1000
    : baseline == null
      ? null
      : baseline * rules.electricRatio;
  const observed = !v ? null : water ? Math.min(...v) : mean(v);
  const valid = occ && v && (water || baseline > 0);
  const hit =
    valid &&
    Math.max(...occ) === 0 &&
    (water
      ? Math.round(observed * 1e6) >= rules.minLitresPerHour * 1000
      : observed >= threshold);
  return {
    status: !valid ? "UNKNOWN" : hit ? "ALERT" : "NORMAL",
    baseline,
    threshold,
    observed,
    validHours: v ? 8 : 0,
    occupancyMax: occ ? Math.max(...occ) : null,
  };
}
function exclude(tag, area, samples) {
  if (!tag) return "noMeter";
  if (!(area > 0)) return "noArea";
  if (samples.length !== 24 || samples.some((p) => p[2] !== 60))
    return "incomplete";
  return null;
}
module.exports = { evaluate, windowValues, exclude };
