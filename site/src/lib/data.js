import fs from 'node:fs';
import path from 'node:path';

const DATA = path.resolve(process.cwd(), '..', 'data');

function read(name, fallback) {
  const p = path.join(DATA, name);
  return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, 'utf8')) : fallback;
}

export const latest = read('latest.json', { as_of: null, entries: [], totals: {}, excluded: [] });
export const series = read('series.json', {});

export function usd(v, digits = 1) {
  if (v === null || v === undefined || Number.isNaN(v)) return '—';
  const a = Math.abs(v);
  const s = v < 0 ? '−' : '';
  if (a >= 1e12) return `${s}$${(a / 1e12).toFixed(2)}T`;
  if (a >= 1e9) return `${s}$${(a / 1e9).toFixed(digits)}B`;
  if (a >= 1e6) return `${s}$${(a / 1e6).toFixed(digits)}M`;
  return `${s}$${a.toLocaleString('en-US', { maximumFractionDigits: 2 })}`;
}

export const pct = (v, d = 1) => (v === null || v === undefined ? '—' : `${(v * 100).toFixed(d)}%`);
export const num = (v) => Math.round(v).toLocaleString('en-US');
export const founderNames = (e) =>
  e.founders.map((f) => f.name + (f.deceased ? ' †' : '')).join(', ');

export function fmtDate(d) {
  if (!d) return '—';
  return new Date(d + 'T12:00:00Z').toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric', timeZone: 'UTC' });
}

export const base = import.meta.env.BASE_URL.replace(/\/?$/, '/');
