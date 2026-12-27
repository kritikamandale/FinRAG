import localFont from "next/font/local"
import "./globals.css"

const inter = localFont({
  src: "./fonts/inter/inter.woff2",
  variable: "--font-inter",
  weight: "400 700",
  display: "swap",
})
const manrope = localFont({
  src: "./fonts/manrope/manrope.woff2",
  variable: "--font-manrope",
  weight: "600 700",
  display: "swap",
})
const plexMono = localFont({
  src: "./fonts/ibm-plex-mono/ibm-plex-mono.woff2",
  variable: "--font-plex-mono",
  weight: "400",
  preload: false,
  adjustFontFallback: false,
  display: "swap",
})

export const metadata = {title:"FinRAG · Indian Paints & Coatings",description:"AI-powered financial research assistant for the Indian paints and coatings industry."}
export default function Layout({children}:{children:React.ReactNode}) {
 return <html lang="en" className={`${inter.variable} ${manrope.variable} ${plexMono.variable}`}>
   <body>{children}</body>
 </html>
}
