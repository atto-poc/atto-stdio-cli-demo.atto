// HOST_ONLY: finite subscription identity safety model; not runtime refinement.
function verifyTokenModel(mutant="none"){
  // Two channel identities, one slot each, generation never reused; at most
  // two generations per channel. One detached readiness ticket may outlive
  // revocation. Abstract safety model only, no liveness or C++ refinement.
  const init={channels:[{gen:0,active:0,ready:false,closed:false},{gen:0,active:0,ready:false,closed:false}],ticket:null};
  const key=s=>JSON.stringify(s),seen=new Set([key(init)]),q=[init];
  let edges=0,stale=0,foreign=0,commits=0,terminalCommits=0,revokes=0;
  const check=(p,msg)=>{if(!p)throw Error(msg)};
  for(let i=0;i<q.length;i++){
    const s=q[i],next=[];
    const add=(op,fn,meta={})=>{const t=JSON.parse(key(s));fn(t);next.push({op,t,...meta})};
    for(let c=0;c<2;c++){
      const x=s.channels[c];
      check(x.active===0||x.active===x.gen,"slot identity invariant");
      if(x.active===0&&x.gen<2)add("register",t=>{const a=t.channels[c];a.active=++a.gen});
      if(x.active)add("revoke",t=>{t.channels[c].active=0});
      if(!x.closed&&!x.ready)add("publish",t=>{t.channels[c].ready=true});
      if(!x.closed)add("close",t=>{t.channels[c].closed=true});
      if(!s.ticket&&x.active&&(x.ready||x.closed))add("capture",t=>{t.ticket={channel:c,gen:x.active}});
    }
    if(s.ticket){
      add("drop",t=>{t.ticket=null});
      for(let c=0;c<2;c++){
        const x=s.channels[c],ticket=s.ticket;
        const exact=c===ticket.channel&&x.active===ticket.gen&&x.active!==0;
        const accepted=(mutant==="ignore_channel"||c===ticket.channel)&&x.active!==0&&(mutant==="ignore_generation"||x.active===ticket.gen);
        if(accepted&&(x.ready||x.closed))add("commit",t=>{t.channels[c].active=0;t.channels[c].ready=false;t.ticket=null},{exact,c,eof:!x.ready});
        else add("reject",()=>{},{exact,c,foreign:c!==ticket.channel,stale:c===ticket.channel&&x.active!==ticket.gen});
      }
      const c=s.ticket.channel,x=s.channels[c];
      const exact=x.active===s.ticket.gen&&x.active!==0;
      if(exact||mutant==="stale_revoke"&&x.active!==0)add("ticket_revoke",t=>{t.channels[c].active=0},{exact});
    }
    for(const e of next){
      edges++;
      if(e.op==="commit"){check(e.exact,"unowned commit");commits++;if(e.eof)terminalCommits++;}
      if(e.op==="ticket_revoke"){check(e.exact,"unowned revoke");revokes++;}
      if(e.op==="reject"){check(key(e.t)===key(s),"rejected ticket mutated state");if(e.stale)stale++;if(e.foreign)foreign++;}
      const k=key(e.t);if(!seen.has(k)){seen.add(k);q.push(e.t);}
    }
  }
  check(stale&&foreign&&commits&&terminalCommits&&revokes,"vacuous safety coverage");
  return {states:seen.size,edges,staleRejects:stale,foreignRejects:foreign,commits,terminalCommits,revokes};
}
console.log(JSON.stringify(verifyTokenModel()));
for(const m of ['ignore_channel','ignore_generation','stale_revoke']){
 let error;try{verifyTokenModel(m)}catch(e){error=e.message}
 if(!error)throw Error('surviving mutant '+m);console.log(m+': '+error);
}
