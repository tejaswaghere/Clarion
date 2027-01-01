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
assert.equal(data.overlap.length,576);
for(const {context,joint} of data.overlap){
  for(const [k,v] of Object.entries(context))el(k).value=JSON.stringify(v);
  el("correction").onchange();
  assert.ok(el("bars").lastChild.textContent.endsWith(joint.cost.toFixed(3)));
  assert.equal(el("strategy").textContent.includes("draft while waiting"),joint.schedule.provisional);
  if(!context.allow_provisional)assert.equal(joint.provisional,0);
}
console.log("432 episode views and 576 scheduling settings passed");
for(const option of el("regime").options){
  el("regime").value=option.value;
  el("regime").onchange();
  for(const price of [0,0.1,1]){
    el("price").value=price;
    el("price").oninput();
    const rows=data.feedback.filter(r=>[r.past,r.current].join(",")===option.value);
    assert.equal(el("auditRows").rows.length,4);
    const cost=r=>r.cost+price*r.audits;
    const best=rows.sort((a,b)=>cost(a)-cost(b))[0];
    assert.ok(el("recommend").textContent.startsWith(best.audit*100+"%"));
  }
}
el("price").value="-1";
el("price").oninput();
assert.equal(el("auditRows").rows.length,0);
console.log("12 review cost comparisons passed");
dom.window.close();

async function checkForm(){
  const page=new JSDOM(html,{url:"http://127.0.0.1:8765/",runScripts:"dangerously"});
  const get=id=>page.window.document.getElementById(id);
  const calls=[];
  page.window.fetch=async (url,options)=>{
    assert.equal(url,"/v1/ask");
    const body=JSON.parse(options.body);
    calls.push(body);
    return {ok:true,json:async()=>({action:body.reply?"act":"ask",
      question:body.reply?null:"Which contact?",draft:"Report for <Jain>",
      assumptions:[],shared_steps:["prepare template"]})};
  };
  const submit=()=>get("ask").onsubmit({preventDefault(){}});
  assert.equal(get("ask").hidden,false);
  await submit();
  assert.equal(get("replyBox").hidden,false);
  get("replyText").value="Jain";
  await submit();
  assert.equal(calls[1].reply,"Jain");
  assert.match(get("answer").textContent,/<Jain>/);
  assert.equal(get("answer").children.length,0);
  await submit();
  get("promptText").oninput();
  assert.equal(get("replyBox").hidden,true);
  page.window.close();
  console.log("Local clarification form passed");
}
checkForm().catch(error=>{console.error(error);process.exitCode=1});
