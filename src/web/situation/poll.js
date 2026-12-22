var tr=window.tr||Object.assign(x=>x,{status:x=>x});

const getJSON=async url=>{const ac=new AbortController(),timeout=setTimeout(()=>ac.abort(),3500);try{const r=await fetch(url,{cache:'no-store',signal:ac.signal});if(!r.ok)throw Error(r.status);return await r.json()}finally{clearTimeout(timeout)}};
let seen='',session='',ok=0;
const age=s=>Math.max(0,Math.floor(Date.now()/1000-s.updated));
const stale=s=>s.state==='live'&&age(s)>=40;
const badge=s=>s.state==='live'?(stale(s)?(tr("等待写入 ·")+" "):'')+age(s)+(" "+tr("秒前更新")):tr.status(s.label);
async function listen(){
 try{const s=await getJSON('/situation/state');await receive(s);ok=Date.now()}
 catch(e){if(!ok||Date.now()-ok>4000)lost()}
 finally{setTimeout(listen,600)}
}
