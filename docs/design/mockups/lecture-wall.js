// Mockup behaviour with made-up data. The app will load and save real notes instead.
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const root=document.documentElement,calm=matchMedia('(prefers-reduced-motion: reduce)');
const OUT='cubic-bezier(.23,1,.32,1)',MAX=280,MAX_Q=200;
const SHORT='What slowed your team down this week?';
const LONG='Think about the last two weeks of your group project. What is one problem that slowed your team down, what did you try first, and what would you tell another team to do differently if they hit it?';
const START=[['Security groups. We blocked our own load balancer for two hours.','Aina'],['Waiting for the lab to start again after the timer ran out','Marcus'],['Nobody agreed on table names, so we had three versions of the same table.','Priya'],['Merge conflicts','Wei Jie'],['The health check kept failing because it needed the database. When the database was slow, every server looked broken and got replaced.','Hafiz'],['Works on my laptop, not on EC2','Chloe'],['We wrote the report last instead of as we went.','Daniel'],['Python version on the server was older than ours','Nurul'],['Too many meetings, not enough decisions','Sanjay'],['Forgot to turn on public IPs, so the servers could not reach GitHub.','Mei Ling'],['Understanding which permissions the lab lets us change','Omar'],['One person knew how everything worked and then they got sick.','Grace']];
const LATER=[['We tested scaling once and assumed it was fine.','Irfan'],['Reading error logs properly would have saved us a day','Yasmin'],['Shell script had Windows line endings!','Kai'],['Costs. We left a load balancer running all weekend.','Divya'],['Group chat got too noisy to find anything','Ben']];
let seq=0,question=SHORT;

// The size step depends only on length, so the server can set it too.
const lengthStep=t=>t.length<=60?'short':t.length<=120?'medium':'long';
function setQuestion(t){question=t;$$('[data-q]').forEach(h=>{h.textContent=t;h.dataset.len=lengthStep(t)})}

class Notes{
  constructor(host,columns,owner){Object.assign(this,{host,columns,owner,unseen:0});
    this.wrap=$('.cols',host);this.toast=$('.toast',host);this.pill=$('.pill',host);this.list=$('.list',host);
    $('button',this.toast).onclick=()=>this.undo();
    this.pill.onclick=()=>{this.firstNew?.scrollIntoView({block:'center',behavior:calm.matches?'auto':'smooth'});this.seen()};
    [this.list,$('.scroll',host)].forEach(e=>e?.addEventListener('scroll',()=>{if(this.unseen&&this.visible(this.lastNew))this.seen()},{passive:true}));
    this.fill(START)}
  scroller(){return getComputedStyle(this.list).overflowY==='auto'?this.list:$('.scroll',this.host)}
  visible(el){const a=el.getBoundingClientRect(),b=this.scroller().getBoundingClientRect();return a.top<b.bottom-60}
  seen(){this.unseen=0;this.pill.classList.remove('on')}
  fill(rows){this.notes=rows.map(([text,name],i)=>({id:++seq,text,name,mine:!this.owner&&i===3}));this.seen();this.draw()}
  draw(){const n=this.columns();this.n=n;this.wrap.style.gridTemplateColumns=`repeat(${n},minmax(0,1fr))`;
    this.cols=Array.from({length:n},()=>Object.assign(document.createElement('div'),{className:'col'}));
    this.wrap.replaceChildren(...this.cols);this.notes.forEach(x=>this.place(x));this.empty()}
  empty(){const none=!this.notes.length;if(this.owner)this.host.classList.toggle('empty',none);else $('.nonotes',this.host).hidden=!none}
  shortest(){const h=c=>c.lastElementChild?c.lastElementChild.offsetTop+c.lastElementChild.offsetHeight:0;return this.cols.reduce((a,b)=>h(b)<h(a)-1?b:a)}
  place(x){const el=document.createElement('article');el.className='note';
    const p=document.createElement('p');p.textContent=x.text;
    const f=document.createElement('footer'),who=document.createElement('span');who.textContent=x.name;f.append(who);el.append(p,f);x.el=el;x.foot=f;this.controls(x);
    const col=this.shortest(),above=col.lastElementChild?.dataset.c;let c=x.id%4+1;if(String(c)===above)c=c%4+1; // never the colour of the note above
    el.dataset.c=c;el.style.setProperty('--c',`var(--n${c})`);col.append(el);return el}
  controls(x){$$('button,.state',x.foot).forEach(e=>e.remove());x.foot.firstChild.textContent=x.state==='failed'?'Not sent':x.name;
    const btn=(t,fn)=>{const b=document.createElement('button');b.textContent=t;b.onclick=fn;x.foot.append(b);return b};
    if(x.state==='sending')x.foot.append(Object.assign(document.createElement('span'),{className:'state',textContent:'Sending…'}));
    else if(x.state==='failed')btn('Try again',()=>this.send(x,false));
    else if(this.owner||x.mine)btn('Delete',()=>this.remove(x)).setAttribute('aria-label','Delete note by '+x.name)}
  add(x){this.notes.push(x);this.empty();const el=this.place(x);
    el.animate(calm.matches?[{opacity:0},{opacity:1}]:[{opacity:0,transform:'translateY(12px) scale(.98)'},{opacity:1,transform:'none'}],{duration:260,easing:OUT});
    if(!x.mine&&this.host.checkVisibility()&&!this.visible(el)){if(!this.unseen)this.firstNew=el;this.lastNew=el;this.unseen++;this.pill.textContent=this.unseen===1?'1 new note':`${this.unseen} new notes`;this.pill.classList.add('on')}
    return el}
  send(x,fail){x.state='sending';this.controls(x);setTimeout(()=>{x.state=fail?'failed':'';this.controls(x)},900)}
  slide(col,change){const old=new Map([...col.children].map(e=>[e,e.getBoundingClientRect().top]));change();
    if(!calm.matches)[...col.children].forEach(e=>{const d=old.get(e)-e.getBoundingClientRect().top;if(d)e.animate([{transform:`translateY(${d}px)`},{transform:'none'}],{duration:260,easing:OUT})})}
  remove(x){const col=x.el.parentElement,next=x.el.nextSibling;this.gone={x,col,next};x.el.inert=true;
    const a=x.el.animate([{opacity:1},{opacity:0,transform:calm.matches?'none':'scale(.97)'}],{duration:150,easing:OUT,fill:'forwards'});
    this.notes=this.notes.filter(n=>n!==x);
    setTimeout(()=>{x.el.inert=false;if(!this.notes.includes(x))this.slide(col,()=>x.el.remove());a.cancel();this.empty()},150);
    this.toast.classList.add('on');clearTimeout(this.t);this.t=setTimeout(()=>this.toast.classList.remove('on'),5000)}
  undo(){const g=this.gone;if(!g)return;this.gone=null;this.notes.push(g.x);this.empty();g.x.el.inert=false;
    if(!g.x.el.isConnected)this.slide(g.col,()=>g.col.insertBefore(g.x.el,g.next?.parentElement===g.col?g.next:null));
    g.x.el.animate([{opacity:0},{opacity:1}],{duration:200,easing:OUT});this.toast.classList.remove('on')}
}

function counter(ta,out,button,max,from){const run=()=>{const n=ta.value.length,left=max-n;button.disabled=!ta.value.trim()||left<0;out.textContent=n<from?'':left>=0?`${left} left`:`${-left} over the limit`;out.classList.toggle('over',left<0)};ta.addEventListener('input',run);run();return run}

function student(host,start){
  host.append($('#student').content.cloneNode(true));const page=$('.student',host);
  const notes=new Notes(page,()=>{const w=page.clientWidth;return w<700?1:w<1000?2:w<1500?3:4},false);
  const ta=$('textarea',page),post=$('.post',page),join=$('.joinpage',page),under=$('.scroll',page),bar=$('.addbar',page);let me='You';
  const run=counter(ta,$('.count',page),post,MAX,210);
  const lock=()=>{const open=page.classList.contains('open'),joining=!join.hidden;under.inert=joining||(open&&page.clientWidth<700);bar.inert=joining||open;$('.composer',page).inert=!open};
  const open=(on,quiet)=>{page.classList.toggle('open',on);lock();if(on)ta.style.setProperty('--c',`var(--n${(seq+1)%4+1})`);if(!quiet)(on?ta:$('.add',page)).focus({preventScroll:true})};
  $('.add',page).onclick=()=>open(true);$('.cancel',page).onclick=$('.scrim',page).onclick=()=>open(false);
  page.addEventListener('keydown',e=>{if(e.key==='Escape'&&page.classList.contains('open'))open(false)});
  post.onclick=()=>{const x={id:++seq,text:ta.value.trim(),name:me,mine:true},fail=$('#fail').checked;$('#fail').checked=false;ta.value='';run();open(false);const el=notes.add(x);notes.send(x,fail);el.scrollIntoView({block:'center',behavior:calm.matches?'auto':'smooth'})};
  ta.addEventListener('keydown',e=>{if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)&&!post.disabled)post.click()});
  $('form',join).onsubmit=e=>{e.preventDefault();me=$('input',join).value.trim()||'You';const a=join.animate([{opacity:1},{opacity:0,transform:calm.matches?'none':'translateY(-10px)'}],{duration:220,easing:OUT});setTimeout(()=>{join.hidden=true;a.cancel();lock()},210)};
  join.hidden=start!=='join';
  if(start==='write'){ta.value='We changed the port in one place and forgot the other three. Next time we will keep every setting in one file, write down who changed it and when, and check that file first before anyone starts guessing about networks or permissions again.';run();open(true,true)}
  lock();notes.rejoin=()=>{join.hidden=false;lock()};return notes}

// Lecturer's boards
let boards=[{t:SHORT,d:'30 Dec 2026',open:true},{t:'Which AWS service still confuses you?',d:'22 Dec 2026',open:true},{t:LONG,d:'15 Dec 2026',open:true},{t:'One thing you want covered before the test',d:'8 Dec 2026',open:false},{t:'Project ideas',d:'24 Nov 2026',open:false}].map((b,i)=>({...b,c:i%4+1}));
let editing=null,doomed=null;
const shutMenus=()=>$$('.menu.on').forEach(m=>{m.classList.remove('on');m.previousElementSibling.setAttribute('aria-expanded',false)});
function drawBoards(){$('.tiles').replaceChildren(...boards.map(b=>{const el=$('#tile').content.firstElementChild.cloneNode(true);
  el.classList.toggle('closed',!b.open);el.style.setProperty('--c',`var(--n${b.c})`);
  const a=$('a',el);a.textContent=b.t;a.onclick=e=>{e.preventDefault();setQuestion(b.t);wall.fill(b.fresh?[]:START);view('wall')};
  $('time',el).textContent=b.open?b.d:`Closed, ${b.d}`;
  const [more,ren,shut,del]=$$('button',el),menu=$('.menu',el);more.setAttribute('aria-label','Options for '+b.t);
  more.onclick=e=>{e.stopPropagation();const on=!menu.classList.contains('on');shutMenus();menu.classList.toggle('on',on);more.setAttribute('aria-expanded',on)};
  shut.textContent=b.open?'Close board':'Reopen board';
  ren.onclick=()=>edit(b);shut.onclick=()=>{b.open=!b.open;drawBoards()};del.onclick=()=>{shutMenus();doomed=b;$('#sure').showModal()};return el}));
  $('.noboards').hidden=boards.length>0}
addEventListener('click',shutMenus);addEventListener('keydown',e=>{if(e.key==='Escape')shutMenus()});
const q=$('#ask textarea'),runQ=counter(q,$('#ask .count'),$('#ask .primary'),MAX_Q,140);
function edit(b){shutMenus();editing=b;$('#ask h2').textContent=b?'Rename board':'New board';$('#ask .primary').textContent=b?'Save question':'Create board';q.value=b?b.t:'';runQ();$('#ask').showModal();q.focus()}
$('#new').onclick=()=>edit(null);
$('#ask form').onsubmit=e=>{e.preventDefault();const t=q.value.trim();$('#ask').close();if(editing){editing.t=t;drawBoards();return}
  boards.unshift({t,d:'30 Dec 2026',open:true,c:boards.length%4+1,fresh:true});drawBoards();setQuestion(t);wall.fill([]);view('wall')};
$('#sure form').onsubmit=e=>{e.preventDefault();boards=boards.filter(b=>b!==doomed);$('#sure').close();drawBoards()};
$$('dialog .cancel').forEach(b=>b.onclick=()=>b.closest('dialog').close());

const wall=new Notes($('.wall'),()=>innerWidth<1100?2:3,true);
const laptop=student($('#laptop'),'board');
const phones=[['Join','join'],['Board','board'],['Writing a note','write']].map(([label,start])=>{const f=document.createElement('figure'),c=document.createElement('figcaption'),p=document.createElement('div');c.textContent=label;p.className='phone';f.append(c,p);$('#phones').append(f);return student(p,start)});
const all=[wall,laptop,...phones];

$('#qr').onclick=()=>$('#big').showModal();
$('#copy').onclick=e=>{ // navigator.clipboard is missing on plain HTTP, so fall back to selecting the text
  const text=$('.url').textContent,b=e.currentTarget;let ok=false;
  const t=Object.assign(document.createElement('textarea'),{value:'http://'+text});document.body.append(t);t.select();try{ok=document.execCommand('copy')}catch{}t.remove();
  if(!ok)getSelection().selectAllChildren($('.url'));b.textContent=ok?'Link copied':'Press Ctrl+C';setTimeout(()=>b.textContent='Copy link',2000)};
$('#close').onclick=e=>{const shut=e.target.textContent==='Close board';e.target.textContent=shut?'Reopen board':'Close board';$('.scan').textContent=shut?'This board is closed':'Scan to add a note'};
$$('[data-go]').forEach(b=>b.addEventListener('click',e=>{e.preventDefault();view(b.dataset.go)}));

function view(v){$$('.view').forEach(e=>e.hidden=e.id!==v);$$('#views button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===v));history.replaceState(null,'','#'+v);all.forEach(n=>{if(n.host.checkVisibility())n.draw()})}
function theme(t){root.dataset.theme=t;$$('.theme').forEach(b=>b.setAttribute('aria-label',t==='dark'?'Use light theme':'Use dark theme'));try{localStorage.setItem('theme',t)}catch{}}
$$('.theme').forEach(b=>b.addEventListener('click',()=>theme(root.dataset.theme==='dark'?'light':'dark')));
$$('#views button').forEach(b=>b.onclick=()=>view(b.dataset.v));
$('#long').onchange=e=>setQuestion(e.target.checked?LONG:SHORT);
$('#rejoin').onclick=()=>[laptop,phones[0]].forEach(n=>n.rejoin());
let k=0;$('#mate').onclick=()=>{const [text,name]=LATER[k++%LATER.length];all.forEach(n=>n.add({id:++seq,text,name}))};
let r;addEventListener('resize',()=>{clearTimeout(r);r=setTimeout(()=>all.forEach(n=>{if(n.host.checkVisibility()&&n.columns()!==n.n)n.draw()}),120)});
let saved;try{saved=localStorage.getItem('theme')}catch{}
theme(saved||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light'));setQuestion(SHORT);drawBoards();
view($$('.view').some(e=>e.id===location.hash.slice(1))?location.hash.slice(1):'boards');
document.fonts.ready.then(()=>all.forEach(n=>{if(n.host.checkVisibility())n.draw()}));
