
const d={dims:tr.en?["Level","Structures","Lanes","Resources","Objective"]:["等级","建筑","兵线","资源","机制"]};
const $=s=>document.getElementById(s), put=(s,h)=>$(s).innerHTML=h,txt=(s,x)=>$(s).textContent=x,
fmt=(v,n=2)=>v==null?'—':Number(v).toFixed(n),pct=v=>v==null?'—':fmt(v)+'%',int=x=>x==null?'—':x.toLocaleString('zh-CN'),
clock=t=>[Math.floor(t/60),Math.floor(t%60)].map(n=>('0'+n).slice(-2)).join(':'),
htmlTime=t=>clock(t)+fmt(t%1,2).slice(1),
opt=a=>a.map(v=>`<option>${v}</option>`).join(''),T=[tr("蓝方"),tr("红方")],C=['blue','red'],colors=['#53d6ff','#ff7188'],
tc=(v,i)=>`<b class="${C[i]}">${v??'—'}</b>`,
signed=(v,n=0)=>v==null?'—':v===0?'0':tc((v>0?'+':'−')+fmt(Math.abs(v),n),+(v<0)),
lead=v=>v===0?tr("均势"):tc(T[+(v<0)]+(tr.en?' ':'')+(tr("领先")+" ")+Math.abs(v)+(" "+tr("分")),+(v<0)),
direction=v=>!v?tr("均势"):T[+(v<0)]+' '+Math.abs(v),
go=(i,msg=clock(i*5))=>`<button class="goto" data-i="${i}">${msg}</button>`,
q=(el,h,rows,cl='')=>put(el,`<div class="scroller ${cl}"><table><thead><tr>${h.map(c=>`<th>${c}</th>`).join('')}</tr></thead><tbody>${rows.map((row,i)=>`<tr data-r="${i}">${row.map(v=>`<td>${v??'—'}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`),
meter=(v)=>`<div class="meter"><i style="background:${colors[+(v<0)]};width:${Math.abs(v)/2}%;left:${50-Math.max(0,g.blueRight?-v:v)/2}%"></i><em></em></div>`;
const signedFields=[tr("综合局势"),...d.dims,tr("蓝临场发挥"),tr("红临场发挥"),tr("蓝终局威胁度"),tr("红终局威胁度")];
const phase=[tr("常态"),tr("临近"),tr("争夺"),tr("推进")];
let axis=0,g,index=0,pos=0,tab=0,ready=false,running=null,focus=0,W=0,X,L,visibleEvents=[],active=-1;
const sideVal=(s,key,i=pos)=>g.facts[s][i][key];
const sameColor=(s,k)=>tc(k,s);
const flag=(el,k)=>[...$(el).children].forEach((b,i)=>{b.classList.toggle('active',i===k);b.setAttribute('aria-pressed',String(i===k))});
function send(){if(ready&&g)$('hud').contentWindow.postMessage({view:'storm-score',values:g.f[pos],blueRight:g.blueRight,instant:true},location.origin)}
$('hud').onload=()=>{ready=true;send()};
$('hud').src='/situation/widget';
function renderChart(){
 W=Math.round($('chart').clientWidth);if(!W||!g)return;
 L=tr.en?(W<450?104:139):(W<450?72:95);const width=W-L-10;X=i=>L+width*i/Math.max(1,g.f.length-1);
 const yt=(r,n)=>r===0?36-n*.30:76*r+62-n*.53;
 let h=`<defs><clipPath id="cb"><rect x="${L}" y="2" width="${width}" height="67"/></clipPath></defs>`;
 const step=W<430?60:36;
 for(let i=0;i<g.f.length;i+=step){
  h+=`<path d="M${X(i)} 6V218" stroke="#27364c" stroke-dasharray="2 3"/>`;
  if(X(i)<W-21)h+=`<text x="${X(i)}" y="238" text-anchor="middle">${clock(i*5)}</text>`;
 }
 for(const [r,name]of [$('metric').value,tr("临场发挥"),tr("终局威胁度")].entries()){
  const y=76*r;
  h+=`<text x="0" y="${y+25}" class="axis">${name}</text><text x="0" y="${y+48}" class="num" id="num${r}"></text>`;
  for(const value of r?[0,50,100]:[-100,0,100]){
   const yy=yt(r,value);
   h+=`<path d="M${L} ${yy}H${W-10}" stroke="${value===0&&!r?'#627897':'#27364c'}" stroke-width="${value===0&&!r?1.2:.85}"/>`;
   if(W>=460)h+=`<text x="${L-6}" y="${yy+3}" text-anchor="end">${value}</text>`;
  }
 }
 const poly=(key,r)=>g.f.map((f,i)=>f[key]==null?'':`${i===0||g.f[i-1][key]==null?'M':'L'}${X(i).toFixed(2)} ${yt(r,f[key]).toFixed(2)}`).join('');
 const path=poly(axis,0);
 h+=`<clipPath id="upper"><rect x="${L-1}" y="3" width="${width+2}" height="33"/></clipPath><clipPath id="lower"><rect x="${L-1}" y="36" width="${width+2}" height="34"/></clipPath>`;
 for(let s=0;s<2;s++){
  h+=`<g clip-path="url(#${s?'lower':'upper'})"><path d="${path}L${W-10} 36H${L}Z" fill="${colors[s]}" opacity=".18"/><path d="${path}" stroke="${colors[s]}" stroke-width="2" fill="none" stroke-linejoin="round"/></g>`;
  for(let r=1;r<3;r++){
   const k=4+2*r+s;
   let track=r===2?poly(k,r):g.f.map((f,i)=>f[k]==null?'':`${i&&g.f[i-1][k]!=null?'H':'M'}${X(i).toFixed(2)}${i&&g.f[i-1][k]!=null?'V':' '}${yt(r,f[k]).toFixed(2)}`).join('');
   h+=`<path d="${track}" stroke="${colors[s]}" stroke-width="${r===2?2:1.85}" fill="none" stroke-linejoin="round"/>`;
  }
 }
 for(let o of g.logs)if(o.done)h+=`<path d="M${X(o.stop)} 143l3 3-3 3-3-3Z" fill="#f4ce8b" opacity=".78"/>`;
 h+='<g id="cursor"></g>';
 put('svg',`<svg viewBox="0 0 ${W} 246" aria-label="${tr("拖动定位到任一时点")}">${h}</svg>`);paintCursor();
}
function paintCursor(){
 if(!$('cursor')||!W||!g)return;
 const f=g.f[pos].slice();f[0]=f[axis];let x=X(pos);
 put('cursor',`<path d="M${x} 2V219" stroke="#e4eafa" stroke-width="1.1" opacity=".78"/>`+[0,6,7,8,9].map(k=>{
  if(f[k]==null)return '';const y=k===0?36-.3*f[k]:76*(k<8?1:2)+62-.53*f[k];
  return `<circle cx="${x}" cy="${y}" r="3.4" fill="${colors[k?k%2:+(f[0]<0)]}" stroke="#08121e" stroke-width="1.3"/>`
 }).join(''));
 $('num0').style.fill=f[0]?colors[+(f[0]<0)]:'#c8d3df';txt('num0',direction(f[0]));
 for(let r of [1,2])put('num'+r,`<tspan fill="${colors[0]}">${f[4+r*2]??'–'}</tspan> <tspan fill="#8297af">/</tspan> <tspan fill="${colors[1]}">${f[5+r*2]??'–'}</tspan>`);
}
function locate(e){
 const mx=e.clientX-$('chart').getBoundingClientRect().left;
 const i=Math.max(0,Math.min(g.f.length-1,Math.round((mx-L)/(W-L-10)*(g.f.length-1))));
 const f=g.f[i];put('hover',`<b>${clock(5*i)}</b>　${$('metric').value}　${lead(f[axis])}<br>${tr("临场发挥")}　${tc(f[6],0)} / ${tc(f[7],1)}<br>${tr("终局威胁")}　${tc(f[8],0)} / ${tc(f[9],1)}`);
 $('hover').style.left=Math.max(0,Math.min(W-192,mx>W*.55?mx-200:mx+10))+'px';$('hover').style.display='block';
 return i
}
let drag=false;
$('chart').onpointerdown=e=>{drag=true;stop();$('chart').setPointerCapture(e.pointerId);seek(locate(e))};
$('chart').onpointermove=e=>{let i=locate(e);if(drag)seek(i)};
$('chart').onpointerleave=()=>$('hover').style.display='none';
$('chart').onpointerup=$('chart').onpointercancel=()=>{drag=false;$('hover').style.display='none'};
function lr(el,items){
 q(el,[tr("指标"),tc(tr("蓝方"),0),tc(tr("红方"),1)],items.map(([name,fn])=>[name,...[0,1].map(i=>tc(fn(i),i))]))
}
function inspect(){
 const f=g.f[pos],r=(i,k)=>sideVal(i,k);
 put('score',lead(f[0]));
 q('dim',[tr("维度"),tr("分数"),g.blueRight?tr("红 ← 0 → 蓝"):tr("蓝 ← 0 → 红")],d.dims.map((x,k)=>[x,signed(f[k+1]),meter(f[k+1])]));
 txt('dimNote',tr("正值偏蓝，负值偏红。"));
 let tower=g.map===tr("末日塔");
 txt('phase',(tr("机制阶段 ·")+" ")+phase[g.phases[pos]]);
 const pts=[[tr("队伍等级"),i=>r(i,'lv')+(tr.en?'':' 级')],[tr("存活人数"),i=>r(i,'alive')+' / 5'],[tr("预计最晚复活"),i=>r(i,'alive')===5?tr("全员在场"):r(i,'lastReturn')?fmt(r(i,'lastReturn'),0)+(" "+tr("秒")):tr("待确认")],
 ...(tower?[[tr("已知祭坛与首领计数"),i=>r(i,'knownChip')],[tr("六塔持续"),i=>r(i,'sixSec')+(" "+tr("秒"))]]:[[tr("已失外堡 / 内堡"),i=>r(i,'fortLoss')+' / '+r(i,'keepLoss')],[tr("敌方防线缺口"),i=>r(i,'opening')?tr("有"):tr("未观测")]]),
 [tr("雇佣单位 / 首领"),i=>r(i,'merc')+' / '+r(i,'boss')],[tr("推进迹象"),i=>r(i,'wave')?tr("有"):tr("未观测")]];
 lr('facts',pts);
 const closed=g.logs.filter(o=>o.done&&o.stop<=pos).at(-1),waiting=g.logs.find(o=>o.idx<=pos&&o.stop>pos);
 txt('paidAt',closed?(tr("最近结算")+" ")+clock(5*(closed.stop)):tr("尚未结算"));
 if(closed)lr('recent',[[tr("预计收益"),i=>fmt(closed.est[i])],[tr("实际收益"),i=>fmt(closed.gain[i])],[tr("高于 / 低于预期"),i=>fmt(closed.gain[i]-closed.est[i])],[tr("防守修正"),i=>fmt(closed.defence[i])],[tr("当前发挥"),i=>closed.grade[i]]]);
 else put('recent',("<p class=\"explain\">"+tr("第一段机会结算后开始计分。")+"</p>"));
 put('upcoming',waiting?(tr("正在观察")+" ")+go(waiting.idx)+(" "+tr("开始的"))+d.reason[waiting.reason]+tr("，本段结束后更新。"):tr("等待下一个机会。"));

 const timeText=x=>x==null?'—':(x>=60?'≥60':Number(x.toFixed(1)))+(" "+tr("秒"));
 lr('threat',[
  [tr("预测时长"),i=>tr("45 秒")],
  [tower?tr("预计出现打击信号"):tr("预计接近核心"),i=>r(i,'eta15')===0?tr("已观测"):timeText(r(i,'eta15'))],
  [tr("人数领先还可保持"),i=>timeText(r(i,'advSpan15'))],
  [tr("推进后人数优势余量"),i=>r(i,'advSpan15')<=0?'—':(r(i,'spare15')>0?'+':'')+timeText(r(i,'spare15'))],
  [tr("对方恢复到 3 / 4 人"),i=>['recover3','recover4'].map(k=>r(i,k)===0?tr("已到"):timeText(r(i,k))).join(' / ')],
  [tr("终局威胁度"),i=>f[8+i]]
 ]);
 txt('threatNote',tr("负余量表示人数领先可能在推进到位前结束。"));

}
function renderLedger(){
 q('ledger',[tr("机会"),tr("起点"),tr("结算点"),tr("蓝预期"),tr("蓝实际"),tr("蓝发挥"),tr("红预期"),tr("红实际"),tr("红发挥")],g.logs.map((o,k)=>[d.reason[o.reason],go(o.idx),o.done?go(o.stop):g.ended?tr("终局截断"):tr("观察中"),...[0,1].flatMap(s=>[fmt(o.est[s]),fmt(o.gain?.[s]),tc(o.grade[s],s)])]));
 $('ledger').querySelectorAll('tbody tr').forEach((row,i)=>{row.style.cursor='pointer';row.onclick=()=>{focus=i;showWindow()}});showWindow()
}
function showWindow(){
 const o=g.logs[focus];if(!o)return;
 $('ledger').querySelectorAll('tbody tr').forEach((row,i)=>row.classList.toggle('active',focus===i));
  const selected=$('ledger').querySelector('tr.active'), scroller=$('ledger').firstElementChild;
 if(selected&&scroller.clientHeight){
   const top=selected.getBoundingClientRect().top-scroller.getBoundingClientRect().top;
   if(top<38||top+selected.offsetHeight>scroller.clientHeight)scroller.scrollTop+=top-scroller.clientHeight*.44;
 }
 const end=o.done?o.stop*5:g.end, t=o.idx*5;
  txt('outcomeTitle',clock(t)+' – '+clock(end)+'　'+d.reason[o.reason]+' · '+o.why);
  txt('settleinfo',o.done?(tr("共")+" ")+(end-t)+(" "+tr("秒，起点的事件归上一段")):g.ended?tr("终局截断不计分"):tr("本段尚未结算"));
  const events=g.ev.filter(([ts,s,k,v,a])=>a>=0&&ts>t&&ts<=end);
  const rows=events.map(([ts,s,k,v,a,n])=>[htmlTime(ts),g.labels[k]+(n?' · '+n:''),d.account[a],...[0,1].map(i=>s===i?tc(fmt(v,4),i):'—')]);
  if(!rows.length)rows.push(['—',tr("本段没有计分事件"),'—','—','—']);
  if(o.done)rows.push(['',tr("合计"),'',...o.gain.map((v,i)=>tc(fmt(v,4),i))]);
  q('earned',[tr("时间"),tr("事件"),tr("计分项"),tr("蓝方收益"),tr("红方收益")],rows);
  const detail=document.createElement('div');detail.id='breakdown';$('earned').appendChild(detail);
  q('breakdown',[tr("分项"),tr("蓝预期"),tr("蓝实际"),tr("蓝差额 / 修正"),tr("蓝近期分"),tr("红预期"),tr("红实际"),tr("红差额 / 修正"),tr("红近期分")],
    [...d.account,tr("防守")].map((x,k)=>[x,...[0,1].flatMap(s=>[
      k===2?'—':fmt(o.expected[s][k],3),k===2?'—':fmt(o.actual?.[s][k],3),
      o.done?tc(fmt(k===2?o.defence[s]:o.actual[s][k]-o.expected[s][k],3),s):'—',tc(o.parts[s][k],s)])]));
  $('earned').insertAdjacentHTML('beforeend',("<p class=\"explain\">"+tr("争夺和兑现合计为实际收益。防守看对方比预期多拿或少拿了多少，只修正发挥分。近期分以 50 为参照，越近的结算影响越大。")+"</p>"));
}
function renderEvents(){
 const s=$('side').selectedIndex-1,k=Number($('kind').value);
 visibleEvents=g.ev.filter(v=>(k===-1||k===v[2])&&(s===-1||v[1]===s));
 q('events',[tr("比赛时间"),tr("队伍"),tr("事件"),tr("计分项"),tr("单次收益"),tr("首次可见时点")],visibleEvents.map(([t,i,l,v,a,n])=>{
   const u=Math.ceil(t/5),last=u>=g.f.length;
   return [last||l===8?htmlTime(t):go(u,htmlTime(t)),tc(T[i],i),g.labels[l]+(n?' · '+n:''),d.account[a]??'—',a>=0?fmt(v,4):'—',l===8?tr("终局标记"):last?(g.ended?tr("末帧之后"):tr("待下一时点")):clock(u*5)]
 }));
 $('events').insertAdjacentHTML('beforeend',`<p class="explain">${tr("共")} ${visibleEvents.length} ${tr("条。单次收益按事件发生时的局面计算，终局截断的部分不计入发挥。")}</p>`);
}
function frameList(){
 txt('nFrames',g.f.length+(" "+tr("个时点")));q('frames',[tr("比赛时间"),tr("综合"),...d.dims,tr("蓝发挥"),tr("红发挥"),tr("蓝威胁"),tr("红威胁")],g.f.map((f,i)=>[go(i),...f.slice(0,6).map(v=>signed(v)),...f.slice(6).map((v,i)=>tc(v,i%2))]));
}
function selectRow(changed=false){
 if(tab===3||tab===2){
  const parent=$(tab===3?'frames':'events');
  const ix=tab===3?pos:visibleEvents.findLastIndex(e=>e[0]<=pos*5);
  parent.querySelector('tr.active')?.classList.remove('active');
  const row=parent.querySelector(`tr[data-r="${ix}"]`);row?.classList.add('active');
  if(row&&(changed||running)){const s=parent.firstElementChild;s.scrollTop=row.offsetTop-s.offsetTop-s.clientHeight*.42}
 }
}
function seek(n,changed=false){
 pos=Math.max(0,Math.min(g.f.length-1,n));$('seek').value=pos;
 txt('now',clock(pos*5));if(!incoming&&pos<g.f.length-1)following=false;
 syncButton();
 $('prev').disabled=pos===0;$('next').disabled=pos===g.f.length-1;
 send();paintCursor();
 if(tab===0)inspect();

 if(tab===1){
   const v=g.logs.findIndex(o=>o.done&&o.stop===pos);
   const u=g.logs.findLastIndex(o=>o.idx<=pos);
   const activeIndex=Math.max(0,v>=0?v:u);if(changed||focus!==activeIndex){focus=activeIndex;showWindow()}
 }
 selectRow(changed);
}
function area(t){
 tab=t;flag('areas',t);for(let j=0;j<4;j++)$('part'+j).hidden=j!==t;
 if(t===1)renderLedger();if(t===2)renderEvents();if(t===3)frameList();
 seek(pos,true);
}
function stop(){
 clearInterval(running);running=null;txt('play',tr("播放"))
}
function start(){
 if(pos===g.f.length-1)seek(0);
 txt('play',tr("暂停"));running=setInterval(()=>{seek(pos+1);if(pos===g.f.length-1)stop()},5000/parseInt($('speed').value))
}

let following=true,incoming=false,finished=false;
function syncButton(){
 txt('follow',finished?tr("跳到末帧"):following?tr("跟随实时"):tr("回到实时"));
 $('follow').classList.toggle('active',following&&!finished);
 txt('liveTag',clock(pos*5)+'　/　'+(finished?tr("回看"):following?tr("同步"):tr("回看")));
}
$('follow').onclick=()=>{if(!g)return;stop();following=true;seek(g.f.length-1,true)};
// Only the game's structured event descriptions have numeric placeholders.
function eventDetail(note){
 if(!note)return note;
 return tr(note).replace(/^第 (.+) [颗个]$/,'#$1')
  .replace(/^交付 (.+) 颗$/,'$1 gems turned in').replace(/^交付 (.+) 枚$/,'$1 coins turned in')
  .replace(/ 颗骷髅$/,' skulls').replace(/ 发$/,' shots').replace(' 比 ',' vs ')
  .replace(/^(对手进度|充能|强度|伤害) /,(_,key)=>tr(key)+' ');
}
function apply(newData,fresh){
 incoming=true;
 try{
 if(fresh){stop();following=true;focus=0;$('side').selectedIndex=0;put('earned','');txt('outcomeTitle','');txt('settleinfo','')}
 Object.assign(d,newData);g=d.games[0];
 if(tr.en){
  for(const field of ['reason','account'])d[field]=d[field].map(tr);
  d.dims=signedFields.slice(1,6);
  g.map=tr(g.map);g.key='Match - '+g.map;
  g.labels=g.labels.map(tr);
  for(const o of g.logs)o.why=tr(o.why);
  for(const event of g.ev)event[5]=eventDetail(event[5]);
 }
 const last=g.f.length-1;
 pos=following?last:Math.min(pos,last);
 $('wait').hidden=true;$('replay').hidden=false;
 txt('name',g.map);put('meta',(review?(g.ended?(tr("时长")+" "):(tr("记录至")+" ")):(tr("已读至")+" "))+clock(g.end)+(g.win==null?'':'　·　'+tc(T[g.win]+(tr.en?' wins':tr("胜")),g.win)));
 $('seek').max=last;txt('total','/ '+clock(last*5));
 let filter=fresh?'-1':$('kind').value;
 put('kind',("<option value=\"-1\">"+tr("全部事件")+"</option>")+g.labels.map((label,k)=>g.ev.some(e=>e[2]===k)?'<option value="'+k+'">'+label+'</option>':'').join(''));
 $('kind').value=filter;if($('kind').selectedIndex<0)$('kind').selectedIndex=0;
 const peak=(fn)=>g.f.reduce((a,b,i,all)=>fn(b)>fn(all[a])?i:a,0);
 put('jump',("<option value=\"\">"+tr("跳转关键时刻")+"</option>")+[[tr("蓝方优势最高"),peak(f=>f[0])],[tr("红方优势最高"),peak(f=>-f[0])],[tr("蓝方威胁最高"),peak(f=>f[8])],[tr("红方威胁最高"),peak(f=>f[9])],[tr("第一笔结算"),g.logs[0]?.stop],[tr("最近一分钟"),Math.max(0,last-12)]].filter(([n,i])=>n!==tr("第一笔结算")||g.logs[0]?.done).map(([n,i])=>`<option value="${i}">${n} ${clock(5*i)}</option>`).join(''));
 renderChart();area(tab)
 }finally{incoming=false}
}
function exportCsv(name,rows){
 const escape=v=>'"'+String(v??'').replaceAll('"','""')+'"';
 const s=rows.map(r=>r.map(escape).join(',')).join('\r\n');
 const blob=new Blob(['\uFEFF',s],{type:'text/csv;charset=utf-8'});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
function framesCsv(){
 const fields=[tr("时间"),...signedFields,tr("机制阶段")];
 const rows=g.f.map((r,i)=>[clock(i*5),...r,phase[g.phases[i]]]);
 exportCsv(g.key+tr("-全量时点"),[fields,...rows]);
}
$('chart').ondragstart=e=>e.preventDefault();
$('metric').onchange=e=>{axis=e.target.selectedIndex;renderChart()};
$('seek').oninput=e=>{stop();seek(Number(e.target.value),true)};
$('play').onclick=()=>running?stop():start();
$('speed').onchange=()=>{if(running){stop();start()}};
$('prev').onclick=()=>{stop();seek(pos-1,true)};$('next').onclick=()=>{stop();seek(pos+1,true)};
$('jump').onchange=e=>{if(e.target.value!==''){stop();seek(+e.target.value,true);e.target.selectedIndex=0}};
$('areas').onclick=e=>{if(e.target.tagName==='BUTTON')area([...$('areas').children].indexOf(e.target))};
$('side').onchange=$('kind').onchange=()=>{renderEvents();selectRow(true)};

document.addEventListener('click',e=>{
 const p=e.target.dataset;
 if(p.i!=null){const row=e.target.closest('tr')?.dataset.r;stop();seek(+p.i,true);if(tab===1&&row!=null){focus=Number(row);showWindow()}}

});
document.addEventListener('keydown',e=>{
 if(['INPUT','SELECT','BUTTON'].includes(e.target.tagName)||$('replay').hidden)return;
 if(['ArrowLeft','ArrowRight',' '].includes(e.key)){
   e.preventDefault();if(e.key===' ')$('play').click();else{stop();seek(pos+(e.key==='ArrowLeft'?-1:1),true)}
 }
});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
$('download').onclick=framesCsv;
$('eventExport').onclick=()=>exportCsv(g.key+tr("-整局事件"),[[tr("比赛秒"),tr("队伍"),tr("事件"),tr("说明"),tr("计分项"),tr("单次收益"),tr("结算状态")],...g.ev.map(([t,s,k,v,a,n])=>[t,T[s],g.labels[k],n,d.account[a]??'',a<0?null:v,a<0?tr("仅标记"):g.logs.find(o=>t>5*o.idx&&t<=5*o.stop)?.done?tr("已结算"):g.ended?tr("终局截断"):tr("观察中")])]);
$('payExport').onclick=()=>exportCsv(g.key+tr("-机会结算"),[[tr("起点"),tr("机会"),tr("结束"),tr("时长秒"),tr("结束原因"),tr("蓝预期"),tr("红预期"),tr("蓝实际"),tr("红实际"),tr("蓝发挥"),tr("红发挥"),...T.flatMap(s=>[tr("预期争夺"),tr("实际争夺"),tr("预期兑现"),tr("实际兑现"),tr("防守修正"),tr("近期争夺"),tr("近期兑现"),tr("近期防守")].map(x=>s+(tr.en?' ':'')+x))],
 ...g.logs.map(o=>{const t=o.done?o.stop*5:g.end;return [clock(o.idx*5),d.reason[o.reason],clock(t),t-o.idx*5,o.why,...o.est,...(o.gain||[null,null]),...o.grade,...[0,1].flatMap(s=>[o.expected[s][0],o.actual?.[s][0],o.expected[s][1],o.actual?.[s][1],o.defence?.[s],...o.parts[s]])]})]);
new ResizeObserver(()=>{if(!$('replay').hidden&&Math.abs($('chart').clientWidth-W)>=1)renderChart()}).observe($('chart'));

const replayRoute=/^\/game\/([a-f0-9]{24})\/analysis$/.exec(location.pathname);
const review=!!replayRoute;
function lost(){txt('status',tr("连接中断 · 保留上次数据"));txt('waiting',tr("等待本机服务重新连接"));if(g)txt('liveTag',clock(pos*5)+("　"+tr("/　已断开")));seen=''}
async function receive(s){
 const fresh=session!==s.id;
 const closing=s.state==='ended'||s.state==='closed';
 if(fresh){stop();g=null;$('replay').hidden=true;$('wait').hidden=false;seen=''}
 if(!s.frame){txt('waiting',tr.status(s.label));txt('prompt',s.state==='off'?tr("在风暴小本本的「局势直播」中开启。"):tr("收到开门后的首批事件，走势和明细会自动显示。"));txt('status',s.state==='off'?tr("已关闭"):tr("监控中"));return}
 if(s.rev!==seen){
   const payload=await getJSON('/situation/data?v='+encodeURIComponent(s.rev));
   if(payload.rev!==s.rev)return;
   finished=closing;apply(payload,fresh);seen=s.rev;session=s.id;
 }
 txt('status',badge(s));finished=closing;syncButton()
}
async function reviewGame(){
 document.title=tr("风暴小本本 · 赛后回看");
 $('smallLink').hidden=true;
 $('follow').hidden=true;
 document.querySelector('footer').textContent=tr("赛后回看　·　每 5 秒一个时点");
 txt('waiting',tr("正在分析该局"));
 txt('prompt',tr("读取录像中的局势和事件…"));
 txt('status',tr("赛后回看"));
 try{
  const res=await fetch('/game/'+replayRoute[1]+'/scores',{cache:'no-store'});
  if(!res.ok)throw Error();
  const p=await res.json();
  if(p.error){txt('waiting',tr(p.error));txt('prompt',tr(p.hint)||'');return}
  finished=true;apply(p,true);$('follow').hidden=false;
  txt('status',(tr("赛后回看　·")+"　")+p.date);
  const sec=Number(new URLSearchParams(location.search).get('sec')||0);
  seek(Number.isFinite(sec)?Math.floor(sec/5):0,true);
 }catch(e){txt('waiting',tr("无法打开回看"));txt('prompt',tr("请确认风暴小本本仍在运行，刷新页面重试。"))}
}
window.addEventListener('languagechange',()=>{
 if(!review||!g)return;
 const here=new URL(location.href);
 here.searchParams.set('sec',pos*5);
 history.replaceState(null,'',here);
});
if(review)reviewGame();else listen();
