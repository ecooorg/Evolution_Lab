const OWNER="ecooorg", REPO="Aether_Reverse", WORKFLOW="aether_pulse.yml";
const COOKIE="aether_session", STATE_COOKIE="aether_oauth_state";
const json=(data,status=200,headers={})=>new Response(JSON.stringify(data),{status,headers:{"Content-Type":"application/json; charset=utf-8","Cache-Control":"no-store",...headers}});
const b64url=bytes=>btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
const fromB64url=value=>Uint8Array.from(atob(value.replace(/-/g,"+").replace(/_/g,"/")+"===".slice((value.length+3)%4)),c=>c.charCodeAt(0));
const cookie=(request,name)=>((request.headers.get("Cookie")||"").split(";").map(x=>x.trim()).find(x=>x.startsWith(name+"="))||"").slice(name.length+1);
const secureCookie=(name,value,maxAge)=>`${name}=${value}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age=${maxAge}`;
async function cryptoKey(secret){
 const raw=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(secret));
 return crypto.subtle.importKey("raw",raw,{name:"AES-GCM"},false,["encrypt","decrypt"]);
}
async function seal(value,secret){
 const iv=crypto.getRandomValues(new Uint8Array(12)),key=await cryptoKey(secret);
 const encrypted=await crypto.subtle.encrypt({name:"AES-GCM",iv},key,new TextEncoder().encode(JSON.stringify(value)));
 return b64url(new Uint8Array([...iv,...new Uint8Array(encrypted)]));
}
// GitHub rejects a workflow_dispatch payload above 65535 characters, so the conversation context is fitted to the
// real sealed size (UTF-8 bytes plus IV and tag, Base64 expanded) instead of a fixed message count.
const MAX_SEALED_CHARS=60000;
function fitContext(text,items,limit=MAX_SEALED_CHARS){
 const encoder=new TextEncoder(),size=context=>Math.ceil((encoder.encode(JSON.stringify({message:text,conversation_context:context})).length+28)*4/3);
 const context=items.slice(-10).map(item=>({role:item.role,content:String(item.content??"")}));
 while(context.length&&size(context)>limit){
  if(context.length>1){context.shift();continue}
  const keep=Math.floor(context[0].content.length*0.8);
  if(keep<1){context.length=0;break}
  context[0]={...context[0],content:context[0].content.slice(0,keep)};
 }
 return context;
}
async function unseal(value,secret){
 try{
  const bytes=fromB64url(value),iv=bytes.slice(0,12),data=bytes.slice(12),key=await cryptoKey(secret);
  const clear=await crypto.subtle.decrypt({name:"AES-GCM",iv},key,data);
  const session=JSON.parse(new TextDecoder().decode(clear));
  return session&&(session.exp===undefined||session.exp>Date.now())?session:null;
 }catch{return null}
}
function cors(request,env){
 const origin=request.headers.get("Origin"),allowed=env.APP_ORIGIN||new URL(request.url).origin;
 if(origin!==allowed)return {};
 return {"Access-Control-Allow-Origin":origin,"Access-Control-Allow-Credentials":"true","Vary":"Origin"};
}
function sameOrigin(request,env){const origin=request.headers.get("Origin"),allowed=env.APP_ORIGIN?new URL(env.APP_ORIGIN).origin:new URL(request.url).origin;return !origin||origin===allowed}
function sameOriginMutation(request,env){const origin=request.headers.get("Origin");return !!origin&&sameOrigin(request,env)}
function constantTimeEqual(left,right){
 if(typeof left!=="string"||typeof right!=="string"||!left||!right)return false;
 const a=new TextEncoder().encode(left),b=new TextEncoder().encode(right);
 let diff=a.length^b.length;
 for(let i=0;i<Math.max(a.length,b.length);i++)diff|=(a[i%a.length]||0)^(b[i%b.length]||0);
 return diff===0;
}
async function boundedJson(request,maxBytes=16384){
 const raw=await request.text();
 if(new TextEncoder().encode(raw).length>maxBytes)throw new Error("payload_too_large");
 return JSON.parse(raw);
}
async function session(request,env){
 const raw=cookie(request,COOKIE);
 return raw?unseal(raw,env.SESSION_ENCRYPTION_KEY):null;
}
async function githubUser(token){
 const response=await fetch("https://api.github.com/user",{headers:{Authorization:"Bearer "+token,Accept:"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"Aether-Chat"}});
 if(!response.ok)throw new Error("github_user_"+response.status);
 return response.json();
}
async function messages(env,login){
 try{
  const prefix="message:"+login+":",keys=[];
  let cursor;
  do{
   const page=await env.AETHER_CHAT.list({prefix,limit:1000,cursor});
   keys.push(...page.keys.map(item=>item.name));
   cursor=page.list_complete?undefined:page.cursor;
  }while(cursor);
  const encrypted=await Promise.all(keys.map(key=>env.AETHER_CHAT.get(key)));
  const items=await Promise.all(encrypted.filter(Boolean).map(value=>unseal(value,env.SESSION_ENCRYPTION_KEY)));
  return items.filter(Boolean).sort((a,b)=>a.created_at.localeCompare(b.created_at)).slice(-100);
 }catch{return []}
}
async function saveMessages(env,login,items){
 await Promise.all(items.map(async item=>env.AETHER_CHAT.put("message:"+login+":"+item.id,await seal(item,env.SESSION_ENCRYPTION_KEY),{expirationTtl:60*60*24*30})));
}
export default {
 async fetch(request,env){
  const url=new URL(request.url),headers=cors(request,env);
  if(request.method==="OPTIONS"){
   if(!headers["Access-Control-Allow-Origin"])return new Response(null,{status:403});
   return new Response(null,{status:204,headers:{...headers,"Access-Control-Allow-Methods":"GET,POST,OPTIONS","Access-Control-Allow-Headers":"Content-Type,Authorization","Access-Control-Max-Age":"600"}});
  }
  if(url.pathname==="/auth/login"&&request.method==="GET"){
   const state=b64url(crypto.getRandomValues(new Uint8Array(24)));
   const verifier=b64url(crypto.getRandomValues(new Uint8Array(32)));
   const challenge=b64url(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(verifier)));
   const statePayload=b64url(new TextEncoder().encode(JSON.stringify({state,verifier})));
   const target=new URL("https://github.com/login/oauth/authorize");
   target.searchParams.set("client_id",env.GITHUB_APP_CLIENT_ID);
   target.searchParams.set("redirect_uri",url.origin+"/auth/callback");
   target.searchParams.set("state",state);
   target.searchParams.set("code_challenge",challenge);
   target.searchParams.set("code_challenge_method","S256");
   target.searchParams.set("login",OWNER);
   target.searchParams.set("allow_signup","false");
   const redirectHeaders=new Headers({Location:target.toString()});
   redirectHeaders.append("Set-Cookie",secureCookie(STATE_COOKIE,statePayload,300));
   return new Response(null,{status:302,headers:redirectHeaders});
  }
  if(url.pathname==="/auth/callback"&&request.method==="GET"){
   const state=url.searchParams.get("state")||"";
   let stateData=null;
   try{stateData=JSON.parse(new TextDecoder().decode(fromB64url(cookie(request,STATE_COOKIE))))}catch{}
   if(!state||state!==stateData?.state||!stateData?.verifier||!url.searchParams.get("code"))return json({error:"oauth_state_invalid"},400,headers);
   const exchange=await fetch("https://github.com/login/oauth/access_token",{method:"POST",headers:{Accept:"application/json","Content-Type":"application/json"},body:JSON.stringify({client_id:env.GITHUB_APP_CLIENT_ID,client_secret:env.GITHUB_APP_CLIENT_SECRET,code:url.searchParams.get("code"),state,code_verifier:stateData.verifier,redirect_uri:url.origin+"/auth/callback",repository_id:1405636802})});
   const auth=await exchange.json();
   if(!exchange.ok||!auth.access_token)return json({error:"oauth_exchange_failed"},502,headers);
   const user=await githubUser(auth.access_token);
   if((user.login||"").toLowerCase()!==OWNER)return json({error:"owner_only"},403,headers);
   const value=await seal({token:auth.access_token,login:user.login,exp:Date.now()+8*60*60*1000},env.SESSION_ENCRYPTION_KEY);
   const redirectHeaders=new Headers({Location:env.APP_ORIGIN||url.origin});
   redirectHeaders.append("Set-Cookie",secureCookie(COOKIE,value,8*60*60));
   redirectHeaders.append("Set-Cookie",secureCookie(STATE_COOKIE,"",0));
   return new Response(null,{status:302,headers:redirectHeaders});
  }
  if(url.pathname==="/api/result"&&request.method==="POST"){
   if(!env.AETHER_WORKFLOW_SECRET||!constantTimeEqual(request.headers.get("Authorization")||"","Bearer "+env.AETHER_WORKFLOW_SECRET))return json({error:"unauthorized"},401);
   let body;
   try{body=await boundedJson(request,20000)}catch{return json({error:"invalid_payload"},400)}
   if(typeof body.message_id!=="string"||typeof body.reply!=="string"||body.reply.length>12000)return json({error:"invalid_payload"},400);
   const list=await messages(env,OWNER);
   const target=list.find(item=>item.id===body.message_id&&item.role==="user");
   if(!target)return json({error:"message_not_found"},404);
   if(list.some(item=>item.role==="assistant"&&item.reply_to===body.message_id))return json({ok:true,duplicate:true});
   if(target.status!=="queued")return json({error:"message_not_pending"},409);
   target.status=body.status==="failed"?"failed":"completed";
   list.push({id:crypto.randomUUID(),role:"assistant",content:body.reply,created_at:new Date().toISOString(),reply_to:body.message_id});
   await saveMessages(env,OWNER,list);
   return json({ok:true});
  }
  if(url.pathname==="/config.js"&&request.method==="GET")return new Response("window.AETHER_API_URL = location.origin;\n",{headers:{"Content-Type":"application/javascript; charset=utf-8","Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}});
  // Static PWA assets and runtime config are public; only /api/* is session-protected.
  if(env.ASSETS&&["GET","HEAD"].includes(request.method)&&!url.pathname.startsWith("/api/")&&!url.pathname.startsWith("/auth/"))return env.ASSETS.fetch(request);
  if(!sameOrigin(request,env)||(request.method==="POST"&&!sameOriginMutation(request,env)))return json({error:"origin_forbidden"},403);
  const current=await session(request,env);
  if(url.pathname==="/api/me"&&request.method==="GET")return json({authenticated:!!current,login:current?.login||null},200,headers);
  if(url.pathname==="/api/logout"&&request.method==="POST")return json({ok:true},200,{...headers,"Set-Cookie":secureCookie(COOKIE,"",0)});
  if(!current||current.login.toLowerCase()!==OWNER)return json({error:"authentication_required"},401,headers);
  if(url.pathname==="/api/messages"&&request.method==="GET")return json({messages:await messages(env,current.login)},200,headers);
  if(url.pathname==="/api/send"&&request.method==="POST"){
   let body;
   try{body=await boundedJson(request,24000)}catch{return json({error:"invalid_payload"},400)}
   const text=String(body.message||"").trim();
   if(!text||text.length>6000)return json({error:"message_must_be_1_to_6000_chars"},400,headers);
   const minute=Math.floor(Date.now()/60000),rateKey="rate:"+current.login+":"+minute;
   const count=Number(await env.AETHER_CHAT.get(rateKey)||"0");
   if(count>=10)return json({error:"rate_limited"},429,headers);
   await env.AETHER_CHAT.put(rateKey,String(count+1),{expirationTtl:120});
   const id=crypto.randomUUID(),list=await messages(env,current.login);
   const conversation_context=fitContext(text,list);
   list.push({id,role:"user",content:text,created_at:new Date().toISOString(),status:"queued"});
   await saveMessages(env,current.login,list);
   const dispatched=await fetch("https://api.github.com/repos/"+OWNER+"/"+REPO+"/actions/workflows/"+WORKFLOW+"/dispatches",{
    method:"POST",headers:{Authorization:"Bearer "+current.token,Accept:"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","Content-Type":"application/json","User-Agent":"Aether-Chat"},
    body:JSON.stringify({ref:"main",inputs:{encrypted_payload:await seal({message:text,conversation_context},env.SESSION_ENCRYPTION_KEY),message_id:id}})
   });
   if(!dispatched.ok){
    list[list.length-1].status="failed";await saveMessages(env,current.login,list);
    return json({error:"workflow_dispatch_failed",status:dispatched.status},502,headers);
   }
   return json({ok:true,message_id:id},202,headers);
  }
  if(url.pathname==="/config.js"&&request.method==="GET")return new Response("window.AETHER_API_URL = location.origin;\n",{headers:{"Content-Type":"application/javascript; charset=utf-8","Cache-Control":"no-store"}});
  if(env.ASSETS)return env.ASSETS.fetch(request);
  return json({error:"not_found"},404,headers);
 }
};
