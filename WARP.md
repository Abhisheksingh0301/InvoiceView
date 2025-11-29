# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Project overview

This repository is a small, static front-end GST Invoice Billing App built with a single HTML page (`index.html`) and a single JavaScript file (`app.js`). Styling is provided via Tailwind CSS loaded from a CDN; there is no build system, bundler, or package manager configured.

## How to run the app locally

The app is pure static HTML + JS. There is no build step.

- Open `index.html` directly in a browser (e.g., via file explorer or by double-clicking).
- Alternatively, serve the repo root with any static file server and open `index.html` through `http://localhost:<port>`.
  - Example (if Python is available): run `python -m http.server 8000` from the repo root, then open `http://localhost:8000/index.html`.

There are currently no configured commands for build, lint, or tests (no `package.json`, test runner, or tooling config exists in this repo).

## High-level architecture

### Entry point and UI structure (`index.html`)

- Declares a single-page layout composed of three main areas:
  - **Supplier & Customer Info panel** (left column): input fields and save buttons for supplier and customer details.
  - **Items panel** (right column): controls for entering line items (description, HSN/SAC, qty, rate), a transaction type toggle, and a table (`#items-body`) where items are rendered.
  - **Invoice Preview panel**: shows supplier/customer summaries and a totals card (Subtotal, GST @ 18%, Invoice Total) plus a "Generate Invoice (Preview Only)" button.
- Uses Tailwind CSS via `<script src="https://cdn.tailwindcss.com"></script>` with `darkMode: 'class'`. The `<html>` element starts with the `dark` class so dark mode is enabled by default.
- Binds all interactive behavior by including `app.js` at the end of the `<body>`.

### Application logic (`app.js`)

`app.js` is the only JavaScript file and contains all state management and DOM interaction:

- **DOM wiring**: Reads and stores references to all key controls and display elements at the top of the file (supplier/customer form fields, item inputs, table body, totals display, buttons, theme toggle, etc.).

- **Persistence layer**:
  - `saveToLocalStorage(key, value)` and `loadFromLocalStorage(key, fallback)` wrap `localStorage` access with JSON serialization and error handling.
  - Supplier and customer data are persisted under the keys:
    - `gst-app-supplier`
    - `gst-app-customer`
  - Theme preference is persisted under `gst-app-theme` (`'dark'` or `'light'`).

- **Party rendering**:
  - `renderParties()` reads supplier and customer objects from `localStorage` and updates `#preview-supplier` and `#preview-customer` using `whitespace-pre-line` in the HTML to preserve line breaks.

- **Items and totals**:
  - In-memory items are stored in a single array `items` (not persisted).
  - Each item has shape `{ description, hsn, qty, rate, amount, type }`, where `type` is `'sale'` or `'purchase'` derived from the transaction type checkbox.
  - `formatCurrency(value)` formats numbers as `₹<amount>` with 2 decimal places.
  - `recalcTotals()` computes:
    - `subtotal` as the sum of `item.amount` over `items`.
    - `gst` as `subtotal * GST_RATE`, where `GST_RATE` is a constant `0.18`.
    - `total` as `subtotal + gst`.
    These are rendered into `#subtotal`, `#gst`, and `#total`.
  - `renderItems()` clears and rebuilds the `#items-body` table, adding one row per item and wiring per-row "Remove" buttons via a `data-index` attribute. It calls `recalcTotals()` at the end.

- **Event wiring**:
  - **Supplier and customer save buttons**: read form values, trim them, persist to `localStorage`, then call `renderParties()`.
  - **Add Item**: validates that description, quantity, and rate are provided; constructs an item object, appends it to `items`, clears the inputs, and calls `renderItems()`.
  - **Items table click handler**: delegates clicks on "Remove" buttons (by checking `event.target.dataset.index`), removes the corresponding item from `items`, and re-renders.
  - **Clear All**: confirms with the user, clears `items` and resets totals to 0, removes supplier and customer data from `localStorage`, and re-renders the parties.
  - **Generate Invoice**: ensures at least one item exists, recalculates totals, and shows an alert instructing the user to use the browser print dialog for printing. There is no separate export/print layout; printing relies on the existing page structure.

- **Theme management**:
  - `applyStoredThemePreference()` reads `gst-app-theme` from `localStorage` (defaulting to `'dark'`) and adds or removes the `dark` class on `document.documentElement` accordingly.
  - `toggleTheme()` toggles the `dark` class and persists the new mode to `gst-app-theme`.
  - The `#theme-toggle` button is wired to `toggleTheme()`.

- **Initialization**:
  - On script load, the app performs a simple boot sequence:
    - `applyStoredThemePreference();`
    - `renderParties();`
    - `renderItems();`

This means the UI always reflects any previously saved supplier/customer info and theme choice as soon as the page is loaded, while line items start from an empty state each session.
