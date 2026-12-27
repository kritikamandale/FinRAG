import { useId } from "react"
import { industryScenes } from "./industry-scenes"

// A fictional waterfront. The illustration is independent of report data.
export default function Art({company}:{company?:string}){
  const scene = company ? industryScenes.get(company) : undefined
  const skyline = !scene || company === "Berkshire Hathaway"
  const id = useId()
  const paint = (name:string) => "url(#" + id + name + ")"
  return <svg className="waterfront" viewBox="0 0 480 180" aria-hidden="true" focusable="false">
    <defs>
      <linearGradient id={id+"sky"} x2="0" y2="1">
        <stop stopColor="#bfdef6"/><stop offset=".78" stopColor="#fff7e7"/>
      </linearGradient>
      <linearGradient id={id+"glass"} x2=".25" y2="1">
        <stop stopColor="#3b73a5"/><stop offset="1" stopColor="#9dcede"/>
      </linearGradient>
      <linearGradient id={id+"water"} x2="0" y2="1">
        <stop stopColor="#afdddd"/><stop offset="1" stopColor="#deeff7"/>
      </linearGradient>
      <pattern id={id+"windows"} width="5" height="6" patternUnits="userSpaceOnUse">
        <path d="M0 0H5M0 0V6" stroke="#f5fafc" strokeOpacity=".65" strokeWidth="1.3"/>
      </pattern>
    </defs>
    <path fill={paint("sky")} d="M0 0h480v180H0z"/>
    <circle cx="218" cy="78" r="39" fill="#ffe5b2"/>
    <circle cx="218" cy="78" r="33" fill="#ffcd87"/>
    <g stroke="#fff" strokeLinecap="round" opacity=".86">
      <path d="M110 67h72m-46-5h27m57 26h55m124-56h46" strokeWidth="3"/>
      <path d="M160 74h46m35-18h41m104-30h44M71 82h56"/>
    </g>
    <path d="M148 42q6 0 8 4 2-5 8-6m8-11q4 0 6 3 1-4 6-4m-3 19q4 0 5 3 2-4 6-4" fill="none" stroke="#497598" strokeWidth="1.6" strokeLinecap="round"/>
    <path d="M0 138v-32l80-12 66 16 40-9 36 5 60-20 198 5v47Z" fill="#c3dce1"/>
    {[[102,32,16],[122,43,20],[144,28,13],[158,40,10],[175,24,20],[196,37,9],[210,28,24],[239,55,13],[253,64,22],[282,72,24],[363,99,26],[408,79,24],[436,91,18],[454,110,22]].map(([x,h,w])=>
      <rect key={x} x={x} y={138-h} width={w} height={h} fill="#96bacc" opacity=".64"/>)}
    {skyline && [[259,57,25,0],[294,92,29,9],[337,124,32,-12],[382,78,28,0],[428,105,38,12],[314,49,24,0],[400,55,20,0]].map(([x,h,w,tilt],i)=>{
      const face="M0 0V"+(-h)+"l"+w+" "+tilt+"V0Z"
      return <g key={x} transform={"translate("+x+" 138)"}>
        <path d={face} fill={i%2?paint("glass"):"#7baac8"}/>
        <path d={face} fill={paint("windows")}/>
        <path d={"M"+w+" 0v"+(tilt-h)+"l13 7V0Z"} fill={i%2?"#335f86":"#20486f"}/>
        {[3,7,11].map(dx=><path key={dx} d={"M"+(w+dx)+" 0V"+(tilt-h+dx*.55)} stroke="#aecddd" opacity=".4"/>)}
      </g>
    })}
    <path fill="#2b7990" d="M0 134q34-19 63-3 36-13 53 1h120q18-15 28-6 17-22 33 4 35-10 60 1 35-15 58-4 35-19 65-8v22H0Z"/>
    <path fill={paint("water")} d="M0 139h480v41H0z"/>
    <path d="M180 144h58m-39 6h28m-43 5h43m-22 8h31m-47 7h32" stroke="#fff3cd" strokeWidth="3" strokeLinecap="round"/>
    <path d="M270 144h102m-79 5h29m21 0h46m-60 6h32m-71 5h22m18 6h16m-241-12h51m-34 10h14" stroke="#7ebbc8" strokeWidth="2"/>
    {skyline && <>
    <g stroke="#325878" fill="none">
      <path d="M20 126H329m-194 0v15m125-15v15" strokeWidth="4"/>
      <path d="M135 128V77m125 51V77" strokeWidth="3"/>
      <path d="M30 124Q96 120 135 80Q198 152 260 80Q285 116 328 125" strokeWidth="1.8"/>
      {[...Array(15)].map((_,i)=><path key={i} d={"M"+(142.8+i*7.8)+" 126V"+(116-36*((i-7)/8)**2)} strokeWidth=".8"/>)}
    </g>
    <path d="M320 180l103-35h57v35Z" fill="#284c70"/>
    <path d="M338 180l90-31h52v31Z" fill="#658da1"/>
    {[ [466,102,26],[442,116,19],[478,79,30] ].map(([x,y,r])=><g key={x}>
      <ellipse cx={x} cy={y} rx={r*.76} ry={r} fill={x===442?"#2b8a89":"#176471"}/>
      <path d={"M"+x+" 151V"+y+"m0 15l-8-10"} stroke="#183e57" strokeWidth="3"/>
    </g>)}
    <g fill="#183955" strokeLinecap="round">
      <circle cx="397" cy="132" r="3.5"/><circle cx="410" cy="129" r="3.7"/>
      <path d="M397 146l-3 12m3-12 4 11m9-13-4 11m4-11 3 9" stroke="#183955" strokeWidth="2.8"/>
      <path d="M396 138l-3 12h9l-4-12Z" fill="#ffbb72" stroke="#ffbb72" strokeWidth="3"/>
      <path d="M410 136v9" stroke="#183955" strokeWidth="8"/>
    </g>
    </>}
    {scene}
  </svg>
}

export function ReviewArt(){
  return <svg className="reviewArt" aria-hidden="true" viewBox="0 0 180 110">
    <ellipse cx="92" cy="97" rx="76" ry="7" fill="#dce8f5"/>
    <rect x="34" y="19" width="67" height="80" rx="6" fill="#98bde6" transform="rotate(-13 34 19)"/>
    <g transform="rotate(6 94 55)">
      <rect x="61" y="8" width="67" height="88" rx="6" fill="white" stroke="#5a8dc8" strokeWidth="2"/>
      <path d="M73 24h23" stroke="#23599b" strokeWidth="5"/>
      <path d="M73 36h43M73 44h37M73 52h43M73 70h43M73 78h32" stroke="#bfd6eb" strokeWidth="3"/>
    </g>
    <circle cx="124" cy="71" r="21" fill="#13796e" stroke="#f6f8fb" strokeWidth="4"/>
    <path d="M115 71l6 6 12-13" fill="none" stroke="white" strokeWidth="3.5" strokeLinecap="round"/>
  </svg>
}
