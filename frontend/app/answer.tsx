import { BookOpen, ChevronDown, ExternalLink, Pencil } from "lucide-react"

type Hit = {
  page:number, text:string, kind:string, cited:boolean, report:string, company:string,
  year?:number, section?:string, document:string, record_id?:string, fiscal_period?:number,
  currency?:string, unit?:string,basis?:string,raw?:string,metric?:string,period?:number
}
export type Turn = {context?:{reports:string[],metrics:string[],basis:string},commentary?:string,comparison?:string,results?:{report:string,basis:string,metric:string,value:string,unit:string,formula?:string,inputs:Hit[]}[],missing?:string[],q:string, answer:string, sources:Hit[], mode:string}
import {pdf} from "./report-link"
import {Mark} from "./company"
import {FinancialChart,amount} from "./chart"
export {pdf}
const pageLink = (s:Hit) => pdf(s.report) + "#page=" + s.page

function citations(text:string, sources:Hit[], primary:string) {
  return text.split(/(\[[\w-]+ p\. \d+\])/).map((part,index) => {
    const token = part.match(/^\[([\w-]+) p\. (\d+)\]$/)
    if (!token) return part
    const key = token[1] === "PDF" ? primary : token[1]
    const source = sources.find(s => s.cited && s.report === key && s.page === Number(token[2]))
    if (!source) return <span key={index} className="warning">{part} · source unavailable</span>
    return <a key={index} href={pageLink(source)} title={source.document} target="_blank" rel="noreferrer">
      {source.company} {source.year} / p. {source.page} <ExternalLink size={12}/>
    </a>
  })
}

function Comparison({rows}:{rows:NonNullable<Turn["results"]>}){
 const reports=[...new Set(rows.map(r=>r.report))]
 const metrics=[...new Set(rows.map(r=>r.metric))]
 return <table className="matrix">
  <caption>Financial comparison · {rows[0].basis}</caption>
  <thead><tr><th scope="col">Metric</th>{reports.map(key=>{
   const source=rows.find(r=>r.report===key)!.inputs[0]
   return <th key={key} scope="col"><div className="issuer"><Mark id={key.split("-")[0]} name={source.company}/><span>{source.company}<code>FY {source.year}</code></span></div></th>
  })}</tr></thead>
  <tbody>{metrics.map(metric=><tr key={metric}><th scope="row" className="metric">{metric}</th>
    {reports.map(key=>{
      const row=rows.find(r=>r.report===key&&r.metric===metric)
      if(!row)return <td key={key}>Unavailable</td>
      return <td key={key} className="amount">{amount(row.value)} {row.unit}
       <small>{row.formula?"Calculated":"Reported"}
        {[...new Set(row.inputs.map(x=>x.page))].map(n=><a key={n} href={pdf(key)+"#page="+n} target="_blank" rel="noreferrer">p. {n}</a>)}
       </small>
      </td>
    })}
  </tr>)}</tbody>
 </table>
}

function AnswerBody({turn,primary}:{turn:Turn,primary:string}) {
  const {answer,sources,mode} = turn
  const render = (line:string) => citations(line,sources,primary)
  if(turn.results?.length)return <>
    <FinancialChart turn={turn}/>
    <div className="tableWrap" tabIndex={0} role="region" aria-label="Financial results">{turn.comparison?<Comparison rows={turn.results}/>:<table><caption>Financial results · {turn.results[0].basis}</caption>
      <thead><tr><th>Company / FY</th><th>Metric</th><th>Value</th><th>PDF</th></tr></thead>
      <tbody>{turn.results.map((r,i)=><tr key={i}>
        <th scope="row"><div className="issuer"><Mark id={r.report.split("-")[0]} name={r.inputs[0].company}/><span>{r.inputs[0].company} <code>FY {r.inputs[0].year}</code></span></div></th>
        <td className="metric">{r.metric}<span>{r.formula?"Calculated":"Reported"}</span></td>
        <td className="amount">{amount(r.value)} {r.unit}</td>
        <td>{[...new Set(r.inputs.map(x=>x.page))].map(n=><a key={n} href={pdf(r.report)+"#page="+n} target="_blank" rel="noreferrer">p. {n} </a>)}</td>
      </tr>)}</tbody>
    </table>}</div>
    {answer.split("\n").filter(l=>/^(Highest|Change|EBIT|Comparability)/.test(l)).map(l=><p key={l}>{render(l)}</p>)}
    {!!turn.missing?.length&&<p className="warning">Unavailable for this basis or definition · {turn.missing.join(", ")}</p>}
    {turn.commentary&&<p>{render(turn.commentary)}</p>}
    <details><summary>Full response<ChevronDown size={16}/></summary><p>{render(answer)}</p></details>
    <details><summary>Methodology and reported inputs</summary>
      <p>Amounts use INR. Reported turnover rates and gross margin definitions vary by issuer. Compare only matching definitions. One crore equals 100 lakhs or 10 million. Comparatives come from the same filing and may differ from prior reports. EBIT and EBITDA calculations include exceptional items.</p>
      {turn.results.map((r,i)=><div className="hit" key={i}><strong>{r.report} · {r.metric}</strong>
        {r.formula&&<p>{r.formula}</p>}
        {r.inputs.map((x,j)=><p key={j}>FY{x.period} · {x.metric} · {x.raw} {x.currency} {x.unit} <a href={pageLink(x)} target="_blank" rel="noreferrer">p. {x.page}</a></p>)}</div>)}
    </details></>
  if (answer.startsWith("Insufficient evidence")) return <div className="warning">
    <strong>{answer}</strong>
    <p>Check the fiscal year or try one metric at a time. For Indigo FY22–23, request standalone figures.</p>
  </div>
  return <><small>{mode==="Gemini"?"Gemini-selected excerpts":"Report excerpts"}</small>
    {answer.split("\n").map((line,i)=><p key={i}>{render(line)}</p>)}</>
}

export function Evidence({turn}:{turn:Turn}){
  const cited=turn.sources.filter(s=>s.cited)
  const context=turn.sources.filter(s=>!s.cited)
  return <>
      <p>Cited records support the answer. Additional matches are for context. Links open the original PDF page.</p>
      {[...cited,...context].map((s,i) => <div className="hit" key={i}>
        <Mark id={s.report.split("-")[0]} name={s.company}/><small>{s.cited?"Cited":"Additional match"} · {s.kind==="row"?"Table row":"Passage"}</small>
        <a href={pageLink(s)} target="_blank" rel="noreferrer">{s.company} {s.year && "FY "+s.year} · {s.document} · Page {s.page} <ExternalLink size={14}/></a>
        {s.fiscal_period && s.fiscal_period!==s.year && <strong>Figure for FY {s.fiscal_period}</strong>}
        {s.section && <p>{s.section} · {s.basis}</p>}<blockquote>{s.text}</blockquote>
        {s.record_id && <p>Record <code>{s.record_id}</code></p>}
      </div>)}

  </>
}

export function Answer({inspect,turn,primary,scope,onEdit,disabled}:{
  inspect:()=>void,turn:Turn,primary:string,scope:string,onEdit:()=>void,disabled:boolean
}) {
  const cited = turn.sources.filter(s=>s.cited)
  const context = turn.sources.filter(s=>!s.cited)
  return <article>
    <div className="questionLine"><h2>{turn.q}</h2>
      <button disabled={disabled} onClick={onEdit}><Pencil size={15}/>Edit question</button>
    </div>
    <p className="byline">{turn.mode} · {scope}</p>
    {turn.comparison&&<p className="byline">Default comparison · {turn.comparison}</p>}
    <div className="answer"><AnswerBody turn={turn} primary={primary}/></div>
    {!!turn.sources.length&&<button className="inspect" onClick={inspect}><BookOpen size={16}/>Open source panel</button>}
    {turn.sources.length ? <details>
      <summary><BookOpen size={17}/>Evidence · {cited.length} cited{context.length ? " · "+context.length+" additional" : ""}<ChevronDown size={16}/></summary>
      <Evidence turn={turn}/>
    </details> : <p>No source records returned.</p>}
  </article>
}
