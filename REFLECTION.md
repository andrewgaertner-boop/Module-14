# Module 14 Reflection

Most of the calculation API was already there from earlier modules. This week was about giving it a UI that actually uses the JWT from login, and proving the whole loop with Playwright.

The annoying part was the path clash: `GET /calculations` is the JSON browse endpoint, so the HTML page had to live somewhere else (`/app`). Login redirects there after storing the token.

Client-side checks for empty operands and divide-by-zero keep noise off the server. Unauthorized requests still return 401; the page boots you back to login if the token is missing.

Wiring Edit onto the same form as Add (swap the button to Save, stash the id in a hidden field) was simpler than a second screen. Delete + refresh the table was enough to show the list stays consistent.

CI stayed the same shape as Module 13: unit/integration, then Playwright against a live uvicorn, then Docker Hub on `main`.
