import { parseWeekCsv } from './csv';

const week = (n = 168) => Array.from({ length: n }, (_, i) => (10 + (i % 24)).toString());

describe('parseWeekCsv', () => {
  it('reads one number per line', () => {
    const r = parseWeekCsv(week().join('\n'));
    expect('hourly' in r && r.hourly.length).toBe(168);
  });

  it('skips the header and takes the start date from a timestamp column', () => {
    const text = ['timestamp,kwh', ...week().map((v) => `2017-02-03 00:00,${v}`)].join('\r\n');
    const r = parseWeekCsv(text);
    expect('hourly' in r && r.weekStart).toBe('2017-02-03');
    expect('hourly' in r && r.hourly[0]).toBe(10);
  });

  it('treats an empty reading as missing and ignores extra rows', () => {
    const rows = week(200).map((v, i) => `2017-02-03,${i === 5 ? '' : v}`);
    const r = parseWeekCsv(rows.join('\n'));
    expect('hourly' in r && r.hourly[5]).toBeNull();
    expect('hourly' in r && r.extra).toBe(32);
  });

  it('says how many readings are missing when the file is too short', () => {
    const r = parseWeekCsv(week(100).join('\n'));
    expect('error' in r && r.error).toContain('This file has 100');
  });

  it('names the row that is not a number', () => {
    const rows = week();
    rows[3] = 'abc';
    const r = parseWeekCsv(rows.join('\n'));
    expect('error' in r && r.error).toContain('Row 4');
  });
});
