export default {
  devIndicators: false,
  distDir: process.env.FINRAG_TEST_BUILD === "1" ? ".next-test" : ".next",
  experimental: { proxyTimeout: 250000 },
  async rewrites() {
    return [{ source: '/api/:path*', destination: process.env.FINRAG_TEST_BUILD === "1" ? "http://127.0.0.1:8108/api/:path*" : "http://127.0.0.1:8000/api/:path*" }]
  }
}
