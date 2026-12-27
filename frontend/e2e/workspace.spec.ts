import { expect, test } from "@playwright/test"

for(const width of [390,1280])test("financial workspace at "+width, async({page})=>{
  await page.setViewportSize({width,height:844})
  const reports=["asian","berger","indigo","nerolac","akzo","shalimar","sirca"].flatMap(issuer=>[2026,2025].map(year=>({issuer,name:issuer+" Paints",id:issuer+"-"+year,year,pages:100,chunks:100,basis:"consolidated"})))
  await page.route("**/api/reports",route=>route.fulfill({json:{reports,signedIn:true}}))
  await page.goto("/")
  await expect(page.getByLabel("Company",{exact:true}).locator("option")).toHaveCount(7)
  await page.getByLabel("Fiscal year").selectOption("asian-2025")
  await page.getByLabel("Compare another report").selectOption("berger-2025")
  const input=page.getByLabel("Question",{exact:true})
  await input.fill("Compare revenue")
  await page.route("**/api/ask",async route=>{
    expect(route.request().postDataJSON().compare).toEqual(["berger-2025"])
    const hit={company:"Asian Paints",report:"asian-2025",year:2025,page:250,cited:true,text:"Total",kind:"row",unit:"crore",period:2025}
    const result={answer:"Reported",results:[{metric:"revenue",value:"33905.62",unit:"INR crore",basis:"consolidated",report:hit.report,inputs:[hit]}],sources:[hit]}
    await route.fulfill({contentType:"text/event-stream",body:"event: answer\ndata: "+JSON.stringify(result)+"\n\n"})
  })
  await input.press("Enter")
  await expect(page.locator(".answer table")).toContainText("33,905.62")
  await expect(page.locator(".answer table a")).toHaveAttribute("href","/api/reports/asian-2025/pdf#page=250")
  await page.getByText("Methodology and reported inputs").click()
  await page.locator("article > details summary").click()
  await expect(page.locator("blockquote")).toBeVisible()
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width)
  await page.getByRole("button",{name:"New chat"}).click()
  await expect(input).toHaveValue("")
})
