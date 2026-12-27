import { ExternalLink, FileText, Layers3, Database } from "lucide-react"
import type { CSSProperties } from "react"
import { pdf } from "./report-link"

export type Doc={id:string,name:string,pages:number,chunks:number,tables:number,year?:number,source?:string,issuer:string,basis:string,publication_date?:string}
const identities:Record<string,string[]>={
  "asian": [
    "Asian Paints",
    "AP",
    "#bf9aed",
    "#eaac72"
  ],
  "berger": [
    "Berger Paints",
    "BP",
    "#77bcec",
    "#e29a81"
  ],
  "nerolac": [
    "Kansai Nerolac",
    "KN",
    "#ee9686",
    "#81bdc4"
  ],
  "indigo": [
    "Indigo Paints",
    "IP",
    "#8bafff",
    "#b0a2ee"
  ],
  "akzo": [
    "Akzo Nobel India",
    "AN",
    "#66b9df",
    "#92dad5"
  ],
  "shalimar": [
    "Shalimar Paints",
    "SP",
    "#e5aa80",
    "#edcb8e"
  ],
  "sirca": [
    "Sirca Paints",
    "SI",
    "#df9e82",
    "#d4b282"
  ]
}

export function identity(id:string, name="") {
 const [display, initials, accent, secondary]=identities[id]??[name,name.slice(0,2),"#91bacf","#7abab8"]
 const renamed=id==="akzo" && name.startsWith("JSW")
 return {id,display:renamed?"JSW Dulux":display, initials:renamed?"JD":initials,
  logo:null, illustration:identities[id]?"/assets/companies/"+id+"/report.svg":undefined,
  style:{"--accent":accent,"--secondary":secondary,"--company-ink":"color-mix(in srgb,var(--ink) 65%,var(--accent))"} as CSSProperties}
}

export function Mark({id,name}:{id:string,name:string}){
 const company=identity(id,name)
 return <span aria-hidden className="mark" style={company.style}>{company.initials}</span>
}

export function CompanyReportCard({doc}:{doc:Doc}){
 const company=identity(doc.issuer,doc.name)
 return <section className="hero" style={company.style} aria-label="Selected report">
  <div aria-hidden key={company.id} className="drawing" style={{backgroundImage:company.illustration?'url('+company.illustration+')':undefined}}/>
  <div className="reportInfo">
   <div className="eyebrow"><Mark id={doc.issuer} name={doc.name}/>Indian Paints &amp; Coatings <span>FY {doc.year}</span></div>
   <h1>{doc.name}</h1>
   <div className="facts">
    <span><FileText/>{doc.pages} pages</span>
    <span><Layers3/>{doc.basis}</span>
    <span><Database/>{doc.chunks.toLocaleString("en-IN")} searchable records</span>
   </div>
   <div className="links"><a href={pdf(doc.id)} target="_blank" rel="noreferrer">View report <ExternalLink size={14}/></a>
    {doc.source&&<a href={doc.source} target="_blank" rel="noreferrer">Original source <ExternalLink size={14}/></a>}</div>
  </div>
 </section>
}

export function Overview({reports,open,recent}:{reports:Doc[],open:(key:string)=>void,recent:string[]}){
 const years=reports.map(r=>r.year!).sort()
 const issuers=Array.from(new Set(reports.map(r=>r.issuer)))
 const latest=reports.filter(r=>r.publication_date).sort((a,b)=>b.publication_date!.localeCompare(a.publication_date!))[0]
 return <section className="content overview">
  <small>INDIAN PAINTS &amp; COATINGS</small><h1>Research overview</h1>
  {!reports.length?<p>No reports available.</p>:<>
  <div className="metrics">{[["Companies",issuers.length],["Annual reports",reports.length],["Fiscal years",years[0]+"–"+years.at(-1)],["Searchable records",reports.reduce((n,r)=>n+r.chunks,0).toLocaleString("en-IN")]].map(([label,value])=><div key={label}><span>{label}</span><b>{value}</b></div>)}</div>
  {latest&&<p>Latest disclosure in library · {latest.name} · {latest.publication_date}</p>}
  {recent.length>0&&<><h2>Recently opened</h2><div className="context">{recent.map(key=>{const d=reports.find(r=>r.id===key)!;return <button key={key} onClick={()=>open(key)}><Mark id={d.issuer} name={d.name}/>{d.name} · FY {d.year}</button>})}</div></>}
  <h2>Company coverage</h2>
  <div className="coverage">{issuers.map(id=>{
    const group=reports.filter(r=>r.issuer===id).sort((a,b)=>b.year!-a.year!)
    const d=group[0], company=identity(id,d.name)
    return <button key={id} style={company.style} onClick={()=>open(d.id)}>
      <Mark id={id} name={d.name}/><strong>{d.name}</strong>
      <span>{group.length} reports · {group.map(r=>"FY"+String(r.year).slice(-2)).join("  ")}</span>
      <span className="drawing" aria-hidden style={{backgroundImage:'url('+company.illustration+')'}}/>
    </button>
  })}</div></>}
 </section>
}
