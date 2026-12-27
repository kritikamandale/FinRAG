import { expect,test } from "@playwright/test"

test("empty approved library offers recovery without uploads",async({page})=>{
 await page.route("**/api/reports",route=>route.fulfill({json:{reports:[],signedIn:true}}))
 await page.goto("/")
 await expect(page.getByText("No reports available")).toBeVisible()
 await expect(page.getByText("Reload library")).toBeVisible()
 await expect(page.locator("input[type=file]")).toHaveCount(0)
})
