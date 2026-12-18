export const WEEK_HOURS = 168;

export interface WeekData {
  hourly: (number | null)[];
  weekStart?: string;
  /** Readings in the file beyond the first week, which are ignored. */
  extra: number;
}

/**
 * Reads one week of hourly kWh from CSV text. Accepts one number per line, or rows such as
 * "2017-02-03 00:00,12.5" where the last column is the reading. A header line is skipped and
 * an empty reading counts as missing.
 */
export function parseWeekCsv(text: string): WeekData | { error: string } {
  const rows = text
    .replace(/^\uFEFF/, '')
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line.length > 0)
    .map((line) => line.split(/[,;\t]/).map((cell) => cell.trim().replace(/^"|"$/g, '')));

  const isNumber = (s: string) => s !== '' && Number.isFinite(Number(s));
  if (rows.length && !isNumber(rows[0][rows[0].length - 1]) && rows[0][rows[0].length - 1] !== '') {
    rows.shift();
  }

  const hourly: (number | null)[] = [];
  for (let i = 0; i < rows.length; i++) {
    const cell = rows[i][rows[i].length - 1];
    if (cell === '') hourly.push(null);
    else if (isNumber(cell)) hourly.push(Number(cell));
    else return { error: `Row ${i + 1} has "${cell}" where a number of kWh should be.` };
  }
  if (hourly.length < WEEK_HOURS) {
    return { error: `One week needs ${WEEK_HOURS} hourly readings. This file has ${hourly.length}.` };
  }

  const first = rows[0].length > 1 ? /^\d{4}-\d{2}-\d{2}/.exec(rows[0][0]) : null;
  return { hourly: hourly.slice(0, WEEK_HOURS), weekStart: first?.[0], extra: hourly.length - WEEK_HOURS };
}
