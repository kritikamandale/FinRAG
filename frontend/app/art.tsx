export default function Art(){
 return <svg className="art" viewBox="0 0 310 175" aria-hidden="true">
 <defs>
 <pattern id="dots" width="13" height="13" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="#b4c8ef"/></pattern>
 <linearGradient id="fill" x2="0" y2="1"><stop stopColor="#5391ff" stopOpacity=".32"/><stop offset="1" stopColor="#5391ff" stopOpacity="0"/></linearGradient>
 </defs>
 <rect width="310" height="175" fill="url(#dots)"/>
 <g transform="rotate(9 190 90)"><rect x="132" y="16" width="111" height="143" rx="9" fill="#ccddfc" stroke="#90b4f7"/></g>
 <g transform="rotate(-7 152 90)">
 <rect x="93" y="15" width="123" height="148" rx="8" fill="white" stroke="#a2bdeb" strokeWidth="1.6"/>
 <path d="M110 36h38" stroke="#3876e9" strokeWidth="6" strokeLinecap="round"/>
 <path d="M110 49h82M110 57h68M110 135h84M110 144h40" stroke="#d9e5f9" strokeWidth="4" strokeLinecap="round"/>
 {[17,29,24,40,50].map((n,i)=><rect key={n} x={111+i*18} y={122-n} width={12} height={n} rx="2" fill={i===4?'#1e61e9':'#aac8ff'}/>)}
 </g>
 <path d="M12 136L48 116L75 125L124 88L149 95L193 67L220 76L272 35V159H12Z" fill="url(#fill)"/>
 <path d="M12 136L48 116L75 125L124 88L149 95L193 67L220 76L272 35M255 35H272V52" fill="none" stroke="#0da784" strokeWidth="4" strokeLinejoin="round" strokeLinecap="round"/>
 {[ [75,125],[124,88],[193,67] ].map(([x,y])=><circle key={x} cx={x} cy={y} r="4" fill="white" stroke="#0da784" strokeWidth="3"/>)}
 </svg>
}
