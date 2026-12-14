// HOST_ONLY; effective outcomes after callback-specific normalization.
function verify(){
  // Effective outcomes after any callback-specific conversion. Completed cleanup only.
  const kinds=["ok","throw","raise","panic","cancel","host"];
  const mutations=["last_wins","equal_replaces","first_wins","discard_suppressed","trap_raise","trap_cancel","omit_suppressed_panic","duplicate_panic","replace_identity","drop_outer_cleanup"];
  const priority=k=>kinds.indexOf(k);
  const event=(kind,slot)=>({kind,slot});
  function run(events,mut=""){
    let primary=events[0], suppressed=[], control=[];
    for(const [i,e] of events.entries()){
      if(i===2&&mut==="drop_outer_cleanup")continue;
      if(e.kind==="panic"&&!(mut==="omit_suppressed_panic"&&primary.kind==="cancel")){
        control.push(e);if(mut==="duplicate_panic")control.push(e);
      }
      if(i===0||e.kind==="ok")continue;
      const replace=mut==="last_wins"||mut!=="first_wins"&&(priority(e.kind)>priority(primary.kind)||mut==="equal_replaces"&&priority(e.kind)===priority(primary.kind));
      if(replace){if(primary.kind!=="ok"&&mut!=="discard_suppressed")suppressed.push(primary);primary=e;}
      else if(mut!=="discard_suppressed")suppressed.push(e);
    }
    if(mut==="replace_identity")primary={...primary};
    const kind=primary.kind;
    return {primary,suppressed,control,route:kind==="ok"?"ok":kind==="throw"||mut==="trap_raise"&&kind==="raise"||mut==="trap_cancel"&&kind==="cancel"?"err":"bypass"};
  }
  function oracle(events){
    const primary=events.reduce((best,e)=>priority(e.kind)>priority(best.kind)?e:best);
    return {primary,suppressed:events.filter(e=>e.kind!=="ok"&&e!==primary),control:events.filter(e=>e.kind==="panic"),route:primary.kind==="ok"?"ok":primary.kind==="throw"?"err":"bypass"};
  }
  const same=(a,b)=>a.primary===b.primary&&a.route===b.route&&a.suppressed.length===b.suppressed.length&&a.suppressed.every(e=>b.suppressed.includes(e))&&new Set(a.suppressed).size===a.suppressed.length&&a.control.length===b.control.length&&a.control.every((e,i)=>e===b.control[i]);
  let cases=0;const killed=new Set();
  for(const a of kinds)for(const b of kinds)for(const c of kinds){
    const events=[event(a,0),event(b,1),event(c,2)];
    const want=oracle(events);
    if(!same(run(events),want))throw Error("oracle disagreement "+JSON.stringify(events));
    cases++;
    for(const m of mutations)if(!same(run(events,m),want))killed.add(m);
  }
  if(killed.size!==mutations.length)throw Error("surviving mutant "+mutations.filter(m=>!killed.has(m)));
  return {cases,mutants_detected:killed.size,guest_executions:0,assumptions:"three distinct effective outcomes, two completed cleanup boundaries, actor CONTROL obligations only; no actual delivery, callback conversion, host fatal cleanup or scheduling guarantee"};
}
console.log(JSON.stringify(verify()));
