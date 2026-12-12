# HypeLens AI — Screenshot Analysis + Community Early-Warning Network

## What is included

This ZIP extends the existing React/Vite + Flask + SQLAlchemy application. It preserves the original registration/login, dashboard, text analysis, explainable risk scoring, optional market snapshot, and analysis history.

### New features
- **Screenshot analysis:** PNG/JPG/JPEG/WEBP uploads (6 MB maximum), image preview, backend image validation, Tesseract OCR, extracted text display, and analysis through the existing NLP and risk-scoring services. OCR screenshot analyses are saved in Analysis History.
- **Community Board:** authenticated post creation, optional screenshot/OCR, database-backed feed, ticker/risk filters, most-discussed sorting, detail view, comments, one-confirmation-per-user, one-report-per-user, and copyable share links.
- **Potentially Related Promotions:** normalized text is compared using a hybrid lexical similarity score (token Jaccard overlap + `difflib.SequenceMatcher`). This avoids a large model download and works offline. Same-ticker messages can be grouped at a lower threshold; messages without a shared ticker require stronger text similarity. It is a screening heuristic, not proof of coordination.
- **Community alerts:** an alert is created when a campaign reaches `COMMUNITY_ALERT_THRESHOLD` (default 3 posts). Alerts and campaign membership are stored in the database. No demo posts or fabricated activity are inserted.

## Windows setup

1. Install **Python 3.11 or 3.12**, **Node.js LTS** (includes npm), and **Tesseract OCR**.
2. During Tesseract setup, include the English language data. The usual Windows install location is `C:\Program Files\Tesseract-OCR\tesseract.exe`.
3. Extract the ZIP to a normal writable folder (for example, `C:\HypeLensAI`).
4. Open `backend\.env.example`, copy it to `backend\.env`, and set a long random `SECRET_KEY`. If Tesseract is not added to PATH, set `TESSERACT_CMD` to the full executable path, for example:
   `TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe`
5. Double-click **START_HYPELENS.bat**. The launcher creates a Python virtual environment, installs backend packages, installs frontend packages, builds the React app, and starts Flask.
6. Open **http://127.0.0.1:5000** in Edge or another browser. Keep the launcher window open.

The first launch requires internet access to download Python and npm dependencies. Later launches reuse the installed environment. If packages change, the launcher rechecks backend requirements and uses the existing frontend `node_modules`; delete `frontend\node_modules` to force a fresh npm install.

## Configuration

`backend/.env.example` documents:
- `SECRET_KEY`: replace with a strong random value.
- `DATABASE_URL`: defaults to SQLite (`sqlite:///hype_lens.db`).
- `MARKET_DATA_PROVIDER`: currently supports `yfinance`.
- `TESSERACT_CMD`: optional absolute path to `tesseract.exe`.
- `COMMUNITY_ALERT_THRESHOLD`: minimum grouped posts required to create an alert (default 3).
- `COOKIE_SECURE`: set `true` only when serving over HTTPS.

## Database

The existing `User` and `Analysis` tables are reused. `db.create_all()` creates the new community tables on startup: `community_posts`, `community_comments`, `community_confirmations`, `community_reports`, `community_campaigns`, `community_campaign_posts`, and `community_alerts`. Unique constraints prevent duplicate confirmations and reports. Existing user/auth tables are not duplicated.

Back up `backend/app/instance/` (if present) before replacing an existing installation. The project does not delete existing database records.

## OCR troubleshooting

- `TesseractNotFoundError`: install Tesseract OCR and set `TESSERACT_CMD` in `backend/.env`.
- Empty/poor OCR: upload a clearer, higher-resolution screenshot or paste the extracted message manually in Analyze Content.
- Only PNG, JPEG/JPG, and WEBP are accepted. Maximum file size is 6 MB.

## Run tests

From the extracted project folder, after the launcher has installed dependencies:

```bat
backend\.venv\Scripts\python.exe -m pytest backend\tests -q
```

The test suite covers the original NLP/risk-engine behavior and basic similarity/ticker extraction. A full browser-driven end-to-end test has not been run in this packaging environment.

## Important limitations and safe interpretation

- Risk scores are transparent heuristic indicators, not calibrated fraud probabilities or investment advice.
- Similarity grouping means **Potentially Related Promotions** only. It does not prove coordinated manipulation and must not be used to label a person or company a scammer.
- The app does not connect to official NSE/BSE disclosure feeds; that status remains explicitly unavailable.
- yfinance data can be delayed or unavailable.
- Screenshots may contain personal information. Upload only content you have permission to share. Community images are served only to authenticated sessions. For public deployment, add moderation workflows, retention controls, CSRF protection, HTTPS, production-grade storage, and operational monitoring.
