# Daymark — weather-aware trip planning

Daymark helps someone compare today's weather in a city, save places they like, and keep a simple trip idea list. It uses Open-Meteo's public geocoding and forecast APIs; neither endpoint requires an API key.

## Run it

Open `application.html` in a modern browser while connected to the internet. No build step or package install is required. The browser calls:

- `https://geocoding-api.open-meteo.com/v1/search`
- `https://api.open-meteo.com/v1/forecast`

Saved places and trip plans are stored in this browser's `localStorage` under `daymark:v1`. They are not synced to an account or another device. If browser storage is blocked, the app displays a notice instead of silently implying that data was saved.

## Views and states

- **Explore** searches for cities and shows current conditions and today's high/low. Save a result to keep it.
- **Saved places** searches the saved list and filters it by warm (20°C or above) or cool (under 20°C). Remove a saved place here.
- **Trip planner** validates and stores a destination, date, and optional note; plans can also be removed.
- **Loading** appears as a live status and decorative skeleton cards while the API is pending.
- **Empty** appears when geocoding returns no matches, and when saved/planned lists have no entries.
- **Error** explains a failed forecast request and provides a keyboard-operable retry button. Storage failures are also surfaced in the page.
- **Success** displays forecast cards and announces that results loaded in the live region.

All document structure is present in `application.html`; JavaScript only updates the data-driven results and status content. The forecast list is a semantic list of articles. Navigation uses ordinary hash links, forms have associated labels, and focus-visible styling and a skip link support keyboard use.

## Self-review record

| Interviewer check | Implementation / result |
| --- | --- |
| Resize | Browser viewport checks at 320px, 768px, 1024px, 1440px, and 844×390 landscape reported no horizontal overflow. Save a screenshot at each size for the submission. |
| Console | Removed `console.error` calls for caught network/storage failures; the app presents those failures in-page. An offline browser can still show a failed network request in DevTools. Check the Console during an online success run and attach the evidence. |
| Keyboard | Found and removed an ineffective attempt to focus a non-focusable status `div`; live announcements remain, while keyboard focus stays predictable. Keyboard activation was exercised through save, list search/filter, and trip creation; the computed focus outline is visible. Record the primary journey on video. |
| Slow 3G | The loading status and skeletons are rendered before the API response. Set DevTools Network to Slow 3G and capture the state during a local reload/search. |
| Lighthouse | No Lighthouse run is included here. Run it against a locally served page and attach the generated report; do not treat an unmeasured score as passing. |
| View source | `application.html` contains the landmarks, headings, navigation, three view shells, labeled forms, and list containers without requiring JavaScript to understand the page outline. |

### Submission evidence still to capture

Capture the four network states (success, loading under throttling, empty via a nonsense city query, and error by taking the API offline, then retry after restoring connectivity). Capture viewport screenshots at 320, 768, 1024, and 1440 CSS pixels and in landscape phone orientation. Record the keyboard journey and attach a Lighthouse report. These are browser/session artifacts and are intentionally not fabricated in this source-only submission.

There are no raster or remote image assets in this version, so there is no image to resize, compress, or lazy-load. Decorative visuals are CSS. Report the actual Lighthouse transfer/page-weight figures from the browser run; there is no historical pre-optimization network capture to compare against.

## Interview simulation (written)

**What does it do?** Daymark lets you check today's weather in a destination, save places worth revisiting, and jot down a simple trip plan.

**How is it structured?** The HTML provides the page landmarks, header navigation, main content, three labeled view sections, and footer. The Explore view owns city search and forecast results. Saved places owns list search, temperature filtering, and removal. Trip planner owns the trip form and the plan list. Keeping each workflow in its own section makes the source readable and lets the hash links work without a framework or router dependency. The JavaScript keeps API access, rendering, storage, and event handling together because this is a small no-build project. Repeated UI is rendered from data, while user-entered strings are escaped before they enter HTML.

**Why these breakpoints?** The 900px change reduces the three forecast columns and narrows the shell before the two-column introduction becomes cramped. At 620px, navigation wraps, the hero becomes a single column, list tools stack, and cards become one column. The 360px adjustment protects the smallest 320px target from long navigation labels and oversized headings. A short landscape-phone rule reduces top spacing so the content remains reachable without an unusually long scroll. These are content-driven layout transitions, not device-specific models.

**What happens on a slow connection?** Search immediately replaces old results with a polite loading message and three skeleton placeholders. Requests use the browser fetch API and the service response is checked before rendering. If either the geocoder or forecast request fails, the user sees an explanation and a Try again button; the error is not hidden in the console. An empty geocoder response has its own message, distinct from both loading and failure.

**What does keyboard and screen-reader use feel like?** The first Tab reveals Skip to content, followed by the named main navigation. Native links, inputs, select, buttons, and date controls retain their expected keyboard behavior. Every interactive control has a visible focus outline. Search fields and trip fields have labels; result cards are in a named list; headings establish the page outline. Loading and success are polite live announcements, while failures use an alert. The saved-place and trip controls have contextual accessible names for removal. A keyboard user can submit with Enter, save/remove with Space or Enter, and complete the form without a pointer.

**Where is the API key?** There is none. Open-Meteo's public endpoints used here do not require one. The browser can call them directly, so a secret key would not be appropriate in this architecture. If a future provider required a private credential, a small server-side proxy would keep it in server configuration and forward only the required request.

**What is the largest asset?** There are no image assets. The page uses typography, CSS shapes, and simple symbols, avoiding large image downloads entirely. The useful performance measurement is the network transfer size of HTML, CSS, JavaScript, and API responses from the browser's Network panel or Lighthouse; this README does not claim an unmeasured before/after number.

**What was the hardest state problem?** Keeping search results, saved places, and browser persistence consistent after a failed storage write. The app updates the in-memory collection, attempts to persist it, and rolls it back if storage rejects the write. Forecast errors, empty results, and loading are separate states so a failed request cannot look like an empty successful result. Search requests are abortable and numbered so a slower earlier query cannot replace a newer one.

**What would change with another week?** I would add automated browser tests for API success, empty and offline paths; use a service worker only if offline behavior were a product requirement; and refine city relevance so common names can be disambiguated before forecasts are fetched. I would also run Lighthouse and accessibility audits on a hosted production build, then attach reproducible reports and viewport captures rather than relying on a local visual check.

In the next iteration, I would first separate API transport from presentation so each state could be tested with deterministic fixtures without changing the user-facing interface. I would add tests for an aborted older search, malformed forecast data, empty search results, failed storage writes, and persistence after a refresh. I would also ask a screen-reader user to review the three routes and test the date input in more than one browser. Those checks matter because a page can look complete while an announcement is missing or a browser-specific control remains difficult to use.

I would measure the built page rather than assume that a small stylesheet guarantees a high score. A production run should record Lighthouse's mobile and desktop scores, the largest contentful paint, accessibility findings, and transferred bytes for the initial document and the API response. If performance were under target, I would inspect the report's largest contributor before changing code; in this version there are no image files, so the first suspects would be the API latency, render-blocking CSS, or the JavaScript payload. If a third-party image is added later, I would request only the displayed dimensions, compress it to a modern format, and lazy-load it only when it is below the fold. I would not lazy-load a hero image because there currently is none.

For the API, I would also consider whether the saved temperature should be a historical snapshot or refreshed when the saved page opens. The present design deliberately stores the forecast shown at save time and labels the filter accordingly; refreshing would require a loading and failure state for saved items too. I would keep that choice explicit rather than quietly changing what "warm" means. Similarly, a backend proxy is unnecessary while these public endpoints need no key, but it would become appropriate if the provider added credentials, rate limiting, or account-specific data. These are product decisions, not reasons to add infrastructure prematurely.
