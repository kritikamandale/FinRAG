// Original editorial illustrations, all drawn in the header's 480 × 180 viewBox.
const ink = "#193955"
const blue = "#35699a"
const teal = "#178482"
const light = "#a5d6e3"
const gold = "#f4ab55"
const paper = "#f6fbff"

function Ground(){
  return <>
    <path fill="#87b6c6" d="M105 155L240 132H480V180H90Z"/>
    <ellipse cx="343" cy="157" rx="134" ry="9" fill="#436d8c" opacity=".58"/>
    <path d="M145 172h97m157 0h64" stroke="#d1e9e8" strokeWidth="2"/>
  </>
}

function Wheels({xs,y=145,r=14}:{xs:number[],y?:number,r?:number}){
  return xs.map(x=><g key={x}>
    <circle cx={x} cy={y} r={r} fill={ink}/>
    <circle cx={x} cy={y} r={r*.58} fill={light}/>
    <circle cx={x} cy={y} r={r*.26} fill={blue}/>
  </g>)
}

function Freight(){
  return <>
    <path d="M80 125H357" stroke={ink} strokeWidth="3"/>
    {[93,145,197,249].map((x,i)=><g key={x} transform={"translate("+x+" 0)"}>
      <rect y="101" width="49" height="20" rx="2" fill={[blue,teal,gold,blue][i]}/>
      {[6,12,18,24,30,36,42].map(n=><path key={n} d={"M"+n+" 104v14"} stroke={ink} opacity=".36" strokeWidth="2"/>)}
      <Wheels xs={[8,41]} r={3.5} y={121}/>
    </g>)}
    <path d="M302 120v-17h22v-8h18l6 13 9 3v9Z" fill={gold}/>
    <path d="M323 95h20m-41 19h54" stroke={ink} strokeWidth="3"/>
    <path d="M328 99h11l3 7h-14Z" fill={ink}/>
    <Wheels xs={[310,319,340,349]} y={121} r={4}/>
  </>
}

function Devices(){
  return <>
    <Ground/>
    <rect x="236" y="34" width="183" height="114" rx="9" fill={ink}/>
    <rect x="243" y="41" width="169" height="100" rx="4" fill={blue}/>
    <path d="M243 116Q284 55 344 85T412 66V141H243Z" fill={light}/>
    <path d="M243 132Q294 133 336 87T412 52V141H243Z" fill={teal}/>
    <path d="M243 141Q320 138 349 104T412 108V141Z" fill="#214c78"/>
    <path d="M215 146h225l-9 9H224Z" fill="#dfeefa" stroke={blue}/>
    <path d="M308 147h39l-4 4h-31Z" fill="#769bb8"/>
    <rect x="385" y="58" width="55" height="104" rx="11" fill={ink} stroke="#bedbe8" strokeWidth="2"/>
    <rect x="390" y="64" width="45" height="92" rx="7" fill="#8edcda"/>
    <path d="M390 127q23-42 45-36v56q0 9-9 9h-27q-9 0-9-9Z" fill={blue}/>
    <path d="M390 149q27-9 45-35v33q0 9-9 9h-27q-9 0-9-7Z" fill={teal}/>
    <rect x="404" y="63" width="17" height="6" rx="3" fill={ink}/>
  </>
}

function Search(){
  return <>
    <Ground/>
    <circle cx="330" cy="91" r="67" fill={blue}/>
    <g stroke={light} fill="none" strokeWidth="1.6">
      <ellipse cx="330" cy="91" rx="38" ry="67"/>
      <path d="M330 24v134m-67-67h134m-124-35q57 14 114 0m-114 70q57-14 114 0"/>
    </g>
    <path d="M279 48l24 1 12 12-9 18-16 1-8 14-14-8 3-21Zm25 43 26 11-3 15-18 25-6-19-11-18Zm43-49 23 3 16 16-6 14-24 1-8 13-16-15 7-11-6-9Z" fill="#77cfc4"/>
    <rect x="191" y="74" width="222" height="41" rx="21" fill={ink} opacity=".32"/>
    <rect x="191" y="70" width="222" height="41" rx="21" fill={paper}/>
    <path d="M216 91h84m11 0h21" stroke="#91b5cd" strokeWidth="6" strokeLinecap="round"/>
    <path d="M400 104l40 40" stroke={ink} strokeWidth="16" strokeLinecap="round"/>
    <circle cx="379" cy="84" r="33" fill="#c6e9ed" fillOpacity=".8" stroke={teal} strokeWidth="9"/>
    <path d="M359 83q2-15 17-18" stroke="white" fill="none" strokeWidth="5" strokeLinecap="round"/>
  </>
}

function Chip(){
  return <>
    <Ground/>
    <path d="M144 144 310 60l170 55v65H244Z" fill={ink}/>
    <path d="M144 136 310 52l170 55v20L340 180h-61Z" fill={teal}/>
    <g stroke="#85dbca" strokeWidth="2" fill="none">
      {[0,1,2,3].map(i=><path key={i} transform={"translate("+i*10+" "+i*4+")"} d="M202 143l44-22 18 5 40-20M335 148l42 11 29-12 26 7"/>)}
    </g>
    <g transform="translate(335 91) rotate(-9)">
      {[0,90,180,270].map(rot=><g key={rot} transform={"rotate("+rot+")"}>
        {Array.from({length:11},(_,i)=><rect key={i} x={i*9-47} y="-67" width="5" height="14" rx="1" fill={gold}/>)}
      </g>)}
      <rect x="-57" y="-57" width="114" height="114" rx="9" fill={ink} stroke="#84b7c4" strokeWidth="3"/>
      <rect x="-42" y="-42" width="84" height="84" rx="5" fill={teal} stroke={light} strokeWidth="2"/>
      {[-32,-9,14].map(x=>[-32,-9,14].map(y=><rect key={x+":"+y} x={x} y={y} width="18" height="18" rx="2" fill={x===y?light:blue}/>))}
    </g>
  </>
}

function Network(){
  return <>
    <Ground/>
    <path d="M223 86 331 65 426 113 277 129Z" stroke={paper} strokeWidth="4" fill="none"/>
    {[[223,86,.78],[426,113,.89],[331,65,1.18]].map(([x,y,s],i)=>
      <g key={x} transform={"translate("+x+" "+y+") scale("+s+")"}>
        <circle r="37" fill={[blue,teal,ink][i]} stroke={paper} strokeWidth="4"/>
        <path d="M-25 24q2-20 25-20t25 20Q0 48-25 24" fill={[light,paper,gold][i]}/>
        <circle cy="-9" r="14" fill={["#f8c594","#ce885b","#f8ceb0"][i]}/>
        <path d="M-14-6q-5-20 12-20 20 0 16 21L6-16q-15 9-20 6" fill={i===2?teal:ink}/>
      </g>)}
    <path d="M263 112h67q7 0 7 7v21q0 7-7 7h-44l-15 10v-10h-8q-7 0-7-7v-21q0-7 7-7" fill={paper}/>
    {[278,296,314].map(x=><circle key={x} cx={x} cy="130" r="5" fill={teal}/>)}
  </>
}

function Box({x,y,size=36}:{x:number,y:number,size?:number}){
  return <g transform={"translate("+x+" "+y+") scale("+size/36+")"}>
    <path d="M0 0h36v33H0Z" fill={gold} stroke="#a56339"/>
    <path d="M36 0l9-6v33l-9 6Z" fill="#bb7541"/>
    <path d="M0 0l9-6h36l-9 6Z" fill="#ffdb9d"/>
    <path d="M18 12V0l9-6" stroke="#fff0c9" strokeWidth="6" fill="none"/>
    <path d="M4 26h10" stroke={ink} strokeWidth="3"/>
  </g>
}

function Delivery(){
  return <>
    <Ground/>
    <path d="M232 145V64q0-10 10-10h122q16 0 24 12l35 40 25 8q9 3 9 15v16Z" fill={ink}/>
    <path d="M237 134V66q0-7 8-7h114v75Z" fill={blue}/>
    <path d="M370 69h9l32 36h-41Z" fill={light}/>
    <path d="M370 77l26 28h-26Z" fill="#e2f3f5"/>
    <path d="M368 115h12m65 7h10" stroke={gold} strokeWidth="5"/>
    <path d="M213 93h102m-93 13h74m-113 12h85" stroke={light} strokeWidth="4" strokeLinecap="round"/>
    <Wheels xs={[283,409]}/>
    <Box x={182} y={122}/><Box x={224} y={127}/><Box x={201} y={91} size={33}/>
  </>
}

function Warehouse(){
  return <>
    <Ground/>
    <path d="M209 135V54l124-32 124 32v81Z" fill="#e4eef4"/>
    <path d="M202 54l131-34 131 34" fill="none" stroke={ink} strokeWidth="7"/>
    {[220,300,380].map(x=><g key={x}>
      <rect x={x} y="63" width="68" height="72" fill={blue}/>
      {[69,75,81].map(y=><path key={y} d={"M"+x+" "+y+"h68"} stroke={light} strokeWidth="3"/>)}
    </g>)}
    {[0,1,2].map(i=><Box key={i} x={214+i*37} y={123} size={34}/>)}
    <Box x={229} y={91} size={34}/><Box x={267} y={91} size={34}/>
    <path d="M274 113h57V71m25 63V86h36l14 45" stroke={ink} strokeWidth="6" fill="none"/>
    <Box x={285} y={81} size={32}/>
    <path d="M331 75v78m10-51v45" stroke={ink} strokeWidth="6"/>
    <path d="M343 116h25l8 10h44q11 0 11 11v11h-88Z" fill={gold}/>
    <Wheels xs={[358,410]} y={149} r={11}/>
  </>
}

function Retail(){
  return <>
    <Ground/>
    <path d="M212 137V51h240v86Z" fill="#d6e7ed"/>
    <path d="M207 53V36h250v17Z" fill={blue}/>
    {[224,279,334,389].map(x=><g key={x}>
      <rect x={x} y="79" width="49" height="58" fill={ink}/>
      <path d={"M"+(x+3)+" 82h43v51Z"} fill="#5389aa"/>
      <path d={"M"+(x+24)+" 79v58"} stroke={paper} strokeWidth="2"/>
    </g>)}
    {Array.from({length:10},(_,i)=><path key={i} d={"M"+(212+i*24)+" 53h24v20q-12 15-24 0Z"} fill={i%2?paper:teal}/>)}
    <path d="M299 83h19l17 57h83" fill="none" stroke={ink} strokeWidth="6" strokeLinecap="round"/>
    <path d="M335 111l-5-29 21-4 9 31m9-13 11-28 15 7-6 30" fill={gold}/>
    <path d="M321 95h107l-10 33h-87Z" fill={paper} stroke={ink} strokeWidth="4"/>
    <path d="M332 111h87m-75-13 5 28m13-28 2 28m15-28v28m18-28-3 28m18-28-4 28" stroke={blue} strokeWidth="3"/>
    <Wheels xs={[346,408]} y={151} r={9}/>
  </>
}

function Electric(){
  return <>
    <Ground/>
    {[[241,53,1],[168,76,.72]].map(([x,y,s])=><g key={x} transform={"translate("+x+" "+y+") scale("+s+")"}>
      <path d="M-3 83 0 0l3 83" fill={paper}/>
      {[0,120,240].map(a=><path key={a} transform={"rotate("+a+")"} d="M0 0Q-9-21 0-44L3-7Z" fill={paper}/>)}
      <circle r="4" fill={blue}/>
    </g>)}
    <rect x="415" y="42" width="43" height="96" rx="8" fill={ink}/>
    <rect x="421" y="48" width="31" height="51" rx="4" fill={teal}/>
    <path d="M440 53l-13 22h9l-4 16 14-23h-10Z" fill={paper}/>
    <path d="M454 68q18 4 12 47t-65 9" stroke={ink} strokeWidth="4" fill="none"/>
    <path d="M180 137q3-21 20-24l46-9q37-34 78-31 27 0 67 32l21 7q12 6 9 30l-12 5H193Z" fill={paper} stroke={blue} strokeWidth="2"/>
    <path d="M258 104q25-28 62-26l-1 26Zm68-26q24 1 54 26h-52Z" fill={ink}/>
    <path d="M265 102q22-20 40-21l-19 21Z" fill={blue}/>
    <path d="M181 137h240v7H186Z" fill={teal}/>
    <path d="M189 121l19 2m190-9 16 4" stroke={gold} strokeWidth="5"/>
    <path d="M296 113h11m43 0h11" stroke={blue} strokeWidth="3"/>
    <Wheels xs={[233,373]} y={142} r={20}/>
  </>
}

function Bottling(){
  return <>
    <Ground/>
    <path d="M218 130V33h242v97" stroke={ink} strokeWidth="8" fill="none"/>
    <path d="M215 42h248" stroke={teal} strokeWidth="8"/>
    <rect x="168" y="132" width="312" height="25" rx="12" fill={ink}/>
    {Array.from({length:14},(_,i)=><circle key={i} cx={182+i*22} cy="144" r="7" fill="#739db7"/>)}
    {[240,290,340,390,440].map(x=><g key={x} transform={"translate("+x+" 0)"}>
      <path d="M-10 45h20v10H4v9h-8v-9h-6Z" fill={blue}/>
      <path d="M-6 67h12v12q0 5 8 14v34q0 5-5 5H-9q-5 0-5-5V93q8-9 8-14Z" fill="#20415a" stroke={light} strokeWidth="2"/>
      <path d="M-8 68H8" stroke={gold} strokeWidth="5"/>
      <path d="M-14 98h28v20h-28Z" fill="#cd624b"/>
      <path d="M-14 112q7 1 14-5t14-3" stroke={paper} strokeWidth="3" fill="none"/>
      <path d="M-8 94l5-9m-6 37v4" stroke={light} strokeWidth="2"/>
    </g>)}
  </>
}

export const industryScenes = new Map([
  ["Alphabet", <Search key="search"/>],
  ["Amazon", <Delivery key="delivery"/>],
  ["Apple", <Devices key="devices"/>],
  ["Berkshire Hathaway", <Freight key="freight"/>],
  ["Coca-Cola", <Bottling key="bottling"/>],
  ["Costco Wholesale", <Warehouse key="warehouse"/>],
  ["Meta Platforms", <Network key="network"/>],
  ["NVIDIA", <Chip key="chip"/>],
  ["Tesla", <Electric key="electric"/>],
  ["Walmart", <Retail key="retail"/>],
])
