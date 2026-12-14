'use strict';

// Panoramas are drawn once per map. Only foreground effects run during the opening.
const BattleScenes=(()=>{
  const themes={
    '诅咒谷':          ['hollow',  '#9c82ff','#55e8ff','#ff92ce','#191332','#614294','#e19bcc'],
    '巨龙镇':          ['shire',   '#ffd18a','#70efd2','#ffad75','#101e35','#2a6479','#ffb26f'],
    '永恒战场':        ['eternity','#ffdeb4','#9de9ff','#ff8559','#201b37','#70437a','#e89761'],
    '蛛后墓':          ['tomb',    '#d293ff','#74eaff','#ff95bc','#21152c','#774177','#bd7045'],
    '恐魔园':          ['garden',  '#ec84ff','#72ffcf','#ff91da','#101c27','#245856','#d06cba'],
    '炼狱圣坛':        ['inferno', '#ff9452','#ffd373','#ff7c80','#261326','#80273d','#ff7132'],
    '末日塔':          ['towers',  '#d3aeff','#9bbcff','#ff92b9','#0d122e','#413387','#af6fd0'],
    '奥特兰克战道':    ['pass',    '#9eeeff','#81eaff','#ffb198','#0c1e3b','#387aa5','#ffcdba'],
    '沃斯卡娅铸造厂':  ['foundry', '#ff9571','#80dcff','#ff8d78','#132238','#465878','#eb775b'],
    '天空殿':          ['temple',  '#ffd66f','#6df4e5','#ffb36d','#172645','#248999','#ffd17d'],
    '布莱克西斯禁区':  ['holdout', '#94a9ff','#64e4ff','#ed8bff','#0d1530','#263b81','#9669c5'],
    '失落洞窟':        ['cavern',  '#c586ff','#91ecff','#ed9bff','#12152f','#4b2e7f','#7072e2'],
    '白银城':          ['silver',  '#ffe5ab','#a1efff','#ffd292','#192544','#708fca','#ffe3a9'],
    '工业园区':        ['district','#a4e3ff','#80eeff','#ffae91','#131934','#596dae','#ed9460'],
    '布莱克西斯前哨':  ['outpost', '#67d4ff','#60ecff','#ff91b5','#070e2b','#162c5b','#207999'],
    '花村寺':          ['hanamura','#ffb0cf','#8ce4ff','#ff9bbb','#301733','#aa4670','#ffba8f'],
    '弹头枢纽站':      ['junction','#c5f77c','#b5f797','#ffae68','#222837','#69674b','#f39850'],
    '黑心湾':          ['bay',     '#ffd482','#60edf0','#ffc073','#051526','#115371','#68bbbf'],
    '鬼灵矿':          ['mines',   '#67fdda','#62ffdd','#ffae79','#081920','#115451','#3e927b'],
    '检查点：花村':    ['festival','#ff7d72','#9ad8ff','#ff857f','#100f2f','#37265b','#e24864'],
    '沙盒（诅咒谷）':  ['spectral','#9c82ff','#55e8ff','#ff92ce','#191332','#614294','#e19bcc'],
    '沙盒（沃斯卡娅铸造厂）':['draft','#ff9571','#80dcff','#ff8d78','#132238','#465878','#eb775b']
  };
  const fallback=['nexus','#99a4ff','#64ecff','#ff829d','#101634','#333f92','#9c5ebe'];
  const bannerHeights={
    hollow:227, spectral:227, shire:193, eternity:231, tomb:164, garden:224,
    inferno:203, towers:226, pass:264, foundry:243, draft:243, temple:180,
    holdout:296, cavern:235, silver:225, district:312, outpost:237, hanamura:175,
    junction:245, bay:221, mines:246, festival:175
  };
  const TAU=2*Math.PI, {sin,cos}=Math;
  const clamp=v=>Math.min(1,Math.max(0,v));
  const random=i=>{
    const v=sin(i*23.61+5.4)*3719.418;
    return v-Math.floor(v);
  };
  const ink='#080e1d';
  let ctx, theme;
  function shape(path,fill,stroke,width=1){
    if(fill){ctx.fillStyle=fill;ctx.fill(path);}
    if(stroke){ctx.lineWidth=width;ctx.strokeStyle=stroke;ctx.stroke(path);}
  }
  function polygon(points,fill,stroke,width){
    const p=new Path2D();
    for(let i=0;i<points.length;i+=2)p.lineTo(points[i],points[i+1]);
    p.closePath();
    shape(p,fill,stroke,width);
  }
  function path(d,fill,stroke,width){shape(new Path2D(d),fill,stroke,width);}
  function place(x,y,scale,draw,angle=0){
    ctx.save();
    ctx.translate(x,y);
    ctx.scale(scale,scale);
    ctx.rotate(angle);
    draw();
    ctx.restore();
  }
  function rect(x,y,w,h,color){
    ctx.fillStyle=color;
    ctx.fillRect(x,y,w,h);
  }
  function line(x,y,u,v,color,width=1){
    ctx.beginPath();
    ctx.moveTo(x,y);
    ctx.lineTo(u,v);
    ctx.lineWidth=width;
    ctx.strokeStyle=color;
    ctx.stroke();
  }
  function ellipse(x,y,rx,ry,fill,stroke,width){
    const p=new Path2D();
    p.ellipse(x,y,rx,ry,0,0,TAU);
    shape(p,fill,stroke,width);
  }
  function circle(x,y,r,fill,stroke,width){ellipse(x,y,r,r,fill,stroke,width);}
  function gradient(x,y,u,v,...colors){
    const g=ctx.createLinearGradient(x,y,u,v);
    colors.forEach((c,i)=>g.addColorStop(i/(colors.length-1),c));
    return g;
  }
  function halo(x,y,r,c,a=1){
    const g=ctx.createRadialGradient(x,y,0,x,y,r);
    g.addColorStop(0,c);
    g.addColorStop(.4,c+'69');
    g.addColorStop(1,c+'00');
    ctx.save();
    ctx.globalAlpha*=a;
    rect(x-r,y-r,r*2,r*2,g);
    ctx.restore();
  }
  function moon(x,y,r,color){
    halo(x,y,r*2.7,color,.48);
    circle(x,y,r,gradient(x,y-r,x,y+r,'#fffef7',color));
    circle(x,y,r+7,null,color+'66',1.5);
    circle(x,y,r+14,null,color+'33');
  }
  function stars(n){
    for(let i=0;i<n;i++){
      const x=1280*random(i),y=360*random(i+901);
      circle(x,y,.3+1.3*random(i+83),'#ddedff9a');
      if(i%16===0){
        line(x-4,y,x+4,y,'#f8fcffb0');
        line(x,y-5,x,y+5,'#f8fcffb0');
      }
    }
  }
  function hills(y,height,step,color,seed,snow=false){
    const points=[-10,540];
    for(let x=-5,i=0;x<1400;x+=step,i++){
      const peak=y-random(seed+i)*height;
      points.push(x,peak);
    }
    points.push(1430,540);
    polygon(points,color);
    if(!snow)return;
    for(let i=4;i<points.length-4;i+=2){
      const x=points[i],top=points[i+1];
      if(top>=points[i-1]||top>=points[i+3])continue;
      const a=(points[i-1]-top)*.46,b=(points[i+3]-top)*.46;
      polygon([x-step*.46,top+a,x,top,x+step*.46,top+b,x+8,top+b*.66,x-6,top+a,x-12,top+a*.6],'#d2efffee');
    }
  }
  function pine(x,y,h,color){
    rect(x-h*.028,y-h,h*.056,h,color);
    for(let k=0;k<4;k++){
      const w=h*(.085+k*.034),b=y-h*(.53-k*.16);
      polygon([x,b-h*.48,x-w,b,x,b-h*.08,x+w,b],color);
    }
  }
  function forest(y,h,c,n=45){
    for(let i=0;i<n;i++)pine(i*1300/n,y+random(i)*24,h*(.28+random(i+15)),c);
  }
  function crag(y,depth,color,seed){
    const pts=[-10,y];
    for(let i=0;i<21;i++){
      const tip=depth*(.14+random(seed+i))*(.3+Math.abs(i-10)/11);
      pts.push(i*64,y+tip*.36,i*64+22,y+tip,i*64+57,y+tip*.24);
    }
    polygon([...pts,1340,y],color);
  }
  function branch(x,y,scale,mirror){
    place(x,y,scale,()=>{
      ctx.scale(mirror,1);
      path('M0 0 L35 -98 L24 -156 L70 -225 L57 -274 L78 -365 L82 -270 L108 -226 L151 -245 L210 -307 L265 -300 L215 -290 L165 -228 L106 -201 L68 -146 L90 -95 L78 0 Z',ink);
      path('M75 -204 L30 -231 L4 -325 L-20 -341 L14 -333 L45 -243 L84 -242 M142 -228 L158 -286 L136 -346 L170 -295 L170 -247 M180 -252 L242 -222 L298 -256 L252 -211 L219 -216 Z',ink);
    });
  }
  function gothic(x,y,s,lit){
    place(x,y,s,()=>{
      rect(-41,-172,82,184,ink);
      polygon([-59,-163,-34,-203,0,-328,36,-201,59,-163],ink);
      for(const dir of [-1,1]){
        const x=dir*51;
        rect(x-11,-126,22,137,ink);
        polygon([x-18,-124,x,-238,x+18,-124],ink);
        line(x,-240,x,-265,ink,3);
      }
      rect(-51,-166,102,8,'#2f2548');
      for(let col=-1;col<=1;col++)for(let k=0;k<2;k++){
        const x=col*19,y=k*49-120;
        polygon([x-4,y+14,x-4,y-6,x,y-15,x+4,y-6,x+4,y+14],lit);
      }
      circle(0,-190,10,lit);
      line(0,-200,0,-180,ink,2);
      line(-10,-190,10,-190,ink,2);
    });
  }
  function fortress(x,y,s){
    place(x,y,s,()=>{
      for(let i=0;i<6;i++){
        const x=-125+48*i;
        const h=[135,90,227,130,170,94][i];
        rect(x-21,-h,42,h+35,'#172336');
        rect(x-21,-h,10,h,'#283d50');
        polygon([x-29,-h,x,-h-81,x+30,-h],'#132038');
        line(x,-h-81,x,-h-119,ink,2);
        polygon([x,-h-118,x+38,-h-107,x+10,-h-98,x,-h-98],'#ef7849');
        for(let k=0;k<3;k++)rect(x-4,-h+20+k*24,6,12,theme.accent);
      }
    });
  }
  function city(x,y,scale){
    place(x,y,scale,()=>{
      for(let i=-4;i<=4;i++){
        const h=110+random(5+i)*120+(i===0?80:0);
        const x=i*38;
        rect(x-20,-h,40,h+44,'#262d52');
        rect(x-20,-h,13,h+5,'#53638d');
        ellipse(x,-h,20,28,'#e7b96f');
        polygon([x-15,-h-17,x,-h-78,x+15,-h-17],'#ffe8af');
        for(let a=0;a<3;a++)rect(x-12+a*10,-h+25,4,h-40,'#ffe6a885');
      }
      for(let n=-1;n<=1;n++){
        const x=n*105;
        ellipse(x,-20,57,117,'#99aecb',theme.accent,4);
        ellipse(x,-14,43,96,'#19203b');
      }
    });
  }
  function torii(x,y,s){
    place(x,y,s,()=>{
      for(const side of [-1,1]){
        const px=side*106;
        rect(px-12,-251,24,268,'#691b2a');
        rect(px-7,-220,6,227,'#eb6148');
        rect(px-17,-36,34,53,ink);
      }
      path('M-192 -266 Q0 -234 192 -266 L169 -235 Q0 -222 -169 -235Z','#b43133');
      path('M-192 -267 Q0 -238 192 -267 L182 -252 Q0 -228 -182 -252Z',ink);
      rect(-153,-199,306,16,'#a13232');
      rect(-16,-232,32,45,ink);
      rect(-9,-223,18,26,'#ffca76');
      path('M-109 -184 Q0 -130 109 -184',null,'#ffdba6',3);
      for(let n=-3;n<=3;n++){
        const y=-157-n*n*2;
        polygon([n*24,y,n*24+8,y+3,n*24-1,y+19,n*24-6,y+12],'#fff6dc');
      }
    });
  }
  function pagoda(x,y,s){
    place(x,y,s,()=>{
      line(0,-230,0,-350,ink,4);
      for(let i=0;i<4;i++){
        const w=115-i*16,level=-i*64;
        rect(-w*.59,level-49,w*1.18,68,'#351a31');
        for(let j=-2;j<=2;j++)rect(j*w*.21-6,level-27,12,18,'#ffac60');
        place(0,level-46,1,()=>{
          ctx.scale(w/115,1);
          path('M-120 -14 Q-60 9 0 -60 Q60 9 120 -14 L109 2 Q0 26 -109 2Z',ink,'#f3a36b',1.4);
        });
      }
    });
  }
  function blossoms(x,y,s){
    place(x,y,s,()=>{
      for(let i=0;i<105;i++){
        const x=(random(i)-.5)*350,y=(random(i+655)-.5)*130+30*sin(x/45);
        circle(x,y,5+random(i+3)*20,['#902f59','#ea7198','#ffc0c9','#ce4e7a'][i%4]);
      }
    });
  }
  function crystal(x,y,r,color){
    place(x,y,r,()=>{
      polygon([-21,-69,0,-116,22,-70,15,-16,0,0,-18,-12],gradient(-19,-59,22,-59,ink,color,'#494580'));
      polygon([0,-116,5,-53,-20,-69],'#ffffff9c');
      polygon([6,-52,22,-69,15,-16,0,0],'#0a143f99');
      line(0,-116,22,-69,'#ffffffbb',1);
      line(-21,-69,0,-116,color,2);
    },.5*sin(x));
  }
  function bloom(x,y,s){
    place(x,y,s,()=>{
      path('M-5 125 Q45 47 -4 0 M-5 97 Q-85 42 -46 -51',null,'#163638',12);
      for(let i=0;i<8;i++){
        place(0,0,1,()=>{
          path('M0 0 Q-35 -26 -22 -61 L-10 -49 L0 -95 Q37 -43 0 0Z',gradient(0,0,0,-95,'#131a37','#572f92','#c878ec'),'#ff98dc',1);
        },i*TAU/8);
      }
      circle(0,0,30,'#35122f');
      halo(0,0,42,'#ffba6b');
      circle(0,0,13,'#ffe67e');
    });
  }
  function sails(x,y,s){
    place(x,y,s,()=>{
      path('M-149 -61 L-115 -39 L39 -32 L142 -78 L104 -12 L62 3 L-100 2Z',ink);
      for(let i=-1;i<=1;i++){
        const h=i===0?234:168,px=i*76;
        line(px,-h,px,-23,ink,5);
        polygon([px,-h,px+48,-h+6,px+15,-h+17,px,-h+13],'#cf6a4c');
        for(let n=0;n<2;n++){
          const b=-h+28+n*(h*.38);
          place(px,b,1,()=>{
            path('M-31 0 Q-3 -8 43 4 Q28 42 51 65 Q-6 53 -35 61 Q-14 23 -31 0Z','#162744','#69a4ac',1);
            line(-38,0,48,3,ink,5);
          });
        }
      }
      for(let i=0;i<7;i++)rect(-93+i*27,-24,11,6,'#ffa64c');
      line(-77,-156,146,-79,ink,1.5);
    });
  }
  function water(y,color){
    rect(0,y,1280,540-y,gradient(0,y,0,540,color,ink));
    for(let i=0;i<150;i++){
      rect(random(i)*1280,y+random(900+i)*(540-y),6+random(i+55)*89,1.5,'#8ad6ef48');
    }
  }

  function factory(x,y,s){
    place(x,y,s,()=>{
      for(let i=-2;i<=2;i++){
        const h=100+random(i+46)*208,x=i*54;
        rect(x-16,-h,30,h,ink);
        rect(x-16,-h,6,h,'#42506b');
        rect(x-19,-h,37,7,theme.accent);
        for(let k=1;k<=3;k++)rect(x-18,-h+k*31,34,4,'#834553');
      }
      rect(-171,-94,326,118,'#19263b');
      polygon([-170,-93,-104,-124,96,-124,168,-93],ink);
      for(let i=0;i<11;i++)rect(-153+28*i,-77,17,9,theme.accent);
    });
  }
  function pylon(x,y,h){
    const top=y-h;
    polygon([x-43,y,x-20,top+56,x,top,x+21,top+56,x+43,y],'#2d2432');
    polygon([x-17,top+56,x,top,x+17,top+56],theme.accent);
    for(let i=0;i<5;i++)rect(x-10,top+67+i*18,20,6,theme.accent);
    rect(x-50,y-37,100,46,ink);
  }
  function web(x,y,r,c,progress=1){
    const count=13;
    for(let i=0;i<count;i++){
      const a=TAU*i/count;
      line(x,y,x+r*cos(a),y+r*sin(a),c,1.7);
    }
    for(let k=1;k<=7;k++){
      const radius=k*r*progress/7;
      ctx.beginPath();
      ctx.moveTo(x+radius,y);
      for(let j=1;j<=count;j++){
        const a=TAU*j/count,b=a-Math.PI/count;
        ctx.quadraticCurveTo(x+cos(b)*radius*.79,y+sin(b)*radius*.79,x+cos(a)*radius,y+sin(a)*radius);
      }
      ctx.strokeStyle=c;
      ctx.stroke();
    }
  }
  // Decorative forms are independent of the live roster. Shared realms reuse materials.
  function terrace(x,y,s,stone,trim){
    place(x,y,s,()=>{
      for(let i=0;i<3;i++){
        const w=129-i*15,h=-i*16;
        polygon([-w,h,-w*.7,h-28,w*.7,h-28,w,h,w*.7,h+27,-w*.7,h+27],stone,trim,2);
        polygon([-w,h,-w*.7,h+27,w*.7,h+27,w,h,w,h+11,w*.7,h+38,-w*.7,h+38,-w,h+11],'#120d206e');
      }
      ellipse(0,-32,81,21,null,trim,3);
      ellipse(0,-32,68,16,null,trim,1);
    });
  }
  function canopy(x,y,s,colors){
    place(x,y,s,()=>{
      for(let i=0;i<110;i++){
        const a=random(i+41)*TAU,r=Math.sqrt(random(i+385));
        const dx=124*r*cos(a),dy=76*r*sin(a)-.22*Math.abs(dx);
        const size=8+random(i+20)*19;
        circle(dx,dy,size,colors[dy<-33?2:dy<4?1:0]);
        for(let k=0;k<4;k++)ellipse(dx+size*sin(k*7),dy+size*cos(k*3),7,4,colors[k%3]);
      }
    });
  }
  const autumn=['#612e36','#a04e29','#d78135'],leaves=['#183a35','#326042','#6f9848'];
  function hedge(y,offset){
    for(let j=0;j<8;j++){
      const x=offset+j*214;
      rect(x,y,192,50,'#162531');
      rect(x,y-8,192,12,'#5d7770');
      rect(x+2,y-42,188,32,'#183a35');
      for(let i=0;i<18;i++){
        circle(x+i*10+10,y-39+random(i)*9,10,leaves[i%3===0?2:1]);
        circle(x+i*10+11,y-21+random(i)*17,5,i%3===0?'#db638b':'#476d42');
      }
    }
  }
  function twilightWoods(){
    moon(932,131,74,'#ffdb9c');
    hills(347,147,101,'#503b59',3);
    for(let i=0;i<8;i++)gothic(168*i+35,354,.38+random(i)*.29,'#ffbb74');
    for(let i=0;i<12;i++)canopy(i*118,289+random(i)*44,.67,autumn);
    hills(389,50,104,'#49323b',57);
    path('M-40 540 Q292 326 550 377 C378 432 469 441 826 370 L917 372 Q686 460 1308 510 L1311 540Z','#836462');
    for(let i=0;i<43;i++){
      const x=i*31,y=348+14*sin(i*.34);
      line(x,y-26,x,y+40,ink,6);
      polygon([x-6,y-23,x,y-45,x+6,y-23],ink);
      for(const d of [0,24])line(x,y+d,x+31,348+14*sin((i+1)*.34)+d,ink,4);
    }
    for(const side of [-1,1]){
      const x=640+side*596;
      canopy(x,112,1.57,autumn);
      branch(x+side*89,516,1.27,-side);
      canopy(x,44,1.45,autumn);
      canopy(x,511,1.28,autumn);
    }
  }
  function tribute(x,t){
    const y=228+10*sin(t*5);
    halo(x,y,148,'#bd6bff',.84);
    place(x,y,1,()=>{
      for(const s of [-1,1]){
        ctx.save();ctx.scale(s,1);
        for(let i=0;i<5;i++){
          place(0,0,1,()=>{
            path('M12 -16 Q71 -35 112 -92 Q105 -23 21 7Z','#160f31','#ad80e6',2);
            path('M28 -14 Q68 -34 98 -65 Q65 -24 28 -8Z','#846bc6');
          },i*.26+.08*sin(6*t));
        }
        ctx.restore();
      }
      polygon([0,-71,31,-18,0,61,-31,-18],gradient(0,-70,0,61,'#fff4ff','#d68aff','#501795'),'#ffe6ff',3);
      polygon([0,-46,19,-15,0,37,-19,-15],'#47207f','#fceaff',2);
      circle(0,-12,9,'#fff8d4');
    });
  }
  function shireShrine(x,sun,t){
    const y=203-sin(4*t)*6,c=sun?'#ffbd46':'#8dedff';
    halo(x,y,136,c,.85);
    circle(x,y,69,'#1c213dcc',c,3);
    circle(x,y,61,null,c,1);
    place(x,y,1,()=>{
      if(sun){
        place(0,0,1,()=>{
          for(let i=0;i<12;i++){
            ctx.rotate(TAU/12);
            polygon([-7,32,0,56,7,32],c);
          }
        },t*.62);
        circle(0,0,28,'#fff8bb',c,3);
      }else{
        path('M18 -42 A45 45 0 1 0 45 16 A39 39 0 0 1 18 -42','#dcfaff');
        path('M24 -27 L28 -14 L40 -11 L28 -8 L24 5 L20 -8 L8 -11 L20 -14Z',c);
      }
    });
    ellipse(x,359,87,19,null,c,3+2*sin(t*4));
  }
  function cage(x,side,c){
    place(x,388,.94,()=>{
      ctx.scale(side,1);
      for(let i=-6;i<=6;i++){
        const u=24*i,y=-145+random(i+5)*50;
        polygon([u-11,25,u-11,y,u,y-28,u+11,y,u+11,25],'#553942','#271e2a',2);
        polygon([u-10,y+2,u,y-28,u+11,y+2],'#d0e9ff');
      }
      rect(-82,-153,164,185,'#111928');
      for(let i=-4;i<=4;i++)rect(i*17-3,-150,7,163,'#7e8e9b');
      for(const y of [-161,-65,-4]){
        rect(-106,y,212,17,'#6d4b46');
        for(const x of [-91,91])circle(x,y+8,4,'#abb3b5');
      }
      rect(-22,-70,44,30,'#bf8844');
      circle(0,-58,5,ink);
      line(0,-58,0,-46,ink,4);
      for(const x of [-96,96]){
        rect(x-12,-193,24,215,'#4b3331');
        polygon([x-18,-148,x-11,-189,x,-218,x+11,-189,x+18,-148],'#c2d6ec');
        for(const y of [-34,-143])rect(x-15,y,30,12,'#8998a8');
      }
      rect(-126,-177,252,17,'#743d35');
      rect(-126,-183,252,7,'#e6f8ff');
      line(-53,-139,53,-139,'#af835a',6);
      polygon([-42,-136,42,-136,42,-87,0,-66,-42,-87],c,'#edc987',3);
      line(0,-131,0,-81,'#fed58c',4);
      line(0,-115,24,-129,'#fed58c',3);
      line(0,-115,-24,-129,'#fed58c',3);
    });
  }
  function bellTower(x,s){
    place(x,412,s,()=>{
      rect(-59,-130,118,136,'#151932');
      for(const side of [-1,1]){
        const a=side*62;
        rect(a-12,-246,24,263,'#17132c');
        rect(a-8,-225,5,226,'#514272');
        polygon([a-21,-229,a,-327,a+21,-229],ink);
        rect(a-19,-145,38,9,'#70576e');
      }
      polygon([-93,-232,0,-386,93,-232,0,-262],ink);
      polygon([-85,-238,0,-386,-27,-266], '#494577');
      path('M-72 -181 Q-4 -309 72 -181 L72 -241 L0 -271 L-72 -241Z','#231d43','#665181',4);
      halo(0,-176,100,'#ffae46',.77);
      rect(-5,-244,10,44,'#ae7253');
      circle(0,-141,11,'#ffe7a4');
      path('M-44 -146 Q-28 -159 -28 -193 A28 28 0 0 1 28 -193 Q28 -159 44 -146Z',gradient(-44,0,44,0,'#8a481b','#ffdf85','#af551e'),'#ffd683',2);
      rect(-47,-148,94,6,'#ffd279');
      for(let j=-1;j<=1;j++)rect(j*25-4,-95,9,41,'#fca853');
      rect(-80,-126,160,12,'#635275');
    });
  }
  function skull(x,y,s){
    place(x,y,s,()=>{
      path('M-14 10 C-32 6 -29 -27 0 -28 C31 -28 32 6 14 10 L12 23 L-12 23Z',gradient(0,-27,0,21,'#e8fff5','#6ccfb9','#307785'),'#15353e',2);
      for(const k of [-1,1])ellipse(k*10,-4,7,8,'#162237');
      polygon([0,1,4,10,-4,10],'#162237');
      for(const u of [-6,0,6])line(u,15,u,24,'#162237',2);
    });
  }
  function treasure(x,y,s){
    place(x,y,s,()=>{
      for(let i=0;i<370;i++){
        const dx=(random(i+87)-.5)*324;
        const dy=random(i+456)*(99-.5*Math.abs(dx));
        ellipse(dx,-dy,8,4,['#ec9539','#d5722e','#ffcf6b','#b36130'][i%4],'#6a3b2c',.8);
        line(dx-4,-dy-2,dx+2,-dy-3,'#ffe398',1);
      }
    });
  }
  function globes(t,y,x=244){
    for(const u of [x,1280-x]){
      const v=y+sin(6*t)*9;
      halo(u,v,103,'#e63dff',.94);
      circle(u,v,36,gradient(u,v-35,u,v+37,'#fff6ff','#f576ff','#8734cd'),'#ffd0fc',2);
      place(u,v,.86,()=>path('M0 26 L-23 3 C-42 -20 -12 -36 0 -15 C12 -36 42 -20 23 3Z','#e658fa','#fff3ff',4));
      ellipse(u,v,46+sin(t*6)*5,46+sin(t*6)*5,null,'#ffd4ff92',1);
    }
  }
  function pillar(x,y,s){
    place(x,y,s,()=>{
      const stone=gradient(-65,0,65,0,'#362239','#865059','#583546','#281d38');
      polygon([-61,0,-43,-420,41,-420,61,0],stone,'#140f22',3);
      for(let i=0;i<5;i++){
        const v=-64-i*91;
        rect(-49,v,99,3,'#c8826d');
        rect(-49,v+3,99,5,'#31172b');
        polygon([0,v-77,21,v-42,0,v-11,-21,v-42],null,'#e4a45c',2);
        polygon([0,v-63,9,v-42,0,v-24,-9,v-42],'#372040');
      }
      for(const n of [-19,-381]){
        rect(-75,n-39,150,44,stone);
        rect(-78,n-45,156,7,'#eaa04e');
        rect(-77,n,154,7,'#e9af6b');
        polygon([0,n-49,22,n-22,0,n+4,-22,n-22],'#8241d1','#eab05c',4);
      }
    });
  }
  function vault(tomb){
    for(let i=0;i<10;i++){
      const x=160*i;
      rect(x,0,156,371,gradient(0,38,0,360,'#251936','#59344a','#362033'));
      rect(x+10,62,134,274,'#28213c');
      polygon([x+76,46,x+131,132,x+78,235,x+25,132],null,'#714665',4);
      for(let n=0;n<4;n++)rect(x+30,255+n*17,93,7,'#482d4d');
    }
    rect(0,349,1280,202,gradient(0,350,0,540,'#915853','#483345'));
    for(let i=-7;i<=7;i++)line(640+i*96,349,640+i*197,540,'#432a35',3);
    for(const y of [365,396,457])rect(0,y,1280,4,'#412338');
    for(const x of [42,435,845,1238])pillar(x,412,1.17);
    for(const x of [233,1047]){
      halo(x,238,305,'#7d37e4',.64);
      web(x,106,215,'#c6defb4a');
      if(tomb){
        terrace(x,420,1.26,'#62454b','#ffc375');
        pillar(x,371,.33);
        ellipse(x,237,58,13,'#6b479d','#ffbe64',4);
        ellipse(x,234,46,9,'#b393ff');
      }else{
        treasure(x-44,371,1.21);
        treasure(x+70,387,.86);
        terrace(x,416,.75,'#51395a','#dc9265');
        for(const k of [-1,1]){
          place(x+k*132,431,.57,()=>{
            path('M-30 -111 Q-9 -99 -44 -65 Q-55 -26 -25 0 L26 0 Q55 -23 44 -65 Q14 -101 30 -111Z','#3b263f','#c88751',4);
            ellipse(0,-112,32,9,ink,'#cc9758',4);
            rect(-47,-63,94,8,'#e7a150');
          },k*.29);
        }
      }
    }
  }
  function palm(x,y,s){
    place(x,y,s,()=>{
      path('M-15 0 Q26 -71 -5 -163 Q53 -67 9 0Z','#845135');
      for(let i=-3;i<=3;i++){
        place(0,-151,1,()=>{
          path('M0 0 Q-17 -69 32 -111 Q11 -86 18 -54 L8 -61 L18 -40 L6 -42 L14 -21Z',i%2?'#205549':'#3e7352');
        },i*.55);
      }
    });
  }
  function sandTemple(x){
    terrace(x,415,1.45,'#b77537','#ffdb85');
    for(let i=-1;i<=1;i+=2){
      const u=x+i*86;
      rect(u-22,215,44,134,gradient(u-23,0,u+23,0,'#9e5126','#ffcb65','#9c5527'));
      for(const y of [209,234,312,333])rect(u-30,y,60,11,'#e8a644');
      for(let k=0;k<3;k++)polygon([u,246+k*20,u+9,256+k*20,u,266+k*20,u-9,256+k*20],'#1c7b8e');
    }
    polygon([x-111,222,x-144,167,x,139,x+144,167,x+111,222],'#bc6f2e','#ffe289',5);
    for(const k of [-1,1])place(x,183,1,()=>{
      ctx.scale(k,1);
      for(let i=0;i<7;i++){
        const u=15*i+27;
        polygon([u,1,u+18,-3,u+4,27,u-9,27],'#1b7c8d','#ffda74',2);
      }
    });
    circle(x,184,43,'#7c4022','#ffe374',8);
    circle(x,184,33,'#209daa','#ffe39a',2);
    ellipse(x,349,54,14,'#37b2c0','#ffdb7d',4);
  }
  function lava(){
    hills(317,220,85,'#703037',41);
    for(let i=0;i<13;i++){
      const x=665+58*i,top=42+random(i+52)*229;
      polygon([x-85,444,x-27,top+97,x+20,top,x+8,top+89,x+61,440],'#361828','#c74729',2);
      polygon([x-26,top+96,x+20,top,x-6,top+122,x+20,top+250],'#762731');
    }
    rect(580,365,780,180,'#461b28');
    for(let i=0;i<9;i++){
      const x=600+i*89;
      polygon([x,357,x+23,397,x+7,430,x+68,543,x+42,542,x,429,x+19,391],'#ff6420');
    }
  }
  function realms(shrines){
    rect(0,0,1280,540,gradient(0,0,1280,0,'#59bcd6','#ffdc9a','#ff9f57','#6a1523'));
    ctx.save();
    ctx.clip(new Path2D('M728 0 L614 171 L681 215 L565 343 L623 368 L514 540 H1280 V0Z'));
    lava();
    ctx.restore();
    moon(317,151,78,'#fff1bc');
    for(let i=0;i<4;i++)city(i*154,348,.54+i*.07);
    for(let i=0;i<5;i++){
      const x=75+i*129;
      ellipse(x,421,83,134,'#fff1c8','#b7883d',6);
      ellipse(x,427,63,112,'#398ba0','#efd28c',7);
    }
    waterEdge();
    halo(1019,239,250,'#ff4116',.72);
    if(shrines){
      for(const x of [236,1044]){
        const c=x<640?'#fadd9e':'#e2753e';
        const base=x<640?'#957148':'#47212c';
        terrace(x,411,1.43,base,c);
        for(const side of [-1,1]){
          place(x,353,1,()=>{
            ctx.scale(side,1);
            path('M35 0 Q119 -64 92 -211 Q162 -106 93 0Z',base,c,4);
            path('M74 0 Q148 -58 156 -159 Q182 -64 127 0Z',base,c,3);
            polygon([84,-57,110,-137,106,-75],c);
          });
        }
        ellipse(x,359,87,23,base,c,5);
      }
    }else{
      ellipse(640,486,565,170,gradient(125,0,1170,0,'#84d3de','#fff0b5','#a1593b','#3f1626'),'#f6bb6f',9);
      for(const w of [496,475,348,325])ellipse(640,473,w,w*.265,null,'#744032',4);
      for(let i=0;i<40;i++){
        const a=i*TAU/40;
        line(640+351*cos(a),473+93*sin(a),640+474*cos(a),473+126*sin(a),'#693827',2);
      }
    }
  }
  function waterEdge(){
    path('M0 399 Q295 347 583 393 L531 444 L510 540 H0Z','#44cbd0','#ffebae',10);
    for(let i=0;i<56;i++)rect(random(i)*484,418+random(i+8)*108,10+random(i+80)*72,2,'#edfffa61');
  }
  function wings(t){
    for(const s of [-1,1]){
      const x=640+s*297,y=323+sin(4*t)*7;
      place(x,y,1,()=>{
        ctx.scale(s,1);
        if(s<0){
          for(let i=0;i<10;i++){
            place(0,0,1,()=>{
              path('M0 0 Q120 -24 248 -205 Q207 -61 3 12Z',gradient(0,0,217,-158,'#38c2ed','#fff7be','#ffffff'),'#fffbee',2);
            },i*.109-.31+sin(5*t)*.052);
          }
        }else{
          path('M0 6 Q61 -293 311 -228 Q236 -179 326 -44 Q216 -90 229 17 Q117 -64 112 49 Q55 -7 0 23Z','#6f101c','#ff7028',6);
          path('M0 0 Q80 -246 306 -228 M78 -155 Q212 -257 303 -64 M78 -155 Q179 -176 225 5 M78 -155 Q118 -83 110 46',null,'#28111f',14);
        }
      },s<0?0:sin(5*t)*.06);
      halo(x,y,133,s<0?'#d3fdff':'#ff5826');
    }
  }
  function belt(x,y,s,t,direction){
    place(x,y,s,()=>{
      ctx.scale(direction,1);
      rect(-870,-58,1740,113,'#243451');
      for(const j of [-1,1]){
        rect(-870,j*52-6,1740,12,'#d16946');
        rect(-870,j*49-2,1740,4,'#f7cb7e');
      }
      for(let i=-10;i<10;i++){
        const u=i*95+(t*206)%95;
        rect(u-43,-44,90,89,gradient(0,-44,0,44,'#5b7496','#29436a','#47628e'));
        polygon([u-26,-26,u-4,-26,u+22,0,u-4,26,u-26,26,u,0],'#7ee6ff');
        for(const d of [-1,1])rect(u-36,d*35-2,67,4,'#7797c3');
      }
    },-.12);
  }
  function assembly(x,y,t){
    place(x,y+47*(1-clamp(t*1.7)),.94,()=>{
      const shell=gradient(0,-134,0,70,'#ffca6b','#db652c','#932d30');
      for(const side of [-1,1]){
        place(0,0,1,()=>{
          ctx.scale(side,1);
          polygon([19,12,61,-5,81,66,63,108,8,108,31,62],'#24304b','#889db1',4);
          polygon([43,36,80,43,61,115,22,118,26,77],shell,'#482a3b',4);
          polygon([12,94,66,91,85,120,83,131,12,131],'#242337','#556575',4);
          polygon([56,-85,122,-67,138,-3,85,20,50,-16],'#333550','#4a5872',4);
          polygon([71,-84,116,-100,150,-49,146,-13,112,-31,67,-24],shell,'#492e3a',4);
          polygon([86,-68,116,-79,130,-60,94,-47],'#ffe19c');
          circle(111,1,23,'#222537','#6a778e',6);
          polygon([86,15,136,3,148,48,125,86,88,67],shell,'#252337',4);
          rect(94,69,30,21,'#232639');
        });
      }
      polygon([-92,-76,-47,-118,47,-118,92,-76,73,-14,34,25,-34,25,-73,-14],shell,'#473043',5);
      polygon([-50,-77,-25,-103,25,-103,50,-77,31,-37,-31,-37],'#202c49','#ffdc82',4);
      rect(-31,-75,62,11,'#9bf7ff');
      halo(0,-71,50,'#6ed8ff',.58);
      for(let i=0;i<3;i++)rect(-25,-22+i*11,50,5,'#3f2030');
    });
  }
  function foundry(district){
    rect(0,0,1280,540,gradient(0,0,0,366,'#717bba','#ffdcc7','#a3d3ff'));
    hills(281,151,91,'#9d99be',22,true);
    for(let i=0;i<9;i++){
      const x=i*173+7;
      factory(x,314,.55);
      if(i%2)continue;
      place(x,177,.94,()=>{
        rect(-30,-17,60,145,'#716483');
        for(let k=-1;k<=1;k++)rect(k*16-4,12,8,42,'#ffd190');
        path('M-33 0 Q-59 -23 -17 -56 L0 -81 L17 -56 Q59 -23 33 0Z',gradient(-40,0,40,0,'#6f627c','#fcc074','#975542'));
        line(0,-78,0,-106,'#684a69',3);
        rect(-36,-3,72,7,'#f1eff7');
      });
    }
    rect(0,290,1280,255,gradient(0,282,0,540,'#e3f0ff','#93afd4','#395779'));
    for(let i=0;i<19;i++)line(i*72,290,i*122-423,540,'#8497bf',3);
    for(const y of [316,360,415,488])rect(0,y,1280,3,'#587398');
    for(let i=0;i<19;i++)rect(73*i,248,9,46,'#833643');
    for(const y of [248,271])rect(0,y,1280,6,'#c4513c');
    if(district)return;
    for(const x of [231,1049]){
      place(x,317,1,()=>{
        polygon([-160,-64,-109,-99,109,-99,160,-64,160,45,109,80,-109,80,-160,45],'#32446b','#f69f42',9);
        ellipse(0,-8,120,55,'#445579','#ffcc58',5);
        for(const sign of [-1,1]){
          const u=sign*103;
          rect(u-15,-116,30,104,'#354264');
          rect(u-18,-144,36,49,'#e57532');
          rect(u-10,-134,20,14,'#ffeaa5');
        }
      });
    }
  }
  function deck(y){
    rect(0,y,1280,540-y,gradient(0,y,0,540,'#6e6f98','#293554','#101326'));
    for(let i=0;i<12;i++){
      const x=i*124-80;
      rect(x,y,118,14,'#1f2b51');
      rect(x+23,y+4,68,4,'#75deff');
      line(x,y+12,x*1.6-384,540,'#151a2b',4);
      rect(x,y+22,117,5,'#353952');
      for(let j=0;j<6;j++)rect(x+15+j*15,y+37,9,22,'#1c2239');
    }
    for(const h of [77,144,150])rect(0,y+h,1280,5,'#161932');
  }
  function braxis(outpost){
    hills(371,284,67,'#8b5363',46);
    hills(320,195,56,'#4d3950',18);
    for(let i=0;i<10;i++)factory(156*i,348,.48+random(i+7)*.42);
    deck(336);
    for(const x of [235,1045]){
      if(outpost){
        for(const k of [-1,1]){
          place(x+k*127,391,.9,()=>{
            polygon([-24,0,-45,-68,-45,-231,-22,-267,23,-267,44,-231,44,-68,24,0],'#203553','#6588a8',5);
            rect(-14,-244,28,130,'#091631');
            for(let i=0;i<6;i++)rect(-9,-230+i*19,18,8,'#76deff');
            rect(-27,-90,53,46,'#995049');
            rect(-17,-80,33,6,'#ffb24c');
          });
        }
        terrace(x,387,.7,'#273b63','#80ceff');
      }else{
        halo(x,281,209,'#b33cff',.8);
        ellipse(x,343,149,38,'#271736','#d84dff',5);
        for(let i=0;i<27;i++){
          const dx=random(i)*252-126,v=314+random(i+94)*48;
          ellipse(x+dx,v,15,21,'#582568','#a951bd',2);
          polygon([x+dx-9,v-7,x+dx-16,v-31,x+dx,v-12,x+dx+15,v-28,x+dx+9,v-6],'#d655a2');
        }
        for(let i=-3;i<=3;i++)rect(x+i*45-3,236,6,135,'#83d3ffbd');
        ellipse(x,235,148,36,'#3c3860','#73c8fb',7);
        rect(x-13,110,26,120,'#1c2748');
        rect(x-4,109,8,105,'#88eaff');
        for(const u of [x-24,x+24])rect(u-4,147,8,84,'#28365b');
      }
    }
    for(let i=0;i<26;i++){
      const x=i<13?i*29:1280-(i-13)*29;
      crystal(x,490+random(i)*41,.42+random(i+33)*.79,'#40caff');
    }
  }
  function warning(x,y,s){
    place(x,y,s,()=>{
      circle(0,0,66,'#f8ce43',ink,6);
      circle(0,0,12,ink);
      for(let i=0;i<3;i++){
        ctx.rotate(TAU/3);
        path('M-9 16 L-26 45 A52 52 0 0 0 26 45 L9 16 A18 18 0 0 1 -9 16Z',ink);
      }
    });
  }
  function payload(x,y,t){
    ellipse(x,y+59,115,16,'#24213c72');
    place(x,y+7*sin(t*5),.93,()=>{
      halo(0,46,110,'#52dcff',.74);
      polygon([-121,3,-68,-43,58,-50,122,2,100,30,-90,35],'#343456','#e1eaff',4);
      polygon([-117,2,-65,-41,44,-46,10,-15,-45,-5],'#c5c6ea');
      polygon([-20,-54,21,-77,67,-58,91,-24,10,-25],'#563e8f','#e6dff1',3);
      for(const u of [-71,69]){
        polygon([u-44,6,u-15,-14,u+31,-10,u+46,24,u+17,41,u-29,39],gradient(u,0,u,40,'#8672af','#302355'),'#e3dafa',3);
        rect(u-20,36,50,7,'#77eaff');
        circle(u,13,14,'#ffc964');
        circle(u,13,10,'#fff9cb');
      }
      rect(102,-1,18,12,'#ff6b48');
    });
  }
  function docks(){
    for(const s of [-1,1]){
      place(640+s*640,461,1,()=>{
        ctx.scale(-s,1);
        for(let i=0;i<13;i++){
          rect(i*33,-26,31,120,'#754734');
          rect(i*33,-26,4,120,'#c38149');
          for(let j=0;j<3;j++)circle(i*33+11,36*j-17,3,ink);
        }
        for(const x of [73,363]){
          rect(x-17,-104,34,152,'#38232c');
          rect(x-13,-104,6,152,'#845437');
          ellipse(x,-105,19,7,'#b6814e');
          for(let i=0;i<3;i++)rect(x-20,-77+8*i,40,6,'#bf905e');
        }
        path('M73 -67 Q211 26 361 -67',null,'#c39765',6);
      });
    }
    rect(889,282,202,124,'#54252b');
    for(const x of [892,933,1043,1081])rect(x,279,12,125,'#c59746');
    treasure(993,401,.91);
    rect(882,374,222,91,'#813e24');
    for(const x of [890,934,1043,1080])rect(x,374,12,92,'#e5a857');
    for(const y of [374,446])rect(880,y,224,14,'#d89242');
    rect(971,391,46,40,'#e8b35a');
    circle(994,408,8,ink);
  }
  function terrain(){
    const {id,sky,mid,low}=theme;
    rect(0,0,1280,540,gradient(0,0,0,490,sky,mid,low));
    switch(id){
      case 'hollow':
      case 'spectral':
        twilightWoods();
        for(const x of [228,1052])terrace(x,397,.95,'#3d2b48','#b17bd9');
        break;
      case 'shire':
        rect(0,0,1280,540,gradient(0,0,0,420,'#4c82ac','#f8dc9e','#77a553'));
        hills(320,132,104,'#6d9981',47);
        for(let i=0;i<5;i++)fortress(i*303+38,348,.54+random(i)*.31);
        hills(389,65,97,'#536d40',26);
        hedge(363,-38);
        hedge(504,-124);
        for(const x of [232,1048]){
          terrace(x,402,1.28,'#8b6e52','#e8c683');
          for(const side of [-1,1]){
            const u=x+side*90;
            rect(u-13,211,26,142,'#b1a888');
            rect(u-20,198,40,21,'#ceab67');
            polygon([u-19,198,u,139,u+19,198],'#3d574b');
          }
        }
        break;
      case 'eternity':
      case 'inferno':
        realms(id==='inferno');
        break;
      case 'tomb':
      case 'cavern':
        vault(id==='tomb');
        break;
      case 'garden':
        moon(871,134,88,'#bce7ef');
        for(let i=0;i<8;i++)gothic(i*171,325,.56+random(i)*.21,'#b87dfe');
        for(let i=0;i<12;i++)canopy(i*119,275,1,leaves);
        rect(0,304,1280,236,'#38533a');
        path('M550 306 Q88 367 720 393 Q1241 417 123 540 H1201 Q1173 400 823 378 Q300 358 677 306Z','#847878');
        hedge(325,-26);
        hedge(484,-77);
        for(const x of [243,1037]){
          terrace(x,407,1.25,'#364542','#9dc995');
          for(let i=0;i<6;i++)bloom(x-120+48*i,377+sin(i)*8,.38);
        }
        break;
      case 'towers':
        moon(357,146,103,'#ffac85');
        hills(351,76,91,'#35204a',55);
        for(let i=0;i<10;i++)gothic(125*i+40,465,.38+random(i)*.5,'#a58bf1');
        for(const x of [50,432,848,1230])bellTower(x,.63);
        for(const x of [233,1047])bellTower(x,1);
        hills(502,71,77,ink,22);
        for(const x of [151,332,965,1121])for(let i=-1;i<=1;i++)ellipse(x+i*14,439,15,25,i?'#9b3c1d':'#e47020');
        break;
      case 'pass':
        hills(327,246,101,'#729abc',75,true);
        hills(405,234,142,'#396484',150,true);
        forest(337,118,'#142e49',66);
        rect(0,335,1280,205,'#b5d4e7');
        path('M512 333 H779 L824 377 L766 440 L917 540 H414 L513 414 L466 380Z','#177498','#ebfcff',12);
        for(let i=0;i<17;i++)rect(422+i*26,363,24,65,'#704841');
        for(const y of [369,417])rect(421,y,444,6,'#3d2a2c');
        for(const [x,s,c] of [[236,1,'#175cbe'],[1044,-1,'#ae252e']])cage(x,s,c);
        forest(543,76,'#163852',39);
        break;
      case 'foundry':
      case 'draft':
      case 'district':
        foundry(id==='district');
        break;
      case 'temple':
        rect(0,0,1280,540,gradient(0,0,0,540,'#428fc0','#ffecad','#e19b49'));
        moon(821,134,81,'#fff6a9');
        for(let i=0;i<19;i++)ellipse(i*76,254+random(i)*95,125,35,'#fff5d4a6');
        hills(398,108,139,'#df9952',3);
        for(const x of [242,1038]){
          pylon(x+(x<640?173:-173),384,249);
          sandTemple(x);
        }
        palm(28,451,1.56);
        palm(1199,414,1.38);
        break;
      case 'holdout':
      case 'outpost':
        stars(73);
        braxis(id==='outpost');
        break;
      case 'silver':
        rect(0,0,1280,540,gradient(0,0,0,540,'#7798b8','#ffefc5','#e4b772'));
        for(let i=0;i<7;i++)city(217*i,355,.65);
        for(const x of [185,1095])city(x,379,.97);
        rect(0,356,1280,184,'#d9c69d');
        for(let i=0;i<15;i++){
          const x=i*96;
          ellipse(x,531,47,101,'#56688c','#ffe3a3',6);
          ellipse(x,531,36,91,'#b2e3e9','#f8edce',3);
        }
        rect(0,389,1280,9,'#fff3bd');
        rect(0,417,1280,9,'#9b6f3f');
        crag(540,-70,'#4f2130',17);
        break;
      case 'hanamura':
      case 'festival':
        rect(0,0,1280,540,gradient(0,0,0,437,'#4d9ada','#eedbef','#f6c890'));
        hills(312,145,125,'#81829b',24);
        for(let i=0;i<14;i++)canopy(i*103,316,.8,leaves);
        rect(0,359,1280,181,'#97b863');
        path('M0 396 Q451 332 1280 433 V540 H0Z','#c6a79a');
        for(let i=0;i<17;i++)line(87*i,396,125*i-324,540,'#997179',2);
        for(let i=0;i<6;i++)blossoms(i*251,312,.68);
        if(id==='hanamura'){
          torii(265,392,1.12);
          pagoda(1041,371,.90);
        }else{
          pagoda(201,361,1.01);
          torii(1021,391,.92);
        }
        for(const s of [-1,1]){
          branch(640+s*707,452,1.18,-s);
          blossoms(640+s*575,80,1.29);
          blossoms(640+s*662,159,1.16);
        }
        break;
      case 'junction':
        moon(337,137,72,'#ffcd78');
        hills(312,146,98,'#936045',75);
        hills(384,157,74,'#76443a',39);
        for(let i=0;i<6;i++)factory(217*i,327,.59);
        rect(0,326,1280,214,'#a6744b');
        for(let i=0;i<250;i++){
          const x=random(i)*1280,y=335+random(i+763)*205;
          ellipse(x,y,9*random(i+31),3,'#5c3537');
        }
        for(const x of [236,1044]){
          terrace(x,368,1.21,'#474242','#c6b79b');
          ellipse(x,332,102,27,ink,'#dc9b39',7);
          for(let i=-5;i<=5;i++)line(x+i*17,318,x+i*17,347,'#67625b',9);
        }
        break;
      case 'bay':
        moon(942,107,76,'#ffefb9');
        hills(356,115,124,'#19354d',45);
        for(let i=0;i<6;i++)gothic(741+i*109,336,.28+random(i)*.25,'#ffb44a');
        water(334,'#207876');
        halo(256,263,241,'#75ffbb',.74);
        sails(248,368,1.21);
        docks();
        break;
      case 'mines':
        twilightWoods();
        for(const x of [230,1050]){
          halo(x,243,229,'#ffa245',.6);
          path('M'+(x-157)+' 413 v-266 l158 -68 157 68 v266Z',ink);
          for(const s of [-1,1]){
            rect(x+s*136-18,132,36,282,'#633b31');
            rect(x+s*136-15,132,6,276,'#a5623a');
            line(x+s*140,251,x+s*48,147,'#915335',23);
            line(x+s*143,121,x,76,'#67372b',28);
          }
          rect(x-180,119,360,42,'#5d322c');
          rect(x-180,119,360,8,'#b57742');
          for(const side of [-1,1]){
            const u=x+side*97;
            line(u,152,u,214,'#402a25',4);
            halo(u,216,65,'#ff9018');
            rect(u-8,205,16,26,'#ffe197');
          }
          for(let i=0;i<10;i++){
            const k=(i/10)**2;
            rect(x-34-k*127,317+k*224,68+k*254,6+k*13,'#795046');
          }
          for(const s of [-1,1])line(x+s*19,318,x+s*118,540,'#a9b2b8',7);
          for(let i=0;i<7;i++)skull(x-94+31*i,347+random(i)*21,.79);
        }
        crag(540,-84,ink,7);
        break;
      default:
        stars(160);
        hills(449,207,72,'#1e255a',22);
    }
    rect(0,0,1280,540,gradient(0,0,0,540,'#050a1733','#08102100','#080e1d18','#060b1cbd'));
  }

  function weather(time,kind,count,color){
    const snow=kind==='snow', falling=snow||kind==='petal'||kind==='feather';
    for(let i=0;i<count;i++){
      const speed=.4+random(i+201);
      const drift=sin(i+time*speed*3);
      let x=random(i+59)*1470+time*(snow?248:59)*speed+drift*19;
      let y=random(i)*740+time*speed*(falling?140:-116);
      x=x%1470-95;
      y=(y+740)%740-100;
      const size=1.1+random(i+90)*2.5;
      if(snow)line(x-4*speed,y-1.7*speed,x+size*speed,y+size*.31,'#effaffb0',size*.66);
      else if(kind==='petal'||kind==='feather'){
        place(x,y,size*.41,()=>{
          if(kind==='petal')path('M-8 0 Q-3 -9 10 -2 L8 0 L10 2 Q-2 8 -8 0',color);
          else path('M-19 -2 Q0 -11 15 -2 L5 -1 L13 1 Q-7 7 -19 -2','#fffaf0');
        },time*2+i);
      }else{
        if(i%4===0)halo(x,y,size*5,color,.57);
        if(kind==='ember')line(x-3,y+12*speed,x,y,color,size*.64);
        else circle(x,y,size*.8,color);
      }
    }
  }
  function birds(t){
    for(let i=0;i<14;i++){
      const x=(random(i+1)*1370+310*t)%1370-45;
      const y=66+random(54+i)*188-30*sin(t+i);
      place(x,y,.6+1.3*random(i),()=>{
        const wing=-12*cos(i+15*t);
        path('M-19 '+wing+' Q-4 -4 0 0 Q5 -4 19 '+wing+' Q7 1 0 6 Q-8 1 -19 '+wing,ink);
      },-.2);
    }
  }
  function motion(t){
    const {id,accent}=theme;
    switch(id){
      case 'hollow':
      case 'spectral':
        birds(t);
        for(const x of [228,1052])tribute(x,t);
        weather(t,'mote',46,'#cc9aff');
        break;
      case 'shire':
        shireShrine(232,true,t);
        shireShrine(1048,false,t);
        weather(t,'mote',49,'#ffeb98');
        break;
      case 'eternity':
        wings(t);
        weather(t,'ember',60,'#ffe5a2');
        break;
      case 'tomb':
        for(const x of [233,1047]){
          const y=32+86*clamp(t*1.9)+sin(t*6)*10;
          line(x,0,x,y,'#dbc5ff',2);
          place(x,y,1,()=>{
            for(const s of [-1,1])for(let i=0;i<4;i++){
              const base=i*18+5;
              line(0,0,s*(54+i),base-53+sin(t*7+i)*4,ink,8);
              line(s*(54+i),base-53+sin(t*7+i)*4,s*(74+9*sin(i)),base*2-59,ink,5);
            }
            ellipse(0,-12,19,25,ink,accent,1.5);
            polygon([0,-29,-8,-9,0,0,8,-9],accent);
            circle(0,17,14,ink);
            circle(-6,21,3,accent);
            circle(6,21,3,accent);
          });
          for(let i=0;i<3;i++){
            const a=t*3+i*TAU/3,u=x+91*cos(a),v=223+22*sin(a);
            halo(u,v,48,accent);
            polygon([u,v-22,u+14,v-3,u,v+23,u-14,v-3],i===0?'#5ddaff':'#cf61ff','#ffe3ff',2);
          }
        }
        break;
      case 'garden':
        for(const x of [243,1037]){
          const rise=clamp(t*2.25),y=360-rise*142+sin(t*6)*6;
          for(const k of [-1,1]){
            place(x,375,rise,()=>{
              ctx.scale(k,1);
              path('M0 0 C-124 -71 88 -88 -80 -194 Q-164 -241 -136 -145 Q-114 -130 -121 -168',null,'#24674c',14);
              path('M-54 -170 Q-96 -166 -144 -189 Q-111 -140 -54 -170 M-34 -95 Q-128 -134 -129 -141 Q-108 -79 -34 -95','#6b995c');
            });
          }
          halo(x,y,143,'#7654ff',.68);
          bloom(x,y,rise*1.08);
          ellipse(x,y,19,26,'#47e6fc','#e1ffd9',3);
          halo(x,y,58,'#81ecff',.62);
        }
        weather(t,'mote',81,'#e6ff96');
        break;
      case 'inferno':
        for(const x of [236,1044]){
          const c=x<640?'#83deff':'#ff6027';
          const a=clamp((t-.06)*2.7);
          const top=359-a*391;
          rect(x-65,top,130,359-top,gradient(x-65,0,x+65,0,c+'00',c+'bf',c+'00'));
          rect(x-3,top,6,359-top,'#ffedce');
          for(let i=0;i<5;i++){
            const k=(i*.2+t*.74)%1;
            ellipse(x,359-k*209,72-k*30,16,null,c,3);
          }
          halo(x,218,89+17*sin(13*t),c,.95);
          place(x,204,1,()=>{
            path('M0 -76 L44 -12 L17 32 L0 70 L-17 32 L-44 -12Z','#422541','#ffe9ad',4);
            path('M0 -55 L27 -11 L0 45 L-27 -11Z',c);
            polygon([0,-35,4,-6,24,0,4,2,0,30,-4,2,-24,0,-4,-6],'#fff7ce');
          });
        }
        weather(t,'ember',52,'#ffcb73');
        break;
      case 'towers':
        for(const x of [233,1047]){
          const k=(t*1.72)%1;
          for(const v of [0,.25,.5]){
            const r=(k+v)%1;
            circle(x,231,57+r*103,null,'rgba(110,255,230,'+(1-r)+')',2);
          }
          const u=x+(x<640?397:-397)*k,y=233-120*sin(k*3.14);
          halo(u,y,56,'#6efad7');
          circle(u,y,7,'#c9fff4');
        }
        break;
      case 'pass':
        for(const [x,d] of [[236,1],[1044,-1]]){
          place(x,220,1,()=>{
            ctx.scale(d,1);
            line(0,4,0,-152,'#463035',6);
            const a=8*sin(9*t);
            path('M0 -147 Q53 '+(-157+a)+' 124 -128 L105 -107 L124 -79 Q67 '+(-116+a)+' 0 -94Z',d===1?'#2061be':'#ac2937','#ffd596',2);
            polygon([16,-137,33,-118,16,-101,6,-118],'#f7d9a5');
          });
        }
        weather(t,'snow',210,'#ffffff');
        break;
      case 'foundry':
      case 'draft':
        belt(640,494,.91,t,1);
        assembly(1049,242,t);
        {
          const x=231,c='#ffb650';
          const k=clamp(t*1.3);
          halo(x,258,125,c,.49);
          circle(x,241,56,'#1c2e53ad','#bedff2',2);
          ctx.beginPath();
          ctx.arc(x,241,59,-Math.PI/2,k*TAU-Math.PI/2);
          ctx.strokeStyle=c;
          ctx.lineWidth=7;
          ctx.stroke();
          ctx.font='italic 900 63px "Segoe UI",sans-serif';
          ctx.textAlign='center';
          ctx.fillStyle='#fff6e6';
          ctx.fillText('A',x,263);
          ellipse(x,310,92,38,null,c,3);
        }
        weather(t,'snow',81,'#fff');
        break;
      case 'temple':
        for(const x of [242,1038]){
          const destX=x<640?-50:1330;
          halo(x,184,88+sin(13*t)*10,'#73fcff');
          line(x,184,destX,40,'#4ab5ffd9',17);
          line(x,184,destX,40,'#eeffff',5);
          circle(x,184,15,'#eeffff');
          const k=t*3%1;
          halo(x+(destX-x)*k,184-144*k,52,'#affcff');
        }
        weather(t,'mote',42,'#fffcd5');
        break;
      case 'holdout':
        for(const x of [235,1045]){
          halo(x,111,76,'#75eaff');
          circle(x,113,10,'#d7ffff');
          for(let i=0;i<4;i++){
            const k=(i*.25+t*.91)%1;
            ctx.save();
            ctx.globalAlpha*=1-k;
            ellipse(x,113-k*65,24+k*107,9+k*23,null,'#80e8ff',3);
            ctx.restore();
          }
          const h=231+95*(t*1.25%1);
          ellipse(x,h,149,35,null,'#dc71ff',2);
        }
        break;
      case 'cavern':
        for(let i=0;i<22;i++){
          const x=(i%2===0?242:1042)+sin(i*13)*126,y=292+sin(i*12)*59;
          const a=clamp(.49+.55*cos(9*t+i*7));
          if(a>.4){
            halo(x,y,34,'#ffbe52',a);
            line(x-8*a,y,x+8*a,y,'#fff5b4',2);
            line(x,y-12*a,x,y+12*a,'#fff5b4',2);
          }
        }
        globes(t,237,233);
        break;
      case 'silver':
        for(let i=0;i<11;i++){
          const x=i*140+56*sin(i+t);
          polygon([x,0,x+70,0,x-145,460,x-263,460],'#fff7d232');
        }
        globes(t,308);
        weather(t,'feather',66,'#fff9ee');
        break;
      case 'district':
        belt(640,303,.86,t,1);
        belt(640,421,.86,t,-1);
        globes(t,219,224);
        weather(t,'snow',98,'#fff');
        break;
      case 'outpost':
        for(const x of [235,1045]){
          for(const s of [-1,1]){
            const h=149+(t*233)%100;
            rect(x+s*114-7,h,14,22,'#c7fdff');
            halo(x+s*114,h,36,'#6addff');
          }
          ellipse(x,357,49+19*sin(6*t),10,null,'#8cdfff',3);
        }
        globes(t,237,235);
        weather(t,'mote',32,'#a2e0ff');
        break;
      case 'hanamura':
      case 'festival':
        payload(id==='hanamura'?70+t*250:1210-t*260,365,t);
        weather(t,'petal',139,'#ffd3e1');
        break;
      case 'junction':
        for(const x of [236,1044]){
          const h=244+sin(t*6)*7;
          halo(x,h,110+21*sin(10*t),accent,.8);
          warning(x,h,.97);
          const k=(t*1.3)%1;
          ellipse(x,334,56+k*87,16+k*16,null,accent,3);
        }
        weather(t,'mote',58,'#ffd584');
        break;
      case 'bay':
        for(let i=0;i<9;i++){
          const y=371+i*19;
          ctx.beginPath();
          const pad=i<3?120:427;
          for(let x=pad;x<1280-pad;x+=8)ctx.lineTo(x,y+6*sin(x*.024+i*3+t*5));
          ctx.strokeStyle=i%2?'#74effe70':'#0c1c398c';
          ctx.lineWidth=3+i*.25;
          ctx.stroke();
        }
        for(let i=0;i<12;i++){
          const k=(i/12+t*.95)%1;
          const u=997+(random(i+8)-.5)*k*423,v=339-k*(1-k)*(521+random(i)*528);
          place(u,v,.6+.4*random(i+7),()=>{
            ctx.scale(.25+.75*Math.abs(cos(t*7+i)),1);
            circle(0,0,23,'#f8ad29','#fff4a5',3);
            circle(0,0,17,null,'#ae5815',2);
            polygon([0,-11,8,0,0,11,-8,0],'#ffe596');
          },i+.1*t);
          halo(u,v,38,'#ffd667',.48);
        }
        break;
      case 'mines':
        for(const x of [230,1050]){
          const y=250+sin(6*t)*11;
          halo(x,y,119,accent,.84);
          skull(x,y,1.84);
          for(let i=0;i<16;i++){
            const k=(i*.23+t*.94)%1;
            const u=x+85*sin(3*t+i*8),v=336-165*k;
            halo(u,v,15,accent,1-k);
          }
        }
        break;
      default:weather(t,'mote',115,accent);
    }
  }

  // The plot shows only measured positions. The colored ends follow the map's
  // fixed starting sides, independent of which side owns the recording.
  function laneMap(title){
    if(typeof lanePlots==='undefined')return null;
    const data=lanePlots[title.replace(/^沙盒（(.+)）$/,'$1')];
    if(!data)return null;
    const {marks,lanes}=data;
    const x=marks.map(m=>m[1]),y=marks.map(m=>m[2]);
    for(let i=0;i<lanes.length;i+=3){
      x.push(lanes[i]);
      y.push(lanes[i+1]);
    }
    const l=Math.min(...x),r=Math.max(...x),b=Math.min(...y),h=Math.max(...y);
    const scale=Math.min(402/(r-l),207/(h-b));
    const X=v=>232+(v-(l+r)/2)*scale,Y=v=>131-(v-(b+h)/2)*scale;
    const map=document.createElement('canvas');
    map.width=464;
    map.height=262;
    const original=ctx;
    ctx=map.getContext('2d');
    const ice='#59dfff',rose='#ff6c93';
    const tint=gradient(X(l),0,X(r),0,ice,'#60baff','#e0e3ff','#ff91b7',rose);
    if(lanes.length){
      for(let i=0;i<lanes.length;i+=3){
        const u=X(lanes[i]),v=Y(lanes[i+1]),k=lanes[i+2];
        ctx.globalAlpha=.11+k*.018;
        circle(u,v,scale*2.32+1,tint);
      }
      ctx.globalAlpha=1;
      ctx.filter='blur(4px)';
      ctx.drawImage(map,0,0);
      ctx.filter='none';
      for(let i=0;i<lanes.length;i+=3){
        const k=lanes[i+2];
        ctx.globalAlpha=.22+k*.073;
        circle(X(lanes[i]),Y(lanes[i+1]),.49+.14*k,'#effbff');
      }
      ctx.globalAlpha=1;
    }else{
      // Checkpoint: symbols are recorded targets. Dashes indicate their order only.
      ctx.beginPath();
      for(const [,u,v] of marks)ctx.lineTo(X(u),Y(v));
      ctx.strokeStyle='#ffeab5';
      ctx.lineWidth=3;
      ctx.setLineDash([7,7]);
      ctx.stroke();
      ctx.setLineDash([]);
    }
    for(const [kind,u,v,side] of marks){
      const a=X(u),b=Y(v),color=side===11?ice:side===12?rose:'#ffdb82';
      if(kind==='point'){
        halo(a,b,19,color,.85);
        if(!lanes.length)circle(a,b,13,'#361833','#ffbf80',2);
        polygon([a,b-6,a+5,b,a,b+6,a-5,b],color,'#281a29',1.6);
      }else if(kind==='core'){
        halo(a,b,29,color,.86);
        place(a,b,1,()=>{
          rect(-10,-10,20,20,'#091831');
          rect(-6,-6,12,12,color);
          ctx.strokeStyle=color;
          ctx.lineWidth=2;
          ctx.strokeRect(-11,-11,22,22);
        },Math.PI/4);
      }else{
        rect(a-5,b-5,10,10,'#0c1429');
        rect(a-3,b-3,6,6,color);
      }
    }
    ctx=original;
    return map;
  }
  function prepare(title){
    const [id,accent,ally,enemy,sky,mid,low]=themes[title]||fallback;
    const art=document.createElement('canvas');
    art.width=1280;
    art.height=540;
    theme={id,accent,ally,enemy,sky,mid,low,art};
    ctx=art.getContext('2d');
    terrain();
    theme.map=laneMap(title);
    return theme;
  }
  function paint(scene,target,time){
    theme=scene;
    ctx=target;
    const zoom=1+.094*(1-clamp(time/1450))**2;
    ctx.save();
    ctx.translate(640,270);
    ctx.scale(zoom,zoom);
    ctx.translate(-640,-270);
    ctx.drawImage(scene.art,0,0);
    motion(time/1000);
    ctx.restore();
  }
  function banner(scene,target){
    const center=bannerHeights[scene.id]||225;
    target.save();
    target.scale(1,.83);
    target.translate(0,65-center);
    paint(scene,target,760);
    target.restore();
  }
  return {prepare,paint,banner};
})();
