// Run with Node after installing jsdom under .cache/report-test.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const {JSDOM} = require("../.cache/report-test/node_modules/jsdom");
const html = fs.readFileSync("docs/results/explorer.html","utf8");
const dom = new JSDOM(html, {runScripts:"dangerously"});
const doc = dom.window.document;
const el = id => doc.getElementById(id);
const data = JSON.parse(el("data").textContent);
assert.match(el("trace").textContent,/invalidate/);
el("pair").click();
assert.doesNotMatch(el("trace").textContent,/invalidate/);
assert.equal(el("scenario").length,48);
for(const [key,run] of Object.entries(data.runs)){
  el("policy").value=key;
  el("policy").onchange();
  for(const [i,row] of run.episodes.entries()){
    el("scenario").selectedIndex=i;
    el("scenario").onchange();
    assert.equal(el("trace").children.length,row.events.length);
    assert.equal(el("badge").className,row.correct?"":"bad");
    assert.equal(el("rows").rows.length,9);
  }
}
el("rows").querySelector("button").click();
assert.equal(el("policy").value,"direct");
for (const [value,label] of [[0,"Ask now"],[40,"Equal cost"],[100,"Wait for shared work"]]){
  el("p").value=value;
  el("p").oninput();
  assert.ok(el("timing").textContent.startsWith(label));
}
console.log("432 episode views, case switch, policy selection and timing controls passed");
dom.window.close();
