#!/usr/bin/env node
// Compares and merges result files of result.schema.json, whichever harness wrote them. No dependencies.
//
//   node compare.mjs compare <before.json> <after.json> [--name <glob>[,<glob>...]]
//   node compare.mjs merge <file.json>... > merged.json
//   node compare.mjs export <file.json> > benchmarks.json
//
// `compare` first reads each input's `<input>/output/*` digests. Where they differ the input is
// NOT EQUIVALENT: its rows show no change, and the exit status is 1. Where one side has no digest
// the input is UNVERIFIED, said and not failed.
import { readFileSync } from "node:fs";

const USAGE = `usage: node compare.mjs compare <before.json> <after.json> [--name <glob>[,<glob>...]]
       node compare.mjs merge <file.json>...
       node compare.mjs export <file.json>`;

class Refusal extends Error {}

function globbed(globs) {
  const patterns = globs.split(",").map((glob) =>
    glob
      .replace(/[.+^${}()|[\]\\]/g, "\\$&")
      .replaceAll("*", ".*")
      .replaceAll("?", "."),
  );
  return new RegExp(`^(?:${patterns.join("|")})$`);
}

function flags(argv, known) {
  const positional = [];
  const named = {};
  for (let at = 0; at < argv.length; at++) {
    if (!argv[at].startsWith("--")) positional.push(argv[at]);
    else if (known.includes(argv[at]) && at + 1 < argv.length) named[argv[at].slice(2)] = argv[++at];
    else throw new Refusal(USAGE);
  }
  return { positional, named };
}

function readFile(path) {
  let file;
  try {
    file = JSON.parse(readFileSync(path, "utf8"));
  } catch (error) {
    throw new Refusal(`${path}: ${error.code ?? error.message}`);
  }
  if (!Array.isArray(file?.results)) throw new Refusal(`${path}: not a result file: it has no results`);
  return file;
}

function seconds(value) {
  return `${Number(value.toFixed(3)).toLocaleString("en", { maximumFractionDigits: 3 })} s`;
}

function shown(entry) {
  if (entry === undefined) return "—";
  if (entry.unit === "s") return seconds(entry.value);
  if (entry.unit === "By") return `${entry.value.toLocaleString("en")} B`;
  return entry.value.toLocaleString("en");
}

function percent(before, after) {
  if (before === 0) return after === 0 ? "0.0%" : "n/a";
  const change = ((after - before) / before) * 100;
  return `${change > 0 ? "+" : ""}${change.toFixed(1)}%`;
}

function multiple(before, after) {
  if (before === 0 || after === 0) return "n/a";
  return `${(before / after).toFixed(2)}×`;
}

function inputOf(name) {
  return name.split("/")[0];
}

// For each input that has digests on either side, what they say.
function equivalence(before, after) {
  const digests = (file) => {
    const found = new Map();
    for (const entry of file.results) {
      if (/^[^/]+\/output\/[^/]+$/.test(entry.name) && entry.sha256 !== undefined) found.set(entry.name, entry);
    }
    return found;
  }
  const [was, is] = [digests(before), digests(after)];
  const inputs = new Set([...was.keys(), ...is.keys()].map(inputOf));
  const verdicts = new Map();
  for (const input of inputs) {
    const names = [...new Set([...was.keys(), ...is.keys()])].filter((name) => inputOf(name) === input).sort();
    const differing = names.filter((name) => was.get(name)?.sha256 !== is.get(name)?.sha256);
    const unpaired = names.filter((name) => was.get(name) === undefined || is.get(name) === undefined);
    if (unpaired.length === names.length) {
      verdicts.set(input, { verdict: "UNVERIFIED", lines: [`${input}: the digests are on one side only`] });
    } else if (differing.length > 0) {
      verdicts.set(input, {
        verdict: "NOT EQUIVALENT",
        lines: differing.map(
          (name) =>
            `${name}: before ${was.get(name)?.value ?? "none"} quads, sha256 ${was.get(name)?.sha256 ?? "none"}; after ${is.get(name)?.value ?? "none"} quads, sha256 ${is.get(name)?.sha256 ?? "none"}`,
        ),
      });
    } else {
      verdicts.set(input, { verdict: "EQUIVALENT", lines: [] });
    }
  }
  return verdicts;
}

function machine(file) {
  const { env, commit } = file;
  return `${env.cpu ?? "unknown CPU"}, ${env.cpus} CPUs, ${env.os}, ${env.runner}, ${env.host}${env.node ? ` on Node ${env.node}` : ""}${env.otherLoad ? `, other load: ${env.otherLoad}` : ""}; ${Object.entries(commit)
    .map(([repository, sha]) => `${repository} ${sha.slice(0, 7)}${sha.endsWith("-dirty") ? "-dirty" : ""}`)
    .join(", ")}`;
}

function compare(argv) {
  const { positional, named } = flags(argv, ["--name"]);
  if (positional.length !== 2) throw new Refusal(USAGE);
  const [before, after] = positional.map(readFile);
  const only = named.name === undefined ? undefined : globbed(named.name);
  const verdicts = equivalence(before, after);
  const find = (file, name) => file.results.find((entry) => entry.name === name);
  const names = [...new Set([...before.results, ...after.results].map(({ name }) => name))].filter(
    (name) => only === undefined || only.test(name),
  );
  let said = `before: ${machine(before)}\nafter: ${machine(after)}\n`;
  if (machine({ ...before, commit: {} }) !== machine({ ...after, commit: {} }))
    said += "NOTE: the two files were written on different machines or settings; their times are not comparable.\n";
  said += "\n";
  let failed = false;
  for (const [input, { verdict, lines }] of verdicts) {
    if (verdict === "EQUIVALENT") continue;
    said += `${verdict} ${input}${verdict === "NOT EQUIVALENT" ? ": no speed-up is reported for it" : ""}\n`;
    for (const line of lines) said += `  ${line}\n`;
    if (verdict === "NOT EQUIVALENT") failed = true;
  }
  const equivalent = [...verdicts].filter(([, { verdict }]) => verdict === "EQUIVALENT").map(([input]) => input);
  if (equivalent.length > 0) said += `EQUIVALENT ${equivalent.join(", ")}: the output digests match\n`;
  said += "\n| name | before | after | change | multiple (before ÷ after) |\n|---|---|---|---|---|\n";
  for (const name of names) {
    const [was, is] = [find(before, name), find(after, name)];
    const blocked = verdicts.get(inputOf(name))?.verdict === "NOT EQUIVALENT" && !/\/output\//.test(name);
    if (was?.sha256 !== undefined || is?.sha256 !== undefined) {
      const same = was?.sha256 === is?.sha256;
      said += `| ${name} | ${shown(was)} | ${shown(is)} | ${same ? "same sha256" : "NOT EQUIVALENT"} | |\n`;
    } else if (was === undefined || is === undefined || was.unit !== is.unit) {
      said += `| ${name} | ${shown(was)} | ${shown(is)} | | |\n`;
    } else if (blocked) {
      said += `| ${name} | ${shown(was)} | ${shown(is)} | not compared | |\n`;
    } else {
      said += `| ${name} | ${shown(was)} | ${shown(is)} | ${percent(was.value, is.value)} | ${multiple(was.value, is.value)} |\n`;
    }
  }
  process.stdout.write(said);
  return failed ? 1 : 0;
}

// The files of one run, made by one harness on one machine, as one file: the first's env, every commit, every result.
function merge(argv) {
  if (argv.length === 0) throw new Refusal(USAGE);
  const files = argv.map(readFile);
  const names = files.flatMap((file) => file.results.map(({ name }) => name));
  const twice = names.find((name, index) => names.indexOf(name) !== index);
  if (twice !== undefined) throw new Refusal(`${twice} is in two of the files`);
  const merged = {
    env: files[0].env,
    commit: Object.assign({}, ...files.map((file) => file.commit)),
    results: files.flatMap((file) => file.results),
  };
  process.stdout.write(`${JSON.stringify(merged, null, 2)}
`);
  return 0;
}

// What github-action-benchmark's customSmallerIsBetter reads: one entry for each row worth a chart over time.
// The rows left out are exact counts that say little over time, and the failures, whose value is no measure.
const NOT_CHARTED = /\/(query-rows|output-bytes|memory\.grow|timeout|refused)\/|\/(index-built|load\/files-read|load\/missing-files)$/;

function exported(argv) {
  if (argv.length !== 1) throw new Refusal(USAGE);
  const charted = readFile(argv[0])
    .results.filter(({ name }) => !NOT_CHARTED.test(name))
    .map(({ name, unit, value, range, extra, sha256 }) => ({
      name,
      unit,
      value,
      ...(range === undefined ? {} : { range }),
      ...(extra === undefined && sha256 === undefined
        ? {}
        : { extra: [extra, sha256 === undefined ? undefined : `sha256 ${sha256}`].filter(Boolean).join(" ") }),
    }));
  process.stdout.write(`${JSON.stringify(charted, null, 2)}
`);
  return 0;
}

try {
  const [command, ...rest] = process.argv.slice(2);
  if (command === "compare") process.exitCode = compare(rest);
  else if (command === "merge") process.exitCode = merge(rest);
  else if (command === "export") process.exitCode = exported(rest);
  else throw new Refusal(USAGE);
} catch (error) {
  process.stderr.write(`compare: ${error instanceof Error ? error.message : String(error)}\n`);
  process.exitCode = 2;
}
