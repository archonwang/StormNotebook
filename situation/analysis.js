
const d={"dims":["等级","建筑","兵线","资源","机制"]};
const $=s=>document.getElementById(s), put=(s,h)=>$(s).innerHTML=h,txt=(s,x)=>$(s).textContent=x,
fmt=(v,n=2)=>v==null?'—':Number(v).toFixed(n),pct=v=>v==null?'—':fmt(v)+'%',int=x=>x==null?'—':x.toLocaleString('zh-CN'),
clock=t=>[Math.floor(t/60),Math.floor(t%60)].map(n=>('0'+n).slice(-2)).join(':'),
htmlTime=t=>clock(t)+fmt(t%1,2).slice(1),
opt=a=>a.map(v=>`<option>${v}</option>`).join(''),T=['蓝方','红方'],C=['blue','red'],colors=['#53d6ff','#ff7188'],
tc=(v,i)=>`<b class="${C[i]}">${v??'—'}</b>`,
signed=(v,n=0)=>v==null?'—':v===0?'0':tc((v>0?'+':'−')+fmt(Math.abs(v),n),+(v<0)),
lead=v=>v===0?'均势':tc(T[+(v<0)]+'领先 '+Math.abs(v)+' 分',+(v<0)),
direction=v=>!v?'均势':T[+(v<0)]+' '+Math.abs(v),
go=(i,msg=clock(i*5))=>`<button class="goto" data-i="${i}">${msg}</button>`,
q=(el,h,rows,cl='')=>put(el,`<div class="scroller ${cl}"><table><thead><tr>${h.map(c=>`<th>${c}</th>`).join('')}</tr></thead><tbody>${rows.map((row,i)=>`<tr data-r="${i}">${row.map(v=>`<td>${v??'—'}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`),
meter=(v)=>`<div class="meter"><i style="background:${colors[+(v<0)]};width:${Math.abs(v)/2}%;left:${v>=0?50-v/2:50}%"></i><em></em></div>`;
const signedFields=['综合局势',...d.dims,'蓝临场发挥','红临场发挥','蓝终局威胁度','红终局威胁度'];
const phase=['常态','临近','争夺','推进'];
let axis=0,g,index=0,pos=0,tab=0,ready=false,running=null,focus=0,W=0,X,L,visibleEvents=[],active=-1;
const sideVal=(s,key,i=pos)=>g.facts[s][i][key];
const sameColor=(s,k)=>tc(k,s);
const flag=(el,k)=>[...$(el).children].forEach((b,i)=>{b.classList.toggle('active',i===k);b.setAttribute('aria-pressed',String(i===k))});
function send(){if(ready&&g)$('hud').contentWindow.postMessage({view:'storm-score',values:g.f[pos],instant:true},location.origin)}
$('hud').onload=()=>{ready=true;send()};
$('hud').src='/situation/widget';
function renderChart(){
 W=Math.round($('chart').clientWidth);if(!W||!g)return;
 L=W<450?72:95;const width=W-L-10;X=i=>L+width*i/Math.max(1,g.f.length-1);
 const yt=(r,n)=>r===0?36-n*.30:76*r+62-n*.53;
 let h=`<defs><clipPath id="cb"><rect x="${L}" y="2" width="${width}" height="67"/></clipPath></defs>`;
 const step=W<430?60:36;
 for(let i=0;i<g.f.length;i+=step){
  h+=`<path d="M${X(i)} 6V218" stroke="#27364c" stroke-dasharray="2 3"/>`;
  if(X(i)<W-21)h+=`<text x="${X(i)}" y="238" text-anchor="middle">${clock(i*5)}</text>`;
 }
 for(const [r,name]of [$('metric').value,'临场发挥','终局威胁度'].entries()){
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
 put('svg',`<svg viewBox="0 0 ${W} 246" aria-label="拖动定位到任一时点">${h}</svg>`);paintCursor();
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
 const f=g.f[i];put('hover',`<b>${clock(5*i)}</b>　${$('metric').value}　${lead(f[axis])}<br>临场发挥　${tc(f[6],0)} / ${tc(f[7],1)}<br>终局威胁　${tc(f[8],0)} / ${tc(f[9],1)}`);
 $('hover').style.left=Math.max(0,Math.min(W-192,mx>W*.55?mx-200:mx+10))+'px';$('hover').style.display='block';
 return i
}
let drag=false;
$('chart').onpointerdown=e=>{drag=true;stop();$('chart').setPointerCapture(e.pointerId);seek(locate(e))};
$('chart').onpointermove=e=>{let i=locate(e);if(drag)seek(i)};
$('chart').onpointerleave=()=>$('hover').style.display='none';
$('chart').onpointerup=$('chart').onpointercancel=()=>{drag=false;$('hover').style.display='none'};
function lr(el,items){
 q(el,['指标',tc('蓝方',0),tc('红方',1)],items.map(([name,fn])=>[name,...[0,1].map(i=>tc(fn(i),i))]))
}
function inspect(){
 const f=g.f[pos],r=(i,k)=>sideVal(i,k);
 put('score',lead(f[0]));
 q('dim',['维度','分数','蓝 ← 0 → 红'],d.dims.map((x,k)=>[x,signed(f[k+1]),meter(f[k+1])]));
 txt('dimNote','正值偏蓝，负值偏红。');
 let tower=g.map==='末日塔';
 txt('phase','机制阶段 · '+phase[g.phases[pos]]);
 const pts=[['队伍等级',i=>r(i,'lv')+' 级'],['存活人数',i=>r(i,'alive')+' / 5'],['预计最晚复活',i=>r(i,'alive')===5?'全员在场':r(i,'lastReturn')?fmt(r(i,'lastReturn'),0)+' 秒':'待确认'],
 ...(tower?[['已知祭坛与首领计数',i=>r(i,'knownChip')],['六塔持续',i=>r(i,'sixSec')+' 秒']]:[['已失外堡 / 内堡',i=>r(i,'fortLoss')+' / '+r(i,'keepLoss')],['敌方防线缺口',i=>r(i,'opening')?'有':'未观测']]),
 ['雇佣单位 / 首领',i=>r(i,'merc')+' / '+r(i,'boss')],['推进迹象',i=>r(i,'wave')?'有':'未观测']];
 lr('facts',pts);
 const closed=g.logs.filter(o=>o.done&&o.stop<=pos).at(-1),waiting=g.logs.find(o=>o.idx<=pos&&o.stop>pos);
 txt('paidAt',closed?'最近结算 '+clock(5*(closed.stop)):'尚未结算');
 if(closed)lr('recent',[['预计收益',i=>fmt(closed.est[i])],['实际收益',i=>fmt(closed.gain[i])],['高于 / 低于预期',i=>fmt(closed.gain[i]-closed.est[i])],['防守修正',i=>fmt(closed.defence[i])],['当前发挥',i=>closed.grade[i]]]);
 else put('recent','<p class="explain">第一段机会结算后开始计分。</p>');
 put('upcoming',waiting?'正在观察 '+go(waiting.idx)+' 开始的'+d.reason[waiting.reason]+'，本段结束后更新。':'等待下一个机会。');

 const timeText=x=>x==null?'—':(x>=60?'≥60':Number(x.toFixed(1)))+' 秒';
 lr('threat',[
  ['预测时长',i=>'45 秒'],
  [tower?'预计出现打击信号':'预计接近核心',i=>r(i,'eta15')===0?'已观测':timeText(r(i,'eta15'))],
  ['人数领先还可保持',i=>timeText(r(i,'advSpan15'))],
  ['推进后人数优势余量',i=>r(i,'advSpan15')<=0?'—':(r(i,'spare15')>0?'+':'')+timeText(r(i,'spare15'))],
  ['对方恢复到 3 / 4 人',i=>['recover3','recover4'].map(k=>r(i,k)===0?'已到':timeText(r(i,k))).join(' / ')],
  ['终局威胁度',i=>f[8+i]]
 ]);
 txt('threatNote','负余量表示人数领先可能在推进到位前结束。');

}
function renderLedger(){
 q('ledger',['机会','起点','结算点','蓝预期','蓝实际','蓝发挥','红预期','红实际','红发挥'],g.logs.map((o,k)=>[d.reason[o.reason],go(o.idx),o.done?go(o.stop):g.ended?'终局截断':'观察中',...[0,1].flatMap(s=>[fmt(o.est[s]),fmt(o.gain?.[s]),tc(o.grade[s],s)])]));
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
  txt('settleinfo',o.done?'共 '+(end-t)+' 秒，起点的事件归上一段':g.ended?'终局截断不计分':'本段尚未结算');
  const events=g.ev.filter(([ts,s,k,v,a])=>a>=0&&ts>t&&ts<=end);
  const rows=events.map(([ts,s,k,v,a,n])=>[htmlTime(ts),g.labels[k]+(n?' · '+n:''),d.account[a],...[0,1].map(i=>s===i?tc(fmt(v,4),i):'—')]);
  if(!rows.length)rows.push(['—','本段没有计分事件','—','—','—']);
  if(o.done)rows.push(['','合计','',...o.gain.map((v,i)=>tc(fmt(v,4),i))]);
  q('earned',['时间','事件','计分项','蓝方收益','红方收益'],rows);
  const detail=document.createElement('div');detail.id='breakdown';$('earned').appendChild(detail);
  q('breakdown',['分项','蓝预期','蓝实际','蓝差额 / 修正','蓝近期分','红预期','红实际','红差额 / 修正','红近期分'],
    [...d.account,'防守'].map((x,k)=>[x,...[0,1].flatMap(s=>[
      k===2?'—':fmt(o.expected[s][k],3),k===2?'—':fmt(o.actual?.[s][k],3),
      o.done?tc(fmt(k===2?o.defence[s]:o.actual[s][k]-o.expected[s][k],3),s):'—',tc(o.parts[s][k],s)])]));
  $('earned').insertAdjacentHTML('beforeend','<p class="explain">争夺和兑现合计为实际收益。防守看对方比预期多拿或少拿了多少，只修正发挥分。近期分以 50 为参照，越近的结算影响越大。</p>');
}
function renderEvents(){
 const s=$('side').selectedIndex-1,k=Number($('kind').value);
 visibleEvents=g.ev.filter(v=>(k===-1||k===v[2])&&(s===-1||v[1]===s));
 q('events',['比赛时间','队伍','事件','计分项','单次收益','首次可见时点'],visibleEvents.map(([t,i,l,v,a,n])=>{
   const u=Math.ceil(t/5),last=u>=g.f.length;
   return [last||l===8?htmlTime(t):go(u,htmlTime(t)),tc(T[i],i),g.labels[l]+(n?' · '+n:''),d.account[a]??'—',a>=0?fmt(v,4):'—',l===8?'终局标记':last?(g.ended?'末帧之后':'待下一时点'):clock(u*5)]
 }));
 $('events').insertAdjacentHTML('beforeend',`<p class="explain">共 ${visibleEvents.length} 条。单次收益按事件发生时的局面计算，终局截断的部分不计入发挥。</p>`);
}
function frameList(){
 txt('nFrames',g.f.length+' 个时点');q('frames',['比赛时间','综合',...d.dims,'蓝发挥','红发挥','蓝威胁','红威胁'],g.f.map((f,i)=>[go(i),...f.slice(0,6).map(v=>signed(v)),...f.slice(6).map((v,i)=>tc(v,i%2))]));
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
 clearInterval(running);running=null;txt('play','播放')
}
function start(){
 if(pos===g.f.length-1)seek(0);
 txt('play','暂停');running=setInterval(()=>{seek(pos+1);if(pos===g.f.length-1)stop()},5000/parseInt($('speed').value))
}

let following=true,incoming=false,finished=false;
function syncButton(){
 txt('follow',finished?'跳到末帧':following?'跟随实时':'回到实时');
 $('follow').classList.toggle('active',following&&!finished);
 txt('liveTag',clock(pos*5)+'　/　'+(finished?'回看':following?'同步':'回看'));
}
$('follow').onclick=()=>{if(!g)return;stop();following=true;seek(g.f.length-1,true)};
function apply(newData,fresh){
 incoming=true;
 try{
 if(fresh){stop();following=true;focus=0;$('side').selectedIndex=0;put('earned','');txt('outcomeTitle','');txt('settleinfo','')}
 Object.assign(d,newData);g=d.games[0];
 const last=g.f.length-1;
 pos=following?last:Math.min(pos,last);
 $('wait').hidden=true;$('replay').hidden=false;
 txt('name',g.map);put('meta',(review?(g.ended?'时长 ':'记录至 '):'已读至 ')+clock(g.end)+(g.win==null?'':'　·　'+tc(T[g.win]+'胜',g.win)));
 $('seek').max=last;txt('total','/ '+clock(last*5));
 let filter=fresh?'-1':$('kind').value;
 put('kind','<option value="-1">全部事件</option>'+g.labels.map((label,k)=>g.ev.some(e=>e[2]===k)?'<option value="'+k+'">'+label+'</option>':'').join(''));
 $('kind').value=filter;if($('kind').selectedIndex<0)$('kind').selectedIndex=0;
 const peak=(fn)=>g.f.reduce((a,b,i,all)=>fn(b)>fn(all[a])?i:a,0);
 put('jump','<option value="">跳转关键时刻</option>'+[['蓝方优势最高',peak(f=>f[0])],['红方优势最高',peak(f=>-f[0])],['蓝方威胁最高',peak(f=>f[8])],['红方威胁最高',peak(f=>f[9])],['第一笔结算',g.logs[0]?.stop],['最近一分钟',Math.max(0,last-12)]].filter(([n,i])=>n!=='第一笔结算'||g.logs[0]?.done).map(([n,i])=>`<option value="${i}">${n} ${clock(5*i)}</option>`).join(''));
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
 const fields=['时间',...signedFields,'机制阶段'];
 const rows=g.f.map((r,i)=>[clock(i*5),...r,phase[g.phases[i]]]);
 exportCsv(g.key+'-全量时点',[fields,...rows]);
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
$('eventExport').onclick=()=>exportCsv(g.key+'-整局事件',[['比赛秒','队伍','事件','说明','计分项','单次收益','结算状态'],...g.ev.map(([t,s,k,v,a,n])=>[t,T[s],g.labels[k],n,d.account[a]??'',a<0?null:v,a<0?'仅标记':g.logs.find(o=>t>5*o.idx&&t<=5*o.stop)?.done?'已结算':g.ended?'终局截断':'观察中'])]);
$('payExport').onclick=()=>exportCsv(g.key+'-机会结算',[['起点','机会','结束','时长秒','结束原因','蓝预期','红预期','蓝实际','红实际','蓝发挥','红发挥',...T.flatMap(s=>['预期争夺','实际争夺','预期兑现','实际兑现','防守修正','近期争夺','近期兑现','近期防守'].map(x=>s+x))],
 ...g.logs.map(o=>{const t=o.done?o.stop*5:g.end;return [clock(o.idx*5),d.reason[o.reason],clock(t),t-o.idx*5,o.why,...o.est,...(o.gain||[null,null]),...o.grade,...[0,1].flatMap(s=>[o.expected[s][0],o.actual?.[s][0],o.expected[s][1],o.actual?.[s][1],o.defence?.[s],...o.parts[s]])]})]);
new ResizeObserver(()=>{if(!$('replay').hidden&&Math.abs($('chart').clientWidth-W)>=1)renderChart()}).observe($('chart'));

const replayRoute=/^\/game\/([a-f0-9]{24})\/analysis$/.exec(location.pathname);
const review=!!replayRoute;
function lost(){txt('status','连接中断 · 保留上次数据');txt('waiting','等待本机服务重新连接');if(g)txt('liveTag',clock(pos*5)+'　/　已断开');seen=''}
async function receive(s){
 const fresh=session!==s.id;
 const closing=s.state==='ended'||s.state==='closed';
 if(fresh){stop();g=null;$('replay').hidden=true;$('wait').hidden=false;seen=''}
 if(!s.frame){txt('waiting',s.label);txt('prompt',s.state==='off'?'在风暴小本本的「局势直播」中开启。':'收到开门后的首批事件，走势和明细会自动显示。');txt('status',s.state==='off'?'已关闭':'监控中');return}
 if(s.rev!==seen){
   const payload=await getJSON('/situation/data?v='+encodeURIComponent(s.rev));
   if(payload.rev!==s.rev)return;
   finished=closing;apply(payload,fresh);seen=s.rev;session=s.id;
 }
 txt('status',badge(s));finished=closing;syncButton()
}
async function reviewGame(){
 document.title='风暴小本本 · 赛后回看';
 $('smallLink').hidden=true;
 $('follow').hidden=true;
 document.querySelector('footer').textContent='赛后回看　·　每 5 秒一个时点';
 txt('waiting','正在分析该局');
 txt('prompt','读取录像中的局势和事件…');
 txt('status','赛后回看');
 try{
  const res=await fetch('/game/'+replayRoute[1]+'/scores',{cache:'no-store'});
  if(!res.ok)throw Error();
  const p=await res.json();
  if(p.error){txt('waiting',p.error);txt('prompt',p.hint||'');return}
  finished=true;apply(p,true);$('follow').hidden=false;
  txt('status','赛后回看　·　'+p.date);
  const sec=Number(new URLSearchParams(location.search).get('sec')||0);
  seek(Number.isFinite(sec)?Math.floor(sec/5):0,true);
 }catch(e){txt('waiting','无法打开回看');txt('prompt','请确认风暴小本本仍在运行，刷新页面重试。')}
}
if(review)reviewGame();else listen();
