# SATA Timetable Hub — Vercel Deployment Guide

This guide explains how to deploy the Next.js React frontend to **Vercel** and connect it to your Render backend API.

---

## Prerequisite Repository Setup
Ensure your Next.js application directory (`timetables/next-app/`) contains:
- `next.config.ts` — configured with local and production rewrites.
- `vercel.json` — Vercel project overrides.
- `.env.local.example` — template for backend environments.

---

## Deployment Steps

1. Go to the [Vercel Dashboard](https://vercel.com/) and click **Add New** -> **Project**.
2. Import your GitHub repository.
3. In the project import configuration, modify the following settings:
   - **Framework Preset**: `Next.js`
   - **Root Directory**: `timetables/next-app` (Click **Edit** next to Root Directory and choose the `timetables/next-app` folder).
4. Expand **Environment Variables** and add:
   - **Key**: `BACKEND_URL`
   - **Value**: `https://your-render-backend-url.onrender.com` (Ensure no trailing slash).
5. Click **Deploy**.

---

## How It Works in Production

- **SSR and Server Components**:
  Server-side functions fetching data at `/setup` or `/sections` will hit the `BACKEND_URL` API from Vercel's edge nodes.
- **Client Side Proxying**:
  All client-side fetches targeting `/api/...` or requests for static timetables (e.g. `/timetables/sections/y1_btech_aiml_sec_a.html`) are automatically proxied directly to the Render backend via Next.js `rewrites` configured in `next.config.ts`, avoiding any CORS blockers.

---

## Troubleshooting Build Errors
- **Lint Errors**: If Next.js build fails due to ESLint or TypeScript validation checks, run `npm run lint` locally inside `timetables/next-app` to resolve warnings before pushing to GitHub.
- **Wrong Root Directory**: Make sure Vercel points to `timetables/next-app` and NOT the repository root. The root folder doesn't have `package.json` for JS compilation, so pointing to the root will fail the Vercel build.
- **Missing Env Variable**: If the page loads with blank data or console network errors, check that `BACKEND_URL` is set correctly under Vercel Settings -> Environment Variables.
