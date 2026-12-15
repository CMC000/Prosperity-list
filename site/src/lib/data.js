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

// ---- presentation helpers -------------------------------------------------
const clean = (n) => n.replace(/\s*†$/, '');

/** "Larry Page & 1 co-founder" — founder-first titles. */
export function leadFounder(e) {
  const n = e.founders.length - 1;
  const first = e.founders[0];
  return { name: first.name + (first.deceased ? ' †' : ''), more: n ? `& ${n} co-founder${n > 1 ? 's' : ''}` : '', short: n ? `+${n}` : '' };
}

export function initials(e) {
  return clean(e.founders[0].name).split(/\s+/).map((w) => w[0]).filter((c) => /[A-ZÀ-Ž]/.test(c)).slice(0, 2).join('');
}

const TINTS = ['t1', 't2', 't3', 't4', 't5'];
export function tint(slug) {
  let h = 7;
  for (const c of slug) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return TINTS[h % TINTS.length];
}

/** Only badges that change how a number should be read. */
export function badges(e) {
  const out = [];
  const text = e.flags.map((f) => f.text).join(' ');
  if (e.status === 'private') out.push({ kind: 'estimate', label: `Estimate${e.confidence ? ` · grade ${e.confidence}` : ''}`,
    title: 'Private company: valuation and founder stakes are estimates' });
  else if (/is an estimate/.test(text)) out.push({ kind: 'estimate', label: 'Estimate', title: 'Part of the founders’ stake is estimated' });
  if (/last reported|\(stale\)|Carried forward/.test(text)) out.push({ kind: 'dated', label: 'Dated', title: 'Some inputs are more than 18 months old' });
  return out;
}

export const allFounders = (e) => e.founders.map((f) => f.name + (f.deceased ? ' †' : '')).join(', ');
export const pctSmart = (v) => (v === null || v === undefined ? '—' : `${(v * 100).toFixed(v < 0.1 ? 1 : 0)}%`);
