const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];

const NAMES: Record<string, string> = {
  weekend_ratio: 'Weekend use compared with weekdays',
  period_night: 'Night use (midnight to 6am)',
  period_morning: 'Morning use (6am to noon)',
  period_afternoon: 'Afternoon use (noon to 6pm)',
  period_evening: 'Evening use (6pm to midnight)',
  cv: 'How much use swings up and down',
  skew: 'How lopsided the use is towards peaks',
  kurtosis: 'How spiky the use is',
  load_factor: 'How flat the use is (average ÷ peak)',
  min_max_ratio: 'Quietest hour compared with busiest',
  q05: 'Quietest 5% of hours',
  q25: 'Quieter quarter of hours',
  q50: 'Middle hour',
  q75: 'Busier quarter of hours',
  q95: 'Busiest 5% of hours',
  peak_hour: 'Hour of the daily peak',
  trough_hour: 'Hour of the daily low',
  daily_load_ratio_mean: 'Daily low compared with daily high',
  daily_load_ratio_std: 'How much that daily pattern changes',
  acf_lag1: 'How smoothly use changes hour to hour',
  acf_lag24: 'How alike one day is to the next',
  zero_fraction: 'Share of hours with no use',
  temp_corr: 'How closely use follows the weather',
};

const clock = (h: number): string => `${String(h).padStart(2, '0')}:00`;

/** A plain-English name for a model feature. */
export function featureLabel(name: string): string {
  const hour = /^hour_(\d+)$/.exec(name);
  if (hour) return `Use at ${clock(Number(hour[1]))}`;
  const day = /^dow_(\d)$/.exec(name);
  if (day) return `Use on ${DAYS[Number(day[1])]}s`;
  return NAMES[name] ?? name.replace(/_/g, ' ');
}

/** The value in words a reader can compare, e.g. "2.3× its average". */
export function featureValue(name: string, v: number): string {
  if (name === 'peak_hour' || name === 'trough_hour') return clock(Math.round(v));
  if (/^(hour_|dow_|period_|q\d)/.test(name)) return `${v.toFixed(2)}× average`;
  if (name === 'zero_fraction') return `${Math.round(v * 100)}%`;
  return v.toFixed(2);
}
