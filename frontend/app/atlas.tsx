// Axonometric projection of the coating samples on the sign-in screen.
function Block({x,y,w,h,d}:{x:number,y:number,w:number,h:number,d:number}){
 const rows=Array.from({length:Math.floor(h/9)-1})
 return <g transform={`translate(${x} ${y-h})`} stroke="#86cfc9" strokeWidth=".75" strokeLinejoin="round">
  <path fill="#275063" d={`M0 0l-${w} -${w/2}v${h}L0 ${h}Z`}/>
  <path fill="#132f42" d={`M0 0l${d} -${d/2}v${h}L0 ${h}Z`}/>
  <path fill="#477f87" d={`M0 0l-${w} -${w/2} ${d} -${d/2} ${w} ${w/2}Z`}/>
  <g transform="skewY(26.565)">{rows.map((_,k)=><path key={k} stroke="#85c6cc" strokeWidth="3" d={`M-4 ${8+k*9}h-${w-8}`}/>)}</g>
  <g transform="skewY(-26.565)">{Array.from({length:Math.floor(d/7)},(_,k)=><path key={k} opacity=".6" d={`M${4+k*7} 4v${h-8}`}/>)}</g>
 </g>
}
export function Atlas(){
 return <svg className="atlas" viewBox="0 0 600 430" aria-hidden>
  <defs><pattern id="mesh" width="48" height="24" patternUnits="userSpaceOnUse"><path d="M0 12L24 0 48 12 24 24Z" fill="none" stroke="#75c4ca" strokeWidth=".65"/></pattern></defs>
  <path fill="url(#mesh)" opacity=".22" d="M0 0H600V430H0Z"/>
  <g fill="none" stroke="#8cb0c9" opacity=".55" strokeDasharray="3 5"><path d="M68 38V344M532 38V344M300 0V430M0 142L576 430M600 142L24 430"/></g>
  {["#527a9a","#d7ad78","#438f92","#75d7c6"].map((color,i)=><g key={color} transform={`translate(300 ${406-i*30})`} stroke={color} strokeLinejoin="round">
    <path fill="#112336" d="M0 0L-232 -116v-8L0 -240 232 -124v8Z"/>
    <path fill={color} fillOpacity=".45" d="M0 0L-232 -116v-8L0 -8Z"/>
    <path fill={color} fillOpacity=".16" d="M0 -8L-232 -124 0 -240 232 -124Z"/>
    <path fill="url(#mesh)" opacity=".38" d="M0 -8L-232 -124 0 -240 232 -124Z"/>
  </g>)}
  <Block x={287} y={155} w={54} d={48} h={74}/>
  <Block x={211} y={189} w={54} d={42} h={46}/>
  <Block x={342} y={207} w={54} d={54} h={156}/>
  <Block x={427} y={209} w={65} d={32} h={47}/>
  <Block x={265} y={226} w={60} d={50} h={105}/>
  <Block x={335} y={252} w={50} d={75} h={43}/>
  <g fill="#e4bb86">{[[160,227],[174,234],[188,241],[202,248],[216,255],[437,146],[453,154],[469,162]].map(([x,y])=><circle key={x} cx={x} cy={y} r="3"/>)}</g>
 </svg>
}
