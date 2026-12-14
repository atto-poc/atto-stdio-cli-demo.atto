// HOST_ONLY: bounded two-source reusable-plan oracle; no guest or scheduler proof.
function verify(){
  // Finite two-source model, with a distinct oracle for each step.
  const streams=[["L0","L1","EOF"],["I0","I1","EOF"]];
  const initial={pos:[0,0],turn:0,cache:[],output:[],terminal:null,live:false,closed:[]};
  const copy=x=>JSON.parse(JSON.stringify(x));
  const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
  const require=(v,msg)=>{if(!v)throw Error(msg)};
  function step(s,event,mutant){
    const n=copy(s);
    if(n.terminal!==null)return n;
    if(event==="begin"){if(!n.live)n.live=true;return n}
    if(event==="cancel"){
      n.live=false;n.terminal="cancel";n.closed=["plan","stdin","tail","db"];
      return n;
    }
    if(!n.live)return n;
    const ready=event;
    if(!ready)return n;
    const first=mutant==="reset-fair"?0:n.turn;
    const winner=ready&(1<<first)?first:1-first;
    const value=streams[winner][n.pos[winner]++];
    if(mutant==="consume-loser"&&ready===3)n.pos[1-winner]++;
    n.live=false;n.turn=1-winner;
    if(value==="EOF"){
      n.terminal=winner===1?"ok":"error";
      if(mutant==="tail-eof-ok")n.terminal="ok";
      n.closed=mutant==="close-order"?["db","tail","stdin","plan"]:["plan","stdin","tail","db"];
    }else if(winner===0){
      n.cache=[...n.cache,value].slice(-1);
    }else{
      n.output.push({input:value,cache:mutant==="bad-snapshot"?["wrong"]:n.cache.slice()});
    }
    return n;
  }
  function check(s,e,n){
    if(s.terminal!==null){require(eq(s,n),"terminal not sticky");return}
    if(e==="cancel"){
      require(n.terminal==="cancel"&&!n.live&&eq(n.pos,s.pos)&&eq(n.output,s.output)&&eq(n.closed,["plan","stdin","tail","db"]),"cancellation rollback or cleanup");return;
    }
    if(e==="begin"){require(eq(n,{...s,live:true}),"begin had side effects");return}
    if(!s.live||e===0){require(eq(n,s),"miss/idle changed state");return}
    const eligible=[0,1].filter(i=>e&(1<<i));
    const winner=eligible.length===2?s.turn:eligible[0];
    require(n.pos[winner]===s.pos[winner]+1&&n.pos[1-winner]===s.pos[1-winner],"loser consumed or FAIR violated");
    require(!n.live&&n.turn===1-winner,"invocation or cursor not retired");
    const item=streams[winner][s.pos[winner]];
    if(item==="EOF"){
      require(n.terminal===(winner===0?"error":"ok"),"wrong EOF classification");
      require(eq(n.closed,["plan","stdin","tail","db"]),"cleanup order");
      require(eq(n.output,s.output)&&eq(n.cache,s.cache),"EOF emitted or changed cache");
    }else if(winner===0){
      require(eq(n.cache,[item])&&eq(n.output,s.output)&&n.terminal===null,"log commit corrupted state");
    }else{
      require(eq(n.output,[...s.output,{input:item,cache:s.cache}])&&eq(n.cache,s.cache)&&n.terminal===null,"input snapshot or ordering");
    }
  }
  function explore(mutant){
    const seen=new Set([JSON.stringify(initial)]),todo=[initial];let edges=0,terminals=0;
    while(todo.length){
      const s=todo.pop();if(s.terminal!==null)terminals++;
      for(const e of ["begin","cancel",0,1,2,3]){
        const n=step(s,e,mutant);check(s,e,n);edges++;
        const k=JSON.stringify(n);if(!seen.has(k)){seen.add(k);todo.push(n)}
      }
    }
    return {states:seen.size,edges,terminals};
  }
  const result=explore(null),mutants={};
  for(const m of ["reset-fair","consume-loser","tail-eof-ok","close-order","bad-snapshot"]){
    try{explore(m)}catch(e){mutants[m]=e.message;continue}
    throw Error("mutation survived: "+m);
  }
  return {...result,mutants};
}
console.log(JSON.stringify(verify()));
