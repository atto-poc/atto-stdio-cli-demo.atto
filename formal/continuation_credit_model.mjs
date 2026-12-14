// HOST_ONLY: bounded continuation identity and physical credit model.
function checkFence(cap, mutant="none") {
  // Bounded identities 1..3; 4 denotes exhausted. Generation 2 is final.
  // Abstract pending identities, claimed leases and external physical credits.
  const start={generation:1,next:1,closed:false,pending:[],claimed:[],external:0};
  const key=s=>JSON.stringify(s), todo=[start], seen=new Set([key(start)]);
  let edges=0,exhausted=0,capacityReject=0,blockedAdvance=0,retire=0;
  const assert=(p,m)=>{if(!p)throw Error(m)};
  for(let i=0;i<todo.length;i++){
    const s=todo[i], transitions=[];
    const used=s.pending.length+s.claimed.length+s.external;
    const add=(op,fn,ok=true)=>{const t=JSON.parse(key(s));fn(t);transitions.push({op,t,ok})};
    const no=()=>{};
    assert(used<=cap,"capacity exceeded");
    assert(s.next>=1&&s.next<=4,"identity bound");
    const ids=[...s.pending,...s.claimed];
    assert(new Set(ids).size===ids.length&&ids.every(x=>x>0&&x<s.next),"identity alias");
    assert(!s.closed||s.pending.length===0,"closed pending");
    if(s.closed&&used===0)retire++;
    const ready=mutant==="early_retire"?s.closed:s.closed&&used===0;
    assert(!ready||used===0,"physical credit remains at retirement");
    if(s.closed)add("closed_reject",no,false);
    else {
      if(s.next===4){add("id_exhausted",no,false);exhausted++}
      else if(used<cap)add("register",t=>{t.pending.push(t.next++)});
      else {add("capacity",no,false);capacityReject++}
      if(used<cap||mutant==="ignore_external_credit"&&s.pending.length+s.claimed.length<cap)add("retain_external",t=>{t.external++});
      else {add("capacity",no,false);capacityReject++}
      for(const id of s.pending){
        add("claim",t=>{t.pending=t.pending.filter(v=>v!==id);t.claimed.push(id);t.claimed.sort((a,b)=>a-b)});
        add("revoke",t=>{t.pending=t.pending.filter(v=>v!==id)});
      }
      if(s.generation<2&&(s.claimed.length+s.external===0||mutant==="advance_with_live"))
        add("advance",t=>{t.generation++;t.pending=[];if(mutant==="reset_id")t.next=1});
      else {add("advance_reject",no,false);if(s.claimed.length+s.external>0)blockedAdvance++}
      add("close",t=>{t.closed=true;t.pending=[]});
    }
    for(const id of s.claimed)add("release_claim",t=>{t.claimed=t.claimed.filter(v=>v!==id)});
    if(s.external)add("release_external",t=>{t.external--});
    for(const {op,t,ok} of transitions){
      edges++;
      assert(t.next>=s.next,"ticket counter reset");
      assert(!s.closed||t.closed,"reopened fence");
      if(!ok)assert(key(t)===key(s),"failure mutated state");
      if(op==="advance")assert(s.claimed.length+s.external===0,"advance with physical credit");
      if(op==="close")assert(t.claimed.length===s.claimed.length&&t.external===s.external,"close lost physical credit");
      const k=key(t);if(!seen.has(k)){seen.add(k);todo.push(t)}
    }
  }
  assert(exhausted&&capacityReject&&blockedAdvance&&retire,"vacuous coverage");
  return {capacity:cap,states:seen.size,edges,exhausted,capacityReject,blockedAdvance,retire};
}
for(const cap of [1,2,3])console.log(JSON.stringify(checkFence(cap)));
for(const m of ['ignore_external_credit','reset_id','advance_with_live','early_retire']){let error;try{checkFence(2,m)}catch(e){error=e.message}if(!error)throw Error('mutant survived '+m);console.log(m+': '+error)}
