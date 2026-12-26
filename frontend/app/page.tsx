"use client"
import { useEffect, useRef, useState } from "react"
import { BookOpen, Files, MessageSquareText, ChartNoAxesCombined, Upload, ArrowUpRight, ArrowUp, FileText, PanelLeft, Sparkles, Layers3, X, ShieldCheck, Landmark, ChartColumn, Scale, BookText, ExternalLink, Plus, Table2, LoaderCircle, ChevronDown, Check, CircleAlert } from "lucide-react"
import { Button } from "@/components/ui/button"
import Art from "./art"

type Doc={id:string,name:string,pages:number,chunks:number,tables:number,year?:number,source?:string}
const reportTitle=(d:Doc)=>d.year?d.name+" · FY "+d.year:d.name
type Hit={page:number,text:string,kind:string,cited:boolean,report:string,company:string,year?:number,section?:string,document:string,record_id?:string,fiscal_period?:number}
type Turn={q:string,answer:string,sources:Hit[],mode:string}
type Review={id:number,question:string,answer:string,before:string,category:string,passed:boolean}
const prompts=[
 ["Revenue","What were total revenues in 2024?"],
 ["Cash flow","Compare operating cash flow in 2024 and 2023."],
 ["Balance sheet","What were total liabilities in 2024 and 2023?"],
 ["Business overview","Where is GEICO headquartered and how does it handle claims?"]
]
const icons=[ChartColumn,Scale,Landmark,BookText]
const pdf=(id:string)=>"/api/reports/"+id+"/pdf"

function Results(){
 const [rows,set]=useState<Review[]>([])
 const [err,error]=useState(false)
 useEffect(()=>{fetch("/api/benchmark").then(r=>r.json()).then(set).catch(()=>error(true))},[])
 const pass=rows.filter(r=>r.passed).length
 return <section className="bench"><small>BERKSHIRE HATHAWAY · 2024</small><h1>Benchmark results</h1>
 <p>Same report, 20 questions, five retrieved records per question. The updated pipeline was tuned on these questions.</p>
 {err?<p>Could not load benchmark.</p>:!rows.length?<p>Loading…</p>:<>
 <div className="bars">{["Basic RAG","Table-aware","Updated"].map((text,i)=><div key={text}><strong>{text}</strong><span><i style={{width:[55,85,pass*5][i]+"%"}}/></span><b>{[55,85,pass*5][i]}%</b></div>)}</div>
 <h2>Answer comparison</h2>
 {rows.map(r=><details key={r.id}><summary>{r.passed?<Check size={18} color="#078464"/>:<CircleAlert size={18}/>} {r.question}<ChevronDown size={16}/></summary><small>ORIGINAL TABLE-AWARE</small><p>{r.before}</p><small>UPDATED</small><p>{r.answer}</p></details>)}</>}
 </section>
}

export default function Home(){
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
 const [docs,setDocs]=useState<Doc[]>([])
 const [filter,setFilter]=useState("")
 const filtered=docs.filter(d=>filter.toLowerCase().trim().split(/\s+/).every(term=>reportTitle(d).toLowerCase().includes(term)))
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
 const input=useRef<HTMLInputElement>(null)
 const bottom=useRef<HTMLDivElement>(null)
 const doc=docs.find(d=>d.id===id)
 function open(key:string){select(key);compareWith([]);update([]);edit("");view(false);toggle(false);fail("");if(!docs.find(d=>d.id===key)?.year)setCloud(false)}
 useEffect(()=>{fetch("/api/reports",{cache:"no-store",signal:AbortSignal.timeout(20000)}).then(r=>{
    if(r.status===401){setLogin(true);return null}
    if(!r.ok)throw Error()
    return r.json()
 }).then(d=>{
    if(!d)return
    setSignedIn(Boolean(d.signedIn))
    if(d.unavailable)fail("Some reports could not be loaded. Contact the operator.")
    const initial=d.reports.find((r:Doc)=>r.id==="berkshire")||d.reports[0]
    setDocs(d.reports);select(initial?.id||"");setModel(d.model||"");setCloud(false)
 }).catch(()=>fail("Could not reach FastAPI. Start the backend and reload."))},[])
 useEffect(()=>{bottom.current?.scrollIntoView({block:"nearest"})},[messages,pending,status])
 async function upload(file?:File){
   if(!file||status)return
   if(file.size>25*1024*1024){fail("Choose a PDF up to 25 MB.");return}
   const data=new FormData();data.append("file",file)
   view(false);toggle(false);busy("Indexing "+file.name);fail("")
   try{
    const r=await fetch("/api/reports",{method:"POST",headers:{"X-Finrag":"1"},body:data,signal:AbortSignal.timeout(235000)})
    if(r.status===401){window.location.reload();return}
    const obj=await r.json();if(!r.ok)throw Error(obj.detail)
    setDocs(old=>[...old.filter(d=>d.id!==obj.id),obj]);setFilter("");open(obj.id)
   }catch(e){fail(e instanceof Error?e.message:"Upload failed")}finally{busy("")}
 }
 async function ask(q:string){
   q=q.trim();if(!q||status||!doc)return
   const controller=new AbortController()
   active.current=controller
   const deadline=setTimeout(()=>controller.abort("timeout"),45000)
   busy("Finding evidence");wait(q);edit("");fail("")
   try{
    const r=await fetch("/api/ask",{method:"POST",headers:{"Content-Type":"application/json","X-Finrag":"1"},signal:controller.signal,body:JSON.stringify({question:q,report:id,cloud,compare})})
    if(r.status===401){window.location.reload();return}
    if(!r.ok||!r.body){
      const message=await r.json().catch(()=>null)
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
       if(kind==="event: status")busy(data)
       if(kind==="event: failure")throw Error(data)
       if(kind==="event: answer"){received=true;update(old=>[...old,{q,...data,mode:cloud?"Gemini":"Local"}])}
      }
    }
    if(!received)throw Error("Connection interrupted. Retry your question.")
   }catch(e){fail(controller.signal.aborted?(controller.signal.reason==="timeout"?"Timed out. Try Local or a smaller comparison.":"Stopped waiting for the answer."):e instanceof Error?e.message:"Request failed");edit(q)}finally{clearTimeout(deadline);active.current=null;busy("");wait("")}
 }
 const qs=compare.length?[["Revenue","Compare revenue."],["Cash flow","Compare operating cash flow."],["Balance sheet","Compare total assets."],["Profitability","Compare net profit margin."]]:id==="berkshire"?prompts:id==="demo"?[["Revenue","What was revenue in FY 2025?"],["Profit","Net profit in 2024?"],["Expenses","Operating expenses in 2023?"],["Sales","Why did sales grow?"]]:[["Revenue","What were total revenues?"],["Cash flow","What was operating cash flow?"],["Balance sheet","What were total assets?"],["Income","What was net income?"]]
 if(login)return <main style={{minHeight:"100dvh",display:"grid",placeItems:"center",background:"#f1f5f9"}}>
   <form className="signin" onSubmit={e=>{e.preventDefault();void signIn(e.currentTarget)}}>
    <div className="brand"><ShieldCheck color="#059669"/>FinRAG</div>
    <h1>Sign in to your workspace</h1>
    <label>Username<input required name="username" autoComplete="username" maxLength={40}/></label>
    <label>Access key<input required name="key" type="password" autoComplete="current-password" maxLength={128}/></label>
    {error&&<p role="alert">{error}</p>}
    <Button type="submit" disabled={!!status}>{status||"Sign in"}</Button>
    <small>Use the account and key issued by your FinRAG operator.</small>
   </form>
 </main>
 return <div className="shell">
 {menu&&<button aria-label="Close menu" className="shade" onClick={()=>toggle(false)}/>}
 <aside className={menu?"show":""}>
  <div className="brand"><svg width="34" height="34" viewBox="0 0 34 34" aria-hidden><path d="M2 26V15l8-5v16l-8 5Z" fill="#51dbb0"/><path d="M13 31V8l8-5v23Z" fill="#6198ff"/><path d="M24 24V7l8-5v17Z" fill="#c0d7ff"/></svg>FinRAG<button className="mobile" onClick={()=>toggle(false)} aria-label="Close"><X/></button></div>
  <nav><button className={!bench?"active":""} onClick={()=>{view(false);toggle(false)}}><MessageSquareText/>Workspace</button>
  <button className={bench?"active":""} disabled={!!status} onClick={()=>{view(true);toggle(false)}}><ChartNoAxesCombined/>Benchmarks</button></nav>
  <div className="divider"/>
  <div className="slabel">REPORT LIBRARY <span>{filtered.length}</span></div>
  <input type="search" aria-label="Find a report" className="library-search" placeholder="Company or year" value={filter} onChange={e=>setFilter(e.target.value)}/>
  <div className="docs">{filtered.map(d=><button key={d.id} className={d.id===id&&!bench?"chosen":""} onClick={()=>open(d.id)} disabled={!!status}><FileText/><span>{d.name}<em>{d.year?"FY "+d.year+" · "+d.pages+" pages":d.id==="demo"?"Sample report":d.pages+" pages"}</em></span>{d.id===id&&!bench&&<i/>}</button>)}
  {filter&&!filtered.length&&<em>No matching reports</em>}</div>
  <input type="file" accept=".pdf" ref={input} hidden onChange={e=>{upload(e.target.files?.[0]);e.target.value=""}}/>
  <button className="upload" disabled={!!status} onClick={()=>input.current?.click()}><Upload/>Upload PDF</button>
  {signedIn&&<button className="upload" disabled={!!status} onClick={signOut}>Sign out</button>}
  <div className="sidefoot"><ShieldCheck/><div>Public reports<em>{new Set(publicReports.map(d=>d.name)).size} companies · {publicReports.reduce((sum,d)=>sum+d.chunks,0).toLocaleString("en-US")} records</em></div></div>
 </aside>
 <main>
 <header><button className="mobile" aria-label="Open menu" onClick={()=>toggle(true)}><PanelLeft/></button><span className="crumb"><Files size={18}/> FinRAG <b>/</b></span><strong>{bench?"Benchmarks":"Workspace"}</strong>
 {!bench&&<div className="controls"><label><i/><select disabled={!!status} value={cloud?"cloud":"local"} aria-label="Answer mode" onChange={e=>setCloud(e.target.value==="cloud")}>
 {model&&doc?.year&&<option value="cloud">Gemini</option>}<option value="local">Local</option></select><ChevronDown size={14}/></label>
 <Button size="sm" variant="outline" disabled={!!status} onClick={()=>open(id)}><Plus size={16}/>New chat</Button></div>}</header>
 {bench?<div className="scroll"><Results/></div>:<>
 <div className="scroll"><section className="content">
 {doc?.year&&<div className="scope">
 <select aria-label="Company" disabled={!!status} value={doc.name} onChange={e=>{const list=publicReports.filter(d=>d.name===e.target.value);open((list.find(d=>d.year===doc.year)||list[0]).id)}}>
 {[...new Set(publicReports.map(d=>d.name))].map(n=><option key={n}>{n}</option>)}</select>
 <select aria-label="Fiscal year" disabled={!!status} value={id} onChange={e=>open(e.target.value)}>
 {publicReports.filter(d=>d.name===doc.name).map(d=><option value={d.id} key={d.id}>FY {d.year}</option>)}</select>
 <select aria-label="Compare another report" value="" disabled={!!status||compare.length>=3} onChange={e=>{compareWith([...compare,e.target.value]);update([]);fail("")}}>
 <option value="" disabled>{compare.length>=3?"4 reports selected":"+ Compare report"}</option>
 {publicReports.filter(d=>d.id!==id&&!compare.includes(d.id)).map(d=><option value={d.id} key={d.id}>{reportTitle(d)}</option>)}</select>
 {compare.map(k=><button key={k} disabled={!!status} onClick={()=>{compareWith(compare.filter(x=>x!==k));update([])}}>{reportTitle(docs.find(d=>d.id===k)!)} <X size={14}/></button>)}
 </div>}
 {doc&&!messages.length&&!pending&&<>
 <div className="hero"><Art/><small><span/> {doc.year?"FY "+doc.year+" ANNUAL REPORT":id==="demo"?"SAMPLE REPORT":"FINANCIAL REPORT"}</small>
 <h1>{doc.name}</h1>
 <div className="metrics"><span><FileText/>{doc.pages} pages</span><span><Table2/>{doc.tables} tables</span><span><Layers3/>{doc.chunks} records</span></div>
 <div className="flex gap-5"><a href={pdf(id)} target="_blank" rel="noreferrer">View report <ExternalLink size={14}/></a>{doc.source&&<a href={doc.source} target="_blank" rel="noreferrer">Original source <ExternalLink size={14}/></a>}</div></div>
 <div className="intro"><Sparkles/><h2>{compare.length?"Compare selected reports":"Ask about this report"}</h2></div>
 <p>{compare.length?"Use annual figures. Fiscal year-end dates may differ across companies.":"Choose a starting question or write your own below."}</p>
 <div className="gridqs">{qs.map(([label,q],i)=>{const Icon=icons[i];return <button key={label} disabled={!!status} onClick={()=>ask(q)}><div><span><Icon/></span>{label}<ArrowUpRight size={17}/></div>{q}</button>})}</div></>}
 {!docs.length&&!error&&<p>Loading report library…</p>}
 {(messages.length>0||pending)&&doc&&<a className="context" href={pdf(id)} target="_blank" rel="noreferrer"><BookOpen size={17}/> {reportTitle(doc)} <ExternalLink size={14}/></a>}
 {messages.map((m,i)=><article key={i}><div className="bubble">{m.q}</div><strong><Sparkles size={18}/> FinRAG <small>{m.mode}</small></strong>
 <div className="answer">{m.answer.split(/(\[[\w-]+ p\. \d+\])/).map((s,j)=>{
 const match=s.match(/^\[([\w-]+) p\. (\d+)\]$/)
 if(!match)return s
 const key=match[1]==="PDF"?id:match[1]==="berkshire-2024"?"berkshire":match[1]
 const source=m.sources.find(h=>h.cited&&h.report===key&&h.page===Number(match[2]))
 return source?<a key={j} title={source.document} href={pdf(key)+"#page="+source.page} target="_blank" rel="noreferrer">{source.company} {source.year} / p. {source.page}</a>:null
 })}</div>
 {m.answer.startsWith("Insufficient evidence")&&<p role="status">Check the selected reports and fiscal years, or ask about one metric at a time.</p>}
 <details><summary><BookOpen size={16}/>Retrieved evidence ({m.sources.length})<ChevronDown size={15}/></summary>{m.sources.map((s,k)=><div className="hit" key={k}><a href={pdf(s.report)+"#page="+s.page} target="_blank" rel="noreferrer">{s.company} {s.year} / {s.document} / Page {s.page} {s.cited?"(cited)":""}</a><p>{s.section} / {s.kind==="row"?"Table row":"Text"}</p><p>{s.text}</p>{s.record_id&&<small>{s.fiscal_period&&s.fiscal_period!==s.year?"Figure for FY "+s.fiscal_period+" / ":""}Record {s.record_id}</small>}</div>)}</details></article>)}
  {pending&&<div className="bubble">{pending}</div>}
 {status&&<div role="status" className="loading"><LoaderCircle className="animate-spin" size={19}/>{status}{pending&&<Button size="sm" variant="outline" onClick={()=>active.current?.abort()}>Cancel</Button>}</div>}
 <div ref={bottom}/>
 </section></div>
 <footer>{error&&<div className="error" role="alert">{error}</div>}<form onSubmit={e=>{e.preventDefault();ask(query)}}>
 <textarea maxLength={900} rows={2} aria-label="Question" placeholder="Ask a question about this report…" value={query} onChange={e=>edit(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();ask(query)}}}/>
 <div><span><FileText size={15}/>{doc?reportTitle(doc)+(compare.length?" + "+compare.length:""):"Select a report"}</span><Button size="icon" type="submit" aria-label="Send question" disabled={!query.trim()||!!status||!doc}><ArrowUp size={21}/></Button></div>
 </form><p>{cloud?"Gemini receives your question and relevant excerpts.":"Local mode returns matching rows and passages."} Verify answers in the PDF.</p></footer></>}
 </main></div>
}
