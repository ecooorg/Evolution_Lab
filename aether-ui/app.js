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
 const title=document.createElement("h3");title.textContent="Покрытие и доверие";card.append(title);
 const grid=document.createElement("div");grid.className="coverage-grid";
 for(const [key,label] of [["measured","Измерено"],["derived","Выведено"],["hypothesis","Гипотезы"]]){
  const item=document.createElement("div");item.className="coverage-metric";
  const heading=document.createElement("b");heading.textContent=label;
  const value=document.createElement("strong");value.textContent=String(data[key].nodes)+" узлов · "+String(data[key].edges)+" связей";
  if(key==="measured"){const extra=document.createElement("small");extra.textContent=String(data.measured.observations)+" наблюдений";item.append(heading,value,extra)}
  else item.append(heading,value);
  grid.append(item);
 }
 card.append(grid);
 const state=document.createElement("p");state.className="coverage-state";
 state.textContent="Устарело: "+data.staleNodes+" узлов / "+data.staleEdges+" связей · открытых противоречий: "+data.contradictions;
 card.append(state);
 if(data.blindModules.length){
  const blind=document.createElement("p");blind.className="coverage-blind";blind.textContent="Слепые модули: "+data.blindModules.join(", ");card.append(blind);
 }
 const trust=document.createElement("p");trust.className="coverage-state";
 trust.textContent="TRACE PSI: "+(data.traceUncertainty.meanPsi===null?"недостаточно данных":data.traceUncertainty.meanPsi.toFixed(3))+
  " · неопределённых утверждений: "+data.traceUncertainty.undetermined+"/"+data.traceUncertainty.claims;
 card.append(trust);
 const evolution=document.createElement("p");evolution.className="coverage-state";
 evolution.textContent="Покрытие allowlist: "+Math.round(data.evolutionCoverage.weighted*100)+"% ("+
  data.evolutionCoverage.direct+" прямых · "+data.evolutionCoverage.transitive+" косвенных · "+
  data.evolutionCoverage.uncovered+" без покрытия). A3: "+
  (data.evolutionCoverage.a3Ready?"порог покрытия достигнут":"порог покрытия не достигнут")+
  "; это не разрешение на автономную эволюцию.";
 card.append(evolution);
 const note=document.createElement("small");note.textContent="Гипотезы отделены от измеренных и структурно выведенных данных; гипотезы не являются доказательствами. PSI и покрытие — диагностические показатели, не разрешения на действие.";
 card.append(note);return card;
}
function renderPrivateMessage(message){
 const owner=message.role==="user",box=document.createElement("article");box.className="message"+(owner?" owner":"");
 const meta=document.createElement("div");meta.className="meta";const who=document.createElement("b"),when=document.createElement("span");
 who.textContent=owner?"Вы":"Aether";when.textContent=date(message.created_at)+(owner&&message.status==="queued"?" · отправлено":"");meta.append(who,when);
 const body=document.createElement("div");body.className="body";
 const coverage=!owner?coverageEnvelope(message.content):null;
 if(coverage)body.append(renderCoverageCard(coverage));else body.textContent=message.content||"";
 if(owner&&["queued","failed"].includes(message.status)){const state=document.createElement("small");state.className="technical";state.textContent=message.status==="queued"?"Aether обрабатывает сообщение…":"Сообщение не обработано. Попробуй отправить ещё раз.";body.append(document.createElement("br"),state)}
 box.append(meta,body);return box
}
function nearBottom(host){return host.scrollHeight-host.scrollTop-host.clientHeight<90}
function showNewMessages(count){
 newMessageCount=count;
 const button=$("new-messages");button.hidden=count===0;
 button.textContent=count===1?"Новое сообщение ↓":"Новых сообщений: "+count+" ↓";
}
function syncMessages(items,{initial=false,forceBottom=false}={}){
 const host=$("messages"),wasAtBottom=nearBottom(host),oldTop=host.scrollTop;
 const welcome=host.querySelector(".welcome");if(welcome)welcome.remove();
 if(!items.length&&!host.children.length){
  host.innerHTML='<div class="welcome"><div class="welcome-mark">A</div><b>Aether</b><p>Привет! Я на связи. Напиши, что будем делать.</p></div>';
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
  $("connection").textContent="● Защищено";
  if(!$("notice").dataset.error)$("notice").textContent="Защищённое соединение установлено. Новые сообщения появляются автоматически.";
 }catch(e){
  if(e.status===401){authenticated=false;$("send").disabled=true;$("connection").textContent="Сессия истекла";$("notice").textContent="Сессия истекла. Войди через GitHub снова.";const action=$("auth-action");action.textContent="Войти через GitHub ↗";action.href=CHAT_API+"/auth/login";action.onclick=null}
  else{$("connection").textContent="Повторное подключение…";$("notice").textContent="Временно нет связи. Переписка сохранена; повторяем подключение."}
 }finally{polling=false}
}
async function refresh(){
 clearTimeout(pollTimer);
 try{
  if(!CHAT_API)throw new Error("Защищённый API не настроен. Публичный канал Issues отключён.");
  const me=await api("/api/me");authenticated=!!me.authenticated;
  $("privacy").textContent="Защищённый чат: переписка доступна только владельцу. Не отправляй пароли и API-ключи.";
  const action=$("auth-action");action.hidden=false;
  $("channel-detail").textContent="Защищённый чат";
  if(!authenticated){
   messageSignatures.clear();$("messages").replaceChildren();showNewMessages(0);
   action.textContent="Войти через GitHub ↗";action.href=CHAT_API+"/auth/login";action.onclick=null;
   $("send").disabled=true;$("notice").textContent="Войди через GitHub, чтобы открыть защищённый личный чат.";
   $("messages").innerHTML='<div class="welcome"><div class="welcome-mark">A</div><b>Aether</b><p>Войди через GitHub, чтобы открыть личный чат.</p></div>';
   $("connection").textContent="● Требуется вход";
  }else{
   action.textContent="Выйти";action.href="#logout";action.onclick=async e=>{e.preventDefault();await api("/api/logout",{method:"POST"});messageSignatures.clear();await refresh()};
   $("send").disabled=false;$("notice").dataset.error="";
   await pollMessages({initial:messageSignatures.size===0});
  }
 }catch(e){
  authenticated=false;$("send").disabled=true;$("connection").textContent="Нет связи";
  $("notice").textContent=e.status===401?"Сессия истекла. Войди через GitHub снова.":e.message||"Не удалось подключиться к защищённому чату.";
  $("channel-detail").textContent="Защищённый чат недоступен";
  $("privacy").textContent="Публичная отправка через GitHub Issues отключена. Повтори подключение позже.";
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
 (data.workflow_runs||[]).forEach(r=>{const row=document.createElement("div");row.className="run";const left=document.createElement("div"),name=document.createElement("b"),detail=document.createElement("small"),badge=document.createElement("span");name.textContent=r.name;detail.textContent=date(r.updated_at)+" · "+r.head_sha.slice(0,7);left.append(name,detail);badge.className="badge"+(r.conclusion==="failure"?" failure":"");badge.textContent=r.status==="completed"?(r.conclusion||"завершён"):"выполняется";row.append(left,badge);row.onclick=()=>window.open(r.html_url,"_blank","noopener");host.append(row)});
}
async function sendMessage(e){
 e?.preventDefault();const input=$("message"),text=input.value.trim();if(!text)return;
 if(!CHAT_API||!authenticated){$("notice").textContent="Сначала войди в защищённый чат.";return}
 $("send").disabled=true;$("draft-state").textContent="Отправка…";
 try{
  await api("/api/send",{method:"POST",body:JSON.stringify({message:text})});
  input.value="";input.style.height="44px";$("draft-state").textContent="Отправлено";
  $("notice").textContent="Сообщение доставлено Aether. Ответ появится здесь.";
  await pollMessages({forceBottom:true});
 }catch(err){
  $("notice").textContent=err.status===401?"Сессия истекла. Войди снова.":"Не удалось отправить сообщение: "+err.message;
  $("draft-state").textContent="Черновик сохранён";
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
const activityLink=document.createElement("button");activityLink.className="text-button";activityLink.textContent="Активность";activityLink.onclick=async()=>{$("chat-view").hidden=true;$("activity-view").hidden=false;try{await loadRuns()}catch{$("runs").textContent="Не удалось загрузить запуски"}};document.querySelector(".top-actions").prepend(activityLink);
if("serviceWorker"in navigator)window.addEventListener("load",()=>navigator.serviceWorker.register("./sw.js").catch(()=>{}));
refresh();
