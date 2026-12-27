import type {Turn} from "./answer"
import {identity} from "./company"

export const amount=(n:string)=>Number(n).toLocaleString("en-IN",{minimumFractionDigits:2,maximumFractionDigits:4})
const series=["#399c99","#6d91b5","#c38b76","#c4a16d","#928acc","#608c9c","#b47999"]
const tick=new Intl.NumberFormat("en-IN",{maximumSignificantDigits:4})

export function FinancialChart({turn}:{turn:Turn}){
 const rows=turn.results
 if(!rows||rows.length<2||turn.missing?.length||turn.answer.includes("Comparability warning"))return null
 const ref=rows[0]
 if(rows.some(r=>!r.inputs[0].year||!Number.isFinite(+r.value)||r.metric!==ref.metric||r.unit!==ref.unit||r.basis!==ref.basis||r.formula!==ref.formula))return null
 const keys=Array.from(new Set(rows.map(r=>r.report.split("-")[0]))).sort()
 const years=Array.from(new Set(rows.map(r=>r.inputs[0].year!))).sort()
 if(keys.length*years.length!==rows.length||new Set(rows.map(r=>r.report)).size!==rows.length||years.at(-1)!-years[0]+1!==years.length)return null
 const lo=Math.min(0,...rows.map(r=>+r.value)), hi=Math.max(0,...rows.map(r=>+r.value))
 if(lo===hi)return null
 const line=keys.length===1&&ref.metric!=="working capital"
 const width=Math.max(610,years.length*Math.max(100,keys.length*25)+126)
 const step=(width-126)/years.length
 const y=(n:number)=>18+154*(hi-n)/(hi-lo)
 const bar=Math.min(60,step*.8/keys.length)
 const title=ref.metric+" · "+ref.unit+" · "+ref.basis+" · "+(ref.formula?"Calculated":"Reported")
 return <figure className="chart">
  <figcaption>{title}</figcaption>
  <div className="legend">{keys.map((key,i)=>{
    const name=rows.find(r=>r.report.startsWith(key+"-"))!.inputs[0].company
    return <span key={key}><i style={{background:series[i]}}/>{i+1} · {identity(key,name).display}</span>
  })}</div>
  <div className="graph" tabIndex={0} role="region" aria-label="Chart area">
   <svg role="img" aria-label={title+". Full values in the following table."} viewBox={`0 0 ${width} 214`} style={{minWidth:width*.88}}>
    {[lo,(hi+lo)/2,hi].map(n=><g key={n}><text x="96" y={y(n)+4} textAnchor="end">{tick.format(n)}</text><path d={`M105 ${y(n)}H${width-12}`} stroke="var(--line)"/></g>)}
    <path d={`M105 ${y(0)}H${width-12}`} stroke="var(--muted)"/>
    {years.map((year,i)=><text key={year} x={105+(i+.5)*step} y={206} textAnchor="middle">FY {year}</text>)}
    {keys.map((key,i)=>{
      const points=rows.filter(r=>r.report.startsWith(key+"-")).sort((a,b)=>a.inputs[0].year!-b.inputs[0].year!).map((r,j)=>({
       x:105+(j+.5)*step+(i-(keys.length-1)/2)*bar,top:y(+r.value),r
      }))
      return <g key={key} fill={series[i]}>
       {line&&<polyline points={points.map(p=>p.x+","+p.top).join(" ")} stroke={series[i]} strokeWidth={3} fill="none"/>}
       {points.map(({x,top,r})=><g key={r.report}>
        <title>{r.inputs[0].company} · FY {r.inputs[0].year} · {amount(r.value)} {r.unit}</title>
        {line?<circle cx={x} cy={top} r="5"/>:<><rect x={x-bar*.43} width={bar*.86} y={Math.min(top,y(0))} height={Math.abs(top-y(0))} rx="2"/><text x={x} y={186} textAnchor="middle">{i+1}</text></>}
       </g>)}
      </g>
    })}
   </svg>
  </div>
 </figure>
}
