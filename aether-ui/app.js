const API="https://api.github.com/repos/ecooorg/reverse";
const CHAT_API=(window.AETHER_API_URL||"").replace(/\/$/,"");
const CHAT_URL=(window.AETHER_CHAT_URL||"").replace(/\/$/,"");
if(CHAT_URL&&location.origin!==new URL(CHAT_URL).origin)location.replace(CHAT_URL);
const $=id=>document.getElementById(id);
let channel=null,lastRefresh=0,authenticated=false;
const date=v=>v?new Date(v).toLocaleString("ru-RU",{dateStyle:"short",timeStyle:"short"}):"";
async function get(path){const r=await fetch(API+path,{headers:{Accept:"application/vnd.github+json"}});if(!r.ok)throw Error("GitHub API "+r.status);return r.json()}
async function api(path,options={}){
 const response=await fetch(CHAT_API+path,{...options,credentials:"same-origin",headers:{"Content-Type":"application/json",...(options.headers||{})}});
 const data=await response.json().catch(()=>({}));
 if(!response.ok)throw Object.assign(Error(data.error||"API "+response.status),{status:response.status});
 return data;
}
function cleanBody(raw){return(raw||"").replace(/^\s*## Aether(?: · результат команды)?\s*/i,"").trim()}
function render(comment){
 const login=(comment.user?.login||"").toLowerCase(),owner=login==="ecooorg";
 const box=document.createElement("article");box.className="message"+(owner?" owner":"");
 const meta=document.createElement("div");meta.className="meta";const who=document.createElement("b"),when=document.createElement("span");
 who.textContent=owner?"Вы":login==="github-actions[bot]"?"Aether":(comment.user?.login||"GitHub");when.textContent=date(comment.created_at);meta.append(who,when);
 const body=document.createElement("div");body.className="body";let raw=cleanBody(comment.body);
 const unfenced=raw.replace(/^\s*```(?:json)?\s*/i,"").replace(/\s*```\s*$/,"").trim();
 let parsed=null;try{parsed=JSON.parse(unfenced)}catch{}
 if(!owner&&parsed&&typeof parsed==="object"){
   const answer=typeof parsed.owner_response==="string"?parsed.owner_response:typeof parsed.response==="string"?parsed.response:null;
   if(answer){body.textContent=answer}
   else{body.textContent=parsed.status==="completed"?"Готово. Технический отчёт доступен в разделе «Активность».":"Aether обработал запрос. Подробный отчёт скрыт.";
     const details=document.createElement("details");details.className="technical";const summary=document.createElement("summary");summary.textContent="Показать технический отчёт";const pre=document.createElement("pre");pre.textContent=JSON.stringify(parsed,null,2);details.append(summary,pre);body.append(details)}
 }else if(!owner&&(unfenced.length>700||(/^\s*[\[{]/.test(unfenced)&&unfenced.includes('"capabilities"')))){
   body.textContent="Aether прислал большой технический отчёт.";
   const details=document.createElement("details");details.className="technical";const summary=document.createElement("summary");summary.textContent="Показать подробности";const pre=document.createElement("pre");pre.textContent=raw;details.append(summary,pre);body.append(details)
 }else body.textContent=raw||"";
 box.append(meta,body);return box
}
function renderPrivateMessage(message){
 const owner=message.role==="user",box=document.createElement("article");box.className="message"+(owner?" owner":"");
 const meta=document.createElement("div");meta.className="meta";const who=document.createElement("b"),when=document.createElement("span");
 who.textContent=owner?"Вы":"Aether";when.textContent=date(message.created_at)+(owner&&message.status==="queued"?" · отправлено":"");meta.append(who,when);
 const body=document.createElement("div");body.className="body";body.textContent=message.content||"";
 if(owner&&["queued","failed"].includes(message.status)){const state=document.createElement("small");state.className="technical";state.textContent=message.status==="queued"?"Aether обрабатывает сообщение…":"Сообщение не обработано. Попробуй отправить ещё раз.";body.append(document.createElement("br"),state)}
 box.append(meta,body);return box
}
async function refreshPrivateChat(){
 const me=await api("/api/me");authenticated=!!me.authenticated;
 $("privacy").textContent="Защищённый чат: переписка доступна только владельцу. Не отправляй пароли и API-ключи.";
 const action=$("auth-action");action.hidden=false;
 const host=$("messages");host.replaceChildren();
 $("empty").hidden=true;$("open-channel").hidden=true;$("github-send-link").hidden=true;
 $("channel-detail").textContent="Защищённый чат";
 if(!authenticated){
  action.textContent="Войти через GitHub ↗";action.href=CHAT_API+"/auth/login";action.onclick=null;
  $("send").disabled=true;$("notice").textContent="Войди в аккаунт ecooorg владельца репозитория, чтобы начать защищённый диалог.";
  host.innerHTML='<div class="welcome"><div class="welcome-mark">A</div><b>Aether</b><p>Войди через GitHub, чтобы открыть личный чат.</p></div>';
 }else{
  action.textContent="Выйти";action.href="#logout";action.onclick=async e=>{e.preventDefault();await api("/api/logout",{method:"POST"});await refresh()};
  $("send").disabled=false;$("notice").textContent="Защищённое соединение установлено. Ответы обновляются автоматически.";
  const data=await api("/api/messages"),items=data.messages||[];
  if(!items.length)host.innerHTML='<div class="welcome"><div class="welcome-mark">A</div><b>Aether</b><p>Привет! Я на связи. Напиши, что будем делать.</p></div>';
  else items.forEach(item=>host.append(renderPrivateMessage(item)));
  host.scrollTop=host.scrollHeight;
 }
 $("connection").textContent=authenticated?"● Защищено":"● Требуется вход";
 lastRefresh=Date.now();
}
async function loadChannel(){
 const issues=await get("/issues?state=open&per_page=100&sort=updated&direction=desc");
 channel=issues.find(x=>!x.pull_request&&x.title.toLowerCase()==="aether direct channel")||null;
 const host=$("messages");host.replaceChildren();
 if(!channel){$("empty").hidden=false;$("open-channel").hidden=true;$("channel-detail").textContent="Канал ещё не создан";$("send").disabled=true;host.innerHTML='<div class="welcome"><div class="welcome-mark">A</div><b>Aether</b><p>Создай канал, чтобы начать разговор.</p></div>';return}
 $("empty").hidden=true;$("open-channel").hidden=false;$("open-channel").onclick=()=>window.open(channel.html_url,"_blank","noopener");$("channel-detail").textContent="Старый канал · #"+channel.number;$("send").disabled=false;
 const comments=await get("/issues/"+channel.number+"/comments?per_page=100");
 if(!comments.length)host.innerHTML='<div class="welcome"><div class="welcome-mark">A</div><b>Aether</b><p>Привет! Я на связи. Напиши, что будем делать.</p></div>';
 else comments.forEach(c=>host.append(render(c)));
 host.scrollTop=host.scrollHeight;
}
async function loadRuns(){
 const data=await get("/actions/runs?per_page=12"),host=$("runs");host.replaceChildren();
 (data.workflow_runs||[]).forEach(r=>{const row=document.createElement("div");row.className="run";const left=document.createElement("div"),name=document.createElement("b"),detail=document.createElement("small"),badge=document.createElement("span");name.textContent=r.name;detail.textContent=date(r.updated_at)+" · "+r.head_sha.slice(0,7);left.append(name,detail);badge.className="badge"+(r.conclusion==="failure"?" failure":"");badge.textContent=r.status==="completed"?(r.conclusion||"завершён"):"выполняется";row.append(left,badge);row.onclick=()=>window.open(r.html_url,"_blank","noopener");host.append(row)});
}
async function refresh(){
 try{if(CHAT_API)await refreshPrivateChat();else{await loadChannel();$("connection").textContent="● Подключено";$("notice").textContent="Старый режим GitHub Issues: сообщения публичны.";$("privacy").textContent="ВНИМАНИЕ: переписка в GitHub Issues публична. Не отправляй секреты." ;lastRefresh=Date.now()}}
 catch(e){$("connection").textContent="Нет связи";$("notice").textContent=e.status===401?"Сессия истекла. Войди через GitHub снова.":"Не удалось обновить чат. Проверь подключение и нажми ↻."}
}
async function sendMessage(e){
 e?.preventDefault();const input=$("message"),text=input.value.trim();if(!text)return;
 if(CHAT_API){
  if(!authenticated){$("notice").textContent="Сначала войди через GitHub.";return}
  $("send").disabled=true;$("draft-state").textContent="Отправка…";
  try{await api("/api/send",{method:"POST",body:JSON.stringify({message:text})});input.value="";input.style.height="44px";$("draft-state").textContent="Отправлено";$("notice").textContent="Сообщение доставлено Aether. Ответ появится здесь.";await refresh()}
  catch(err){$("notice").textContent=err.status===401?"Сессия истекла. Войди снова.":"Не удалось отправить сообщение: "+err.message;$("draft-state").textContent="Черновик сохранён"}
  finally{$("send").disabled=!authenticated;input.focus()}
  return;
 }
 if(!channel)return;
 const link=$("github-send-link");link.href=channel.html_url+"#issuecomment-new";link.hidden=false;
 try{await navigator.clipboard.writeText(text);$("notice").textContent="Сообщение скопировано. Нажми «Открыть форму отправки», вставь текст в GitHub и нажми Comment.";$("draft-state").textContent="Скопировано"}
 catch{$("notice").textContent="Скопируй текст из поля, затем открой форму GitHub и вставь его.";$("draft-state").textContent="Черновик сохранён"}
 input.focus();
}
$("composer").addEventListener("submit",sendMessage);
$("message").addEventListener("input",()=>{$("message").style.height="auto";$("message").style.height=Math.min($("message").scrollHeight,100)+"px"});
$("message").addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();$("composer").requestSubmit()}});
$("refresh").onclick=refresh;
$("open-channel").addEventListener("click",()=>channel&&window.open(channel.html_url,"_blank","noopener"));
$("back-chat").onclick=()=>{$("activity-view").hidden=true;$("chat-view").hidden=false};
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!$("activity-view").hidden){$("activity-view").hidden=true;$("chat-view").hidden=false}});
const activityLink=document.createElement("button");activityLink.className="text-button";activityLink.textContent="Активность";activityLink.onclick=async()=>{$("chat-view").hidden=true;$("activity-view").hidden=false;try{await loadRuns()}catch{$("runs").textContent="Не удалось загрузить запуски"}};document.querySelector(".top-actions").prepend(activityLink);
if("serviceWorker"in navigator)window.addEventListener("load",()=>navigator.serviceWorker.register("./sw.js").catch(()=>{}));
refresh();setInterval(()=>{if(Date.now()-lastRefresh>(CHAT_API?4000:85000))refresh()},CHAT_API?5000:90000);
