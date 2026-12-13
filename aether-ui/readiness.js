const REPO="https://api.github.com/repos/ecooorg/Aether_Reverse";
const RAW="https://raw.githubusercontent.com/ecooorg/Aether_Reverse/main";
const $=id=>document.getElementById(id);
function card(title,status,detail,meta=""){
 const el=document.createElement("section");el.className="readiness-card";
 const h=document.createElement("h2");h.textContent=title;
 const st=document.createElement("div");st.className="readiness-status "+(status==="passed"?"pass":status==="failed"?"fail":"");st.textContent=status;
 const p=document.createElement("p");p.textContent=detail;
 const small=document.createElement("div");small.className="readiness-meta";small.textContent=meta;
 el.append(h,st,p,small);return el;
}
async function json(url){const r=await fetch(url,{headers:{Accept:"application/vnd.github+json"}});if(!r.ok)throw Error("GitHub API "+r.status);return r.json()}
async function text(url){const r=await fetch(url);if(!r.ok)throw Error("Source "+r.status);return r.text()}
async function load(){
 $("readiness-status").textContent="Checking main, Actions and the roadmap…";
 $("readiness-grid").replaceChildren();
 try{
  const [repoInfo,head,runs,roadmap,settings]=await Promise.all([
   json(REPO),json(REPO+"/commits/main"),json(REPO+"/actions/runs?branch=main&per_page=50"),
   text(RAW+"/docs/ROADMAP.md"),text(RAW+"/aether/config/settings.yaml")
  ]);
  const latest={};
  for(const run of runs.workflow_runs||[]){
   if(!latest[run.name])latest[run.name]=run;
  }
  const checkNames=["Aether CI","Capabilities","Structure","Supply chain"];
  for(const name of checkNames){
   const run=latest[name];
   $("readiness-grid").append(card(name,run?.status==="completed"?(run.conclusion==="success"?"passed":"failed"):"pending",
    run?run.conclusion||run.status:"No run found",
    run?"run #"+run.id+" · "+run.head_sha.slice(0,12):""));
  }
  const line=(prefix)=>roadmap.split("\n").find(row=>row.startsWith(prefix))||"Status is missing from the roadmap";
  $("readiness-grid").append(
   card("GROUND G3–G7","in progress",line("| GROUND G2–G4 |")+" "+line("| G5-06/07 |")+" "+line("| G6/G7 |")),
   card("TRACE T0–T2","in progress",line("| TRACE T0 |")+" "+line("| TRACE T1/T2 |")),
   card("TRACE T3–T8","not started","Open phases are decomposed into tasks and registered scenario iterations before any numeric iteration estimate is shown; code presence is not acceptance."),
   card("Compatibility Knowledge Base","partial","Windows/Linux/Mac/Android sourced tables are aggregated. Oracle trials, image provenance and remaining Patch Q coverage still require evidence."),
   card("Evidence Integrity + Critic","in progress","Merkle/Ed25519 verification and independent candidate review are code-level checks; runtime acceptance remains pending."),
   card("T0-07 full cycle","pending","One complete end-to-end verification iteration is required, including exact candidate/pushed SHA equality and all mandatory remote checks. No candidate is generated while evolution is disabled."),
   card("Iteration-based readiness","in progress","34 registered scenario iterations: G3 7 · G5 8 · G7 9 · T2-03 7 · T2-04 3. Actual remaining iterations are calculated by the fail-closed Aether launch-gates report from signed manifests; this public page does not expose private SQLite evidence.")
  );
  const disabled=/^\s*evolution_enabled:\s*false\s*$/m.test(settings);
  $("evolution-state").textContent="evolution_enabled: "+(disabled?"false (verified)":"not confirmed false");
  $("evolution-state").className="readiness-status "+(disabled?"pass":"fail");
  $("readiness-status").textContent="main HEAD: "+head.sha.slice(0,12)+" · pushed "+new Date(repoInfo.pushed_at).toLocaleString("ru-RU")+" · latest Actions status loaded";
 }catch(error){
  $("readiness-status").textContent="Could not refresh the data: "+String(error.message||error);
  $("readiness-grid").append(card("GitHub data","unavailable","Check the GitHub connection and refresh again."));
 }
}
$("refresh-readiness").addEventListener("click",load);load();
