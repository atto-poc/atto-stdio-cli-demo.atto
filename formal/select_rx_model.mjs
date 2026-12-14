// HOST_ONLY: finite transition model; no compiler/runtime certification.
function verifyModel(){
  // Abstract finite model: two source slots, one downstream credit,
  // two uniquely numbered input occurrences; log tokens are abstract readiness.
  const initial={phase:"running",wait:false,ready:0,credit:1,next:0,active:-1,emitted:0,retired:false,terminal:"none",closed:false,turn:0};
  const key=s=>JSON.stringify(s);
  const step=s=>{
    const out=[];const add=(op,patch)=>out.push([op,{...s,...patch}]);
    if(s.phase==="done")return out;
    if(s.phase==="closing"){
      if(s.active!==-1)add("physical-ack",{active:-1,credit:1});
      if(!s.retired)add("join-tail",{retired:true});
      if(s.retired&&s.active===-1)add("close",{phase:"done",closed:true});
      return out;
    }
    if(!(s.ready&2))add("log-ready",{ready:s.ready|2});
    if(!(s.ready&1)&&s.next<2)add("stdin-ready",{ready:s.ready|1});
    if(!s.wait && s.active===-1 && s.ready===0)add("select-park",{wait:true});
    // A non-suspending probe cannot park, register or consume on a miss.
    if(!s.wait && s.active===-1 && s.ready===0)add("do-select-miss",{});
    if(s.active===-1 && s.credit===1 && s.ready){
      const arm=(s.ready===3)?(s.turn===0?1:2):s.ready;
      if(arm===1)add("commit-input",{wait:false,ready:s.ready&~1,credit:0,active:s.next,next:s.next+1,turn:1});
      else add("commit-log",{wait:false,ready:s.ready&~2,turn:0});
    }
    if(s.active!==-1)add("emit-ack",{emitted:s.emitted|(1<<s.active),active:-1,credit:1});
    for(const terminal of ["error","cancelled"])add(terminal,{phase:"closing",terminal,wait:false,ready:0});
    if(s.next===2&&s.active===-1)add("eof",{phase:"closing",terminal:"complete",wait:false,ready:0});
    return out;
  };
  const fail=(m,s)=>{throw Error(m+" "+key(s))};
  const seen=new Set([key(initial)]),queue=[initial];let edges=0,done=0,misses=0,parks=0;
  for(let i=0;i<queue.length;i++){
    const s=queue[i];
    if(s.credit<0||s.credit>1||s.credit+(s.active!==-1?1:0)!==1)fail("credit conservation",s);
    if((s.emitted & ~((1<<s.next)-1))!==0)fail("unadmitted emission",s);
    if(s.wait&&(s.phase!=="running"||s.active!==-1))fail("invalid waiter",s);
    if(s.phase==="done"){done++;if(!s.retired||!s.closed||s.wait||s.active!==-1||s.terminal==="none")fail("retirement",s);}
    const next=step(s);
    if(s.phase==="closing"&&next.length===0)fail("closure deadlock",s);
    for(const [op,t] of next){
      edges++;
      if(s.terminal!=="none"&&t.terminal!==s.terminal)fail("terminal overwritten",t);
      if(s.phase!=="running"&&t.emitted!==s.emitted)fail("late emission",t);
      if(op==="emit-ack"&&(s.emitted&(1<<s.active)))fail("duplicate emission",s);
      if(op==="do-select-miss"){misses++;if(key(s)!==key(t))fail("probe mutation",t);}
      if(op==="select-park"){parks++;if(!t.wait||s.ready!==0)fail("lost wait",t);}
      if(op==="commit-input"||op==="commit-log"){
        if(t.wait||((s.ready^t.ready)!==(op==="commit-input"?1:2)))fail("non-atomic commit",t);
      }
      if(!seen.has(key(t))){seen.add(key(t));queue.push(t);}
    }
  }
  if(!done||!misses||!parks)throw Error("vacuous coverage");
  return {states:seen.size,edges,terminalStates:done,nonSuspendingMisses:misses,suspendingParks:parks};
}
const receipt = verifyModel();
console.log(JSON.stringify(receipt));
