import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

class FakeElement {
  constructor(tag = "div") {
    this.tagName = tag;
    this.children = [];
    this.listeners = {};
    this.textContent = "";
    this.className = "";
  }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = [...children]; }
  addEventListener(name, callback) { this.listeners[name] = callback; }
  set innerHTML(_value) { throw new Error("unsafe innerHTML rendering is forbidden"); }
}

const ids = ["readiness-status", "readiness-grid", "evolution-state", "refresh-readiness"];
const elements = new Map(ids.map(id => [id, new FakeElement(id)]));
const document = {
  getElementById(id) {
    if (!elements.has(id)) throw new Error("unexpected DOM id: " + id);
    return elements.get(id);
  },
  createElement(tag) { return new FakeElement(tag); },
};

const repo = "https://api.github.com/repos/ecooorg/Aether_Reverse";
const raw = "https://raw.githubusercontent.com/ecooorg/Aether_Reverse/main";
const headSha = "a".repeat(40);
const roadmap = [
  "| GROUND G2–G4 | <img src=x onerror=alert(1)>",
  "| G5-06/07 | shadow",
  "| G6/G7 | pending",
  "| TRACE T0 | pending",
  "| TRACE T1/T2 | pending",
].join("\n");
const fixtures = new Map([
  [repo, { pushed_at: "2026-12-10T00:00:00Z" }],
  [repo + "/commits/main", { sha: headSha }],
  [repo + "/actions/runs?branch=main&per_page=50", {
    workflow_runs: [
      { name: "Aether CI", status: "completed", conclusion: "success", id: 101, head_sha: headSha },
      { name: "Capabilities", status: "completed", conclusion: "success", id: 102, head_sha: headSha },
      { name: "Structure", status: "completed", conclusion: "success", id: 103, head_sha: headSha },
      { name: "Supply chain", status: "completed", conclusion: "success", id: 104, head_sha: headSha },
    ],
  }],
  [raw + "/docs/ROADMAP.md", roadmap],
  [raw + "/aether/config/settings.yaml", "evolution_enabled: false\n"],
]);
const calls = [];
async function fetch(url) {
  const key = String(url);
  calls.push(key);
  if (!fixtures.has(key)) return { ok: false, status: 404 };
  const value = fixtures.get(key);
  return {
    ok: true,
    json: async () => value,
    text: async () => value,
  };
}

const source = readFileSync("aether-ui/readiness.js", "utf8");
vm.runInNewContext(source, { document, fetch, Promise, Date, Error, Number, String, Math, console });
await new Promise(resolve => setTimeout(resolve, 0));

const status = elements.get("readiness-status");
const state = elements.get("evolution-state");
const grid = elements.get("readiness-grid");
assert.match(status.textContent, /main HEAD: a{12}/);
assert.match(state.textContent, /evolution_enabled: false \(verified\)/);
assert.equal(grid.children.length, 11, "renders four CI cards and seven readiness cards");
const grounding = grid.children.find(card => card.children[0]?.textContent === "GROUND G3–G7");
assert.ok(grounding);
assert.match(grounding.children[2].textContent, /<img src=x onerror=alert\(1\)>/,
  "untrusted roadmap content remains text and is never interpreted as HTML");
assert.ok(calls.every(url => !/aether\/state|memory\.db|private/i.test(url)),
  "public dashboard must never request private Aether state");
assert.equal(calls.length, 5);

await elements.get("refresh-readiness").listeners.click();
await new Promise(resolve => setTimeout(resolve, 0));
assert.equal(calls.length, 10, "refresh reloads the same public sources");
console.log("readiness dashboard browser-contract harness passed");
