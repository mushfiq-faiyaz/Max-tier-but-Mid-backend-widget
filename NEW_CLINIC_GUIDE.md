# New Clinic Setup Guide (Plain-English Checklist)

Follow these steps in order whenever you set up a new clinic. You do **not** need to know how to code — just follow each step carefully.

---

## Step 1: Copy the Project Folder & Remove Old Clinic Data

1. Copy the whole project folder and rename it for the new clinic (for example: `oakwood-dental-bot`).
2. Inside the new folder, **delete** these old items so none of the previous clinic's data leaks through:
   - Delete **all files** inside the `docs` folder (keep the empty `docs` folder).
   - Delete the entire **`chroma_db`** folder. *(Important: this clears old saved leads, old chat history, old questions, and old search data.)*
   - Delete **`clinic_questions.json`** (unless you are replacing it with the new clinic's own follow-up questions).
   - Delete the **`Max reference`** folder if it is present.

---

## Step 2: Add the New Clinic's Documents

1. Put the new clinic's `.txt` or `.pdf` files (treatments, prices, team bios, FAQs, policies, contact info) inside the **`docs`** folder.
2. *(Optional)* If you want suggested follow-up question buttons under the bot's replies, put a new **`clinic_questions.json`** file in the main folder. Otherwise leave it deleted.

---

## Step 3: Edit the One Clinic Settings File (`client_config.py`)

Open **`client_config.py`** in Notepad / VS Code. Everything you need to change for the clinic is grouped under numbered headings with plain-English comments:

1. **Clinic Identity & Contact Details**:
   - `CLINIC_ID`: a short lowercase name with underscores and no spaces (e.g. `"oakwood_dental"`).
   - `CLIENT_NAME`: the clinic's display name (e.g. `"Oakwood Dental"`).
   - `LOGO_URL`: paste a web link to their logo image, or leave as `None` to show the first letter of their name in a circle.
   - `CLINIC_PHONE`, `CLINIC_EMAIL`, `CLINIC_ADDRESS`.
2. **Booking & Privacy Links**:
   - `BOOKING_URL`: their real online booking link, or `""` if they don't have one. *(If set, patients are offered a choice in chat between "Book online" and "Ask the clinic to contact me" with no automatic redirect; if `""`, typing a booking request or tapping **Book Visit** goes straight to the in-chat booking request form.)*
   - `PRIVACY_POLICY_URL`: link to the privacy policy shown on the chat consent screen.
3. **Opening Hours**:
   - `OPENING_HOURS_SUMMARY`, `OPENING_HOURS_WEEKDAY`, `OPENING_HOURS_EVENING`, `OPENING_HOURS_WEEKEND`.
   - `OPEN_DAYS`, `OPEN_HOUR`, `CLOSE_HOUR`: controls when the green **"Open now"** dot turns green or red.
4. **Emergency Wording & Numbers**:
   - Change `EMERGENCY_NUMBER`, `URGENT_ADVICE_LABEL`, `URGENT_ADVICE_NUMBER`, and the emergency messages if the clinic is in a different country (e.g. `911`) or wants different wording.
5. **Brand Colours**:
   - `WIDGET_COLORS`: colours for the chat widget and dashboard (`primary`, `accent`, `background`, `text`).
   - `EMAIL_COLORS` and `EMAIL_FROM_NAME`: colours and sender name for lead alert emails.
6. **Greeting & Quick Buttons**:
   - `WELCOME_MESSAGE`, `BUBBLE_OPEN_TEXT`, `BUBBLE_CLOSED_TEXT`, and the 3 `QUICK_ACTIONS` starter buttons.
7. **Popular Prices**:
   - `POPULAR_PRICES`: the short list shown when someone asks `"What are your prices?"`.
8. **Lead Form Treatment Options**:
   - `LEAD_FORM_TREATMENTS`: the treatments shown in the callback request dropdown.
9. **Message Limits & Limit Message**:
   - `SESSION_MESSAGE_LIMIT`, `DAILY_MESSAGE_LIMIT`, `LIMIT_REACHED_TITLE`, `LIMIT_REACHED_SUBTEXT`.
10. **Preview Page Text**:
    - `PREVIEW_TAGLINE` and `PREVIEW_HIGHLIGHTS`: shown on the built-in preview page.
11. **Agency / Portal Branding** *(optional)*:
    - `PREPARED_BY_LABEL`, `PORTAL_BRAND_NAME`, `SUPPORT_EMAIL`.

Save `client_config.py` when finished.

---

## Step 4: Create the Clinic's Own Neon Database

1. Log in to **Neon** (https://neon.tech) and create a **new project/database** for this clinic.
2. Copy the **Pooled connection string** (it usually has `-pooler` in the address and starts with `postgresql://`).
3. You do **not** need to create any tables manually — the app creates them automatically the first time it starts.

---

## Step 5: Set Keys, Passwords, Lead Email & Allowed Websites (`.env`)

Open the **`.env`** file in the main folder (if you don't see one, copy `.env.example` and rename it to `.env`). Fill in these values for the new clinic:

- **AI Keys**:
  - `GROQ_API_KEY`
  - `COHERE_API_KEY`
  - `OPENROUTER_API_KEY`
- **Email Alerts**:
  - `RESEND_API_KEY`: your Resend API key.
  - `LEAD_NOTIFY_EMAIL`: the clinic email address that should receive new patient requests (e.g. `reception@oakwooddental.co.uk`).
  - *(Optional)* `RESEND_FROM_ADDRESS`: verified sender email (defaults to `onboarding@resend.dev`).
  - *(Optional)* `RESEND_FROM_NAME`: sender name (defaults to `EMAIL_FROM_NAME` in `client_config.py`).
- **Database**:
  - `DATABASE_URL`: paste the new Neon `-pooler` connection string from Step 4.
- **Dashboard Login & Security Passwords** *(make fresh, unique passwords for each clinic)*:
  - `ADMIN_PASSWORD`: the passcode the clinic staff will type to log into `/dashboard`.
  - `AUTH_TOKEN`: another secret password/token for API access.
  - `DASHBOARD_SECRET`: a long random string used to keep dashboard logins secure.
  - `WIDGET_PUBLIC_TOKEN`: a random secret token for this clinic's chat widget.
- **Allowed Website Addresses**:
  - `ALLOWED_ORIGINS`: comma-separated list of the clinic's live website addresses, with **no** trailing slash and **no** `localhost` on the live server (example: `https://oakwooddental.co.uk,https://www.oakwooddental.co.uk`).

> **Note:** Never share `.env` or upload it to GitHub. It is already listed in `.gitignore` so Git skips it automatically.

---

## Step 6: Rebuild the Knowledge Base & Test on Your Computer

1. Open a terminal in the clinic's folder and run:
   ```bash
   python ingest.py
   ```
   Wait until you see: **`Success! Database rebuilt with X chunks.`**
2. Start the server on your computer:
   ```bash
   python api.py
   ```
3. Open your browser and go to **`http://127.0.0.1:8000/`**:
   - Check that the clinic name, colours, greeting, quick buttons, opening hours, and preview cards match your new clinic.
   - Ask a treatment price question, an opening hours question, and an emergency question.
   - Submit a test callback request in the chat.
4. Open **`http://127.0.0.1:8000/dashboard`**:
   - Log in with the `ADMIN_PASSWORD` you put in `.env`.
   - Confirm your test request shows up, and check that `LEAD_NOTIFY_EMAIL` received the alert email.
5. Before going live, delete any test leads from the dashboard (or click **Clear Chat History** in the dashboard if you tested locally).

---

## Step 7: Put It on GitHub & Render (Go Live)

1. **Delete `chroma_db` before pushing to GitHub** *(optional but recommended — Render rebuilds it cleanly from `docs/` during the Docker build, and deleting it locally ensures no local test leads/chats ever get uploaded to GitHub).*
2. Create a **new GitHub repository** for this clinic and push the folder to it.
3. Log in to **Render** (https://render.com) → **New +** → **Web Service** → connect the new GitHub repository:
   - **Runtime / Language**: `Docker`
   - **Health Check Path**: `/health`
4. In Render, go to **Environment** → **Environment Variables**, and add every variable from your `.env` file (`GROQ_API_KEY`, `COHERE_API_KEY`, `OPENROUTER_API_KEY`, `RESEND_API_KEY`, `LEAD_NOTIFY_EMAIL`, `DATABASE_URL`, `ADMIN_PASSWORD`, `AUTH_TOKEN`, `DASHBOARD_SECRET`, `WIDGET_PUBLIC_TOKEN`, `ALLOWED_ORIGINS`).
   - Make sure `ALLOWED_ORIGINS` has the clinic's real website URLs (and **not** `localhost`).
5. Click **Deploy** and wait for the build to finish. Render will give you a live URL like `https://oakwood-dental-bot.onrender.com`.
6. **One-line update in `widget.js`**:
   - Open `widget.js` line 5 and replace the old `.onrender.com` URL with this clinic's new Render URL (`https://oakwood-dental-bot.onrender.com`), then push that change to GitHub so Render redeploys.
   - *(Alternatively, if you don't want to edit `widget.js`, you can pass `window.RAG_WIDGET_CONFIG = { baseUrl: "https://oakwood-dental-bot.onrender.com" };` right before the `<script>` tag on the clinic's website.)*

---

## Step 8: Add to the Clinic's Website & Test Live

1. Paste this snippet before `</body>` on the clinic's website:
   ```html
   <script src="https://YOUR-NEW-RENDER-URL.onrender.com/widget.js"></script>
   ```
2. Visit `https://YOUR-NEW-RENDER-URL.onrender.com/health` — it should show `{"status":"ok"}`.
3. Open the clinic's **live website**, open the chat widget, ask a question, and send one test enquiry to verify:
   - The chat replies properly (proves `ALLOWED_ORIGINS` and `WIDGET_PUBLIC_TOKEN` are working).
   - The enquiry appears on `https://YOUR-NEW-RENDER-URL.onrender.com/dashboard` and sends an email to `LEAD_NOTIFY_EMAIL`.
4. Delete the test enquiry from the dashboard. You are live!
