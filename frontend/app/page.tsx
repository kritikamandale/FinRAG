"use client"
import { useEffect, useLayoutEffect, useRef, useState } from "react"
import { LayoutGrid, LockKeyhole, Files, MessageSquareText, ChartNoAxesCombined, ArrowUpRight, ArrowUp, FileText, PanelLeft, X, Landmark, ChartColumn, Scale, BookText, ExternalLink, Plus, LoaderCircle, ChevronDown, Check, CircleAlert, History, CircleHelp, LogOut, Search } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Answer, pdf, Evidence, type Turn } from "./answer"
import { Atlas } from "./atlas"
import { CompanyReportCard, Mark, Overview, identity, type Doc } from "./company"

const reportTitle=(d:Doc)=>d.year?d.name+" · FY "+d.year:d.name
type Analysis={id:string,compare:string[],messages:Turn[],query:string}
type Review={id:number,question:string,answer:string,before:string,category:string,split:string,passed:boolean}
const generalComparison=/^(?:please\s+)?(?:compare|compair|compar|comapre)(?:\s+(?:the|these|selected|my|our|both|all))*\s*(?:(?:financial|annual)\s+)?(?:reports?|statements?|financials|companies|performance)?[?.!]*$/i
const defaultComparison="Compare revenue, revenue growth, net profit margin and current ratio."
const prompts=[
 ["Revenue growth","Compare revenue growth."],
 ["Profitability","Compare net profit margin across all seven companies."],
 ["Liquidity","Calculate the current ratio."],
 ["Input costs","What does management disclose about raw material costs?"]
]
const icons=[ChartColumn,Scale,Landmark,BookText]

function Brand(){
 return <div className="brand"><svg width="30" height="30" viewBox="0 0 34 34" aria-hidden><path d="M2 26V15l8-5v16l-8 5Z" fill="#5ad0be"/><path d="M13 31V8l8-5v23Z" fill="#31968e"/><path d="M24 24V7l8-5v17Z" fill="#88b5cf"/></svg>FinRAG</div>
}

function Modal({title,close,children,drawer=false}:{title:string,close:()=>void,children:React.ReactNode,drawer?:boolean}){
 const ref=useRef<HTMLDialogElement>(null)
 useLayoutEffect(()=>{
   const dialog=ref.current!
   const trigger=document.activeElement
   dialog.showModal()
   return ()=>{
     dialog.close()
     if(trigger instanceof HTMLElement)trigger.focus({preventScroll:true})
   }
 },[])
 return <dialog ref={ref} aria-label={title} className={drawer?"drawer":"modal"} onCancel={close}
   onClick={e=>{if(e.target===e.currentTarget)close()}}>
   <div>
     <div className="modalTitle">{drawer?<Brand/>:<h2>{title}</h2>}<button aria-label="Close" onClick={close}><X size={20}/></button></div>
     {children}
   </div>
 </dialog>
}

function Results(){
 const [rows,set]=useState<Review[]>([])
 const [state,setState]=useState("loading")
 const [attempt,retry]=useState(0)
 useEffect(()=>{
   const controller=new AbortController()
   fetch("/api/benchmark",{signal:AbortSignal.any([controller.signal,AbortSignal.timeout(15000)])}).then(async r=>{
     if(r.status===401){window.location.reload();return}
     if(!r.ok)throw Error()
     const data=await r.json()
     if(!Array.isArray(data))throw Error()
     set(data);setState("ready")
   }).catch(()=>{if(!controller.signal.aborted)setState("error")})
   return ()=>controller.abort()
 },[attempt])
 const pass=rows.filter(r=>r.passed).length
 return <section className="bench"><small>INDIAN PAINTS & COATINGS</small><h1>Benchmark results</h1>
 <p>Local regression checks. Narrative checks measure topic matches, not explanation quality. Expand a row to inspect the reference.</p>
 {state==="error"?<p role="alert">Could not load benchmarks. <button onClick={()=>{setState("loading");retry(attempt+1)}}>Retry</button></p>:state==="loading"?<p role="status">Loading benchmarks…</p>:!rows.length?<p>No benchmark results available.</p>:<>
 <p>{pass} of {rows.length} checks passed</p>
 <h2>Answer comparison</h2>
 {rows.map(r=><details key={r.id}><summary>{r.passed?<Check size={18} color="var(--positive)"/>:<CircleAlert size={18}/>} <span>{r.passed?"Passed":"Missed"} · {r.split} · {r.question}</span><ChevronDown size={16}/></summary><small>REFERENCE</small><p>{r.before}</p><small>RESPONSE</small><p>{r.answer}</p></details>)}</>}
 </section>
}

export default function Home(){
 const [overview,setOverview]=useState(false)
 const [visited,visit]=useState<string[]>([])
 const [evidence,inspect]=useState<Turn|null>(null)
 const [login,setLogin]=useState(false)
 const [signedIn,setSignedIn]=useState(false)
 const active=useRef<AbortController|null>(null)
 async function signIn(form:HTMLFormElement){
   const fields=new FormData(form)
   busy("Signing in");fail("")
   try{
     const r=await fetch("/api/session",{method:"POST",headers:{"Content-Type":"application/json","X-Finrag":"1"},
       body:JSON.stringify(Object.fromEntries(fields)),signal:AbortSignal.timeout(10000)})
     if(r.ok){window.location.reload();return}
     fail(r.status===429?"Sign-in limit reached. Retry later.":"Check your username and access key.")
   }catch{fail("Could not reach FinRAG.")}finally{busy("")}
 }
 async function signOut(){
   try{
     const r=await fetch("/api/session",{method:"DELETE",headers:{"X-Finrag":"1"}})
     if(!r.ok&&r.status!==401)throw Error()
     window.location.reload()
   }catch{fail("Could not sign out. Retry when connected.")}
 }
 const [catalog,setDocs]=useState<Doc[]>([])
 const docs=catalog
 const [filter,setFilter]=useState("")
 const filtered=docs.filter(d=>filter.toLowerCase().trim().split(/\s+/).every(term=>(reportTitle(d)+" "+(d.issuer==="akzo"?"Akzo Nobel India JSW Dulux":"")).toLowerCase().includes(term)))
 const publicReports=docs.filter(d=>d.year)
 const [id,select]=useState("")
 const [compare,compareWith]=useState<string[]>([])
 const [model,setModel]=useState("")
 const [cloud,setCloud]=useState(false)
 const [bench,view]=useState(false)
 const [menu,toggle]=useState(false)
 const [query,edit]=useState("")
 const [status,busy]=useState("")
 const [error,fail]=useState("")
 const [pending,wait]=useState("")
 const [messages,update]=useState<Turn[]>([])
 function focusQuestion(){requestAnimationFrame(()=>document.getElementById("question")?.focus())}
 const scroll=useRef<HTMLDivElement>(null)
 const [panel,show]=useState("")
 const [history,save]=useState<Analysis[]>([])
 const recent=history.filter(a=>[a.id,...a.compare].every(key=>docs.some(d=>d.id===key)))
 const [notice,notify]=useState("")
 const [unavailable,setUnavailable]=useState(0)
 const [loading,setLoading]=useState(true)
 const [retryable,setRetryable]=useState(false)
 const doc=docs.find(d=>d.id===id)
 function title(key:string){return reportTitle(docs.find(d=>d.id===key)!)}
 function scope(keys:string[]){return keys.map(title).join(" · ")}
 function remember(){
   if(messages.length||query.trim())save(old=>[{id,compare,messages,query},...old].slice(0,10))
 }
 function open(key:string, next:string[]=[], note="", restore?:Analysis){
   remember()
   setOverview(false);inspect(null)
   visit(old=>[key,...old.filter(v=>v!==key)].slice(0,4))
   select(key);compareWith(next);update(restore?.messages||[]);edit(restore?.query??query)
   view(false);toggle(false);show("");fail("");setRetryable(false);notify(note)
   if(restore||!docs.find(d=>d.id===key)?.year)setCloud(false)
   scroll.current?.scrollTo(0,0)
 }
 function revise(text:string){
   if(query.trim()&&query!==text)remember()
   edit(text);fail("");setRetryable(false);show("")
   focusQuestion()
 }
 useEffect(()=>{fetch("/api/reports",{cache:"no-store",signal:AbortSignal.timeout(20000)}).then(r=>{
    if(r.status===401){setLogin(true);return null}
    if(!r.ok)throw Error()
    return r.json()
 }).then(d=>{
    if(!d)return
    setSignedIn(Boolean(d.signedIn))
    setUnavailable(d.unavailable||0)
    const initial=d.reports[0]
    setDocs(d.reports);select(initial?.id||"");setModel(d.model||"");setCloud(false)
 }).catch(()=>fail("Could not load your reports. Check the server and try again.")).finally(()=>setLoading(false))},[])
 useEffect(()=>{
   const current=scroll.current
   if(!current)return
   const container=current.clientHeight<current.scrollHeight?current:current.closest("main")
   if(!container)return
   const target=current.querySelector("article:last-of-type")
   if(pending||status.startsWith("Preparing "))container.scrollTop=container.scrollHeight
   else if(target){
     const offset=container===current?0:60
     container.scrollTop+=target.getBoundingClientRect().top-container.getBoundingClientRect().top-offset
   }
 },[messages,pending,status,bench])
 async function ask(q:string){
   q=q.trim();if(!q||status||!doc)return
   const generic=generalComparison.test(q)
   if(generic&&!compare.length){
     edit(q);notify("Select another report under Comparison, then send your question again.")
     document.querySelector<HTMLSelectElement>('[aria-label="Compare another report"]')?.focus()
     return
   }
   const question=generic?defaultComparison:q
   inspect(null)
   const controller=new AbortController()
   active.current=controller
   const deadline=setTimeout(()=>controller.abort("timeout"),45000)
   if(query.trim()&&query.trim()!==q)remember()
   notify("");setRetryable(false);busy("Sending your question…");wait(q);edit("");fail("")
   try{
    const r=await fetch("/api/ask",{method:"POST",headers:{"Content-Type":"application/json","X-Finrag":"1"},signal:controller.signal,body:JSON.stringify({question,report:id,cloud,compare,context:messages.at(-1)?.context})})
    if(r.status===401){window.location.reload();return}
    if(!r.ok||!r.body){
      const message=await r.json().catch(()=>null)
      if([429,503].includes(r.status))throw Error("The service is busy or a request limit was reached. Please try again later.")
      throw Error(typeof message?.detail==="string"?message.detail:"Unable to submit the question.")
    }
    const reader=r.body.pipeThrough(new TextDecoderStream()).getReader()
    let buffer="",received=false
    while(true){
      const {value,done}=await reader.read();if(done)break
      buffer+=value
      const frames=buffer.split("\n\n");buffer=frames.pop()||""
      for(const frame of frames){
       const [kind,line]=frame.split("\n");const data=JSON.parse(line.slice(6))
       if(kind==="event: status")busy(data==="Searching the report"?"Searching selected reports…":data)
       if(kind==="event: failure")throw Error(data)
       if(kind==="event: answer"){received=true;update(old=>[...old,{q,...data,comparison:generic?question:undefined,mode:cloud&&["passage","mixed"].includes(data.kind)?"Gemini":"Local"}])}
      }
    }
    if(!received)throw Error("Connection interrupted. Retry your question.")
   }catch(e){setRetryable(true);fail(controller.signal.aborted?(controller.signal.reason==="timeout"?"Timed out. Try Local or a smaller comparison.":"Stopped waiting for the answer."):e instanceof Error&&e.name==="Error"?e.message:"Connection interrupted. Check the server and retry.");edit(q)}finally{clearTimeout(deadline);active.current=null;busy("");wait("")}
 }
 const qs=prompts.map(([label,q],i)=>[label,i===0&&!compare.length?"What was revenue growth?":i===1&&compare.length?"Compare net profit margin.":q])
 if(login)return <main className="access">
  <div className="accessTop"><Brand/></div>
  <div className="accessBody"><section className="poster">
   <small>INDIAN PAINTS &amp; COATINGS</small>
   <h2>Financial research</h2>
   <p>Compare performance, trace financial trends and inspect the source behind each figure.</p>
   <Atlas/>
  </section>
   <form className="signin" onSubmit={e=>{e.preventDefault();void signIn(e.currentTarget)}}>
    <div className="lock"><LockKeyhole size={21}/></div>
    <h1>Sign in to FinRAG</h1>
    <p>Access your Indian paints &amp; coatings research workspace.</p>
    <label>Username<input required name="username" autoComplete="username" maxLength={40}/></label>
    <label>Access key<input required name="key" type="password" autoComplete="current-password" maxLength={128}/></label>
    {error&&<p role="alert">{error}</p>}
    <Button type="submit" disabled={!!status}>{status||"Sign in"}</Button>
    <small>Use the account and key issued by your FinRAG operator.</small>
   </form></div>
 </main>

 const library=<aside aria-label="Report library">
  {!menu&&<Brand/>}
  <nav aria-label="Main">
   <button aria-current={!bench&&!overview?"page":undefined} onClick={()=>{view(false);setOverview(false);toggle(false)}}><MessageSquareText/>Workspace</button>
   <button aria-current={overview?"page":undefined} disabled={!!status} onClick={()=>{view(false);setOverview(true);toggle(false)}}><LayoutGrid/>Overview</button>
   <button aria-current={bench?"page":undefined} disabled={!!status} onClick={()=>{view(true);setOverview(false);toggle(false)}}><ChartNoAxesCombined/>Benchmarks</button>
  </nav>
  <div className="divider"/>
  <div className="slabel">REPORT LIBRARY <span>{filtered.length}</span></div>
  <div className="searchBox"><Search size={16}/><input type="search" aria-label="Find a report" className="library-search" placeholder="Company or year" value={filter} onChange={e=>setFilter(e.target.value)}/></div>
  <div className="docs">{Array.from(new Set(filtered.map(d=>d.issuer))).map(issuer=>{
    const group=filtered.filter(d=>d.issuer===issuer)
    const current=group.find(d=>d.id===id)
    const label=identity(issuer,(current||group[0]).name).display
    return <details key={issuer+id+filter} open={!!current||!!filter}>
     <summary><Mark id={issuer} name={(current||group[0]).name}/><span>{label}</span><ChevronDown size={14}/></summary>
     {group.map(d=><button key={d.id} aria-current={d.id===id&&!bench&&!overview?"true":undefined} onClick={()=>{if(d.id===id){view(false);setOverview(false);toggle(false)}else open(d.id)}} disabled={!!status} aria-label={reportTitle(d)}><span>FY {d.year}</span><em>{d.pages} pages</em>{d.id===id&&<Check/>}</button>)}
    </details>
   })}
  {filter&&!filtered.length&&<div role="status">No matching reports<button onClick={()=>setFilter("")}>Clear search</button></div>}</div>
  <button className="logout" disabled={!!status} onClick={()=>{toggle(false);show("Recent analyses")}}><History/>Recent analyses <span>{recent.length}</span></button>
  {signedIn&&<button className="logout" disabled={!!status} onClick={signOut}><LogOut/>Sign out</button>}

  <div className="sidefoot">{new Set(publicReports.map(d=>d.issuer)).size} companies · {publicReports.reduce((sum,d)=>sum+d.chunks,0).toLocaleString("en-US")} records</div>
 </aside>
 const started=!!messages.length||!!pending
 const composer=<footer>
  {error&&<div className="error" role="alert">{error}
    {retryable&&cloud&&<button onClick={()=>{setCloud(false);revise(query)}}>Switch to Local</button>}
    {retryable&&<button onClick={()=>ask(query)} disabled={!query.trim()}>Retry</button>}
    <button onClick={()=>{fail("");setRetryable(false)}}>Dismiss</button></div>}
  <form onSubmit={e=>{e.preventDefault();ask(query)}}>
   <textarea id="question" maxLength={900} rows={2} aria-label="Question" aria-describedby="privacy" readOnly={!!status}
     placeholder={compare.length?"Compare a financial metric across these reports…":"Ask about revenue, margins or working capital…"}
     value={query} onChange={e=>edit(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();ask(query)}}}/>
   <div><span><FileText size={15}/>{doc&&title(id)}{compare.length?" + "+compare.length:""}</span>
    <span className="shortcut">{query.length>750?query.length+" / 900":"Shift + Enter for a new line"}</span>
    <Button type="submit" aria-label="Send question" disabled={!query.trim()||!!status||!doc}>{status?"Working":"Ask"} <ArrowUp size={18}/></Button></div>
  </form>
  <p id="privacy">{cloud?"Gemini receives your question and relevant public report excerpts.":"Local mode does not send your question to Gemini."} Check answers against the PDF.</p>
 </footer>
 return <div className="shell">
 {menu?<Modal title="Navigation" drawer close={()=>toggle(false)}>{library}</Modal>:library}
 {panel&&<Modal title={panel} close={()=>show("")}>
   {panel==="Help"?<>
    <h3>Indian paints and coatings</h3><p>FY is the March year-end. Choose reports or name companies and years in your question to override the selection. JSW Dulux was formerly Akzo Nobel India. Consolidated figures are the default. Request standalone explicitly for Indigo FY22–23.</p>
    <h3>Ask a complete question</h3><p>Follow-ups such as “What about their profitability?” use the last answer’s report scope. New chat resets it. Press Enter to send or Shift + Enter for a new line. Choose an example to edit it first.</p>
    {doc?.year&&["Calculate free cash flow.","Calculate the current ratio.","Compare revenue."].map(q=><button className="example" key={q} disabled={!!status} onClick={()=>revise(q)}>{q}<ArrowUpRight size={16}/></button>)}
    <h3>Read the evidence</h3><p>Reported figures come from statements. FinRAG calculates results from those inputs. Current ratio divides current assets by current liabilities. Expand Evidence to see excerpts, then open the PDF to confirm the page and units.</p>
    <h3>Local and Gemini</h3><p>Local searches the reports without an outside AI service. When configured, Gemini can use excerpts from public reports. Gemini selects narrative quotations. Calculations never use Gemini.</p>
   </>:<>
    <p>Up to 10 previous analyses, including drafts, are kept in this tab until reload or sign-out. Reopening starts in Local mode.</p>
    {!recent.length&&<p>No previous analyses yet. Changing reports or starting a new chat saves your current work here.</p>}
    {recent.map((a,i)=><button className="recent" key={i} onClick={()=>open(a.id,a.compare,"Reopened in Local mode.",a)}>
      <b>{scope([a.id,...a.compare])}</b>{a.query||a.messages.at(-1)?.q}</button>)}
    {!!recent.length&&<Button variant="outline" onClick={()=>save([])}>Clear history</Button>}
   </>}
 </Modal>}
 <main>
 <header><button className="mobile" aria-label="Open menu" onClick={()=>toggle(true)}><PanelLeft/></button><span className="crumb"><Files size={18}/> FinRAG <b>/</b></span><strong>{bench?"Benchmarks":overview?"Overview":"Workspace"}</strong>
 <div className="controls">{!bench&&!overview&&<><label><i/><select disabled={!!status} value={cloud?"cloud":"local"} aria-label="Answer mode" onChange={e=>setCloud(e.target.value==="cloud")}>
 {model&&doc?.year&&<option value="cloud">Gemini</option>}<option value="local">Local</option></select><ChevronDown size={14}/></label>

 <button aria-label="Help" title="Help" onClick={()=>show("Help")}><CircleHelp size={19}/></button>
 <Button aria-label="New chat" size="sm" variant="outline" disabled={!!status||!doc} onClick={()=>{open(id);edit("");focusQuestion()}}><Plus size={16}/>New chat</Button></>}</div></header>

 {overview?<div className="scroll"><Overview reports={publicReports} recent={visited} open={open}/></div>:bench?<div className="scroll">{error&&<p className="error" role="alert">{error}</p>}<Results/></div>:<>
 <div className="scroll" ref={scroll}><section className="content">
 {loading?<div className="skeleton" role="status">Loading report library…</div>:!doc&&<div className="empty">
   <h1>{signedIn?"No reports available":"Library unavailable"}</h1>
   <p role="alert">{error||"No verified annual reports are available. Check the local ingestion status."}</p>
   <Button onClick={()=>window.location.reload()}>Reload library</Button>
 </div>}
 {unavailable>0&&<p className="warning">{unavailable} reports could not be loaded. Try reloading the library or contact your operator.</p>}
 {doc?.year&&<div className="scope">
 <label>Company<select aria-label="Company" disabled={!!status} value={doc.issuer} onChange={e=>{const list=publicReports.filter(d=>d.issuer===e.target.value);const match=list.find(d=>d.year===doc.year);open((match||list[0]).id,[],match?"":"FY "+doc.year+" is unavailable for "+list[0].name+". Showing FY "+list[0].year+".")}}>
 {[...new Set(publicReports.map(d=>d.issuer))].map(n=><option key={n} value={n}>{n==="akzo"?"Akzo Nobel India / JSW Dulux":publicReports.find(d=>d.issuer===n)?.name}</option>)}</select></label>
 <label>Fiscal year<select aria-label="Fiscal year" disabled={!!status} value={id} onChange={e=>open(e.target.value)}>
 {publicReports.filter(d=>d.issuer===doc.issuer).map(d=><option value={d.id} key={d.id}>FY {d.year}</option>)}</select></label>
 <label>Comparison<select aria-label="Compare another report" value="" disabled={!!status||compare.length>=publicReports.length-1} onChange={e=>{open(id,[...compare,e.target.value])}}>
 <option value="" disabled>{compare.length>=publicReports.length-1?publicReports.length+" reports selected":"+ Compare report"}</option>
 {publicReports.filter(d=>d.id!==id&&!compare.includes(d.id)).map(d=><option value={d.id} key={d.id}>{reportTitle(d)}</option>)}</select></label>
 {!!compare.length&&<div className="peers">{compare.map(k=><button key={k} aria-label={"Remove "+title(k)} disabled={!!status} onClick={()=>{open(id,compare.filter(x=>x!==k))}}><Mark id={k.split("-")[0]} name={title(k)}/>{reportTitle(docs.find(d=>d.id===k)!)} <X size={14}/></button>)}</div>}
 </div>}

 {notice&&<p role="status" className="notice">{notice}</p>}
 {!!compare.length&&<p className="notice">Consolidated by default · March year-end. Ask “Compare financial reports” for revenue, growth, net margin and current ratio. Named companies and years override selections.</p>}
 {doc&&!started&&<>
  <CompanyReportCard doc={doc}/>
  <h2 className="intro">{compare.length?"Compare selected reports":"Research this report"}</h2>
 </>}
 {doc&&!started&&composer}
 {doc&&!started&&!status&&<><div className="suggestLabel">Suggested questions</div>
 <div className="gridqs">{qs.map(([label,q],i)=>{const Icon=icons[i];return <button key={label} disabled={!!status} onClick={()=>revise(q)}><div><span><Icon/></span>{label}<ArrowUpRight size={17}/></div>{q}</button>})}</div>

 </>}
 {started&&doc&&<><h1 className="sr-only">Report analysis</h1><div className="context">{[id,...compare].map(key=><a key={key} href={pdf(key)} target="_blank" rel="noreferrer"><Mark id={key.split("-")[0]} name={title(key)}/>{title(key)} <ExternalLink size={14}/></a>)}</div></>}
 {messages.map((m,i)=><Answer inspect={()=>inspect(m)} key={i} turn={m} primary={id} scope={scope(m.context?.reports.every(key=>docs.some(d=>d.id===key))?m.context.reports:[id,...compare])} onEdit={()=>revise(m.q)} disabled={!!status}/>)}
 {pending&&<h2>{pending}</h2>}
 <div role="status" className={status?"loading":"sr-only"}>{status?<><LoaderCircle className="animate-spin" size={19}/>{status}</>:messages.length?"Response ready. "+messages.length+" questions answered.":""}
 {pending&&<Button size="sm" variant="outline" onClick={()=>active.current?.abort()}>Cancel</Button>}</div>
 </section></div>
 {started&&composer}
 </>}
 </main>
 {evidence&&!bench&&!overview&&<section className="evidencePanel" aria-label="Source panel"><div className="modalTitle"><h2>Source evidence</h2><button aria-label="Close evidence" onClick={()=>inspect(null)}><X/></button></div><p>{evidence.q}</p><Evidence turn={evidence}/></section>}
 </div>
}
