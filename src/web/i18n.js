'use strict';

// Only translate known UI strings. Player names, notes, chat and file paths
// must never be passed through a DOM observer or a global search/replace.
function initializeLanguage({language,strings}){
  const english=language==='en';
  const tr=key=>Object.hasOwn(strings,key)?strings[key]:key;
  tr.language=language;
  tr.en=english;
  tr.status=value=>{
    if(!english||typeof value!=='string'||tr(value)!==value)return tr(value);
    if(value.startsWith('ValueError: '))return tr(value.slice(12));
    for(const prefix of ['已入库 ·','已自动导入 ·','已识别本局 ·','等待录像可读取，将重试 ·','赛后更新异常 ·','大厅暂时无法解析 ·','局势监控重试']){
      if(!value.startsWith(prefix))continue;
      let rest=value.slice(prefix.length).trimStart();
      if(prefix==='已入库 ·')rest=rest.replace(/^[^·]+?(?= · )/,tr);
      if(prefix==='大厅暂时无法解析 ·'||prefix==='赛后更新异常 ·')rest=tr(rest);
      return tr(prefix)+' '+rest;
    }
    return value.replace(/^(.+) (· 等待开门|· 等待完整事件)$/,(_,map,state)=>tr(map)+' '+tr(state))
      .replace(/^GitHub 返回 HTTP (\d+)，请稍后重试$/,'GitHub returned HTTP $1. Try again later.')
      .replace(/^GitHub 最新正式版是 (.+)，低于本机 v(.+)，已保留当前版本。$/,'The latest GitHub release ($1) is older than your version (v$2). Keeping the current version.');
  };
  window.tr=tr;
  document.documentElement.lang=language;
  if(english){
    // Run once, on the static HTML, before any local data is rendered.
    const walker=document.createTreeWalker(document,NodeFilter.SHOW_TEXT);
    for(let node;node=walker.nextNode();){
      if(node.parentElement?.matches('script,style'))continue;
      const key=node.data.trim();
      if(key&&tr(key)!==key)node.data=node.data.replace(key,()=>tr(key));
    }
    for(const attr of ['title','aria-label','placeholder','alt']){
      for(const node of document.querySelectorAll('['+attr+']'))node.setAttribute(attr,tr(node.getAttribute(attr)));
    }
  }
  // OBS has its own browser profile. A server preference also reaches it
  // when localStorage isn't shared with the main window.
  if(location.pathname!=='/'&&window===window.top){
    setInterval(async()=>{
      try{
        const r=await fetch('/language',{cache:'no-store'});
        if(r.ok&&await r.json()!==language){
          window.dispatchEvent(new Event('languagechange'));
          location.reload();
        }
      }catch{}
    },3000);
  }
}
