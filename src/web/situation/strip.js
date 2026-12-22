'use strict';

// The strip consumes the same blue/red frame as the classic board. The server
// supplies expiry times so reloading a source cannot restart an old highlight.
const StormStrip=(()=>{
  const {$,team,name,color,reduced}=StormBoard;
  const period=3000;
  const strip=$('strip'),label=$('stripLabel'),ticks=$('stripTicks');
  let timer,previous='';
  function stop(){
    clearTimeout(timer);
    previous='';
  }
  function graphic(tag,attrs,text=''){
    const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
    for(const [key,value] of Object.entries(attrs))el.setAttribute(key,value);
    el.textContent=text;
    $('stripChange').append(el);
  }
  function change(event,i,side){
    const d=event.after[side]-event.before[side];
    const trend=event.kind==='threat';
    const movement=d===0?'–':(d>0?'↑':'↓')+Math.abs(d);
    const x=i?241:111,y=trend?21:25;
    if(d){
      const arrowX=x-String(Math.abs(d)).length*4;
      graphic('path',{d:'M0 5V-5M-4-1L0-5 4-1',fill:'none',stroke:color[side],
        'stroke-width':1.8,'stroke-linecap':'round','stroke-linejoin':'round',
        transform:'translate('+arrowX+' '+(y-5)+') scale(1 '+(d>0?1:-1)+')'});
    }
    graphic('text',{x:d?x+6:x,y,class:'delta '+(d?team[side]:'flat')},d?Math.abs(d):'–');
    if(trend){
      const points=event.trend.map(pair=>pair[side]);
      const left=i?224:49,width=79;
      const valid=points.filter(Number.isFinite);
      const low=Math.min(...valid),span=Math.max(25,Math.max(...valid)-low);
      // Both charts read from past to present, even when the teams swap.
      let path='',last=null;
      points.forEach((v,k)=>{
        if(!Number.isFinite(v)){last=null;return}
        const x=left+width*k/Math.max(1,points.length-1),y=35-(v-low)*10/span;
        path+=(last?'L':'M')+x+' '+y;
        last={cx:x,cy:y};
      });
      graphic('path',{d:'M'+left+' 35h'+width,stroke:'#304259'});
      graphic('path',{d:path,stroke:color[side],class:'trail'});
      if(last)graphic('circle',{...last,r:2,fill:color[side]});
    }
    return movement;
  }
  function draw(title,blueRight,values,index,count,winner=null,stale=false,event=null){
    strip.toggleAttribute('data-stale',stale);
    strip.dataset.kind=event?.kind||'';
    $('stripChange').replaceChildren();
    const parts=[title];
    for(let i=0;i<2;i++){
      const side=blueRight?1-i:i,won=winner===side;
      const club=$('stripTeam'+i),score=$('stripScore'+i);
      $('stripEdge'+i).setAttribute('class',team[side]);
      club.setAttribute('class','side '+team[side]+(won?' winner':''));
      club.textContent=name[side]+(won?(tr.en?' ✓':tr("胜")):'');
      score.setAttribute('class','score '+team[side]);
      const x=event?69:83;
      score.setAttribute('x',i?352-x:x);
      score.setAttribute('y',event?.kind==='threat'?22:event?27:28);
      score.textContent=values[side];
      parts.push(club.textContent+' '+score.textContent+(event?' '+change(event,i,side):''));
    }
    label.textContent=title;
    label.setAttribute('y',count>1?24:25);
    strip.setAttribute('aria-label',parts.join(' · '));
    ticks.replaceChildren();
    if(count>1){
      for(let j=0;j<count;j++){
        const bar=document.createElementNS('http://www.w3.org/2000/svg','rect');
        bar.setAttribute('x',176-count*6+j*12+1);
        bar.setAttribute('y',31);bar.setAttribute('width',10);bar.setAttribute('height',2);
        if(j===index)bar.setAttribute('class','active');
        ticks.append(bar);
      }
    }
    if(previous && previous!==title && !reduced.matches){
      $('stripData').animate([{opacity:.2,transform:'translateY(4px)'},{opacity:1,transform:'none'}],
        {duration:220,easing:'ease-out'});
    }
    previous=title;
  }
  function notice(text,blueRight,stale=false){
    stop();
    draw(text,blueRight,['',''],0,0,null,stale);
  }
  function scores(frame,col){
    if(col>=6)return [frame[col]??'–',frame[col+1]??'–'];
    const v=frame[col];
    if(!v)return ['0','0'];
    return v>0?['+'+v,'']:['','+'+(-v)];
  }
  function live(frame,blueRight,events=[]){
    clearTimeout(timer);
    function tick(){
      const now=Date.now();
      const event=events.find(e=>e.until*1000>now);
      if(event){
        const values=event.after.map(v=>v+(event.kind==='threat'?'%':''));
        draw(METRICS[event.kind][0],blueRight,values,0,0,null,false,event);
        timer=setTimeout(tick,Math.ceil(event.until*1000-now));
        return;
      }
      draw(METRICS.overall[0],blueRight,scores(frame,0),0,0);
      // A centered meter preserves the direction and magnitude at a glance.
      const width=Math.abs(frame[0])*.56;
      const side=+(frame[0]<0);
      graphic('rect',{x:120,y:31,width:112,height:3,rx:1.5,fill:'#35485f'});
      graphic('rect',{x:Boolean(side)!==blueRight?176:176-width,y:31,width,height:3,rx:1.5,fill:color[side]});
      graphic('path',{d:'M176 30v5',stroke:'#dce7ef'});
    }
    tick();
  }
  function recap(game,metrics,start,duration){
    const frame=game.f[game.f.length-1];
    const cycles=Math.max(1,Math.round(duration/(period*metrics.length)));
    const ms=duration/(cycles*metrics.length);
    clearTimeout(timer);
    function tick(){
      const elapsed=Math.max(0,Date.now()-start);
      const index=Math.floor(elapsed/ms)%metrics.length;
      const [title,col]=METRICS[metrics[index]];
      draw(title,game.blueRight,scores(frame,col),index,metrics.length,game.win);
      if(metrics.length>1)timer=setTimeout(tick,Math.ceil(ms-elapsed%ms));
    }
    tick();
  }
  return {stop,notice,live,recap};
})();
