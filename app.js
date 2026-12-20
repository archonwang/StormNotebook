'use strict';
const $=id=>document.getElementById(id), E=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const pages=['我的战绩','玩家名册','对局记录','录像管理','对局浮窗','组队战绩','局势直播'], icons=['◈','◎','☷','▤','◩','♧','◒']
const recentPeriods=[['6m','近 6 个月'],['3m','近 3 个月'],['1m','近 1 个月'],['7d','近 1 星期'],['3d','近 3 天'],['1d','近 1 天']]
let lib,names,owners,families,all,scope,players,mine,tab=0,pg={},sorts={},focusId,stack=[],timer
const F=n=>n.toLocaleString('en-US'), pct=(a,b)=>b?(100*a/b).toFixed(1)+'%':'—'
const total=s=>s.w+s.l, rate=s=>pct(s.w,total(s)), ratio=s=>total(s)?s.w/total(s):-1
const wl=s=>F(s.w)+' 胜 · '+F(s.l)+' 负',color=s=>total(s)?(ratio(s)>=.5?'win':'loss'):'muted'
const winrate=s=>'<b class="'+color(s)+'">'+rate(s)+'</b>'
const stat=()=>({n:0,w:0,l:0})
function add(s,g,p){s.n++;if(g.valid)s[p[4]===1?'w':'l']++;return s}
function bucket(m,k){if(!m.has(k))m.set(k,stat());return m.get(k)}
const opt=(v,t)=>'<option value="'+E(v)+'">'+E(t)+'</option>'
function options(id,rows){let v=$(id).value;$(id).innerHTML=rows.map(([a,b])=>opt(a,b)).join('');if(rows.some(r=>r[0]===v))$(id).value=v}
function toast(s){$('toast').textContent=s;clearTimeout(timer);timer=setTimeout(()=>$('toast').textContent='',4000)}
async function req(path,body){
 const r=await fetch('/'+path,body===undefined?{}:{method:'POST',body:JSON.stringify(body)})
 if(!r.ok)throw Object.assign(Error(r.status),{status:r.status})
 return r.json()
}
const name=id=>names.get(id)?.label||id
const link=(id,label)=>'<button class="link" data-player="'+E(id)+'">'+E(label||name(id))+'</button>'
const tag=id=>(lib.tags[id]||'').split(/[,，\n]/).map(t=>t.trim()).filter(Boolean).map(t=>'<span class="pill" title="'+E(t)+'">'+E(t)+'</span>').join('')
function index(data){
 lib=data;all=lib.games;names=new Map();owners=new Map();families=new Map()
 for(const g of all){
  for(const [id,path] of g.sources){
   const folder=path.match(/[\\/]Accounts[\\/](\d+)[\\/]/i)?.[1]
   if(!folder||!id)continue
   if(!families.has(folder))families.set(folder,new Set())
   families.get(folder).add(id)
  }
  g.owners=[...new Set(g.sources.map(r=>r[0]).filter(Boolean))]
  for(const id of g.owners)owners.set(id,(owners.get(id)||0)+1)
  for(const [id,n] of g.players){
   if(!id)continue
   if(!names.has(id))names.set(id,{label:n,aliases:new Set()})
   names.get(id).aliases.add(n)
  }
 }
}
function firstRun(data){
 document.body.classList.add('starting')
 $('main').innerHTML=`<article class="welcome">
  <div class="welcomeBanner"><div class="mark">✦</div><div><h1>风暴小本本</h1><p>一眼认出老队友，也记得老对手。</p></div></div>
  <div class="welcomeForm">
   <h2>你的录像放在哪儿？</h2>
   <p class="note">${data.detected?'找到了游戏默认的录像目录，确认一下就能开始。':'选一个放着 .StormReplay 的文件夹，子文件夹也会一起读。'}</p>
   <div class="tools"><input id="initialPath" aria-label="录像文件夹" placeholder="粘贴文件夹路径"><button id="browseFirst">选择文件夹…</button></div>
   <p class="note">录像和标签都留在这台电脑上。以后想换目录，去「录像管理」就行。</p>
   <label class="releaseChoice"><input type="checkbox" id="firstAuto" disabled>自动从 GitHub 更新小本本（可选）</label>
   <div id="initStatus" role="status"></div><progress id="initProgress" hidden></progress>
   <button id="begin" class="primary">开始导入</button>
   <div class="welcomeMerge">
    <div><b>用过旧版小本本？</b><span>直接带回战绩、标签和设置，无需先扫录像。</span></div>
    <button id="mergeFirst">合并旧版数据</button>
   </div>
  </div></article>`
 const path=$('initialPath'),browse=$('browseFirst'),begin=$('begin'),info=$('initStatus'),bar=$('initProgress')
 path.value=data.detected?data.root:''
 $('firstAuto').onchange=e=>setSoftware(e.target.checked?'enable':'disable')
 paintSoftware()
 const merge=$('mergeFirst')
 merge.onclick=openMerge
 function busy(on){path.disabled=browse.disabled=begin.disabled=merge.disabled=on}
 browse.onclick=async()=>{
  busy(true)
  try{
   const value=await req('folder/pick',{})
   if(value?.error)info.textContent=value.error
   else if(value){path.value=value;info.textContent=''}
  }catch{info.textContent='也可以直接粘贴文件夹路径。'}
  finally{busy(false)}
 }
 begin.onclick=async()=>{
  if(!path.value.trim()){info.textContent='先选一个文件夹。';path.focus();return}
  busy(true);bar.hidden=false;bar.removeAttribute('value');info.textContent='正在找录像…'
  try{
   const r=await req('folder',path.value.trim())
   if(r.error){info.textContent=r.error;return}
   let s
   while((s=await req('status')).busy){
    if(s.total){
     bar.max=s.total;bar.value=s.done
     info.textContent='正在导入　'+F(s.done)+' / '+F(s.total)
    }
    await new Promise(resolve=>setTimeout(resolve,450))
   }
   if(s.error){info.textContent=s.error;return}
   await loadLibrary()
   if(!lib.games.length){render(3);toast(s.total?'这些录像没能读出来，看看下方记录。':'这里还没有录像。打完一局会自动导入，也可以换个文件夹。')}
   else toast('已导入 '+F(lib.games.length)+' 局，开始看看吧！')
  }catch{info.textContent='导入中断了，确认小本本的运行窗口还开着，再试一次。'}
  finally{bar.hidden=true;busy(false)}
 }
 path.onkeydown=e=>{if(e.key==='Enter')begin.click()}
}
async function loadLibrary(background=false){
 const data=await req('library')
 const m=data.migration
 if(m){
  $('migrationLocation').hidden=false
  $('installFolder').value=m.directory
  $('databaseName').textContent=m.atRoot?'notebook.sqlite':'data\\notebook.sqlite'
  $('copyData').textContent=m.atRoot
    ?'复制旧版启动脚本旁的 notebook.sqlite 和同目录中可能存在的 notebook.sqlite-wal、notebook.sqlite-shm，放到新版启动脚本旁。'
    :'复制旧版整个 data 文件夹，放到新版启动脚本旁。复制后应为 data\\notebook.sqlite。'
 }
 if(data.configured===false){firstRun(data);return}
 document.body.classList.remove('starting')
 if(background&&($('drawer').open||document.activeElement?.matches('input,select')))return
 const fields=['query','order','rel','min','gamequery','outcome'].filter(k=>$(k)).map(k=>[k,$(k).value])
 index(data)
 const multi=[...families].filter(([k,ids])=>ids.size>1).map(([k,ids])=>[k,name([...ids][0])+' · 跨区合并（'+ids.size+' 个）· '+k])
 options('account',[['','合并目录账号（'+owners.size+' 个）'],...multi,...[...owners].sort((a,b)=>b[1]-a[1]).map(([id,n])=>[id,name(id)+' · '+id+' · '+n+' 局'])])
 for(let [key,label] of [['mode','全部模式'],['year','全部时间'],['map','全部地图']]){
  let keys=[...new Set(all.map(g=>key==='year'?g.date.slice(0,4):g[key]))]
  const extra=key==='year'?recentPeriods:key==='mode'?[['pvp','仅真人对战']]:[]
  options(key,[['',label],...extra,...keys.map(v=>[v,v])])
 }
 if(owners.has(localStorage.account)||multi.some(x=>x[0]===localStorage.account))$('account').value=localStorage.account
 rebuild()
 if(background&&fields.length){
  for(let [k,v] of fields)if($(k))$(k).value=v
  if(tab===1)fillRoster()
  if(tab===2)$('outcome').onchange()
 }
}
function perspective(g,account){
 const ps=g.players.filter(p=>p[0]&&(account?p[0]===account||families.get(account)?.has(p[0]):g.owners.includes(p[0])))
 return ps.length===1?ps[0]:null
}
// Replay timestamps use Beijing time; use UTC methods on a shifted clock for calendar arithmetic.
function recentBounds(period,now=Date.now()){
 if(!recentPeriods.some(([key])=>key===period))return null
 const end=new Date(now+8*3600000), start=new Date(end)
 const amount=parseInt(period,10)
 if(period.endsWith('d')) start.setUTCDate(start.getUTCDate()-amount)
 else{
  const day=start.getUTCDate()
  start.setUTCDate(1)
  start.setUTCMonth(start.getUTCMonth()-amount)
  const lastDay=new Date(Date.UTC(start.getUTCFullYear(),start.getUTCMonth()+1,0)).getUTCDate()
  start.setUTCDate(Math.min(day,lastDay))
 }
 const stamp=d=>d.toISOString().slice(0,19).replace('T',' ')
 return [stamp(start),stamp(end)]
}
function collect(account,mode,year,map){
 players=new Map();scope=[];mine=[]
 const bounds=recentBounds(year)
 for(const g of all){
  g.me=perspective(g,account)
  if(bounds?(g.date<bounds[0]||g.date>bounds[1]):(year&&!g.date.startsWith(year)))continue
  if((account&&!g.me&&!g.owners.some(x=>x===account||families.get(account)?.has(x)))||(mode&&(mode==='pvp'?g.players.some(p=>!p[0])||new Set(g.players.map(p=>p[3])).size!==2:g.mode!==mode))||(map&&map!==g.map))continue
  scope.push(g)
  if(g.me)mine.push([g,g.me])
  for(const p of g.players){
   const id=p[0];if(!id)continue
   if(!players.has(id))players.set(id,{id,s:stat(),ally:stat(),enemy:stat(),self:0,rows:[],heroes:new Map(),party:0})
   let a=players.get(id)
   a.rows.push([g,p]);add(a.s,g,p);add(bucket(a.heroes,p[2]),g,p)
   if(p[5]>0&&g.players.some(x=>x!==p&&x[5]===p[5]&&x[0]&&x[3]===p[3]))a.party++
   if(!g.me)continue
   if(g.me===p)a.self++
   else add(p[3]===g.me[3]?a.ally:a.enemy,g,p)
  }
 }
}
function rebuild(){
 localStorage.account=$('account').value
 collect(...['account','mode','year','map'].map(k=>$(k).value))
 render(tab)
}
function cards(rows){return '<div class="cards">'+rows.map(([k,v,h])=>'<div class="card">'+k+'<b>'+v+'</b><small>'+h+'</small></div>').join('')+'</div>'}
function table(head,rows){return rows.length?'<div class="scroll"><table><thead><tr>'+head.map(v=>'<th>'+v+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>':'<div class="empty">当前条件下没有记录</div>'}
const redraw={}
function paged(id,rows,head,fn,size=30){
 function draw(){
  const last=Math.max(1,Math.ceil(rows.length/size)),n=pg[id]=Math.min(last,Math.max(1,pg[id]||1))
  $(id).innerHTML=table(head,rows.slice((n-1)*size,n*size).map(fn))+'<div class="page"><span>共 '+F(rows.length)+' 条</span><div><button data-page="'+id+'" data-step="-1" '+(n===1?'disabled':'')+'>上一页</button>　'+n+' / '+last+'　<button data-page="'+id+'" data-step="1" '+(n===last?'disabled':'')+'>下一页</button></div></div>'
 }
 redraw[id]=draw;draw()
}
function aggregate(rows,field){
 let m=new Map()
 for(let [g,p] of rows){
  if(field==='party'){
   if(p[5]>0)for(const q of g.players)if(q!==p&&q[0]&&q[3]===p[3]&&q[5]===p[5])add(bucket(m,q[0]),g,p)
  }else add(bucket(m,field==='hero'?p[2]:g.map),g,p)
 }
 return m
}
function board(id,rows,field,title,size=10){
 const m=aggregate(rows,field),party=field==='party'
 $(id).innerHTML='<div class="head"><h2>'+title+'</h2><select aria-label="排序" id="'+id+'Sort">'+opt('n','按场次')+opt('w','按胜率')+opt('l','按败场')+'</select></div><div id="'+id+'List"></div>'
 let sel=$(id+'Sort');sel.value=sorts[id]||'n'
 function show(){
  let by=sorts[id]=sel.value
  let list=[...m].sort((a,b)=>(by==='w'?ratio(b[1])-ratio(a[1]):b[1][by]-a[1][by])||b[1].n-a[1].n||a[0].localeCompare(b[0]))
  paged(id+'List',list,[party?'组队玩家':field==='hero'?'英雄':'地图',party?'组队次数':'场次','占比','胜 / 负','胜率'],([key,s])=>[
   party?link(key)+'<br><small>'+E(key)+'</small>':E(key||'未知'),F(s.n),pct(s.n,rows.length)+'<span class="track"><i style="width:'+pct(s.n,rows.length)+'"></i></span>',s.w+' / '+s.l,winrate(s)],size)
 }
 sel.onchange=()=>{pg[id+'List']=1;show()};show()
}
function overview(){
 const s=stat();for(const [g,p] of mine)add(s,g,p)
 const recent=mine.filter(([g])=>g.valid).slice(0,20).reverse(),met=[...players.values()].filter(a=>a.ally.n+a.enemy.n)
 $('main').innerHTML=cards([['我的胜率',rate(s),wl(s)],['参战局数',F(s.n),F(s.n-total(s))+' 局无明确胜负'],['遇到的玩家',F(met.length),'按游戏账号去重'],['使用过的英雄',aggregate(mine,'hero').size,'按实际出场统计']])+
 '<article class="row recent"><b>最近 '+recent.length+' 局</b><div class="days"><small>较早　</small>'+recent.map(([g,p])=>'<i title="'+E(g.date+' '+p[2])+'" class="'+(p[4]===1?'':'lost')+'"></i>').join('')+'<small>　最近</small></div><span><b class="win">● 胜</b>　<b class="loss">● 负</b></span></article>'+
 '<div class="note">场次和占比包含无明确胜负的出场，胜率只统计已结算对局。全部模式包含人机，可在上方切换。</div><div class="grid"><article id="hero"></article><article id="maps"></article></div><article id="partners"></article>'
 board('hero',mine,'hero','我的英雄');board('maps',mine,'map','我的地图');board('partners',mine,'party','我的组队搭档')
}
function render(n){
 tab=n;pg={};$('title').textContent=pages[n]
 $('nav').innerHTML=[0,5,1,2,3,4,6].map(i=>'<button data-nav="'+i+'" class="'+(i===tab?'on':'')+'"><b>'+icons[i]+'</b>'+pages[i]+'</button>').join('')
 $('filters').style.display=n===3||n===4||n===6?'none':'flex'
 ;[overview,roster,historyView,report,liveView,teamView,situationView][n]()
 paintSoftware()
}
const recapSection=`<article class="pad recapSettings">
 <section>
  <h2>终局回顾</h2>
  <fieldset id="recapFields" disabled>
   <div class="recapDuration">
    <label for="recapSeconds">保留时间</label>
    <input id="recapSeconds" type="number" min="0" step="1" required inputmode="numeric">
    <span>秒</span><small>填 0 跳过回顾</small>
   </div>
   <div class="recapLegend">展示数据</div>
   <div id="recapOptions"></div>
   <small id="recapHint"></small>
   <div class="recapActions">
    <button id="saveRecap" class="primary">保存设置</button>
    <button id="resetRecap">恢复默认</button>
    <small id="recapNotice" role="status">正在读取设置…</small>
   </div>
  </fieldset>
 </section>
 <section class="recapDemo">
  <div class="row"><b>测试预览</b><small id="recapState"></small></div>
  <div class="recapCanvas"><iframe id="recapPlayer" title="局势直播测试预览" src="about:blank"></iframe></div>
  <small class="previewTip">点击预览或测试，会同步到 OBS 和直播姬。</small>
  <div class="recapActions">
   <button id="testRecap" disabled>预览终局</button><button id="testFull" disabled>测试全程</button><button id="stopRecap" disabled>清屏</button>
  </div>
 </section>
</article>`
window.addEventListener('message',event=>{
 const player=$('recapPlayer')
 if(!player||event.origin!==location.origin||event.source!==player.contentWindow||event.data?.type!=='recap-status')return
 $('recapState').textContent=event.data.phase
})
async function recapEditor(){
 const fields=$('recapFields'),notice=$('recapNotice'),player=$('recapPlayer')
 const seconds=$('recapSeconds'),options=$('recapOptions'),save=$('saveRecap')
 const test=$('testRecap'),full=$('testFull'),stop=$('stopRecap'),hint=$('recapHint')
 let ready=false,stored,defaults,maximum
 function read(){
  const metrics=Array.from(options.querySelectorAll('input:checked'),el=>el.value)
  if(!metrics.length||!seconds.validity.valid)return null
  return {seconds:seconds.valueAsNumber,metrics}
 }
 function set(value){
  seconds.value=value.seconds
  for(const cb of options.querySelectorAll('input'))cb.checked=value.metrics.includes(cb.value)
 }
 function play(action){
  const settings=read()
  if(!ready||!player.isConnected||(!settings&&action!=='stop'))return
  player.contentWindow.postMessage({type:'recap-test',settings,action},location.origin)
 }
 async function broadcast(action){
  const settings=read()
  if(!ready||(!settings&&action!=='stop'))return
  test.disabled=full.disabled=stop.disabled=true
  try{
   const command=action==='stop'?{action}:{action,settings}
   const result=await req('situation/preview',command)
   if(!fields.isConnected)return
   if(result.error){toast(result.error);return}
   if(action==='stop')play('stop')
   $('recapState').textContent=action==='stop'?'已清除测试':'正在同步直播源…'
  }catch{toast('测试指令发送失败，请检查小本本是否在运行')}
  finally{
   const draft=read()
   test.disabled=!draft||!draft.seconds
   full.disabled=!draft
   stop.disabled=false
  }
 }
 function refresh(){
  const draft=read(),changed=JSON.stringify(draft)!==JSON.stringify(stored)
  const pages=draft?Math.ceil(draft.metrics.length/3):0
  save.disabled=!draft||!changed
  test.disabled=!ready||!draft||!draft.seconds
  full.disabled=!ready||!draft
  stop.disabled=!ready
  notice.classList.toggle('invalid',!draft)
  if(!draft){
   notice.textContent=seconds.validity.valid?'至少选一项':'请输入 0 到 '+maximum+' 的整数'
   hint.textContent=''
   play('stop')
   return
  }
  hint.textContent=!draft.seconds?'终局后直接清屏。':pages>1?
    '共 '+pages+' 页，依次播放，总计 '+draft.seconds+' 秒。':'最多同屏显示 3 项，多选时自动分页。'
  notice.textContent=changed?'尚未保存':''
  play('still')
 }
 try{
  const data=await req('situation/recap')
  if(!fields.isConnected)return
  stored=data.settings;defaults=data.defaults;seconds.max=maximum=data.maxSeconds
  const labels=Object.entries(data.labels)
  const group=(list)=>'<div>'+list.map(([key,title])=>'<label><input type="checkbox" value="'+E(key)+'">'+E(title)+'</label>').join('')+'</div>'
  options.innerHTML=group(labels.slice(0,3))+group(labels.slice(3))
  set(stored);fields.disabled=false
  options.onchange=seconds.oninput=refresh
  $('resetRecap').onclick=()=>{set(defaults);refresh()}
  test.onclick=()=>broadcast('end')
  full.onclick=()=>broadcast('full')
  stop.onclick=()=>broadcast('stop')
  player.onload=()=>{
   if(!player.isConnected)return
   ready=true;refresh()
  }
  player.src='/situation/preview'
  refresh()
  save.onclick=async()=>{
   const draft=read()
   if(!draft)return
   fields.disabled=true;notice.textContent='正在保存…'
   try{
    stored=await req('situation/recap',draft)
    if(!fields.isConnected)return
    set(stored);save.disabled=true;notice.textContent='已保存，下次终局生效'
   }catch{notice.textContent='保存失败，请重试'}
   finally{fields.disabled=false}
  }
 }catch{
  notice.textContent='设置读取失败，请重新打开局势直播'
 }
}
function situationView(){
 const entries=[['overlay','OBS / 哔哩哔哩直播姬','浏览器源　·　352 × 240','打开直播画面'],['analysis','局势实时监控','实时走势、机会结算、事件记录和全部时点','打开完整分析']]
 $('main').innerHTML='<article class="pad broadcastHead"><div><h2>局势直播</h2><span id="situationStatus" role="status">读取状态中…</span></div><label class="switchLabel"><span id="switchText">开启直播</span><input type="checkbox" role="switch" aria-label="开启局势直播" id="situationToggle" disabled></label></article>'+
  '<div class="sourcePair">'+entries.map(([page,title,hint,action])=>'<article class="pad broadcastCard"><h2>'+title+'</h2><small>'+hint+'</small><div class="tools"><input readonly id="source-'+page+'" aria-label="'+title+'地址" value="'+E(location.origin+'/situation/'+page)+'"><button data-copy="'+page+'">复制地址</button><a target="_blank" rel="noopener" href="/situation/'+page+'">'+action+' ↗</a></div></article>').join('')+
  '</div>'+briefSection+recapSection
 mountBrief()
 recapEditor()
 for(const btn of document.querySelectorAll('[data-copy]'))btn.onclick=async()=>{
  const field=$('source-'+btn.dataset.copy)
  try{await navigator.clipboard.writeText(field.value);toast('已复制地址')}
  catch{field.select();toast('按 Ctrl + C 复制地址')}
 }
 const toggle=$('situationToggle')
 let serial=0
 async function update(value){
  const n=++serial
  if(value!==undefined)toggle.disabled=true
  try{
   const state=await req(value===undefined?'situation/state':'situation',value)
   if(n!==serial||!toggle.isConnected)return
   toggle.checked=state.enabled
   $('switchText').textContent=state.enabled?'已开启':'已关闭'
   $('situationStatus').textContent=state.preview?'测试中 · 已同步到直播源':state.state==='live'?state.map+'　·　'+[Math.floor(state.sec/60),state.sec%60].map(x=>String(x).padStart(2,'0')).join(':')+'　·　正在更新':state.label
  }catch{
   if(n===serial&&toggle.isConnected){
    if(value!==undefined)toggle.checked=!value
    $('situationStatus').textContent='连接失败，请检查小本本是否在运行'
   }
  }finally{if(n===serial)toggle.disabled=false}
 }
 toggle.onchange=()=>update(toggle.checked)
 async function refresh(){
  if(!toggle.isConnected)return
  if(!toggle.disabled||!serial)await update()
  if(toggle.isConnected)setTimeout(refresh,2000)
 }
 refresh()
}
const briefSection=`<article class="pad briefCard">
  <div class="row">
   <h2>局中简报</h2>
   <label class="releaseChoice"><input id="briefEnabled" type="checkbox" disabled>启用快捷键</label>
  </div>
  <p>在游戏画面上方查看局势、双方等级、存活人数和终局威胁。再按一次刷新并重新计时。</p>
  <div class="tools">
   <label>快捷键<select id="briefKey" disabled><option>读取中…</option></select></label>
   <label>显示时长<select id="briefSeconds" disabled><option>读取中…</option></select></label>
   <button class="primary" id="briefDemo" disabled>预览简报</button>
   <button id="briefRetry" hidden>重试注册</button>
   <span id="briefStatus" role="status">正在检查快捷键…</span>
  </div>
  <small>直播关闭时也能使用。简报预览只在本机显示，分数随游戏分批更新。独占全屏看不到时可改用无边框窗口。</small>
 </article>`
function mountBrief(){
 const enabled=$('briefEnabled'),key=$('briefKey'),seconds=$('briefSeconds'),status=$('briefStatus')
 const demo=$('briefDemo'),retry=$('briefRetry')
 let timer,serial=0,last,disconnected=false
 const value=()=>({enabled:enabled.checked,key:+key.value,seconds:+seconds.value})
 function paint(result){
  const {config:c,state}=result
  if(!last){
   key.innerHTML=result.keys.map(n=>opt(n,'Ctrl + F'+n)).join('')
   seconds.innerHTML=result.durations.map(n=>opt(n,n+' 秒')).join('')
  }
  enabled.checked=c.enabled
  key.value=c.key
  seconds.value=c.seconds
  last=result
  disconnected=false
  enabled.disabled=false
  key.disabled=seconds.disabled=!c.enabled
  demo.disabled=state!=='ready'
  retry.hidden=!['failed','conflict'].includes(state)
  retry.textContent='重试注册'
  retry.disabled=false
  status.classList.toggle('problem',!retry.hidden)
  const hotkey='Ctrl + F'+c.key
  status.textContent=({
   off:'快捷键已关闭。',
   starting:'正在注册 '+hotkey+'…',
   ready:hotkey+' 已就绪　·　显示 '+c.seconds+' 秒后自动收起',
   conflict:hotkey+' 注册失败，可能已被占用。请选择其他组合或重试。',
   failed:'简报浮窗未启动，请确认新版已完整解压，再点重试。'
  })[state]||'正在检查…'
 }
 async function syncBrief(body){
  clearTimeout(timer)
  const id=++serial
  if(body!==undefined)enabled.disabled=key.disabled=seconds.disabled=demo.disabled=retry.disabled=true
  try{
   const r=await req('brief',body)
   if(id!==serial||!status.isConnected)return
   if(r.error){toast(r.error);if(last)paint(last);return}
   paint(r)
  }catch(err){
   if(id!==serial||!status.isConnected)return
   if(last)paint(last)
   else key.options[0].textContent=seconds.options[0].textContent='未连接'
   disconnected=true
   enabled.disabled=key.disabled=seconds.disabled=demo.disabled=true
   retry.hidden=retry.disabled=false
   retry.textContent='重新连接'
   status.classList.add('problem')
   status.textContent=err.status===404
    ?'当前后台不支持局中简报。请关闭所有小本本运行窗口，启动新版后重新连接。'
    :'无法连接小本本。请确认运行窗口已打开，再点「重新连接」。'
  }finally{
   if(id===serial&&status.isConnected)timer=setTimeout(()=>{if(status.isConnected)syncBrief()},!disconnected&&last?.state==='starting'?400:3500)
  }
 }
 enabled.onchange=key.onchange=seconds.onchange=()=>syncBrief(value())
 retry.onclick=()=>syncBrief(disconnected?undefined:value())
 demo.onclick=()=>syncBrief('preview')
 syncBrief()
}
async function liveView(){
 $('main').innerHTML='<article class="pad"><h2 id="liveStatus">正在检查…</h2></article><article class="pad"><div class="tools"><label>加载时自动弹出<select id="enabled">'+opt('yes','开启')+opt('no','关闭')+'</select></label><label>历史范围<select id="range">'+opt('all','合并目录账号')+opt('current','仅本局账号')+'</select></label><label>自动隐藏<select id="seconds">'+[20,30,45,90,0].map(n=>opt(n,n?n+' 秒':'手动隐藏')).join('')+'</select></label><label>本人识别<select style="max-width:290px" id="who">'+opt('','自动识别')+[...owners.keys()].map(id=>opt(id,name(id)+' · '+id)).join('')+'</select></label></div><div class="tools"><button class="primary" id="demo">预览上一局</button><button id="showLive">重新显示</button><button id="endLive">清除画面</button></div><p class="muted">拖动标题移动浮窗　·　Alt + Shift + H 显示或隐藏</p></article><article id="livePanel"></article>'
 const target=$('liveStatus')
 $('main').insertAdjacentHTML('afterbegin','<article class="pad"><div class="row"><h2>OBS / 哔哩哔哩直播姬</h2><small>1280 × 540　·　阵容实色背景</small></div><div class="tools"><input id="obsAddress" aria-label="直播浏览器源地址" readonly><button id="copyObs">复制地址</button><a href="/obs" target="_blank" rel="noopener">打开直播画面</a></div><small>预览会同步到直播源，清除画面后自动隐藏。</small></article>')
 const obsAddress=$('obsAddress')
 obsAddress.value=location.origin+'/obs'
 $('copyObs').onclick=async()=>{
  try{await navigator.clipboard.writeText(obsAddress.value);toast('已复制直播浏览器源地址')}
  catch{obsAddress.select();toast('地址已选中，按 Ctrl + C 复制')}
 }
 $('main').insertAdjacentHTML('afterbegin','<article class="pad"><div class="row"><h2>赛后标签</h2><button class="primary" id="recentEdit">编辑最近一局标签</button></div><p><label><input type="checkbox" id="postEnabled" disabled> 赛后自动打开标签编辑窗口</label></p><p id="postStatus" class="muted"></p></article>')
 $('recentEdit').onclick=()=>editPost('recent')
 $('postEnabled').onchange=async e=>{
  let el=e.target;el.disabled=true
  try{await req('postgame',el.checked)}catch{el.checked=!el.checked;toast('设置保存失败')}
  finally{el.disabled=false}
 }
 req('updates').then(x=>{
  if($('liveStatus')!==target)return
  $('postEnabled').checked=x.enabled
  $('postEnabled').disabled=false
  $('postStatus').textContent=x.message
 }).catch(()=>{if($('postStatus'))$('postStatus').textContent='请退出旧版本并重新启动工具'})
 let old='',first=true
 async function update(){
  if($('liveStatus')!==target)return
  try{
   let x=await req('live')
   if($('liveStatus')!==target)return
   const c=x.config,p=x.panel
   target.textContent=(c.enabled?'● 自动识别已开启':'○ 自动识别已关闭')+'　'+x.message
   if(first){
    $('enabled').value=c.enabled?'yes':'no';$('range').value=c.scope;$('who').value=c.me;$('seconds').value=c.seconds
    first=false
   }
   let now=JSON.stringify(p)
   if(old!==now){
    old=now
    $('showLive').disabled=!p
    $('livePanel').innerHTML=!p?'<div class="empty">等待新对局，也可以用最近一局测试浮窗。</div>':'<div class="head"><h2>'+E(p.title)+'</h2><small>'+E(p.subtitle)+'</small></div>'+table(['阵营','战网昵称','标签','常用英雄','同队 · 我的胜率','对阵 · 我的胜率'],p.rows.map(r=>[
     '<b class="'+(r.side==='队友'?'win':'loss')+'">'+r.side+'</b>',E(r.name)+'<br><small>'+E(r.id)+'</small>','<div class="path" style="max-width:240px">'+E(r.tag)+'</div>',E(r.fav).replace('\n','<br>'),E(r.ally),E(r.enemy)]))
   }
  }catch(e){target.textContent='请关闭旧版运行窗口，重新启动小本本。'}
  setTimeout(update,1000)
 }
 const send=v=>req('live',v).catch(e=>toast('操作失败，请检查本地工具是否运行'))
 for(let k of ['enabled','range','who','seconds'])$(k).onchange=()=>send({enabled:$('enabled').value==='yes',me:$('who').value,seconds:+$('seconds').value,scope:$('range').value})
 const previewMaps=new Set(all.filter(g=>g.valid&&g.players.length===10&&g.players.every(p=>p[0])&&g.players.filter(p=>p[3]===0).length===5).map(g=>g.map))
 const chooseMap=document.createElement('select')
 chooseMap.setAttribute('aria-label','预览地图')
 chooseMap.innerHTML=opt('','最近一局')+[...previewMaps].sort((a,b)=>a.localeCompare(b,'zh-CN')).map(v=>opt(v,v)).join('')
 const demo=$('demo')
 demo.before(chooseMap)
 demo.textContent='预览阵容'
 demo.onclick=()=>send(chooseMap.value?'demo:'+chooseMap.value:'demo')
 $('showLive').onclick=()=>send('show')
 $('endLive').onclick=()=>send('end')
 update()
}
function debounce(fn){let id;return ()=>{clearTimeout(id);id=setTimeout(fn,175)}}
const match=(id,q)=>!q||[id,lib.tags[id]||'',...names.get(id).aliases].some(v=>v.toLowerCase().includes(q))
function roster(){
 $('main').innerHTML='<div class="tools"><input id="query" placeholder="搜索战网昵称、曾用名、账号 ID 或标签"><select id="rel">'+['所有玩家','当过队友','当过对手','有标签','目录账号'].map((s,i)=>opt(i,s)).join('')+'</select><select id="order">'+['相遇最多','同队最多','对阵最多','出场最多','最近遇到','玩家胜率最高'].map((s,i)=>opt(i,s)).join('')+'</select><select id="min">'+[1,3,5,10,20,50].map(n=>opt(n,n+' 局以上')).join('')+'</select></div><p class="note">点击昵称查看英雄、地图、组队搭档和标签。队友胜率双方相同，对阵时分别列出我的胜率和玩家胜率。</p><article id="roster"></article>'
 for(let k of ['rel','order','min','query'])$(k).oninput=debounce(()=>{if(tab===1){pg.roster=1;fillRoster()}})
 fillRoster()
}
function fillRoster(){
 let q=$('query').value.trim().toLowerCase(),r=+$('rel').value,o=+$('order').value,min=+$('min').value
 let rows=[...players.values()].filter(a=>[a.s.n,a.ally.n,a.enemy.n,lib.tags[a.id]?a.s.n:0,owners.has(a.id)?a.s.n:0][r]>=min&&match(a.id,q))
 const value=a=>[a.ally.n+a.enemy.n,a.ally.n,a.enemy.n,a.s.n,0,ratio(a.s)][o]
 rows.sort((a,b)=>value(b)-value(a)||(o===5?total(b.s)-total(a.s):0))
 paged('roster',rows,['玩家 / 标签','最常用英雄','出场 / 玩家胜率','同队 / 胜率','对阵 / 我的胜率','对阵 / 玩家胜率'],a=>{
  let fav=[...a.heroes].sort((x,y)=>y[1].n-x[1].n),[h,s]=fav[0],ties=fav.filter(x=>x[1].n===s.n).length
  const pair=s=>s.n?F(s.n)+' 局　'+winrate(s):'—'
  return [link(a.id)+(owners.has(a.id)?' <span class="pill">目录账号</span>':'')+'<br><small>'+E(a.id)+'</small><div class="tagline">'+tag(a.id)+'</div>',E(h)+(ties>1?' 等 '+ties+' 位':'')+'<br><small>'+s.n+' 局 · '+pct(s.n,a.s.n)+'</small>',pair(a.s),pair(a.ally),pair({n:a.enemy.n,w:a.enemy.l,l:a.enemy.w}),winrate(a.enemy)]
 })
}

const result=(g,p)=>!p?'未参战 / 视角不明':!g.valid?'胜负未知':p[4]===1?'<b class="win">胜</b>':'<b class="loss">负</b>'
const relation=(g,p)=>!g.me?'无视角':p===g.me?'本人':p[3]===g.me[3]?'队友':'对手'
function matches(id,rows,personal){
 paged(id,rows,['录像时间 · 北京','地图','模式',personal?'与我关系':'我的账号','英雄',personal?'玩家结果':'我的结果','对局详情'],([g,p])=>[
 E(g.date.slice(0,16)),E(g.map),E(g.mode),personal?relation(g,p):E(p?.[1]||'—'),E(p?.[2]||'—'),result(g,p),'<button class="link" data-game="'+g.id+'">查看 ›</button>'],personal?10:30)
}
function historyView(){
 $('main').innerHTML='<div class="tools"><input id="gamequery" placeholder="搜索日期、玩家、标签或英雄"><select id="outcome">'+['全部对局','我赢了','我输了','胜负未知','无本人视角'].map((x,i)=>opt(i,x)).join('')+'</select></div><article id="history"></article>'
 function update(){
  if(tab!==2)return
  let q=$('gamequery').value.toLowerCase().trim(),i=+$('outcome').value
  pg.history=1
  matches('history',scope.filter(g=>[true,g.valid&&g.me?.[4]===1,g.valid&&g.me?.[4]===2,!g.valid,!g.me][i]&&(!q||g.date.includes(q)||g.players.some(p=>p[2].includes(q)||p[0]&&match(p[0],q)))).map(g=>[g,g.me]),false)
 }
 $('gamequery').oninput=debounce(update);$('outcome').onchange=update;update()
}

function matchesTeam(game,me,selected,rule){
 if(!selected.length)return false
 const teammates=game.players.filter(p=>p!==me&&p[0]&&p[3]===me[3])
 if(rule==='side')return selected.every(id=>teammates.some(p=>p[0]===id))
 if(!(me[5]>0))return false
 const party=teammates.filter(p=>p[5]===me[5])
 if(rule==='exact'&&(party.length!==selected.length||teammates.some(p=>p[5]==null)))return false
 return selected.every(id=>party.some(p=>p[0]===id))
}

function teamView(){
 const account=$('account').value,storageKey='teamQuery.'+account
 let saved={}
 try{saved=JSON.parse(localStorage.getItem(storageKey))||{}}catch{}
 const selected=Array.isArray(saved.ids)?[...new Set(saved.ids)].filter(id=>names.has(id)&&id!==account).slice(0,4):[]
 const counts=new Map()
 // Keep the picker usable even if the time or map filter returns no games.
 for(const g of all){
  const me=g.me
  if(!me)continue
  for(const p of g.players)if(p[0]&&p!==me&&p[3]===me[3])counts.set(p[0],1+(counts.get(p[0])||0))
 }
 const choices=[...names.keys()].filter(id=>id!==account).sort((a,b)=>(counts.get(b)||0)-(counts.get(a)||0))
 $('main').innerHTML='<article class="pad"><div class="head"><h2>选择队友</h2><label>匹配条件 <select id="teamRule">'+opt('party','所选成员均与我组队')+opt('exact','队伍恰好由我和所选成员组成')+opt('side','所选成员均与我同队')+'</select></label></div><div id="teamMembers" class="tools teamMembers"></div><div class="tools"><input id="teamSearch" aria-label="搜索队友" placeholder="输入昵称、战网账号 ID 或标签添加队友，最多 4 人"></div><div id="teamChoices" class="teamChoices"></div></article><div id="teamResult"></div>'
 const rule=$('teamRule')
 if(['side','exact','party'].includes(saved.rule))rule.value=saved.rule
 function refreshChoices(){
  const term=$('teamSearch').value.trim().toLowerCase()
  const list=[]
  for(const id of choices){
   if(!term&&!counts.has(id))break
   if(!selected.includes(id)&&match(id,term))list.push(id)
   if(list.length===8)break
  }
  $('teamChoices').innerHTML=selected.length===4?'<small>已选满 4 人</small>':list.length?list.map(id=>'<button data-add="'+E(id)+'"><b>＋ '+E(name(id))+'</b><small>'+E(id)+' · 同队 '+F(counts.get(id)||0)+' 局</small></button>').join(''):'<small>没有匹配的玩家</small>'
 }
 function showTeam(){
  localStorage.setItem(storageKey,JSON.stringify({ids:selected,rule:rule.value}))
  $('teamMembers').innerHTML=selected.length?selected.map(id=>'<button data-remove="'+E(id)+'" title="'+E(id)+'"> '+E(name(id))+' ×</button>').join(''):'<small>可从常见队友中选择，或搜索录像库中的玩家。</small>'
  refreshChoices()
  const dest=$('teamResult')
  if(!selected.length){dest.innerHTML='';return}
  const rows=mine.filter(([g,me])=>matchesTeam(g,me,selected,rule.value))
  const s=stat()
  for(const [g,p] of rows)add(s,g,p)
  const latest=rows[0]?.[0]
  dest.innerHTML=cards([['组合胜率',rate(s),wl(s)],['共同出场',F(s.n),F(s.n-total(s))+' 局胜负未知'],['最近同场',latest?latest.date.slice(5,10):'—',latest?E(latest.map):''],['所选队友',selected.length+' 人',E(rule.selectedOptions[0].text)]])+'<article><div class="head"><h2>组合对局记录</h2></div><div id="teamHistory"></div></article>'
  pg.teamHistory=1
  matches('teamHistory',rows,false)
 }
 $('teamSearch').oninput=refreshChoices
 $('teamChoices').onclick=e=>{
  const b=e.target.closest('[data-add]')
  if(!b||selected.includes(b.dataset.add)||selected.length===4)return
  selected.push(b.dataset.add)
  $('teamSearch').value=''
  showTeam()
 }
 $('teamMembers').onclick=e=>{
  const b=e.target.closest('[data-remove]')
  if(!b)return
  selected.splice(selected.indexOf(b.dataset.remove),1)
  showTeam()
 }
 rule.onchange=showTeam
 showTeam()
}

function report(){
 let issues=lib.errors.map(([p,e])=>[p,'读取失败 · '+e]),missing=0,unknown=0,valid=0,doubles=lib.total-all.length-lib.errors.length,mode=0,pending=0
 for(let g of all){
  const problems=[],me=perspective(g,'')
  if(!me){missing++;problems.push('无法确定本人参战')}
  if(!g.valid){pending++;problems.push('胜负未知')}
  if(g.valid&&me)valid++
  if(g.mode.startsWith('其他')){mode++;problems.push('其他 / 未识别模式')}
  if(g.players.some(x=>x[0]&&x[5]==null)){unknown++;problems.push('组队字段不完整')}
  if(g.sources.length>1)problems.push('已合并 '+g.sources.length+' 份')
  if(problems.length)issues.push([g.sources.map(x=>x[1]).join('\n'),problems.join(' · ')])
 }
 $('main').innerHTML=cards([['已索引文件',F(lib.total),lib.errors.length+' 份读取失败'],['独立对局',F(all.length),'合并 '+doubles+' 份重复或分段录像'],['可计我的胜率',F(valid),'合并目录账号 · 全部模式'],['真人账号',F(names.size),Object.keys(lib.tags).length+' 个已标注']])+
 '<article class="pad"><h2>录像文件夹</h2><p class="muted" id="currentFolder">当前目录　'+E(lib.root)+'</p><div class="tools"><input id="folderPath" aria-label="录像文件夹完整路径"><button id="chooseFolder">选择文件夹…</button><button id="saveFolder" class="primary">保存并扫描</button></div><p id="folderStatus" role="status" class="muted">扫描和赛后自动导入会读取所选文件夹及其子目录。以前导入的对局和标签保留在本机录像库。</p></article>'+
 '<article class="pad"><h2>统计口径</h2><p>合并模式按每份录像所在目录识别本人。指定账号后，统计录像库里该账号参战的全部对局。以游戏账号 ID 区分玩家，昵称取最近一次记录，曾用名可搜索。</p><p>胜率 = 胜场 ÷（胜场 + 败场）。出场和偏好占比包含胜负未知的对局。无本人视角的对局只计入玩家自身统计。人机角色不建档。</p><p>同局同队且组队标记一致才算组队，多人队分别给每位搭档计一次。偏好按出场频次衡量，乱斗等模式受到可选英雄限制。所有数据仅来自本地录像。</p><p class="muted">胜负未知 '+pending+' 局 · 本人视角不明 '+missing+' 局 · 组队字段不完整 '+unknown+' 局 · 其他或未识别模式 '+mode+' 局。分类可能重叠。</p></article><article><div class="head"><h2>合并与异常记录</h2></div><div id="issues"></div></article>'
 paged('issues',issues,['录像路径','处理说明'],([p,e])=>['<div class="path">'+E(p).replaceAll('\n','<br>')+'</div>','<div class="path">'+E(e)+'</div>'],15)
 const path=$('folderPath'),pick=$('chooseFolder'),save=$('saveFolder'),message=$('folderStatus')
 path.value=lib.root
 pick.onclick=async()=>{
  pick.disabled=save.disabled=true
  try{
   const selected=await req('folder/pick',{})
   if(selected?.error)message.textContent=selected.error
   else if(selected){path.value=selected;message.textContent='点击「保存并扫描」应用此目录。'}
  }catch{message.textContent='无法打开选择窗口，可直接输入路径。'}
  finally{pick.disabled=save.disabled=false}
 }
 save.onclick=async()=>{
  pick.disabled=save.disabled=true
  try{
   const result=await req('folder',path.value)
   if(result.error){message.textContent=result.error;return}
   lib.root=result.folder
   if($('currentFolder'))$('currentFolder').textContent='当前目录　'+result.folder
   message.textContent='目录已保存，正在扫描。'
   await sync(false)
   const state=await req('status')
   if(message.isConnected&&!state.busy)message.textContent=state.error||('扫描完成，共找到 '+F(state.total)+' 份录像。')
  }catch{message.textContent='目录设置失败，请检查本地工具是否运行。'}
  finally{pick.disabled=save.disabled=false}
 }
}
function safeLeave(){return !$('edit')||$('edit').value===(lib.tags[focusId]||'')||confirm('标签尚未保存，放弃修改吗？')}
function openDetail(type,key,back=false){
 if(!safeLeave())return
 const dlg=$('drawer')
 if(!dlg.open){stack=[];dlg.showModal()}
 if(back){stack.pop();[type,key]=stack.at(-1)}
 else stack.push([type,key])
 dlg.classList.toggle('gameDrawer',type==='game')
 dlg.innerHTML='<header><div>'+(stack.length>1?'<button id="back">‹ 返回</button>　':'')+'<b>'+(type==='player'?'玩家档案':'对局详情')+'</b></div><button id="close">关闭 ×</button></header><div id="detail"></div>'
 $('close').onclick=()=>{if(safeLeave())dlg.close()}
 if($('back'))$('back').onclick=()=>openDetail(null,null,true)
 dlg.scrollTop=0
 if(type==='player')playerView(key)
 else gameView(scope.find(g=>g.id===key))
}
function gameView(g){
 const teams=[...new Set(g.players.map(p=>p[3]))].sort((a,b)=>Number(b===g.me?.[3])-Number(a===g.me?.[3]))
 const side=team=>!teams.includes(team)?'其他':!g.me?'第 '+(team+1)+' 队':team===g.me[3]?'我方':'对方'
 $('detail').innerHTML='<div class="gameSummary"><div><h2>'+E(g.map)+'　'+E(g.mode)+'</h2><p class="note">'+E(g.date)+' · 版本 '+g.build+' · 我的结果　'+result(g,g.me)+'</p></div></div>'+
 '<div class="gameTabs"><button class="on" data-pane="lineup">双方阵容</button><button data-pane="chat">聊天记录</button></div>'+
 '<div class="gameBody"><div class="lineup">'+teams.map((team,i)=>{
  let ps=g.players.filter(p=>p[3]===team)
  return '<article class="pad"><h3><span class="teamColor side'+i+'">'+side(team)+'</span>　'+result(g,ps[0])+'</h3>'+table(['当时的昵称','英雄','关系','本局组队','标签'],ps.map(p=>[
   p[0]?link(p[0],p[1]):E(p[1])+'（电脑）',E(p[2]),relation(g,p),!p[0]?'—':p[5]==null?'未知':p[5]>0?'组 '+p[5]:'—',tag(p[0])]))+'</article>'
 }).join('')+'</div><article id="chatPanel" aria-label="聊天记录"></article></div>'+
 '<p class="note">'+g.sources.map(r=>E(r[1])).join('<br>')+'</p>'
 const actions=document.createElement('div')
 actions.className='reviewActions'
 actions.innerHTML='<button class="primary" id="analyzeGame">分析该局 ↗</button>'
 document.querySelector('.gameSummary').appendChild(actions)
 $('analyzeGame').onclick=()=>window.open('/game/'+encodeURIComponent(g.id)+'/analysis','_blank','noopener')
 if(g.valid&&perspective(g,'')){
  actions.insertAdjacentHTML('beforeend','<button id="editGame">批量编辑本局标签</button>')
  $('editGame').onclick=()=>{editPost(g.id);$('drawer').close()}
 }
 const body=document.querySelector('.gameBody')
 for(const button of document.querySelectorAll('.gameTabs button'))button.onclick=()=>{
  body.classList.toggle('showChat',button.dataset.pane==='chat')
  for(const tab of button.parentElement.children)tab.classList.toggle('on',tab===button)
 }
 showChat(g,teams,side,$('chatPanel'))
}
function chatTime(loop){
 const sec=Math.floor(loop/16)
 return [Math.floor(sec/60),sec%60].map(n=>String(n).padStart(2,'0')).join(':')
}
async function showChat(g,teams,side,panel){
 panel.innerHTML='<div class="head"><h3>聊天记录</h3></div><div role="status" class="empty">正在读取录像…</div>'
 let data
 try{data=await req('game/'+g.id+'/chat')}
 catch{data={error:'聊天读取失败，请检查小本本服务是否已更新并启动。'}}
 if(!panel.isConnected)return
 if(data.error){
  panel.innerHTML='<div class="head"><h3>聊天记录</h3></div><div class="empty">'+E(data.error)+'<p><button>重试</button></p></div>'
  panel.querySelector('button').onclick=()=>showChat(g,teams,side,panel)
  return
 }
 const roster=new Map(g.players.filter(p=>p[0]).map(p=>[p[0],p]))
 const messages=data.messages.map(m=>{
  const p=roster.get(m.id),team=p?.[3]??(teams.includes(m.team)?m.team:-1),nick=p?.[1]||m.name||'未知玩家',hero=p?.[2]||''
  const channel=({All:'全体',Observers:'观战',Enemies:'敌方频道'})[m.channel]||''
  const text=E(m.text),who=p?link(p[0],nick):E(nick)
  const html='<li class="side'+teams.indexOf(team)+'"><div class="chatMeta">'+
   '<time title="录像时间">'+chatTime(m.loop)+'</time><b class="teamColor">'+side(team)+'</b>'+
   '<span class="chatNick">'+who+'</span><small>'+E(hero)+'</small></div>'+
   '<div class="chatText" dir="auto">'+(channel?'<span class="pill">'+channel+'</span> ':'')+text+'</div></li>'
  return {team,html,search:[nick,hero,m.text].join('\n').toLowerCase()}
 })
 const filters=[{key:null,label:'全部'},...teams.map(key=>({key,label:side(key)}))]
 if(messages.some(m=>!teams.includes(m.team)))filters.push({key:-1,label:'其他'})
 panel.innerHTML='<div class="chatHeader"><div class="row"><h3>聊天记录</h3><small id="chatTotal" role="status"></small></div>'+
  '<div class="chatFilters" role="group" aria-label="发言阵营">'+filters.map(({key,label})=>
   '<button>'+label+' <b>'+F(messages.filter(m=>key===null||m.team===key).length)+'</b></button>').join('')+'</div>'+
  '<input type="search" id="chatQuery" aria-label="搜索聊天" placeholder="搜索发言、玩家或英雄">'+
  (data.partial?'<p class="chatWarning">部分录像未能完整读取，聊天可能有缺失。</p>':'')+'</div>'+
  '<ol id="chatList" tabindex="0" aria-label="按录像时间排序的聊天"></ol>'
 const query=$('chatQuery'),list=$('chatList'),buttons=[...panel.querySelectorAll('.chatFilters button')]
 let active=0
 function update(){
  const q=query.value.trim().toLowerCase(),{key,label}=filters[active]
  const rows=messages.filter(m=>(key===null||m.team===key)&&m.search.includes(q))
  buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(i===active)))
  $('chatTotal').textContent=F(rows.length)+' 条'
  const empty=q?'没有匹配的聊天':key===null?'本局录像未记录到文字聊天':'录像中没有'+label+'的发言'
  list.innerHTML=rows.length?rows.map(m=>m.html).join(''):'<li class="empty">'+empty+'</li>'
  list.scrollTop=0
 }
 buttons.forEach((b,i)=>b.onclick=()=>{active=i;update()})
 query.oninput=update
 update()
}
function playerView(id){
 focusId=id
 let a=players.get(id),s=a.s,e=a.enemy,rev={w:e.l,l:e.w},aliases=[...names.get(id).aliases].slice(1)
 $('detail').innerHTML='<h2>'+E(name(id))+'</h2><p class="note">'+E(id)+'　·　最近出场 '+a.rows[0][0].date.slice(0,10)+(aliases.length?'<br>曾用名　'+aliases.map(E).join('、'):'')+'</p>'+
 '<article class="pad"><label for="edit">个人标签 · 多个标签用逗号分开，清空后保存可删除</label><div class="row"><input id="edit" maxlength="500" placeholder="例如　擅长治疗，配合默契"><button class="primary" id="save">保存标签</button><span id="saved"></span></div></article>'+
 cards([['玩家胜率 · '+s.n+' 局',rate(s),wl(s)],['同队胜率 · '+a.ally.n+' 局',rate(a.ally),wl(a.ally)],['对阵时我的胜率 · '+e.n+' 局',rate(rev),'玩家 '+rate(e)+' · 我 '+wl(rev)]])+
 '<div class="tools"><select id="subset">'+['全部出场','当我队友','当我对手'].map((s,i)=>opt(i,s)).join('')+'</select>'+['英雄偏好','地图','组队搭档','对局'].map((s,i)=>'<button data-view="'+i+'">'+s+'</button>').join('')+'</div><p class="note" id="sample"></p><article id="stats"></article>'
 $('edit').value=lib.tags[id]||''
 $('edit').oninput=()=>$('saved').textContent=''
 $('edit').onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing)$('save').click()}
 $('save').onclick=async()=>{
  const btn=$('save'),v=$('edit').value.trim();btn.disabled=true
  try{
   let before=lib.tags[id]||''
   while(true){
    const changed=await req('tag',[id,v,before])
    if(!Object.hasOwn(changed,id))break
    before=changed[id]
    if(!confirm('标签已在其他窗口改为「'+before+'」。要用此处的输入覆盖吗？'))return
   }
   if(v)lib.tags[id]=v;else delete lib.tags[id]
   if($('save')===btn){$('edit').value=v;$('saved').textContent='已保存'}
   if(tab===1)fillRoster()
  }catch(err){alert('保存失败，请检查本地工具是否仍在运行。')}
  finally{btn.disabled=false}
 }
 let view=0
 function draw(i){
  view=i
  let sub=+$('subset').value,rows=sub?a.rows.filter(([g,p])=>relation(g,p)===(sub===1?'队友':'对手')):a.rows
  for(let b of $('drawer').querySelectorAll('[data-view]')){b.classList.toggle('on',+b.dataset.view===i);b.onclick=()=>draw(+b.dataset.view)}
  pg.statsList=pg.stats=1;sorts.stats='n'
  let n=rows.length,partied=rows.filter(([g,p])=>p[5]>0&&g.players.some(q=>q!==p&&q[0]&&q[3]===p[3]&&q[5]===p[5])).length
  $('sample').textContent='下表从该玩家视角统计。共 '+n+' 局，'+rows.filter(r=>r[0].valid).length+' 局有明确胜负。'+(i===2?'确认组队 '+partied+' 局，多人队按搭档分别计数。':i===0?'偏好按出场占比衡量。':'')
  if(i===3)matches('stats',rows,true)
  else board('stats',rows,['hero','map','party'][i],['英雄出场与胜率','地图出场与胜率','组队次数与胜率'][i],12)
 }
 $('subset').onchange=()=>draw(view);draw(0)
}
$('drawer').oncancel=e=>{if(!safeLeave())e.preventDefault()}
$('drawer').onclose=()=>{$('drawer').innerHTML=''}
window.onbeforeunload=e=>{if($('edit')&&$('edit').value!==(lib.tags[focusId]||'')){e.preventDefault();e.returnValue=true}}
document.addEventListener('click',e=>{
 let b=e.target.closest('button');if(!b)return
 let d=b.dataset
 if(d.nav)render(+d.nav)
 if(d.page){pg[d.page]+=+d.step;redraw[d.page]();$(d.page).scrollIntoView({block:'start'})}
 if(d.player)openDetail('player',d.player)
 if(d.game)openDetail('game',d.game)
})
$('filters').onchange=rebuild
$('reset').onclick=()=>{for(let e of $('filters').querySelectorAll('select'))e.value='';rebuild()}
async function sync(start){
 let btn=$('scan');btn.disabled=true
 try{
  if(start)await req('scan',{})
  let s=await req('status'),active=start||s.busy
  while(s.busy){
   btn.textContent='读取 '+s.done+' / '+s.total
   await new Promise(r=>setTimeout(r,700));s=await req('status')
  }
  if(s.error)throw Error(s.error)
  if(active){
   if($('drawer').open)await new Promise(r=>$('drawer').addEventListener('close',r,{once:true}))
   await loadLibrary();toast('扫描完成 · 处理 '+s.new+' 份 · 读取失败 '+lib.errors.length+' 份')
  }
 }catch(e){toast('扫描失败 · '+e.message)}
 finally{btn.textContent='↻ 扫描新录像';btn.disabled=false}
}
$('scan').onclick=()=>sync(true)
async function editPost(key){
 try{await req('postgame',key);toast('正在打开赛后标签窗口，已打开时可按 Alt + Tab 切换')}
 catch{toast('请退出旧版本并重新启动工具')}
}
let softwareState,softwareRequest=0,softwareTimer
function paintSoftware(){
 const x=softwareState
 if(!x)return
 const failed=x.phase==='failed',ready=x.phase==='ready'
 for(const id of ['autoUpdate','firstAuto']){
  if($(id)){$(id).checked=x.enabled;$(id).disabled=false}
 }
 $('appVersion').textContent=$('buildNumber').textContent='v'+x.version
 $('software').hidden=!(lib&&tab===3||failed||ready||x.busy)
 $('software').classList.toggle('updateError',failed)
 $('updateHint').hidden=!(lib&&tab===3)
 const labels={
  idle:x.enabled?'自动更新已开启':'已关闭自动更新，可以手动检查。',
  checking:'正在检查新版本…',downloading:'正在下载 '+x.target+'　'+x.progress+'%',
  installing:'正在校验并安装 '+x.target+'…',current:x.message||'已是最新版本',
  ready:x.target+' 已安装，下次启动自动启用。现在可以继续使用当前版本。',
  failed:x.message+'。当前版本仍可用。',cancelled:'本次更新已取消，继续使用当前版本。',
  skipped:'已跳过 '+x.target+'，手动检查可以重新尝试。'
 }
 $('releaseText').textContent=labels[x.phase]||''
 $('checkRelease').hidden=ready||x.busy
 $('checkRelease').textContent=failed?'重试':'检查并更新'
 $('cancelRelease').hidden=!(failed||ready||x.busy&&x.phase!=='cancelled')
 $('cancelRelease').textContent=failed?'取消本次更新，继续使用旧版':'取消本次更新'
 $('skipRelease').hidden=!x.target||!(failed||ready)
 $('releaseProgress').hidden=x.phase!=='downloading'
 $('releaseProgress').value=x.progress
}
async function setSoftware(action){
 clearTimeout(softwareTimer)
 const serial=++softwareRequest
 try{
  const status=await req('software',action)
  if(serial!==softwareRequest)return
  softwareState=status
  paintSoftware()
  if(action==='cancel'||action==='skip')toast($('releaseText').textContent)
 }catch{
  if(action){paintSoftware();toast('未能保存更新选项，请检查运行窗口。')}
 }finally{
  if(serial===softwareRequest)softwareTimer=setTimeout(()=>setSoftware(),softwareState?.busy?650:10000)
 }
}
$('autoUpdate').onchange=e=>setSoftware(e.target.checked?'enable':'disable')
$('checkRelease').onclick=()=>setSoftware('check')
$('cancelRelease').onclick=()=>setSoftware('cancel')
$('skipRelease').onclick=()=>setSoftware('skip')
function openMerge(){
 const dialog=$('mergeDialog'),path=$('oldFolder'),pick=$('pickOld'),go=$('mergeGo'),cancel=$('mergeCancel')
 const status=$('mergeStatus'),summary=$('mergeSummary'),info=$('mergeInfo')
 const labels={replay_folder:'录像目录',live:'赛前浮窗',post_popup:'赛后弹窗',situation_live:'局势直播',situation_recap:'终局回顾',brief:'局中简报'}
 let token='',done=false,busy=false,needsFolder=false
 function reset(message=''){
  token=''
  summary.hidden=true
  go.hidden=false
  go.textContent='预览数据'
  status.className=message?'problem':''
  status.textContent=message
 }
 function working(on){
  busy=path.disabled=pick.disabled=go.disabled=cancel.disabled=on
 }
 function line(text,cls=''){
  const p=document.createElement('p')
  p.textContent=text;p.className=cls;info.append(p)
 }
 function show(r){
  summary.hidden=false
  $('mergeCounts').innerHTML=[[r.games,'新增对局'],[r.tags,'更新玩家标签'],[r.settings.length,'补充设置']]
   .map(([n,label])=>'<div><b>'+F(n)+'</b>'+label+'</div>').join('')
  info.replaceChildren()
  if(!done)line('旧库　'+r.source,'location')
  if(r.changed){
   line('纳入 '+F(r.files)+' 份录像记录，同一局只计一次。'+(r.combined?'合并 '+F(r.combined)+' 位玩家的新旧标签。':''))
   if(r.settings.length)line('沿用旧版的'+r.settings.map(k=>labels[k]).join('、')+'。')
   if(r.settings.includes('replay_folder'))line('录像目录　'+r.folder,'location')
   if(!done)line('确认后先备份当前数据库，再合并。当前设置优先，同一玩家的不同标签会合并。')
  }
  if(r.conflicts)line(F(r.conflicts)+' 份同路径录像对应不同对局，保留当前记录。','warning')
  if(r.tooLong)line(F(r.tooLong)+' 位玩家的标签合并后会超过 500 字，保留当前内容。请到旧版核对。','warning')
  if(r.skipped)line('跳过 '+F(r.skipped)+' 条读取失败或格式不兼容的记录。','warning')
  if(r.needsFolder)line('录像目录不可用。请另行选择原录像所在的文件夹，战绩和标签仍可保留。','warning')
  if(r.backup)line('合并前备份　'+r.backup,'location')
  if(r.restart)line('数据已保存，请重启新版以应用设置。','warning')
 }
 async function run(browse=false){
  if(busy)return
  if(done){
   dialog.close()
   if(needsFolder&&lib){render(3);$('folderPath').focus()}
   return
  }
  working(true)
  try{
   if(browse){
    const value=await req('migration/pick',{})
    if(value?.error){reset(value.error);return}
    if(!value)return
    path.value=value
    reset()
   }
   const folder=path.value.trim()
   if(!folder){reset('请先选择旧版本文件夹。');return}
   status.className=''
   status.textContent=token?'正在备份并合并，请保持运行窗口开启…':'正在检查旧版数据…'
   const r=await req(token?'migration/merge':'migration/preview',{folder,token})
   if(r.error){reset(r.error);return}
   token=r.token||''
   done=!!r.backup
   needsFolder=r.needsFolder
   show(r)
   if(done){
    status.className='done'
    status.textContent='合并完成，旧版数据已保留。'
    $('mergeSource').hidden=$('mergeHelp').hidden=cancel.hidden=true
    try{await loadLibrary()}catch{line('已合并，请刷新页面查看。','warning')}
    go.textContent=needsFolder?'选择录像目录':'完成'
   }else{
    status.textContent=r.changed?'请核对本次合并内容':'没有可新增的数据，当前库保持不变。'
    go.textContent='确认合并'
    go.hidden=!r.changed
   }
  }catch{reset(token?'连接中断，请刷新页面核对合并结果。':'无法读取旧库，请检查运行窗口，或粘贴文件夹路径。')}
  finally{working(false)}
 }
 path.value=''
 $('mergeSource').hidden=$('mergeHelp').hidden=cancel.hidden=false
 $('mergeHelp').open=false
 reset()
 path.oninput=()=>reset()
 path.onkeydown=e=>{if(e.key==='Enter'&&!token)run()}
 pick.onclick=()=>run(true)
 go.onclick=()=>run()
 cancel.onclick=()=>dialog.close()
 dialog.oncancel=e=>{if(busy)e.preventDefault()}
 dialog.showModal()
}
$('mergeFromLibrary').onclick=openMerge
$('copyInstall').onclick=async()=>{
 const path=$('installFolder')
 try{await navigator.clipboard.writeText(path.value);toast('已复制启动目录，粘贴到文件资源管理器地址栏即可打开')}
 catch{path.select();toast('请按 Ctrl + C 复制目录')}
}
setSoftware()
async function checkUpdates(){
 try{
  if(!lib||document.hidden||$('mergeDialog').open)return
  let x=await req('updates')
  if($('postStatus'))$('postStatus').textContent=x.message
  const editingFolder=$('folderPath')&&($('folderPath').value!==lib.root||$('chooseFolder').disabled)
  if(x.revision!==lib.revision&&!editingFolder&&!x.busy&&!$('scan').disabled&&!$('drawer').open&&!document.activeElement?.matches('input,select')){
   await loadLibrary(true)
  }
 }catch{}finally{setTimeout(checkUpdates,3000)}
}
checkUpdates()
loadLibrary().then(()=>{if(lib)return sync(false)}).catch(e=>{$('main').textContent='数据库加载失败，请重新启动工具。'+e.message})
