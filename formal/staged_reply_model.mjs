// HOST_ONLY abstract staged reply model, not a concrete runtime refinement.
function verify(mutant="none"){
 const start={gen:1,phase:"pending",staged:false,terminal:"none",history:[],active:true};
 const seen=new Set([JSON.stringify(start)]),todo=[start];
 let edges=0,commits=0,stale=0,failedAfterStage=0,revokedAfterStage=0;
 const check=(ok,msg)=>{if(!ok)throw Error(msg)};
 for(let i=0;i<todo.length;i++){
  const s=todo[i];
  check(s.history.length<=s.gen,"too many settlements");
  check(new Set(s.history.map(x=>x.gen)).size===s.history.length,"duplicate terminal");
  check(s.history.every(x=>x.outcome!=="success"||x.turn==="success"&&x.staged),"published without successful staged turn");
  check(s.active===(s.terminal==="none"),"pending mismatch");
  for(const op of ["stage","return","fail","cancel","restart"])for(const gen of op==="restart"?[s.gen]:[1,2]){
   let t=JSON.parse(JSON.stringify(s));const exact=gen===s.gen;
   const live=s.active&&(exact||mutant==="stale");
   const settle=(outcome,turn)=>{t.history.push({gen:s.gen,outcome,turn,staged:s.staged});t.terminal=outcome;t.active=false;t.staged=false;t.phase="done"};
   if(op==="restart"&&s.gen===1){
    if(s.active)settle("cancel","restart");
    t.gen=2;t.active=true;t.phase="pending";t.staged=false;t.terminal="none";
   }else if(live){
    if(op==="stage"&&!s.staged){t.staged=true;t.phase="staged";if(mutant==="early_publish")settle("success","stage")}
    if(op==="return"){if(s.staged)settle("success","success");else settle("failure","missing")}
    if(op==="fail"){if(s.staged)failedAfterStage++;settle(mutant==="publish_on_failure"&&s.staged?"success":"failure","failure")}
    if(op==="cancel"){if(s.staged)revokedAfterStage++;settle("cancel","cancel")}
   }else if(mutant==="duplicate"&&op==="return"&&exact&&!s.active){settle("success","success")}
   edges++;
   if(op!=="restart"&&!exact){stale++;check(JSON.stringify(t)===JSON.stringify(s),"stale authority changed state")}
   check(t.history.length>=s.history.length,"settlement lost");
   check(s.history.every((x,k)=>JSON.stringify(x)===JSON.stringify(t.history[k])),"settlement rewritten");
   if(op!=="restart"&&!s.active)check(JSON.stringify(s)===JSON.stringify(t),"terminal replay");
   if(op==="stage")check(t.history.length===s.history.length,"staging published reply");
   if(op==="return"&&live&&s.staged){commits++;check(t.terminal==="success","missing successful commit")}
   if(op==="fail"&&live)check(t.terminal==="failure","failed turn published reply");
   const key=JSON.stringify(t);if(!seen.has(key)){seen.add(key);todo.push(t)}
  }
 }
 check(commits&&stale&&failedAfterStage&&revokedAfterStage,"vacuous");
 return {states:seen.size,edges,commits,stale,failedAfterStage,revokedAfterStage};
}
console.log('STAGED_REPLY_PASS '+JSON.stringify(verify()));
for(const m of ['stale','early_publish','publish_on_failure','duplicate']){let reason;try{verify(m)}catch(e){reason=e.message}if(!reason)throw Error('surviving mutant '+m);console.log(m+': '+reason)}
