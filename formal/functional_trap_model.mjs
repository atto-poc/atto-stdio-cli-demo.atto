// HOST_ONLY: finite entry-boundary reference model, not guest execution.
function verify(){
  const sites=["config","open_scope","open_input","sink","close_input","close_scope"];
  const kinds=["throw","raise","panic","cancel","host","oom"];
  const fail=(kind,site)=>({kind,site});
  const mutants=["skip_input_close","double_scope_close","publish_before_cleanup","trap_terminal","replace_error","retry_get","unwrap_err","swallow_report_failure","success_on_nonzero"];
  function actual(code,failure,reportFailure,mut=""){
    const events=[]; let entered=0,scope=false,input=false, outcome={kind:"ok",code};
    const step=site=>{events.push(site);if(failure?.site===site)throw failure};
    try {entered++;step("config");step("open_scope");scope=true;step("open_input");input=true;step("sink")}catch(e){outcome=e}
    if(mut==="publish_before_cleanup")events.push("capture");
    if(input&&mut!=="skip_input_close"){try{step("close_input")}catch(e){outcome=e}}
    if(scope){try{step("close_scope");if(mut==="double_scope_close")step("close_scope")}catch(e){outcome=e}}
    if(mut!=="publish_before_cleanup")events.push("capture");
    if(mut==="retry_get")entered++;
    if(outcome.kind==="ok")return {events,entered,exit:mut==="success_on_nonzero"?0:code===0?0:1};
    if(outcome.kind!=="throw"&&mut!=="trap_terminal")return {events,entered,escaped:outcome};
    const error=mut==="replace_error"?{...outcome}:outcome;
    if(mut==="unwrap_err")return {events,entered,escaped:error};
    events.push("report");
    if(reportFailure&&mut!=="swallow_report_failure")return {events,entered,reported:error,escaped:reportFailure};
    return {events,entered,reported:error,exit:1};
  }
  function expected(code,failure,reportFailure){
    let path;
    switch(failure?.site){
      case "config":path=["config"];break;
      case "open_scope":path=["config","open_scope"];break;
      case "open_input":path=["config","open_scope","open_input","close_scope"];break;
      default:path=sites.slice();
    }
    path.push("capture");
    const x={events:path,entered:1};
    if(!failure)return {...x,exit:Number(code!==0)};
    if(failure.kind!=="throw")return {...x,escaped:failure};
    path.push("report");
    return reportFailure?{...x,reported:failure,escaped:reportFailure}:{...x,reported:failure,exit:1};
  }
  const equal=(a,b)=>a.entered===b.entered&&a.exit===b.exit&&a.escaped===b.escaped&&a.reported===b.reported&&JSON.stringify(a.events)===JSON.stringify(b.events);
  let cases=0; const killed=new Set();
  for(const code of [0,1,-1,42])for(const failure of [null,...sites.flatMap(s=>kinds.map(k=>fail(k,s)))])for(const reportFailure of [null,...kinds.map(k=>fail(k,"report"))]){
    const want=expected(code,failure,reportFailure);
    if(!equal(actual(code,failure,reportFailure),want))throw Error("oracle disagreement "+JSON.stringify({code,failure,reportFailure}));
    cases++;
    for(const m of mutants)if(!equal(actual(code,failure,reportFailure,m),want))killed.add(m);
  }
  if(killed.size!==mutants.length)throw Error("surviving mutants "+mutants.filter(m=>!killed.has(m)));
  return {cases,mutants_detected:killed.size,guest_executions:0,scope:"single operation failure, optional independent reporter failure; cleanup succeeds unless it is the designated failure; no competing cleanup arbitration"};
}
console.log(JSON.stringify(verify()));
