// FINRAG_STATIC_EXPORT=1 writes plain files that the API serves itself (Hugging Face, Railway).
// Otherwise Next.js runs as its own server and forwards /api to the backend.
const staticExport = process.env.FINRAG_STATIC_EXPORT === "1"
const testBuild = process.env.FINRAG_TEST_BUILD === "1"
const configuredOrigin = process.env.FINRAG_API_URL?.trim().replace(/\/+$/, "")
if (configuredOrigin && !/^https?:\/\/[^/\s]+$/.test(configuredOrigin)) {
  throw new Error("FINRAG_API_URL must be an http:// or https:// origin without a path.")
}
const apiOrigin = configuredOrigin || (testBuild ? "http://127.0.0.1:8108" : "http://127.0.0.1:8000")

const served = {
  distDir: testBuild ? ".next-test" : ".next",
  experimental: { proxyTimeout: 250000 },
  async rewrites() {
    return [{ source: '/api/:path*', destination: `${apiOrigin}/api/:path*` }]
  },
  // The API sets its own headers. These keep other sites from framing the page itself.
  async headers() {
    return [{ source: "/((?!api/).*)", headers: [
      { key: "Content-Security-Policy", value: "frame-ancestors 'none'; object-src 'none'; base-uri 'none'" },
      { key: "X-Content-Type-Options", value: "nosniff" },
      { key: "Referrer-Policy", value: "same-origin" }
    ] }]
  }
}

export default {
  devIndicators: false,
  ...(staticExport ? { output: "export", distDir: ".next-static" } : served)
}
