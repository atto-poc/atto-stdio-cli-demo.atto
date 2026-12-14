// HOST_ONLY finite Flow/serial-pipe composition model.
function check(cap,mutant="none"){
  const init={next:0,credit:0,q:[[],[],[]],out:[],dropped:[],terminal:"none",joined:false};
  const key=s=>JSON.stringify(s), seen=new Set([key(init)]), todo=[init];let edges=0,completed=0,cancelled=0;
  const assert=(p,m)=>{if(!p)throw Error(m)};
  for(let i=0;i<todo.length;i++){
    const s=todo[i],next=[];
    const add=(op,fn)=>{const t=JSON.parse(key(s));fn(t);next.push([op,t])};
    assert(s.credit>=0&&s.credit<=1,"credit bound");
    assert(s.q.every(q=>q.length<=cap),"queue bound");
    const all=[...s.q.flat(),...s.out,...s.dropped];
    assert(new Set(all).size===all.length,"duplicate occurrence");
    assert(all.length===s.next&&all.every(x=>x>=0&&x<s.next),"occurrence accounting");
    assert(s.out.every((x,j)=>x===j*2),"output order or filter violation");
    if(s.joined){assert(s.q.every(q=>q.length===0)&&s.credit===0&&s.terminal!=="none","premature join");if(s.terminal==="complete"){completed++;assert(s.out.length===2,"lost completion output")}else cancelled++;}
    if(s.terminal==="none"){
      if(s.credit===0&&s.next<4)add("request",t=>{t.credit=1});
      if(s.next<4&&(s.credit===1||mutant==="no_credit")&&s.q[0].length<cap)add("admit",t=>{t.q[0].push(t.next++);t.credit--});
      if(s.q[0].length&&(s.q[0][0]%2===1||s.q[1].length<cap))add("filter",t=>{const x=t.q[0].shift();if(x%2===1)t.dropped.push(x);else t.q[1].push(x)});
      if(s.q[1].length&&(s.q[2].length<cap||mutant==="overflow"))add("forward",t=>{t.q[2].push(t.q[1].shift())});
      if(s.q[2].length)add("sink",t=>{t.out.push(mutant==="reorder"?t.q[2].pop():t.q[2].shift())});
      if(s.next===4&&s.q.every(q=>q.length===0))add("complete",t=>{t.terminal="complete"});
      add("cancel",t=>{t.terminal="cancelled";t.credit=0});
    }else if(!s.joined){
      if(s.terminal==="cancelled"&&s.q.some(q=>q.length))add("retire",t=>{for(const q of t.q){t.dropped.push(...q);q.length=0}});
      if(s.q.every(q=>q.length===0)||mutant==="early_join")add("join",t=>{t.joined=true});
    }
    for(const [op,t] of next){edges++;assert(s.terminal==="none"||t.terminal===s.terminal,"terminal overwrite");assert(s.terminal==="none"||t.out.length===s.out.length,"late output");const k=key(t);if(!seen.has(k)){seen.add(k);todo.push(t)}}
  }
  assert(completed>0&&cancelled>0,"vacuous lifecycle");
  return {capacity:cap,states:seen.size,edges,completed,cancelled};
}
for(const cap of [1,2])console.log(JSON.stringify(check(cap)));
for(const m of ['no_credit','overflow','reorder','early_join']){let error;try{check(m==='reorder'?2:1,m)}catch(e){error=e.message}if(!error)throw Error('surviving mutation '+m);console.log(m+': '+error)}
