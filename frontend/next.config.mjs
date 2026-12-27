const configuredOrigin = process.env.FINRAG_API_URL?.trim().replace(/\/+$/, "")
if (configuredOrigin && !/^https?:\/\/[^/\s]+$/.test(configuredOrigin)) {
  throw new Error("FINRAG_API_URL must be an http:// or https:// origin without a path.")
}
const apiOrigin =
  configuredOrigin ||
  (process.env.FINRAG_TEST_BUILD === "1"
    ? "http://127.0.0.1:8108"
    : process.env.FINRAG_CONTAINER === "1"
      ? "http://api:8000"
      : "http://127.0.0.1:8000")

export default {
  devIndicators: false,
  distDir: process.env.FINRAG_TEST_BUILD === "1" ? ".next-test" : ".next",
  experimental: { proxyTimeout: 250000 },
  async rewrites() {
    return [{ source: '/api/:path*', destination: `${apiOrigin}/api/:path*` }]
  }
}
