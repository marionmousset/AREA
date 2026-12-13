#!/usr/bin/env node

import { readFileSync, writeFileSync } from 'node:fs';
import { relative } from 'node:path';

const [mode, ...args] = process.argv.slice(2);

function percent(covered, total) {
  if (total === 0) return '100%';
  let value = Math.round((100 * covered) / total);
  if (value === 100 && covered < total) value = 99;
  if (value === 0 && covered > 0) value = 1;
  return `${value}%`;
}

function ranges(lines) {
  const sorted = [...new Set(lines)].sort((a, b) => a - b);
  const out = [];
  for (let i = 0; i < sorted.length; i += 1) {
    const start = sorted[i];
    while (i + 1 < sorted.length && sorted[i + 1] === sorted[i] + 1) i += 1;
    out.push(start === sorted[i] ? `${start}` : `${start}-${sorted[i]}`);
  }
  return out.join(', ');
}

const escape = (text) => text.replace(/([_*`|\\])/g, '\\$1');

function fileTotals(file) {
  const missLines = [];
  let stmts = 0;
  let miss = 0;
  for (const [id, hits] of Object.entries(file.s)) {
    stmts += 1;
    if (hits === 0) {
      miss += 1;
      missLines.push(file.statementMap[id].start.line);
    }
  }
  let branch = 0;
  let taken = 0;
  let partial = 0;
  for (const outcomes of Object.values(file.b)) {
    const hit = outcomes.filter((n) => n > 0).length;
    branch += outcomes.length;
    taken += hit;
    if (hit > 0 && hit < outcomes.length) partial += 1;
  }
  return { stmts, miss, branch, taken, partial, missLines };
}

function toTotals(t) {
  return {
    num_statements: t.stmts,
    missing_lines: t.miss,
    num_branches: t.branch,
    covered_branches: t.taken,
    num_partial_branches: t.partial,
  };
}

function readTotals(path) {
  const json = JSON.parse(readFileSync(path, 'utf8'));
  return json.totals ?? json;
}

function row(name, t, missing = '', bold = false) {
  const cover = percent(
    t.num_statements - t.missing_lines + t.covered_branches,
    t.num_statements + t.num_branches,
  );
  const cells = [
    t.num_statements,
    t.missing_lines,
    t.num_branches,
    t.num_partial_branches,
    cover,
  ].map(String);
  return bold
    ? [`**${name}**`, ...cells.map((c) => `**${c}**`), missing]
    : [escape(name), ...cells, missing];
}

function table(rows, withMissing) {
  const header = ['Name', 'Stmts', 'Miss', 'Branch', 'BrPart', 'Cover'];
  if (withMissing) header.push('Missing');
  const body = rows.map((r) => r.slice(0, header.length));
  const widths = header.map((h, i) => Math.max(h.length, ...body.map((r) => r[i].length)));
  const line = (cells) =>
    `| ${cells.map((c, i) => (i === 0 ? c.padEnd(widths[i]) : c.padStart(widths[i]))).join(' | ')} |`;
  const rule = `|${widths
    .map((w, i) => (i === 0 ? `-${'-'.repeat(w)} ` : ` ${'-'.repeat(w - 1)}: `))
    .join('|')}|`;
  return [line(header), rule, ...body.map(line)].join('\n');
}

function sum(list) {
  const keys = [
    'num_statements',
    'missing_lines',
    'num_branches',
    'covered_branches',
    'num_partial_branches',
  ];
  return Object.fromEntries(keys.map((k) => [k, list.reduce((acc, t) => acc + (t[k] ?? 0), 0)]));
}

if (mode === 'files') {
  const [reportPath, root, totalsOut] = args;
  const report = JSON.parse(readFileSync(reportPath, 'utf8'));
  const files = Object.values(report)
    .map((file) => ({ name: relative(root, file.path), ...fileTotals(file) }))
    .sort((a, b) => a.name.localeCompare(b.name));
  const rows = files.map((f) => row(f.name, toTotals(f), ranges(f.missLines)));
  const total = sum(files.map(toTotals));
  rows.push(row('TOTAL', total, '', true));
  if (totalsOut) writeFileSync(totalsOut, JSON.stringify({ totals: total }, null, 2));
  console.log(table(rows, true));
} else if (mode === 'total') {
  const parts = args.map((arg) => {
    const [label, path] = arg.split('=');
    return { label, totals: readTotals(path) };
  });
  const rows = parts.map((p) => row(p.label, p.totals));
  rows.push(row('TOTAL', sum(parts.map((p) => p.totals)), '', true));
  console.log(table(rows, false));
} else {
  console.error('Usage: coverage-table.mjs files <coverage-final.json> <root> <totals.json>');
  console.error('       coverage-table.mjs total <Label>=<totals.json> ...');
  process.exit(2);
}