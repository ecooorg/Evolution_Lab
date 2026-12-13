const API="https://api.github.com/repos/ecooorg/Aether_Reverse";
const CHAT_API=(window.AETHER_API_URL||"").replace(/\/$/,"");
const CHAT_URL=(window.AETHER_CHAT_URL||"").replace(/\/$/,"");
if(CHAT_URL&&location.origin!==new URL(CHAT_URL).origin)location.replace(CHAT_URL);
const $=id=>document.getElementById(id);
let lastRefresh=0,authenticated=false,polling=false,pollTimer=null,newMessageCount=0;
const messageSignatures=new Map();
const date=v=>v?new Date(v).toLocaleString("ru-RU",{dateStyle:"short",timeStyle:"short"}):"";
async function get(path){const r=await fetch(API+path,{headers:{Accept:"application/vnd.github+json"}});if(!r.ok)throw Error("GitHub API "+r.status);return r.json()}
async function api(path,options={}){
 const response=await fetch(CHAT_API+path,{...options,credentials:"same-origin",headers:{"Content-Type":"application/json",...(options.headers||{})}});
 const data=await response.json().catch(()=>({}));
 if(!response.ok)throw Object.assign(Error(data.error||"API "+response.status),{status:response.status});
 return data;
}
function coverageEnvelope(content){
 const marker="AETHER_COVERAGE@1\\n";
 if(typeof content!=="string"||!content.startsWith(marker))return null;
 try{
  const data=JSON.parse(content.slice(marker.length));
  const count=value=>Number.isFinite(Number(value))?Math.max(0,Math.floor(Number(value))):0;
  const categories=data.coverage_classification||{};
  return {
   measured:{nodes:count(categories.measured?.nodes),edges:count(categories.measured?.edges),observations:count(categories.measured?.observations)},
   derived:{nodes:count(categories.derived?.nodes),edges:count(categories.derived?.edges)},
   hypothesis:{nodes:count(categories.hypothesis?.nodes),edges:count(categories.hypothesis?.edges)},
   staleNodes:count(data.stale_nodes),staleEdges:count(data.stale_edges),
   contradictions:count(data.open_contradictions),
   traceUncertainty:{
    meanPsi:data.trace_uncertainty?.mean_psi===null||data.trace_uncertainty?.mean_psi===undefined?null:
     (Number.isFinite(Number(data.trace_uncertainty.mean_psi))?Math.max(0,Math.min(1,Number(data.trace_uncertainty.mean_psi))):null),
    undetermined:count(data.trace_uncertainty?.undetermined_claims),
    claims:count(data.trace_uncertainty?.claims)
   },
   evolutionCoverage:{
    eligible:count(data.evolution_coverage?.eligible_modules),
    direct:count(data.evolution_coverage?.directly_tested),
    transitive:count(data.evolution_coverage?.transitively_exercised),
    uncovered:count(data.evolution_coverage?.uncovered),
    weighted:Number.isFinite(Number(data.evolution_coverage?.weighted_coverage))?Math.max(0,Math.min(1,Number(data.evolution_coverage.weighted_coverage))):0,
    a3Ready:data.evolution_coverage?.a3_ready===true
   },
   blindModules:Array.isArray(data.blind_modules)?data.blind_modules.slice(0,5).map(item=>String(item.id||"unknown")):[]
  };
 }catch{return null}
}
function renderCoverageCard(data){
 const card=document.createElement("section");card.className="coverage-card";
 const title=document.createElement("h3");title.textContent="Coverage and trust";card.append(title);
 const grid=document.createElement("div");grid.className="coverage-grid";
 for(const [key,label] of [["measured","Measured"],["derived","Derived"],["hypothesis","Hypotheses"]]){
  const item=document.createElement("div");item.className="coverage-metric";
  const heading=document.createElement("b");heading.textContent=label;
  const value=document.createElement("strong");value.textContent=String(data[key].nodes)+" nodes · "+String(data[key].edges)+" edges";
  if(key==="measured"){const extra=document.createElement("small");extra.textContent=String(data.measured.observations)+" observations";item.append(heading,value,extra)}
  else item.append(heading,value);
  grid.append(item);
 }
 card.append(grid);
 const state=document.createElement("p");state.className="coverage-state";
 state.textContent="Stale: "+data.staleNodes+" nodes / "+data.staleEdges+" edges · open contradictions: "+data.contradictions;
 card.append(state);
 if(data.blindModules.length){
  const blind=document.createElement("p");blind.className="coverage-blind";blind.textContent="Blind modules: "+data.blindModules.join(", ");card.append(blind);
 }
 const trust=document.createElement("p");trust.className="coverage-state";
 trust.textContent="TRACE PSI: "+(data.traceUncertainty.meanPsi===null?"not enough data":data.traceUncertainty.meanPsi.toFixed(3))+
  " · undetermined claims: "+data.traceUncertainty.undetermined+"/"+data.traceUncertainty.claims;
 card.append(trust);
 const evolution=document.createElement("p");evolution.className="coverage-state";
 evolution.textContent="Allowlist coverage: "+Math.round(data.evolutionCoverage.weighted*100)+"% ("+
  data.evolutionCoverage.direct+" direct · "+data.evolutionCoverage.transitive+" indirect · "+
  data.evolutionCoverage.uncovered+" uncovered). A3: "+
  (data.evolutionCoverage.a3Ready?"coverage threshold reached":"coverage threshold not reached")+
  "; this is not permission for autonomous evolution.";
 card.append(evolution);
 const note=document.createElement("small");note.textContent="Hypotheses are kept apart from measured and structurally derived data; hypotheses are not evidence. PSI and coverage are diagnostic indicators, not permissions to act.";
 card.append(note);return card;
}
function renderPrivateMessage(message){
 const owner=message.role==="user",box=document.createElement("article");box.className="message"+(owner?" owner":"");
 const meta=document.createElement("div");meta.className="meta";const who=document.createElement("b"),when=document.createElement("span");
 who.textContent=owner?"You":"Aether";when.textContent=date(message.created_at)+(owner&&message.status==="queued"?" · sent":"");meta.append(who,when);
 const body=document.createElement("div");body.className="body";
 const coverage=!owner?coverageEnvelope(message.content):null;
 if(coverage)body.append(renderCoverageCard(coverage));else body.textContent=message.content||"";
 if(owner&&["queued","failed"].includes(message.status)){const state=document.createElement("small");state.className="technical";state.textContent=message.status==="queued"?"Aether is processing the message…":"The message was not processed. Try sending it again.";body.append(document.createElement("br"),state)}
 box.append(meta,body);return box
}
function nearBottom(host){return host.scrollHeight-host.scrollTop-host.clientHeight<90}
function showNewMessages(count){
 newMessageCount=count;
 const button=$("new-messages");button.hidden=count===0;
 button.textContent=count===1?"New message ↓":"New messages: "+count+" ↓";
}
function syncMessages(items,{initial=false,forceBottom=false}={}){
 const host=$("messages"),wasAtBottom=nearBottom(host),oldTop=host.scrollTop;
 const welcome=host.querySelector(".welcome");if(welcome)welcome.remove();
 if(!items.length&&!host.children.length){
  host.innerHTML='<div class="welcome"><div class="welcome-mark">A</div><b>Aether</b><p>Hello! I am here. Tell me what we will do.</p></div>';
  return;
 }
 let added=0,changed=false;
 for(const item of items){
  if(!item||!item.id)continue;
  const signature=JSON.stringify(item),previous=messageSignatures.get(item.id);
  if(previous===signature)continue;
  const node=renderPrivateMessage(item);node.dataset.messageId=item.id;
  const existing=Array.from(host.children).find(child=>child.dataset.messageId===item.id);
  if(existing){existing.replaceWith(node);changed=true}
  else{host.append(node);if(previous===undefined)added++;changed=true}
  messageSignatures.set(item.id,signature);
 }
 if(initial||forceBottom){host.scrollTop=host.scrollHeight;showNewMessages(0)}
 else if(wasAtBottom&&changed){host.scrollTop=host.scrollHeight;showNewMessages(0)}
 else if(!wasAtBottom&&changed){if(added)showNewMessages(newMessageCount+added);host.scrollTop=oldTop}
}
async function pollMessages(options={}){
 if(polling||!authenticated||document.hidden)return;
 polling=true;
 try{
  const data=await api("/api/messages");
  syncMessages(data.messages||[],options);
  lastRefresh=Date.now();
  $("connection").textContent="● Secured";
  if(!$("notice").dataset.error)$("notice").textContent="The secure connection is established. New messages appear automatically.";
 }catch(e){
  if(e.status===401){authenticated=false;$("send").disabled=true;$("connection").textContent="Session expired";$("notice").textContent="The session expired. Sign in with GitHub again.";const action=$("auth-action");action.textContent="Sign in with GitHub ↗";action.href=CHAT_API+"/auth/login";action.onclick=null}
  else{$("connection").textContent="Reconnecting…";$("notice").textContent="The connection is temporarily lost. The conversation is saved; reconnecting."}
 }finally{polling=false}
}
async function refresh(){
 clearTimeout(pollTimer);
 try{
  if(!CHAT_API)throw new Error("The secure API is not configured. The public Issues channel is disabled.");
  const me=await api("/api/me");authenticated=!!me.authenticated;
  $("privacy").textContent="Secure chat: the conversation is visible only to the owner. Do not send passwords or API keys.";
  const action=$("auth-action");action.hidden=false;
  $("channel-detail").textContent="Secure chat";
  if(!authenticated){
   messageSignatures.clear();$("messages").replaceChildren();showNewMessages(0);
   action.textContent="Sign in with GitHub ↗";action.href=CHAT_API+"/auth/login";action.onclick=null;
   $("send").disabled=true;$("notice").textContent="Sign in with GitHub to open the secure personal chat.";
   $("messages").innerHTML='<div class="welcome"><div class="welcome-mark">A</div><b>Aether</b><p>Sign in with GitHub to open the personal chat.</p></div>';
   $("connection").textContent="● Sign-in required";
  }else{
   action.textContent="Sign out";action.href="#logout";action.onclick=async e=>{e.preventDefault();await api("/api/logout",{method:"POST"});messageSignatures.clear();await refresh()};
   $("send").disabled=false;$("notice").dataset.error="";
   await pollMessages({initial:messageSignatures.size===0});
  }
 }catch(e){
  authenticated=false;$("send").disabled=true;$("connection").textContent="No connection";
  $("notice").textContent=e.status===401?"The session expired. Sign in with GitHub again.":e.message||"Could not connect to the secure chat.";
  $("channel-detail").textContent="Secure chat unavailable";
  $("privacy").textContent="Public sending through GitHub Issues is disabled. Try connecting again later.";
 }
 schedulePoll();
}
function schedulePoll(delay=10000){
 clearTimeout(pollTimer);
 if(!authenticated)return;
 pollTimer=setTimeout(async()=>{
  if(!document.hidden)await pollMessages();
  schedulePoll(document.hidden?15000:10000);
 },delay);
}
async function loadRuns(){
 const data=await get("/actions/runs?per_page=12"),host=$("runs");host.replaceChildren();
 (data.workflow_runs||[]).forEach(r=>{const row=document.createElement("div");row.className="run";const left=document.createElement("div"),name=document.createElement("b"),detail=document.createElement("small"),badge=document.createElement("span");name.textContent=r.name;detail.textContent=date(r.updated_at)+" · "+r.head_sha.slice(0,7);left.append(name,detail);badge.className="badge"+(r.conclusion==="failure"?" failure":"");badge.textContent=r.status==="completed"?(r.conclusion||"completed"):"in progress";row.append(left,badge);row.onclick=()=>window.open(r.html_url,"_blank","noopener");host.append(row)});
}
async function sendMessage(e){
 e?.preventDefault();const input=$("message"),text=input.value.trim();if(!text)return;
 if(!CHAT_API||!authenticated){$("notice").textContent="Sign in to the secure chat first.";return}
 $("send").disabled=true;$("draft-state").textContent="Sending…";
 try{
  await api("/api/send",{method:"POST",body:JSON.stringify({message:text})});
  input.value="";input.style.height="44px";$("draft-state").textContent="Sent";
  $("notice").textContent="The message was delivered to Aether. The reply will appear here.";
  await pollMessages({forceBottom:true});
 }catch(err){
  $("notice").textContent=err.status===401?"The session expired. Sign in again.":"Could not send the message: "+err.message;
  $("draft-state").textContent="Draft saved";
 }finally{$("send").disabled=!authenticated;input.focus()}
}
$("composer").addEventListener("submit",sendMessage);
$("message").addEventListener("input",()=>{$("message").style.height="auto";$("message").style.height=Math.min($("message").scrollHeight,100)+"px"});
$("message").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("composer").requestSubmit()}});
$("refresh").onclick=()=>refresh();
$("new-messages").onclick=()=>{const host=$("messages");host.scrollTo({top:host.scrollHeight,behavior:"smooth"});showNewMessages(0)};
$("messages").addEventListener("scroll",()=>{if(nearBottom($("messages")))showNewMessages(0)},{passive:true});
document.addEventListener("visibilitychange",()=>{if(!document.hidden&&authenticated){pollMessages();schedulePoll(10000)}else clearTimeout(pollTimer)});
$("back-chat").onclick=()=>{$("activity-view").hidden=true;$("chat-view").hidden=false};
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!$("activity-view").hidden){$("activity-view").hidden=true;$("chat-view").hidden=false}});
const activityLink=document.createElement("button");activityLink.className="text-button";activityLink.textContent="Activity";activityLink.onclick=async()=>{$("chat-view").hidden=true;$("activity-view").hidden=false;try{await loadRuns()}catch{$("runs").textContent="Could not load the runs"}};document.querySelector(".top-actions").prepend(activityLink);
if("serviceWorker"in navigator)window.addEventListener("load",()=>navigator.serviceWorker.register("./sw.js").catch(()=>{}));
refresh();
