import { readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const repo = resolve(here, "../../..");
const args = process.argv.slice(2);
const roots = (args.length ? args : ["apps/web/src"]).map((path) => resolve(repo, path));

const declaration = /^\s*(padding|margin|gap|row-gap|column-gap|inset)(?:-[a-z]+)?\s*:\s*([^;]+);/;
const pixel = /(-?\d*\.?\d+)px/g;
const violations = [];

function scan(file) {
  if (!/\.(css|vue)$/.test(file)) return;
  readFileSync(file, "utf8").split("\n").forEach((line, index) => {
    const match = line.match(declaration);
    if (!match) return;
    for (const value of match[2].matchAll(pixel)) {
      if (Number(value[1]) !== 0) {
        violations.push(`${relative(repo, file)}:${index + 1} ${match[1]}: ${value[0]}`);
      }
    }
  });
}

function walk(path) {
  for (const entry of readdirSync(path, { withFileTypes: true })) {
    const full = join(path, entry.name);
    if (entry.isDirectory()) walk(full);
    else scan(full);
  }
}

for (const root of roots) {
  if (statSync(root).isDirectory()) walk(root);
  else scan(root);
}

const tokens = readFileSync(join(here, "../src/tokens.css"), "utf8");
for (const step of tokens.matchAll(/--space-(\d+):\s*(\d+)px/g)) {
  if (Number(step[2]) % 4 !== 0) violations.push(`tokens.css: --space-${step[1]} is off grid`);
}

if (violations.length) {
  console.error(`Grid check FAIL (${violations.length})\n${violations.join("\n")}`);
  process.exit(1);
}
console.log("Grid check PASS — spacing uses tokens on the 4px baseline");
