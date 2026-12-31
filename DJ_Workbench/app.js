'use strict';
const $=id=>document.getElementById(id);
function make(tag,cls,parent,txt){
  const el=document.createElement(tag);
  if(cls) el.className=cls;
  if(txt!==undefined) el.textContent=txt;
  if(parent) parent.append(el);
  return el;
}
const glyphs={
  rows:'M3 4h18M3 9h18M3 14h18M3 19h18',
  plus:'M12 4v16M4 12h16',minus:'M4 12h16',up:'M6 15l6-6 6 6',down:'M6 9l6 6 6-6',
  copy:'M9 9h12v12H9zM15 6V3H3v12h3',in:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  undo:'M9 5 3 11l6 6M4 11h10q7 0 7 8', redo:'M15 5l6 6-6 6m5-6H10q-7 0-7 8',
  home:'M5 4v16M19 5 8 12l11 7z',play:'M6 4 20 12 6 20z',pause:'M6 5h4v14H6zM14 5h4v14h-4z',
  stop:'M5 5h14v14H5z',loop:'M3 13V9q0-3 3-3h14m-3-3 3 3-3 3M21 11v4q0 3-3 3H4m3-3-3 3 3 3',
  volume:'M3 9h4l5-5v16l-5-5H3zM16 8q4 4 0 8M19 5q6 7 0 14',
  magnet:'M4 4v10a8 8 0 0 0 16 0V4h-5v10a3 3 0 0 1-6 0V4zM4 9h5M15 9h5',
  range:'M4 4v16M20 4v16M8 12h8',fit:'M8 4H3v16h5M16 4h5v16h-5M7 12h10',
  reset:'M3 11a9 9 0 1 1 2 7M3 5v6h6',fadein:'M3 5v14h18M4 18 20 4',fadeout:'M21 5v14H3M20 18 4 4'
};
glyphs.cut='M9 6a3 3 0 1 1-6 0 3 3 0 1 1 6 0M9 18a3 3 0 1 1-6 0 3 3 0 1 1 6 0M8 8l13 12M8 16 21 4';
glyphs.trash='M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7';
glyphs.library='M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z';
glyphs.arrow='M4 12h16m-7-7 7 7-7 7';
glyphs.search='M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6';
glyphs.tracks='M3 5h11v4H3zM8 15h13v4H8zM18 5h3v4h-3zM3 15v4';
glyphs.flag='M5 21V4c5-4 9 4 15 0v10c-6 4-10-4-15 0';
function icon(el,name){
  el.querySelector('svg')?.remove();
  const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');
  svg.setAttribute('viewBox','0 0 24 24');
  svg.setAttribute('fill',['play','stop','pause'].includes(name)?'currentColor':'none');
  svg.setAttribute('stroke','currentColor');svg.setAttribute('stroke-width','1.8');
  svg.setAttribute('stroke-linejoin','round');svg.setAttribute('stroke-linecap','round');
  path.setAttribute('d',glyphs[name]);svg.append(path);el.prepend(svg);
}
document.querySelectorAll('[data-icon]').forEach(el=>icon(el,el.dataset.icon));
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)), round=x=>Math.round(x*10000)/10000;
const pad=x=>String(x).padStart(2,'0');
function fmt(t,ms=true){
  const q=Math.round(Math.max(0,t)*1000);
  return pad(Math.floor(q/60000))+':'+pad(Math.floor(q/1000)%60)+(ms?'.'+String(q%1000).padStart(3,'0'):'');
}
const abs=(x,ms)=>fmt(p.origin+x,ms);
function parseTime(s,origin=p.origin){
  s=s.trim();
  if(!/^(?:\d+:)?\d+(?:\.\d+)?$/.test(s))throw Error('请用 分:秒.毫秒 或秒数输入位置');
  const time=s.split(':').reduce((sum,x)=>sum*60+Number(x),0)-origin;
  if(time<0||time>86400)throw Error('起始时间应在 '+abs(0)+' 之后');
  return round(time);
}
const colors=['#68e2c3','#b29afa','#74bfff','#8c9bff','#c092ea','#f4ad72','#f08586','#ed98c1','#67d4ee','#87b7da','#81cdc2','#92cf93'];
let p=null,selected='',pos=0,returned=0,scale=1,label=200,span=0,region=null,loop=false,snap=false,reference=false;
let busy=false,dirty=false,saving=null,conflict=false,timer,toastTimer,gesture=null,marker=null,ready=false;
let undo=[],redo=[],listing=[],rows=new Map(),cache=new Map(),palette=new Map();
const sc=$('scroll'),track=()=>p?.tracks.find(t=>t.id===selected);
const all=()=>p.reference?[...p.tracks,p.reference]:p.tracks;
const first=()=>all().length?Math.min(...all().map(t=>t.start)):0;
const end=()=>Math.max(0,...all().map(t=>t.start+t.duration));
const spanEnd=()=>Math.max(10,end(),...p.notes.map(m=>Math.max(m.at+1,m.end??0)));
function toast(msg){
  $('toast').textContent=msg;$('toast').hidden=false;
  clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('toast').hidden=true,3000);
}
function warn(msg){
  const a=$('alert');a.hidden=!msg;a.replaceChildren();
  if(!msg)return;
  make('span','',a,msg);
  if(conflict){
    make('button','',a,'另存我的版本').onclick=()=>duplicateProject();
    make('button','',a,'读取新版').onclick=()=>{
      if(confirm('将放弃本页尚未保存的改动，确定读取磁盘上的新版？'))openProject(p.id,true);
    };
  }else make('button','',a,'关闭').onclick=()=>warn('');
}
function ask(title,value){
  $('question').textContent=title;$('answer').value=value;
  const dlg=$('dialog');dlg.returnValue='';dlg.showModal();$('answer').select();
  return new Promise(resolve=>dlg.onclose=()=>resolve(dlg.returnValue==='ok'?$('answer').value.trim():null));
}
async function api(url,data){
  const res=await fetch('/api/'+url,data===undefined?{}:{method:'POST',headers:{'X-Mixroom':'1'},
    body:data instanceof File?data:JSON.stringify(data)});
  const json=await res.json();
  if(!res.ok)throw Object.assign(Error(json.error||'保存失败'),{code:res.status});
  return json;
}
function status(){
  $('status').textContent=busy?'读取中…':conflict?'版本冲突':dirty||saving?'待保存…':p?'已保存 · r'+p.revision:'正在连接';
  $('status').classList.toggle('pending',!!(dirty||saving||busy||conflict));
  $('undo').disabled=!undo.length||busy;$('redo').disabled=!redo.length||busy;
  $('play').disabled=!ready||busy||!p?.tracks.length;
  clipControls();
  $('showNotes').disabled=busy||!p;
  $('home').disabled=busy;
  $('makeNew').disabled=$('continue').disabled=busy||!$('connection').classList.contains('online');
  for(const id of ['projects','copy','new','import','mark','flagNow','flagRange'])$(id).disabled=busy||!p||(conflict&&id!=='copy');
}
function queue(){
  dirty=true;status();clearTimeout(timer);timer=setTimeout(save,350);
}
async function save(){
  if(saving)return saving;
  if(!dirty||conflict||busy||gesture)return !dirty;
  dirty=false;
  saving=api('save',p).then(data=>{
    p.revision=data.revision;p.updated=data.updated;
    if(!dirty)warn('');
    return true;
  }).catch(e=>{dirty=true;conflict=e.code===409;warn(conflict?e.message:'未写入本机，请点右上角重试。'+e.message);return false;})
    .finally(()=>{saving=null;status();if(dirty&&!conflict&&!$('alert').textContent)queue();});
  status();return saving;
}
async function flush(){
  if(saving)await saving;
  if(dirty)await save();
  return !dirty&&!saving&&!busy&&!gesture;
}
$('status').onclick=async()=>{if(await flush())toast('已保存到本机 · r'+p.revision);};
window.onbeforeunload=e=>{if(dirty||saving||gesture||marker){e.preventDefault();e.returnValue='';}};
function clipControls(){
  $('cut').disabled=$('remove').disabled=$('deleteClip').disabled=!ready||busy||!track();
  $('flagClip').disabled=$('cut').disabled||conflict;
}
function commit(before,selection=selected){
  // Only whole-clip flags follow edits. Point notes and ruler ranges stay on the timeline.
  let moved=false;
  for(const m of p.notes){
    if(!isClipFlag(m))continue;
    const t=p.tracks.find(t=>t.id===m.track);
    if(t&&(m.at!==t.start||m.end!==t.start+t.duration)){
      m.at=t.start;m.end=t.start+t.duration;moved=true;
    }
  }
  if(moved)notes();
  if(before===JSON.stringify(p))return;
  undo.push({state:before,selection});if(undo.length>80)undo.shift();redo=[];queue();
}
function change(fn,paint='full'){
  if(busy||!p)return;
  const before=JSON.stringify(p),selection=selected;fn();commit(before,selection);refresh(paint);
}
function historyMove(from,to){
  if(!from.length||busy||gesture)return;
  to.push({state:JSON.stringify(p),selection:selected});
  const entry=from.pop();
  selected=entry.selection;
  p=Object.assign(JSON.parse(entry.state),{revision:p.revision,updated:p.updated});
  $('toast').hidden=true;
  queue();refresh('full');
}
$('undo').onclick=()=>historyMove(undo,redo);
$('redo').onclick=()=>historyMove(redo,undo);
function options(list){
  if(list.map(x=>x.id+x.title).join(',')!==listing.map(x=>x.id+x.title).join(',')){
    $('projects').replaceChildren(...list.map(x=>new Option(x.title,x.id)));
  }
  listing=list;if(p)$('projects').value=p.id;
}
async function poll(){
  if(!p||busy||conflict||dirty||saving||gesture||marker||$('newDialog').open||$('dialog').open)return;
  const old=p;
  try{
    const list=(await api('projects')).projects;
    if(old!==p||$('newDialog').open||$('dialog').open||busy||conflict||dirty||saving||gesture||marker)return;
    options(list);
    if($('status').textContent==='本机连接中断')status();
    if(list.find(x=>x.id===p.id)?.revision>p.revision&&!document.activeElement.matches('input:not([type=range]),textarea')){
      if(playing){$('status').textContent='有新版 · 暂停后读取';return;}
      await openProject(p.id,true);toast('已同步另一端保存的修改');
    }
  }catch{if(!dirty)$('status').textContent='本机连接中断';}
}
async function openProject(id,keep=false,source=null){
  if(busy)return;
  busy=true;pause();status();
  try{
    const data=source||await api('project/'+id);
    if(!keep){backToClip();selected=data.tracks[0]?.id||'';region=null;snap=loop=reference=false;
      $('zoom').value=0;sc.scrollTo(0,0);cache.clear();palette.clear();}
    else{
      const used=new Set([...data.tracks,data.reference].filter(Boolean).map(t=>t.asset));
      for(const asset of cache.keys())if(!used.has(asset))cache.delete(asset);
    }
    p=data;ready=false;conflict=dirty=false;warn('');undo=[];redo=[];closeNote();
    pos=returned=keep?clamp(pos,0,spanEnd()):first();
    document.body.classList.remove('inLibrary');
    $('projects').value=id;setRoute(id);
    document.title=p.title+' · Mixroom';refresh('full');
    let n=0;
    for(const t of all()){
      $('status').textContent='载入 '+(++n)+' / '+all().length;
      if(!cache.has(t.asset)){
        const res=await fetch('/media/'+t.asset);
        if(!res.ok)throw Error('找不到 '+t.name);
        await decode(t.asset,await res.arrayBuffer());
      }
      draw(t);
    }
    ready=true;paintWaves();inspect();center(false);
  }catch(e){setRoute(p?.id||'',true);warn('载入失败，请检查工程并刷新。'+e.message);}
  finally{busy=false;status();}
}
function leaveNotes(){
  if(marker&&!confirm('未保存的标记会丢失，继续吗？'))return false;
  closeNote();return true;
}
$('projects').onchange=async e=>{
  const id=e.target.value;e.target.value=p.id;
  if(leaveNotes()&&await flush())await openProject(id);
};
async function duplicateProject(){
  if(busy||!p||!leaveNotes())return;
  const title=await ask('另存为新工程',p.title+' · 副本');
  if(!title||(!conflict&&!await flush()))return;
  busy=true;status();pause();
  try{
    const data=await api('create',{title,copy:p});
    options([data,...listing]);busy=false;await openProject(data.id,false,data);
  }catch(e){busy=false;status();warn(e.message);}
}
$('new').onclick=()=>beginNew();$('copy').onclick=()=>duplicateProject();


// A single sample clock drives every track and the reference. Read-only media.
const ctx=new AudioContext({sampleRate:44100}),master=ctx.createGain(),split=ctx.createChannelSplitter(2);
master.connect(ctx.destination);master.connect(split);
const meters=[...document.querySelectorAll('.meters i')].map((el,i)=>{
  const a=ctx.createAnalyser();a.fftSize=2048;split.connect(a,i);
  return {el,a,b:new Float32Array(a.fftSize),last:0};
});
function levels(){
  for(const m of meters){
    m.a.getFloatTimeDomainData(m.b);let peak=0;
    for(const x of m.b)peak=Math.max(peak,Math.abs(x));
    const db=20*Math.log10(peak+1e-8);
    m.last=Math.max(clamp((db+54)/54,0,1),m.last-.035);
    m.el.style.clipPath='inset(0 '+((1-m.last)*100)+'% 0 0)';
    m.el.style.backgroundColor=peak>=1?'#ff5656':'';
    m.el.style.backgroundImage=peak>=1?'none':'';
  }
}
async function decode(id,bytes){
  const buf=await ctx.decodeAudioData(bytes);
  const samples=buf.getChannelData(0),other=buf.numberOfChannels>1?buf.getChannelData(1):samples;
  const bins=new Float32Array(Math.ceil(buf.length/128));let top=0;
  for(let j=0;j<bins.length;j++){
    let v=0;const last=Math.min(samples.length,j*128+128);
    for(let i=j*128;i<last;i++)v=Math.max(v,Math.abs(samples[i]),Math.abs(other[i]));
    bins[j]=v;top=Math.max(top,v);
  }
  cache.set(id,{buf,bins,top:Math.max(top,.014)});return buf.duration;
}
const amp=db=>Math.pow(10,db/20);
let playing=false,anchor=0,where=0,limit=0,streams=[],ahead=false;
function audible(t){
  if(t===p.reference)return reference;
  return !reference&&!t.mute&&(t.solo||!p.tracks.some(c=>c.solo));
}
function envelope(t,s){
  const peak=t.crest??1;
  if(t.fadeIn&&s<t.fadeIn)return peak+((t.edgeIn||0)-peak)*clamp(1-s/t.fadeIn,0,1);
  if(t.fadeOut&&s>t.duration-t.fadeOut)return peak+((t.edgeOut||0)-peak)*clamp(1-(t.duration-s)/t.fadeOut,0,1);
  return peak;
}
function mix(){
  master.gain.setTargetAtTime(amp(p.monitorDb),ctx.currentTime,.008);
  for(const n of streams){
    const t=all().find(t=>t.id===n.id);
    if(!t)continue;
    n.vol.gain.setTargetAtTime(audible(t)?amp(t.db):0,ctx.currentTime,.006);
    n.pan.pan.setTargetAtTime(t.pan,ctx.currentTime,.006);
  }
}
// Use the same integer sample boundary for a clip's stop and the next clip's start.
// A floating-point duration passed into start() can make the browser play an extra sample.
function playClip(src,fade,t,begin,until,clock){
  const rate=ctx.sampleRate,frame=x=>Math.round(x*rate);
  const base=frame(begin),head=frame(t.start),first=Math.max(base,head);
  const last=Math.min(frame(until),head+frame(t.duration));
  const at=(frame(clock)+first-base)/rate,offset=(first-head)/rate,to=(last-head)/rate;
  fade.gain.setValueAtTime(envelope(t,offset),at);
  for(const point of [t.fadeIn,t.duration-t.fadeOut,to])
    if(point>offset&&point<=to)fade.gain.linearRampToValueAtTime(envelope(t,point),at+(point-offset));
  src.start(at,(frame(t.offset||0)+first-head)/rate);
  src.stop((frame(clock)+last-base)/rate);
}
function schedule(begin,until,clock){
  for(const t of all()){
    const start=Math.max(begin,t.start),stop=Math.min(until,t.start+t.duration);
    if(stop-start<.00001||!cache.has(t.asset))continue;
    const src=ctx.createBufferSource(),fade=ctx.createGain(),vol=ctx.createGain(),pan=ctx.createStereoPanner();
    src.buffer=cache.get(t.asset).buf;
    src.connect(fade).connect(vol).connect(pan).connect(master);
    vol.gain.value=audible(t)?amp(t.db):0;pan.pan.value=t.pan;
    playClip(src,fade,t,begin,until,clock);
    const node={src,vol,pan,id:t.id};streams.push(node);
    src.onended=()=>{src.disconnect();pan.disconnect();streams=streams.filter(n=>n!==node);};
  }
}
function silence(){
  for(const {src,vol} of streams){
    vol.gain.setTargetAtTime(0,ctx.currentTime,.003);
    try{src.stop(ctx.currentTime+.015);}catch{}
  }
  streams=[];ahead=false;
}
const bounds=()=>loop&&region?region:[first(),end()];
function now(){
  if(!playing)return pos;
  const t=where+Math.max(0,ctx.currentTime-anchor),[a,b]=bounds();
  if(loop&&t>=b&&b>a)return a+(t-b)%(b-a);
  return Math.min(t,limit);
}
function start(){
  if(!ready||busy||!p.tracks.length)return;
  ctx.resume().catch(e=>toast(e.message));silence();
  const [a,b]=bounds();if(pos>=b-.0001||(loop&&pos<a))pos=a;
  if(pos>=b)return;
  anchor=ctx.currentTime+.025;where=pos;limit=b;playing=true;
  schedule(pos,limit,anchor);icon($('play'),'pause');
}
function pause(){
  if(!playing)return;
  pos=now();playing=false;silence();icon($('play'),'play');line();
}
function restart(){if(playing){pos=now();start();}}
function seek(t,follow=true){
  pos=clamp(t,0,spanEnd());
  if(loop&&region&&(pos<region[0]||pos>=region[1])){loop=false;controls();}
  if(playing)start();else returned=pos;
  line();if(follow)center(false);
}
function tick(){
  if(playing){
    const clockEnd=anchor+limit-where,[a,b]=bounds();
    if(loop&&b>a&&!ahead&&ctx.currentTime+.12>=clockEnd){
      schedule(a,b,clockEnd);ahead=true;
    }
    if(ctx.currentTime>=clockEnd){
      if(!loop){pause();pos=returned;line();center(false);return;}
      anchor=clockEnd;where=a;limit=b;ahead=false;
      if(ctx.currentTime>anchor+b-a){pos=now();start();}
    }
    pos=now();line();if(!gesture)center(false);
  }
}
setInterval(tick,26);
function animate(){
  if(playing||meters.some(m=>m.last>0))levels();
  requestAnimationFrame(animate);
}
animate();
$('play').onclick=()=>{if(playing)pause();else{returned=pos;start();}};
$('rewind').onclick=()=>seek(first());
$('stop').onclick=()=>{pause();seek(returned);};
$('loop').onclick=()=>{loop=!loop;if(loop&&region)seek(region[0]);else restart();controls();};
$('range').onclick=()=>{if(region){loop=true;seek(region[0]);controls();if(!playing)$('play').click();}else toast('在上方时间标尺上按住拖动，划出循环区间');};
$('position').onclick=async()=>{
  const s=await ask('定位到时间 · 分:秒.毫秒',abs(pos));
  if(s)try{seek(parseTime(s));}catch(e){toast(e.message);}
};
function audition(use){
  reference=!!p.reference&&use;mix();controls();
}
$('ref').onclick=()=>audition(true);$('edit').onclick=()=>audition(false);
function rangeStyle(el){el.style.setProperty('--at',100*(+el.value-el.min)/(el.max-el.min)+'%');}
function controls(){
  $('compare').hidden=!p.reference;
  for(const [id,on] of Object.entries({edit:!reference,ref:reference,loop,snap})){
    $(id).classList.toggle('on',on);$(id).setAttribute('aria-pressed',on);
  }
  $('tempo').textContent=barAt(pos).bpm;$('monitor').value=p.monitorDb;rangeStyle($('monitor'));
  $('tempo').parentElement.title=p.barMap?'跟随本曲小节速度':'点击设置吸附网格的 BPM';
  $('monitorDb').textContent=p.monitorDb+' dB';
  $('count').textContent=p.tracks.length+' 轨';
  $('format').textContent=reference?'定稿参考 · 只读':'44.1 kHz · 立体声';
  $('hint').textContent=reference?'正在听定稿，切回「当前混音」可听到编辑效果':'B 分割　·　Delete 删除　·　⌘Z 撤销　·　拖两端修剪　·　上角淡入淡出　·　拖中间移动';
  $('flagRange').hidden=!region;
  $('range').textContent=region?abs(region[0],false)+' – '+abs(region[1],false):'拖标尺选区';icon($('range'),'range');
}
$('snap').onclick=()=>{snap=!snap;controls();};
$('tempo').parentElement.title='点此设定吸附网格的 BPM，不改变原音频速度';
$('tempo').parentElement.style.cursor='pointer';
$('tempo').parentElement.onclick=async()=>{
  if(p?.barMap)return toast('本曲按原编排变速吸附，速度跟随播放头');
  const x=await ask('节拍网格 BPM · 30 至 300',p.bpm);
  if(x&&Number(x)>=30&&Number(x)<=300)change(()=>p.bpm=+x);
};


// Timeline and virtualized peak drawing, in project seconds.
function line(){
  if(p?.barMap)$('tempo').textContent=barAt(pos).bpm;
  $('position').textContent=abs(pos);
  $('line').style.left=(label+scale*pos)+'px';
  $('area').hidden=!region;
  if(region){
    $('area').style.left=(label+scale*region[0])+'px';
    $('area').style.width=(region[1]-region[0])*scale+'px';
  }
}
function center(always){
  const x=pos*scale,w=sc.clientWidth-label;
  if(always||x<sc.scrollLeft||x>sc.scrollLeft+w-2)sc.scrollLeft=Math.max(0,x-w*.24);
}
function ruler(){
  const r=$('ruler');r.replaceChildren();
  const gap=[.05,.1,.2,.25,.5,1,2,5,10,15,30,60,120,300,600,1200,3600,7200,14400].find(s=>s*scale>=64)||14400;
  const a=p.origin+sc.scrollLeft/scale,b=Math.min(p.origin+span,p.origin+(sc.scrollLeft+sc.clientWidth)/scale);
  for(let second=Math.ceil(a/gap)*gap;second<=b;second+=gap){
    const tick=make('div','tick',r,gap>=1?fmt(second,false):fmt(second).slice(0,-1));tick.style.left=(second-p.origin)*scale+'px';
  }
  for(const m of p.notes){
    const flag=make('button','flag',r);flag.style.left=m.at*scale+'px';
    if(m.end!=null){
      flag.classList.add('interval');flag.style.width=(m.end-m.at)*scale+'px';
    }
    flag.classList.toggle('resolved',!!m.resolved);
    flag.title=noteTime(m)+' · '+noteSource(m)+' · '+m.text;
    flag.setAttribute('aria-label',flag.title);
    flag.onclick=()=>{jump(m);showNote(m);};flag.onpointerdown=e=>e.stopPropagation();
  }
}
function layout(focus=false){
  if(!p)return;
  if(sc.classList.contains('compact'))
    sc.style.setProperty('--compactHeight',clamp(Math.floor((sc.clientHeight-36)/Math.max(1,p.tracks.length)),34,52)+'px');
  label=document.querySelector('.corner').offsetWidth;
  const width=Math.max(150,sc.clientWidth-label);
  span=spanEnd()+Math.min(3,spanEnd()/45);
  scale=Math.min(2500,width/span*2**Number($('zoom').value));
  $('sheet').style.width=(label+Math.max(width,Math.floor(scale*span)))+'px';
  let div=240/p.bpm*scale;
  while(div<14)div*=4;
  sc.classList.toggle('mapped',!!p.barMap);
  const bars=$('bargrid');bars.replaceChildren();
  let previous=-Infinity;
  for(const at of p.barMap||[]){
    if(at*scale-previous<14)continue;
    previous=at*scale;
    make('i','barline',bars).style.left=(label+previous)+'px';
  }
  if(focus)center(true);
  for(const t of p.tracks){
    const row=rows.get(t.id);if(!row)continue;
    row.lane.style.backgroundSize=div+'px 100%';
    row.lane.style.backgroundPosition=(p.beat*scale)+'px 0';
    draw(t);
  }
  line();ruler();rangeStyle($('zoom'));
}
function draw(t){
  const row=rows.get(t.id);if(!row)return;
  const w=Math.max(3,t.duration*scale),x=t.start*scale;
  row.clip.style.width=w+'px';row.clip.style.left=x+'px';
  row.clip.classList.toggle('thin',w<36);
  if(w<36){
    row.clip.style.setProperty('--in-edge',-clamp(x,0,13)+'px');
    row.clip.style.setProperty('--out-edge',-clamp(scale*span-x-w,0,13)+'px');
  }
  row.left.style.left=clamp(t.fadeIn*scale-6,0,w-13)+'px';
  row.right.style.right=clamp(t.fadeOut*scale-6,0,w-13)+'px';
  const peaks=cache.get(t.asset);if(!peaks)return;
  const left=Math.max(0,Math.floor(sc.scrollLeft-x)-30),right=Math.min(Math.ceil(w),Math.ceil(sc.scrollLeft+sc.clientWidth-label-x)+30);
  if(right<=left)return;
  const vw=right-left,h=row.clip.clientHeight,c=row.canvas,dpr=Math.min(devicePixelRatio,2);
  c.style.left=left+'px';c.style.width=vw+'px';c.style.height=h+'px';
  c.width=vw*dpr;c.height=h*dpr;
  const g=c.getContext('2d');g.scale(dpr,dpr);g.translate(-left,0);
  g.fillStyle=palette.get(t.id);g.globalAlpha=.24;g.fillRect(left,h/2,vw,1);g.globalAlpha=.96;
  const chunk=peaks.buf.sampleRate/128/scale,base=(t.offset||0)*peaks.buf.sampleRate/128;
  for(let i=left;i<right;i++){
    const a=Math.floor(base+i*chunk),b=Math.min(peaks.bins.length,Math.ceil(base+(i+1)*chunk));
    let v=0;for(let j=a;j<b;j++)v=Math.max(v,peaks.bins[j]);
    const height=Math.min(.96,(v/peaks.top)**.7*.89*amp(t.db)**.6*envelope(t,i/scale));
    if(height>.002)g.fillRect(i,(1-height)*h/2,1,Math.max(.75,height*h));
  }
  for(const [a,b] of [[0,t.fadeIn*scale],[w,w-t.fadeOut*scale]]){
    if(a===b)continue;
    g.beginPath();g.moveTo(a,h);g.lineTo(b,0);g.strokeStyle='#effffbe0';g.lineWidth=1.4;g.stroke();
    g.lineTo(a,0);g.closePath();g.fillStyle='#10121966';g.fill();
  }
}
function paintWaves(){p?.tracks.forEach(draw);}
let frame=0,lastScroll=-1;
sc.addEventListener('scroll',()=>{
  if(sc.scrollLeft===lastScroll||frame||!p)return;
  frame=requestAnimationFrame(()=>{lastScroll=sc.scrollLeft;frame=0;if(p){ruler();paintWaves();}});
});
new ResizeObserver(()=>layout()).observe(sc);
$('compact').onclick=()=>{
  const on=sc.classList.toggle('compact');
  $('compact').classList.toggle('on',on);$('compact').setAttribute('aria-pressed',on);
  sc.scrollTop=0;layout();
};
$('zoom').oninput=()=>layout(true);
for(const [id,incr] of [['smaller',-.6],['larger',.6],['fit',-9]]){
  $(id).onclick=()=>{$('zoom').value=+$('zoom').value+incr;layout(true);};
}
function barAt(s){
  const bars=p.barMap;
  if(!bars)return {at:p.beat,bpm:p.bpm,inc:15/p.bpm};
  const i=clamp(bars.findLastIndex(b=>b<=s),0,bars.length-2),d=bars[i+1]-bars[i];
  return {at:bars[i],bpm:Math.round(2400/d)/10,inc:d/16};
}
function grid(s){
  if(!snap)return round(Math.max(0,s));
  const {at,inc}=barAt(s);
  return Math.max(0,at+Math.round((s-at)/inc)*inc);
}
function sourceLength(t){
  return cache.get(t.asset)?.buf.duration??t.sourceDuration??((t.offset||0)+t.duration);
}
function frames(s){return Math.round(s*ctx.sampleRate)/ctx.sampleRate;}
// Slice the existing envelope as well as the audio. Cuts inside fades stay continuous.
function fragment(t,a,b){
  const d=b-a,fi=clamp(t.fadeIn-a,0,d),fo=clamp(b-t.duration+t.fadeOut,0,d-fi);
  return {...t,start:t.start+a,offset:(t.offset||0)+a,sourceDuration:sourceLength(t),
    duration:d,fadeIn:fi,fadeOut:fo,edgeIn:fi?envelope(t,a):0,edgeOut:fo?envelope(t,b):0,
    crest:clamp(envelope(t,a+fi),0,1)};
}
$('cut').onclick=()=>{
  const t=track();
  if(!t||!ready||busy||gesture)return;
  if(p.tracks.length>=128)return toast('已到 128 条上限，请先移除不用的片段');
  const here=playing?now():pos,a=frames((snap?grid(here):here)-t.start);
  if(a<.001||a>t.duration-.001||t.start+a>86400)return toast('请把播放头放到选中波形内部再分割');
  const left=fragment(t,0,a),right=fragment(t,a,t.duration);
  right.id=crypto.randomUUID();right.name=t.name.slice(0,70)+' · 右';
  palette.set(right.id,palette.get(t.id));
  audition(false);
  change(()=>{
    p.tracks.splice(p.tracks.indexOf(t),1,left,right);selected=right.id;
    for(const m of p.notes)if(m.track===t.id){
      if(isClipFlag(m))detachFlag(m,t);
      else if(m.at>=right.start-.5/ctx.sampleRate)m.track=right.id;
    }
  });
  if(!playing)seek(right.start);
  reveal(right.id);toast('已分割，当前选中右段 · 点选要标的片段后按 ⇧F');
};
function trim(t,src,mode,delta,magnet){
  const left=mode==='trimStart',o=src.offset||0,len=sourceLength(src),d=src.duration;
  const anchor=src.start+(left?0:d);
  const shift=frames(magnet?grid(anchor+delta)-anchor:delta);
  const move=left?clamp(shift,Math.max(-o,-src.start),Math.min(86400-src.start,d-.001))
                 :clamp(shift,.001-d,len-o-d);
  t.start=src.start+(left?move:0);t.offset=Math.max(0,o+(left?move:0));t.sourceDuration=len;
  t.duration=d+(left?-move:move);
  t.fadeIn=Math.min(src.fadeIn,t.duration);t.fadeOut=Math.min(src.fadeOut,t.duration-t.fadeIn);
}
$('deleteClip').onclick=$('remove').onclick=()=>{
  const t=track();if(!t||!ready||busy||gesture)return;
  audition(false);
  change(()=>{
    const i=p.tracks.indexOf(t);p.tracks.splice(i,1);
    for(const m of p.notes)if(m.track===t.id)detachFlag(m,t);
    if(marker?.track===t.id)marker.track='';
    selected='';
  });
  toast('已删除「'+t.name+'」 · ⌘Z 撤销');
};
function mouseTime(e){return clamp((e.clientX-sc.getBoundingClientRect().left+sc.scrollLeft-label)/scale,0,span);}
function showTrim(t,mode,e){
  const left=mode==='trimStart',o=t.offset||0,tip=$('trimReadout');
  const bound=left?(o<1e-6?'素材开头':t.start<1e-6?'时间轴起点':''):
    (sourceLength(t)-o-t.duration<1e-6?'素材末尾':'');
  tip.textContent=(left?'入点 ':'出点 ')+fmt(o+(left?0:t.duration))+' · 长度 '+fmt(t.duration)+
    (bound?' · 已到'+bound:t.duration<.00101?' · 最短片段':'');
  tip.hidden=false;
  tip.style.left=clamp(e.clientX-tip.offsetWidth/2,6,innerWidth-tip.offsetWidth-6)+'px';
  tip.style.top=Math.max(6,e.clientY-tip.offsetHeight-21)+'px';
}
function pointer(e,t,mode,overview=false){
  if(e.button!==0||busy||gesture||!ready)return;
  if(t){select(t.id);if(!overview)backToClip();}
  const x=e.clientX,at=mouseTime(e),initial=t&&{...t},before=JSON.stringify(p);
  const trimming=mode==='trimStart'||mode==='trimEnd';
  const perPixel=overview?sourceLength(t)/$('sourceRange').getBoundingClientRect().width:1/scale;
  gesture={before};let moved=false,prev=x,travel=0;
  const target=e.currentTarget;target.setPointerCapture(e.pointerId);
  if(trimming){
    document.body.classList.add('trimming');
    showTrim(t,mode,e);
    gesture.cancel=()=>finish(null,true);
  }
  target.onpointermove=ev=>{
    if(!moved&&Math.abs(ev.clientX-x)<3)return;
    moved=true;const next=mouseTime(ev);
    if(mode==='range'){
      const a=grid(at),b=grid(next);region=Math.abs(a-b)>.12?[Math.min(a,b),Math.max(a,b)]:null;
      line();controls();return;
    }
    if(mode==='seek')return;
    const delta=next-at;
    if(mode==='start')t.start=Math.min(86400,grid(initial.start+delta));
    else if(trimming){
      travel+=(ev.clientX-prev)*(ev.shiftKey?.1:1);prev=ev.clientX;
      trim(t,initial,mode,travel*perPixel,snap&&!ev.shiftKey);
      showTrim(t,mode,ev);
    }
    else{
      const up=mode==='fadeIn',remain=t.duration-(up?t.fadeOut:t.fadeIn);
      t[up?'edgeIn':'edgeOut']=0;
      const offset=up?t.start:t.start+t.duration;
      t[mode]=clamp(round((up?1:-1)*(grid(offset+initial[mode]*(up?1:-1)+delta)-offset)),0,remain);
    }
    draw(t);inspect();
  };
  function finish(ev,cancel=false){
    target.onpointermove=target.onpointerup=target.onpointercancel=target.onlostpointercapture=null;
    gesture=null;
    if(trimming){
      document.body.classList.remove('trimming');$('trimReadout').hidden=true;
      if(target.hasPointerCapture(e.pointerId))target.releasePointerCapture(e.pointerId);
    }
    if(cancel&&trimming){
      Object.assign(t,initial);draw(t);inspect();
    }else if(!moved||mode==='seek'){
      if(mode==='range'){region=null;loop=false;controls();restart();}
      if(!['fadeIn','fadeOut','trimStart','trimEnd'].includes(mode))seek(mouseTime(ev),false);
    }else if(mode==='range'){
      if(region){loop=true;seek(region[0],false);}else{loop=false;restart();}
      controls();
    }else{
      commit(before);audition(false);layout();restart();
    }
    if(dirty)queue();
  }
  target.onpointerup=ev=>finish(ev);
  target.onpointercancel=target.onlostpointercapture=ev=>finish(ev,true);
}
for(const [id,mode] of [['inGrip','trimStart'],['outGrip','trimEnd']]){
  $(id).onpointerdown=e=>{if(track())pointer(e,track(),mode,true);};
  $(id).onkeydown=e=>{
    if(!['ArrowLeft','ArrowRight'].includes(e.key))return;
    e.stopPropagation();e.preventDefault();
    const t=track();if(!ready||!t||busy||gesture)return;
    const delta=(e.key==='ArrowRight'?1:-1)*(e.shiftKey?.001:.01);
    audition(false);change(()=>trim(t,{...t},mode,delta,false),'time');
  };
}
$('ruler').onpointerdown=e=>pointer(e,null,'range');
function select(id){
  selected=id;for(const [k,r] of rows)r.row.classList.toggle('sel',k===id);
  inspect();clipControls();
}
function toggle(t,key){
  if(!t)return;
  audition(false);
  change(()=>{t[key]=!t[key];if(t[key])t[key==='solo'?'mute':'solo']=false;},'level');
}
function buildRows(){
  const box=$('rows');box.replaceChildren();rows.clear();
  p.tracks.forEach((t,i)=>{
    if(!palette.has(t.id))palette.set(t.id,colors[palette.size%colors.length]);
    const row=make('div','row',box);row.dataset.id=t.id;row.style.setProperty('--tone',palette.get(t.id));
    const head=make('div','head',row);head.onclick=()=>{select(t.id);backToClip();};
    const top=make('div','trackline',head);make('small','',top,pad(i+1));make('strong','',top,t.name).title=t.name;
    const bottom=make('div','trackline',head),m=make('button','m',bottom,'M'),s=make('button','s',bottom,'S');
    m.title='静音 · M';s.title='独听，可多选 · S';m.onclick=()=>toggle(t,'mute');s.onclick=()=>toggle(t,'solo');
    const db=make('output','',bottom),lane=make('div','lane',row);
    const clip=make('div','clip',lane),canvas=make('canvas','',clip);
    const left=make('i','handle left',clip),right=make('i','handle right',clip);
    left.title='向右拖出淡入';right.title='向左拖出淡出';
    const trimL=make('i','trim first',clip),trimR=make('i','trim last',clip);
    trimL.title='拖动入点 · 按住 Shift 细调';trimR.title='拖动出点 · 按住 Shift 细调';
    lane.onpointerdown=e=>pointer(e,t,e.target===trimL?'trimStart':e.target===trimR?'trimEnd':e.target===left?'fadeIn':e.target===right?'fadeOut':e.target===lane?'seek':'start');
    rows.set(t.id,{row,head,lane,clip,m,s,db,canvas,left,right});
  });
  if(!p.tracks.length){
    const empty=make('div','empty',box,'把分轨文件拖到此处，或点击右上角导入音轨');
    make('button','primary',empty,'选择本机音频').onclick=()=>$('files').click();
  }
  if(selected&&!track())selected=p.tracks[0]?.id||'';
  select(selected);layout();
}
function rowLevels(){
  const solo=p.tracks.some(t=>t.solo);
  for(const t of p.tracks){
    const r=rows.get(t.id);if(!r)continue;
    r.row.classList.toggle('quiet',t.mute||solo&&!t.solo);
    r.m.classList.toggle('on',t.mute);r.s.classList.toggle('on',t.solo);
    r.db.textContent=(t.db>0?'+':'')+t.db.toFixed(1)+' dB';
  }
}
function refresh(mode){
  if(mode==='full'){buildRows();notes();restart();}
  if(mode==='time'){layout();restart();}
  controls();inspect();rowLevels();mix();status();
}


function inspect(){
  const t=track();$('nothing').hidden=!!t;$('props').hidden=!t;$('reset').disabled=!t;
  if(!t)return;
  flagLabel(t);
  $('props').style.setProperty('--tone',palette.get(t.id));
  $('name').value=t.name;$('start').value=abs(t.start);$('duration').value=fmt(t.duration);
  const a=t.offset||0,b=a+t.duration,len=sourceLength(t);
  $('sourceIn').textContent=fmt(a);$('sourceOut').textContent=fmt(b);
  $('sourceRange').title='原素材长度 '+fmt(len);
  $('sourceSpan').style.left=100*a/len+'%';
  $('sourceSpan').style.right=100*Math.max(0,1-b/len)+'%';
  for(const [id,v,min,max] of [['inGrip',a,Math.max(0,a-t.start),b-.001],['outGrip',b,a+.001,len]]){
    const grip=$(id);grip.setAttribute('aria-valuetext',fmt(v));
    for(const [key,value] of [['min',min],['max',max],['now',v]])grip.setAttribute('aria-value'+key,value.toFixed(3));
  }
  $('db').value=+t.db.toFixed(2);$('gain').value=t.db;rangeStyle($('gain'));
  $('pan').value=t.pan*100;$('panLabel').textContent=t.pan===0?'居中':(t.pan<0?'左 ':'右 ')+Math.round(Math.abs(t.pan)*100);
  for(const key of ['fadeIn','fadeOut'])$(key).value=+t[key].toFixed(4);
  for(const key of ['mute','solo'])$(key).classList.toggle('on',t[key]);
  $('up').disabled=p.tracks[0]===t;$('down').disabled=p.tracks.at(-1)===t;
}
for(const key of ['name','db','start','duration','fadeIn','fadeOut']){
  $(key).onkeydown=e=>{if(e.key==='Enter')e.target.blur();if(e.key==='Escape'){inspect();e.target.blur();}};
  $(key).onchange=e=>{
    const t=track();if(!t||busy)return;
    try{
      const value=e.target.value.trim();if(!value)throw Error('不能为空');
      if(key==='duration'){
        const d=parseTime(value,0);
        if(d<.001)throw Error('片段至少保留 1 毫秒');
        if(d>sourceLength(t)-(t.offset||0)+.0005)throw Error('已到原素材末尾，最长可用 '+fmt(sourceLength(t)-(t.offset||0)));
        audition(false);change(()=>trim(t,{...t},'trimEnd',d-t.duration,false),'time');return;
      }
      let v=key==='name'?value:key==='start'?parseTime(value):Number(value);
      if(key==='db')v=clamp(round(v),-60,12);
      if(key.startsWith('fade')){
        const max=t.duration-t[key==='fadeIn'?'fadeOut':'fadeIn'];
        if(v>max||v<0)throw Error('淡入和淡出之和不能超过片段长度');
      }
      if(key!=='name')audition(false);
      change(()=>{t[key]=v;if(key.startsWith('fade'))t[key==='fadeIn'?'edgeIn':'edgeOut']=0;},key==='name'?'full':key==='db'?'level':'time');
      draw(t);
    }catch(err){toast(err.message);inspect();}
  };
}
for(const [id,key,ratio] of [['gain','db',1],['pan','pan',100],['monitor','monitorDb',1]]){
  const slider=$(id);
  slider.oninput=()=>{
    if(busy||!p)return;
    const t=id==='monitor'?p:track();if(!t)return;
    if(!gesture)gesture={before:JSON.stringify(p),id};
    t[key]=Number(slider.value)/ratio;
    if(id!=='monitor'){
      audition(false);inspect();rowLevels();if(id==='gain')draw(t);
    }else{controls();mix();}
  };
  slider.onchange=()=>{
    if(gesture?.id!==id)return;
    const {before}=gesture;gesture=null;commit(before);if(dirty)queue();
  };
}
$('pan').ondblclick=()=>change(()=>track().pan=0,'level');
for(const key of ['mute','solo'])$(key).onclick=()=>toggle(track(),key);
$('reset').onclick=()=>{
  audition(false);
  change(()=>Object.assign(track(),{pan:0,db:0,fadeIn:0,fadeOut:0,edgeIn:0,edgeOut:0,crest:1}),'time');
};
for(const [id,d] of [['up',-1],['down',1]])$(id).onclick=()=>change(()=>{
  const i=p.tracks.indexOf(track());
  p.tracks.splice(i+d,0,...p.tracks.splice(i,1));
});
function jump(m){
  if(m.kind==='transition'){loop=false;region=m.end!=null?[m.at,m.end]:null;controls();}
  if(m.track&&rows.has(m.track)){
    select(m.track);reveal(m.track);
  }
  seek(m.at);center(true);
}
function reveal(id){
  const row=rows.get(id).row;
  const top=row.getBoundingClientRect().top-sc.getBoundingClientRect().top;
  if(top<35)sc.scrollTop+=top-35;
  else if(top+row.offsetHeight>sc.clientHeight)sc.scrollTop+=top+row.offsetHeight-sc.clientHeight;
}
// A clip flag is bound until that clip is split or removed. Keep its original window on the ruler.
function isClipFlag(m){return m.kind==='transition'&&!!m.track&&m.end!=null;}
function detachFlag(m,t){
  if(isClipFlag(m))m.sourceName=t.name;
  m.track='';
}
function noteTime(m){return abs(m.at)+(m.end==null?'':' – '+abs(m.end));}
function noteSource(m){
  const t=p.tracks.find(t=>t.id===m.track);
  if(t)return (isClipFlag(m)?'整段 · ':'')+t.name;
  if(m.sourceName)return '固定区间 · 原片段 '+m.sourceName;
  return m.end==null?'时间点':'选区';
}
function pendingClip(t){return p.notes.find(m=>isClipFlag(m)&&m.track===t.id&&!m.resolved);}
function flagLabel(t){
  const btn=$('flagClip'),marked=!!pendingClip(t);
  btn.classList.toggle('marked',marked);
  btn.querySelector('strong').textContent=marked?'已标整段':'标记整段';
  btn.querySelector('time').textContent=noteTime({at:t.start,end:t.start+t.duration});
  btn.title=(marked?'查看标记':'标记整个选中片段')+' · Shift + F';
}
function backToClip(){if(!marker)document.querySelector('aside').scrollTop=0;}
function showNote(m){
  const aside=document.querySelector('aside'),list=document.querySelector('.markers');
  let target=null;
  for(const el of $('notes').children){
    const active=!!m&&el.dataset.note===m.id;
    el.classList.toggle('active',active);
    if(active)target=el;
  }
  const top=(target||list).getBoundingClientRect().top-aside.getBoundingClientRect().top;
  aside.scrollTop+=top-(target?46:0);
}
function editNotes(fn){
  if(!p||busy||gesture||conflict)return false;
  const before=JSON.stringify(p),spanBefore=spanEnd();
  fn();commit(before);notes();
  if(spanEnd()!==spanBefore)layout();else ruler();
  return true;
}
const flagDefault='衔接待检查';
function addFlag(at,end,t){
  if(!ready||busy||gesture||conflict)return;
  if(marker)return toast('请先保存或取消正在写的备注');
  const prev=t?pendingClip(t):p.notes.find(m=>m.kind==='transition'&&!m.resolved&&!m.track&&m.at===at&&m.end===end);
  if(prev){showNote(prev);return toast('已标记，可在列表补充备注');}
  if(p.notes.length>=2000)return toast('标记已满，请先整理旧标记');
  if(at>100800||end>100800)return toast('超出工程标记时间范围');
  const m={id:crypto.randomUUID(),at,track:t?.id||'',kind:'transition',resolved:false,text:flagDefault};
  if(end!=null)m.end=end;
  if(editNotes(()=>p.notes.push(m))){
    showNote(m);toast('已标记'+(t?'整段':end!=null?'选区':'此处')+' · '+noteTime(m));
  }
}
$('flagClip').onclick=()=>{
  const t=track();if(t)addFlag(t.start,t.start+t.duration,t);
};
$('flagNow').onclick=()=>addFlag(round(now()));
$('flagRange').onclick=()=>{if(region)addFlag(...region);};
$('showNotes').onclick=()=>showNote();
$('backClip').onclick=()=>{if(leaveNotes())backToClip();};
function listenNote(m){
  const a=Math.max(0,m.at-3),b=Math.min(end(),(m.end??m.at)+3);
  if(!ready||busy||b<=a)return toast('标记附近没有可播放的素材');
  pause();jump(m);region=[a,b];loop=true;controls();seek(a);start();
  toast('循环回听 · 前后各留 3 秒 · Esc 退出循环');
}
function closeNote(){marker=null;$('comment').hidden=true;$('text').value='';}
function writeNote(m){
  if(busy||conflict||marker&&!leaveNotes())return;
  if(!m&&p.notes.length>=2000)return toast('标记已满，请先整理旧标记');
  marker=m?{...m}:{at:round(now()),track:selected,id:crypto.randomUUID(),text:''};
  $('place').textContent=noteTime(marker)+' · '+noteSource(marker);
  $('comment').hidden=false;$('text').value=m?.kind==='transition'&&m.text===flagDefault?'':marker.text;
  showNote();$('text').focus();
}
function notes(){
  const list=$('notes');list.replaceChildren();$('noteCount').textContent=p.notes.length;
  const pending=p.notes.filter(m=>m.kind==='transition'&&!m.resolved);
  $('pendingCount').textContent=pending.length;
  $('showNotes').title=pending.length+' 处待检查 · 查看全部标记与留言';
  $('showNotes').setAttribute('aria-label','标记列表，'+pending.length+' 处待检查');
  const marked=new Set(pending.filter(isClipFlag).map(m=>m.track));
  for(const [id,r] of rows)r.row.classList.toggle('marked',marked.has(id));
  if(track())flagLabel(track());
  for(const m of [...p.notes].sort((a,b)=>a.at-b.at)){
    const el=make('div','note',list),title=make('div','noteTitle',el);
    el.dataset.note=m.id;el.classList.toggle('resolved',!!m.resolved);
    const time=make('button','locate',title);make('time','',time,noteTime(m));
    time.title='定位到标记起点';
    if(m.kind==='transition')make('span','state',title,m.resolved?'已处理':'待检查');
    make('div','sourceName',el,noteSource(m)).title=noteSource(m);
    make('p','',el,m.text);
    el.onclick=()=>{jump(m);showNote(m);};
    const bar=make('div','noteActions',el);
    function action(label,fn){
      const b=make('button','',bar,label);
      b.onclick=e=>{e.stopPropagation();fn();};return b;
    }
    action('回听',()=>listenNote(m)).title='循环回听标记及前后各 3 秒 · Esc 退出循环';
    action('备注',()=>writeNote(m));
    if(m.kind==='transition')action(m.resolved?'重开':'已处理',()=>{
      if(editNotes(()=>{m.resolved=!m.resolved;}))showNote(m);
    });
    action('删除',()=>{
      if(marker?.id===m.id&&!leaveNotes())return;
      if(editNotes(()=>{p.notes=p.notes.filter(n=>n.id!==m.id);}))toast('已删除标记 · ⌘Z 撤销');
    }).title='只删除标记，保留音频片段';
  }
  if(!p.notes.length)make('div','empty',list,'选中片段按 ⇧F 标记整段，或按 F 标记播放位置');
}
$('mark').onclick=()=>writeNote();
$('cancel').onclick=closeNote;
$('comment').onsubmit=e=>{
  e.preventDefault();
  const text=$('text').value.trim();
  if(!marker||!text)return;
  let m=p.notes.find(n=>n.id===marker.id);
  if(!m&&marker.text)return toast('这条标记已被撤销，请先恢复标记');
  if(editNotes(()=>{
    if(!m){
      m={...marker};if(!p.tracks.some(t=>t.id===m.track))m.track='';
      p.notes.push(m);
    }
    m.text=text;
  })){closeNote();showNote(m);}
};
async function importFiles(files){
  if(!p||busy||conflict||!files.length||!await flush())return;
  if(files.length+p.tracks.length>128){toast('当前工程最多支持 128 条音轨');return;}
  pause();busy=true;status();
  const at=p.tracks.length?round(pos):0,added=[],failed=[];
  for(const file of files){
    try{
      $('status').textContent='导入 '+(added.length+failed.length+1)+' / '+files.length;
      const ext=file.name.split('.').pop().toLowerCase();
      if(!/^(wav|mp3|flac|aiff?|m4a|ogg|aac|opus|webm)$/.test(ext)||file.size>512*1024**2)throw Error('请用 512 MB 以内的音频文件');
      const id=crypto.randomUUID(),duration=await decode(id,await file.arrayBuffer());
      if(duration>14400)throw Error('单轨超过 4 小时');
      const {asset}=await api('media/'+ext,file);cache.set(asset,cache.get(id));cache.delete(id);
      added.push({id,name:file.name.replace(/\.[^.]*$/,'').trim().slice(0,75)||'音轨',asset,duration,start:at,
        db:0,pan:0,mute:false,solo:false,fadeIn:0,fadeOut:0});
    }catch(err){failed.push(file.name+' · '+err.message);}
  }
  busy=false;status();
  if(added.length){
    selected=added[0].id;reference=false;
    change(()=>p.tracks.push(...added));
    reveal(selected);seek(at);toast('已在 '+abs(at)+' 放入 '+added.length+' 轨');
  }
  if(failed.length)warn('以下音频未能导入，请检查格式。'+failed.join(' / '));
}
$('import').onclick=()=>$('files').click();
$('files').onchange=e=>{importFiles([...e.target.files]);e.target.value='';};
window.ondragover=e=>{e.preventDefault();document.body.classList.add('drop');};
window.ondragleave=e=>{if(!e.relatedTarget)document.body.classList.remove('drop');};
window.ondrop=e=>{e.preventDefault();document.body.classList.remove('drop');
  const files=[...e.dataTransfer.files];
  if(!files.length||busy||$('dialog').open)return;
  if($('newDialog').open)chooseFiles(files);
  else if(!p)beginNew(files);
  else importFiles(files);
};
window.onkeydown=e=>{
  if(e.key==='Escape'&&gesture?.cancel){e.preventDefault();gesture.cancel();return;}
  if(!p||busy||e.target.isContentEditable||e.target.matches('input:not([type=range]),textarea,select')||$('newDialog').open||$('dialog').open||gesture)return;
  const mod=e.ctrlKey||e.metaKey,k=e.key.toLowerCase();
  if(mod&&k==='z'){e.preventDefault();$(e.shiftKey?'redo':'undo').click();return;}
  if(mod&&k==='s'){e.preventDefault();$('status').click();return;}
  if(mod||e.altKey)return;
  const flagFocus=e.target.closest('.markers,.flagTools,.flag,#flagClip');
  if(flagFocus&&k==='enter'&&e.target.matches('button'))return;
  if((k==='delete'||k==='backspace')&&!e.target.matches('input')){
    if(flagFocus){e.preventDefault();return;}
    e.preventDefault();if(!e.repeat&&!e.shiftKey)$('deleteClip').click();return;
  }
  const cmd={' ':'play',enter:'rewind',m:'mute',s:'solo',l:'loop',n:'mark',b:'cut',f:e.shiftKey?'flagClip':'flagNow'};
  if(cmd[k]){e.preventDefault();if(!e.repeat)$(cmd[k]).click();}
  if(k==='escape'){loop=false;region=null;line();controls();restart();}
  if(!e.target.matches('input')&&['arrowleft','arrowright'].includes(k)){
    e.preventDefault();seek(pos+(k==='arrowleft'?-1:1)*(e.shiftKey?1:.1));
  }
};
// The library reads only project metadata. Audio is decoded on opening an editor.
function setRoute(id,replace=false){
  const hash=id?'#'+id:'';
  if(location.hash!==hash)history[replace?'replaceState':'pushState'](null,'',location.pathname+location.search+hash);
}
function drawOverview(project){
  const canvas=$('overview'),w=canvas.width=980,h=canvas.height=324,ctx=canvas.getContext('2d');
  ctx.fillStyle='#c0f9f018';
  for(let x=0;x<w;x+=w/16)ctx.fillRect(x,0,2,h);
  if(!project?.tracks.length)return;
  const tracks=project.tracks,extent=Math.max(...tracks.map(t=>t.start+t.duration)),step=h/tracks.length;
  const height=Math.min(34,step*.76);
  tracks.forEach((t,i)=>{
    ctx.fillStyle=colors[i%colors.length];
    ctx.fillRect(w*t.start/extent,step*(i+.5)-height/2,Math.max(2,w*t.duration/extent),height);
  });
}
const tempoLabel=item=>item.variable?'变速':item.bpm+' BPM';
function renderList(){
  const list=$('projectList'),filter=$('findProject').value.trim().toLowerCase();
  list.replaceChildren();
  listing.forEach((item,i)=>{
    if(!item.title.toLowerCase().includes(filter))return;
    const row=make('button','projectGrid',list);icon(row,'arrow');
    const name=make('span','projectName',row),deco=make('i','',name);
    deco.style.color=colors[i%colors.length];icon(deco,'tracks');
    make('strong','',name,item.title);make('small','',name,'r'+item.revision);
    const d=new Date(item.updated);
    const date=d.getFullYear()+'/'+pad(d.getMonth()+1)+'/'+pad(d.getDate())+' '+pad(d.getHours())+':'+pad(d.getMinutes());
    for(const value of [item.tracks+' 轨',fmt(item.duration,false),tempoLabel(item),date])make('span','',row,value);
    row.onclick=()=>openProject(item.id);
  });
  if(!list.childElementCount)make('div','noResults',list,'未找到匹配的工程');
}
$('findProject').oninput=renderList;
let requestNo=0;
async function loadLibrary(id=''){
  const n=++requestNo;
  try{
    const data=await api('projects');
    if(n!==requestNo||busy||p)return;
    options(data.projects);
    $('connection').textContent='本机已连接';$('connection').classList.add('online');
    $('retry').hidden=true;status();
    const recent=listing[0];
    $('blank').hidden=!!recent;
    $('libTools').hidden=$('projectTable').hidden=$('resume').hidden=!recent;
    $('total').textContent=listing.length;
    renderList();
    const issues=data.unavailable?.length?[data.unavailable.length+' 个工程暂时无法读取，原文件仍保留。']:[];
    if(id&&!listing.some(item=>item.id===id)){
      issues.push('找不到链接中的工程，请从项目库选择。');setRoute('',true);id='';
    }
    warn(issues.join(' '));
    if(id)return openProject(id);
    if(!recent)return;
    $('recentTitle').textContent=recent.title;
    $('recentMeta').textContent=[recent.tracks+' 轨',fmt(recent.duration,false),tempoLabel(recent),'r'+recent.revision].join('   ·   ');
    $('continue').onclick=()=>openProject(recent.id);
    drawOverview(null);
    const project=await api('project/'+recent.id);
    if(n===requestNo&&!p)drawOverview(project);
  }catch(e){
    if(n!==requestNo||p)return;
    $('connection').textContent='连接中断';$('connection').classList.remove('online');
    $('retry').hidden=false;status();
    warn('请双击「打开多轨工作台.command」，再点重新连接。'+e.message);
  }
}
async function navigate(id=''){
  const current=p?.id||'';
  if(busy||gesture||$('newDialog').open||$('dialog').open||!leaveNotes()||!await flush()){
    setRoute(current,true);return;
  }
  if(id&&p&&listing.some(item=>item.id===id))return openProject(id);
  pause();clearTimeout(timer);p=null;ready=false;selected='';conflict=false;undo=[];redo=[];
  rows.clear();cache.clear();palette.clear();$('rows').replaceChildren();$('toast').hidden=true;
  document.body.classList.add('inLibrary');document.title='项目库 · Mixroom';
  $('findProject').value='';$('library').scrollTop=0;
  status();setRoute(id);await loadLibrary(id);
}
$('home').onclick=()=>navigate();
window.onhashchange=()=>navigate(location.hash.slice(1));
function refreshLibrary(){
  if(!p&&!busy&&!$('newDialog').open)loadLibrary(location.hash.slice(1));
}
$('retry').onclick=refreshLibrary;
window.addEventListener('focus',refreshLibrary);

let pendingFiles=[];
function chooseFiles(files){
  pendingFiles=files;
  if(files.length&&!$('newTitle').value.trim())$('newTitle').value=files[0].name.replace(/\.[^.]+$/,'').slice(0,100);
  $('newHint').textContent=files.length?'已选 '+files.length+' 个文件，将从 00:00 分轨对齐。':'可多选，也可以先创建空白工程。';
}
function beginNew(files=[]){
  if(busy||conflict||(!p&&$('makeNew').disabled))return;
  pause();$('newForm').reset();$('createError').hidden=true;chooseFiles(files);
  $('newDialog').showModal();$('newTitle').select();
}
$('makeNew').onclick=()=>beginNew();
$('pickAudio').onclick=()=>$('newFiles').click();
$('newFiles').onchange=e=>chooseFiles([...e.target.files]);
$('newDialog').oncancel=e=>{if($('confirmNew').disabled)e.preventDefault();};
$('newDialog').onclose=()=>{pendingFiles=[];$('newFiles').value='';};
$('cancelNew').onclick=()=>$('newDialog').close();
$('newForm').oninput=()=>{$('createError').hidden=true;};
$('newForm').onsubmit=async event=>{
  event.preventDefault();
  const title=$('newTitle').value.trim(),bpm=$('newBpm').valueAsNumber,files=pendingFiles;
  const fail=msg=>{$('createError').textContent=msg;$('createError').hidden=false;};
  if(busy||$('confirmNew').disabled)return;
  if(!title)return fail('请填写工程名称。');
  if(files.length>128)return fail('一个工程最多支持 128 条音轨。');
  $('confirmNew').disabled=$('cancelNew').disabled=true;
  try{
    if(!leaveNotes())return;
    if(!await flush())return fail('当前工程未保存，请先取消并重试保存。');
    busy=true;status();
    const project=await api('create',{title,bpm});
    $('newDialog').close();options([project,...listing]);busy=false;
    await openProject(project.id,false,project);
    if(files.length&&p?.id===project.id&&ready)await importFiles(files);
  }catch(e){fail(e.message);}
  finally{busy=false;$('confirmNew').disabled=$('cancelNew').disabled=false;status();}
};
document.title='项目库 · Mixroom';status();refreshLibrary();setInterval(poll,1900);
