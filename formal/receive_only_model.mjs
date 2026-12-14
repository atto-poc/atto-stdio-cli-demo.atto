// HOST_ONLY: finite abstract transition system; no compiler/runtime refinement claim.
function verify() {
  const assert=(x,msg)=>{if(!x)throw Error(msg)};
  // Two bounded correlation slots, each with at most two generations.
  const initial={slots:[{g:0,p:"free",st:false},{g:0,p:"free",st:false}],active:-1,guard:false,stopped:false};
  const clone=s=>JSON.parse(JSON.stringify(s));
  const step=(s,a,mutant="")=>{
    const n=clone(s),[op,i,g]=a, q=n.slots[i];
    const live=q&&q.g===g&&q.p!=="free"&&q.p!=="retired";
    let event=null;
    if(op==="admit"&&!n.stopped&&q.p==="free"&&q.g<2){q.g++;q.p="queued";q.st=false;event="admitted";}
    if(op==="enter"&&live&&q.p==="queued"&&n.active===-1&&!n.stopped){q.p="running";n.active=i;event="receive";}
    if(op==="guard"&&live&&n.active===i&&q.p==="running"&&!n.guard){n.guard=true;event="guard";}
    if(op==="release"&&live&&n.active===i&&n.guard){n.guard=false;event="release";}
    if(op==="suspend"&&live&&n.active===i&&q.p==="running"&&(!n.guard||mutant==="guard-suspend")){q.p="suspended";event="suspend";}
    if(op==="resume"&&live&&n.active===i&&q.p==="suspended"){q.p="running";event="resume";}
    if(op==="stage"&&(live||mutant==="stale-stage")&&q.p==="running"&&n.active===i&&!n.guard&&(!q.st||mutant==="duplicate-stage")){q.st=true;event=mutant==="early-publish"?"success":"staged";}
    if(op==="finish"&&live&&n.active===i&&q.p==="running"&&!n.guard){event=q.st?"success":"error";q.p="retired";q.st=false;n.active=-1;}
    if(op==="fail"&&live){event=mutant==="failure-publishes"&&q.st?"success":"error";q.p="retired";q.st=false;if(n.active===i){n.active=-1;n.guard=false;}}
    if(op==="recycle"&&q.p==="retired"){q.p=q.g<2?"free":"retired";event=q.g<2?"recycled":null;}
    if(op==="stop"&&!n.stopped){n.stopped=true;n.guard=false;n.active=-1;for(const v of n.slots){if(v.p!=="free"&&v.p!=="retired"){v.p="retired";v.st=false;}}event="stop";}
    if(op==="direct"&&mutant==="direct-dispatch"){event="receive";}
    return [n,event];
  };
  const check=(s,a,n,e)=>{
    const [op,i,g]=a,q=s.slots[i],target=n.slots[i];
    assert(n.slots.filter(x=>x.p==="running"||x.p==="suspended").length===(n.active===-1?0:1),"serial turn");
    assert(!n.guard||(n.active!==-1&&n.slots[n.active].p==="running"),"guard across suspension");
    assert(!n.stopped||(n.active===-1&&!n.guard&&n.slots.every(x=>x.p==="free"||x.p==="retired")),"stop drain");
    assert(n.slots.every(x=>x.g<=2&&(!x.st||x.p==="running"||x.p==="suspended")),"bounded staging");
    if(e==="receive")assert(op==="enter"&&q.p==="queued"&&g===q.g&&s.active===-1,"receive-only ingress");
    if(e==="success")assert(op==="finish"&&q.st&&q.p==="running"&&s.active===i&&!s.guard&&g===q.g&&target.p==="retired","commit-only publication");
    if(e==="staged")assert(op==="stage"&&q.g===g&&!q.st&&!s.guard&&s.active===i,"authenticated unique stage");
    if(["enter","guard","release","suspend","resume","stage","finish","fail"].includes(op)&&q.g!==g)assert(e===null,"stale generation");
    if(e===null)assert(JSON.stringify(s)===JSON.stringify(n),"rejected action must not mutate");
    if(op!=="stop"&&e!==null)assert(JSON.stringify(s.slots[1-i])===JSON.stringify(n.slots[1-i]),"unrelated slot mutation");
  };
  const actions=[["stop",0,0]];
  for(let i=0;i<2;i++){for(const op of ["admit","recycle","direct"])actions.push([op,i,0]);for(let g=1;g<=2;g++)for(const op of ["enter","guard","release","suspend","resume","stage","finish","fail"])actions.push([op,i,g]);}
  const run=mutant=>{const seen=new Set([JSON.stringify(initial)]),todo=[initial];let edges=0;for(let j=0;j<todo.length;j++){const s=todo[j];for(const a of actions){const [n,e]=step(s,a,mutant);check(s,a,n,e);edges++;const k=JSON.stringify(n);if(!seen.has(k)){seen.add(k);todo.push(n);}}}return {states:seen.size,edges};};
  const result=run("");
  const mutants=["guard-suspend","stale-stage","duplicate-stage","early-publish","failure-publishes","direct-dispatch"];
  for(const mutant of mutants){let rejected=false;try{run(mutant)}catch(e){rejected=true;}assert(rejected,"survived mutant "+mutant);}
  return {...result,mutants:mutants.length};
}
console.log('RECEIVE_ONLY_MODEL_PASS HOST_ONLY', JSON.stringify(verify()));
