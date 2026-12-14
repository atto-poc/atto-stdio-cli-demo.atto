// HOST_ONLY finite model; output commit is not physical ack.
function checkLifecycle(mutation="none"){
  // Finite abstraction of one downstream credit, 2 input occurrences and
  // a write commitment distinct from physical acknowledgement.
  const start={state:"open",next:0,slot:-1,stage:"idle",published:0,filtered:0,terminal:"none",tail:false,closed:false};
  const key=s=>JSON.stringify(s),states=[start],seen=new Set([key(start)]);
  let edges=0,terminals=0,postCommitCancel=0,filteredTransitions=0;
  const assert=(ok,msg,s)=>{if(!ok)throw Error(msg+" "+key(s))};
  for(let i=0;i<states.length;i++){
    const s=states[i],next=[];
    const add=(name,patch)=>next.push([name,{...s,...patch}]);
    const admitted=(1<<s.next)-1;
    assert((s.published & ~admitted)===0,"unadmitted output",s);
    assert((s.filtered & s.published)===0,"filtered emitted",s);
    assert((s.slot===-1)===(s.stage==="idle"),"credit/slot mismatch",s);
    assert(s.slot<0||s.slot===s.next-1,"wrong in-flight occurrence",s);
    if(s.closed){terminals++;assert(s.tail&&s.slot===-1&&s.terminal!=="none","premature resource close",s);}
    if(s.state==="open"){
      if(s.slot===-1&&s.next<2)add("admit",{slot:s.next,next:s.next+1,stage:"input"});
      if(mutation==="extra_credit"&&s.slot!==-1&&s.next<2)add("admit",{next:s.next+1});
      if(s.stage==="input"){
        add("filter",{filtered:s.filtered|(1<<s.slot),slot:-1,stage:"idle"});
        add("lookup",{stage:"lookup"});
      }
      if(s.stage==="lookup")add("ready-to-write",{stage:"write"});
      if(s.stage==="write")add("publish",{published:s.published|(1<<s.slot),stage:"committed"});
      if(s.stage==="committed")add("ack",{slot:-1,stage:"idle"});
      for(const terminal of ["error","cancelled"])add(terminal,{state:"closing",terminal});
      if(s.next===2&&s.slot===-1)add("eof",{state:"closing",terminal:"complete"});
    }else if(s.state==="closing"){
      if(s.slot!==-1)add("retire",{slot:-1,stage:"idle"});
      if(!s.tail)add("join-tail",{tail:true});
      if((s.slot===-1&&s.tail)||mutation==="early_close")add("close",{closed:true,state:"done"});
      if(mutation==="late_publish"&&s.stage==="write")add("publish",{published:s.published|(1<<s.slot),stage:"committed"});
      if(mutation==="rollback"&&s.stage==="committed")add("retire",{published:s.published&~(1<<s.slot),slot:-1,stage:"idle"});
    }
    if(s.state==="closing")assert(next.length>0,"closure deadlock",s);
    for(const [op,t] of next){
      edges++;
      if(op==="filter")filteredTransitions++;
      if(op==="cancelled"&&s.stage==="committed")postCommitCancel++;
      assert((s.published & ~t.published)===0,"committed output rollback",t);
      assert(s.terminal==="none"||s.terminal===t.terminal,"terminal overwritten",t);
      assert(s.state==="open"||t.published===s.published,"late output",t);
      if(op==="admit")assert(s.slot===-1,"admission without credit",s);
      if(op==="publish")assert((s.published&(1<<s.slot))===0,"duplicate output",s);
      if(!seen.has(key(t))){seen.add(key(t));states.push(t);}
    }
  }
  if(!terminals||!postCommitCancel||!filteredTransitions)throw Error("vacuous coverage");
  return {states:seen.size,edges,terminals,postCommitCancel,filteredTransitions};
}
const result=checkLifecycle();
for(const m of ['extra_credit','early_close','late_publish','rollback']){
 let rejected=false;try{checkLifecycle(m)}catch(e){rejected=true;console.log(m+': '+e.message)}
 if(!rejected)throw Error('mutant survived: '+m);
}
console.log(JSON.stringify(result));
