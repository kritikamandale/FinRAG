import { defineConfig } from "@playwright/test"

export default defineConfig({
  testDir: "./e2e",
  outputDir: "../data/browser-results",
  use: { baseURL: process.env.FINRAG_TEST_BUILD==="1" ? "http://127.0.0.1:3108" : "http://127.0.0.1:3000", channel: "chrome", headless: true }
})
