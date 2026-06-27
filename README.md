# ChurchOS Public Web

Public web pages for ChurchOS by The Creative Origin.

This repository contains only the public-facing HTML pages required for App Store Connect and Vercel deployment. It does not contain the ChurchOS application, backend, database, private TCO materials, or iOS source code.

## Routes

| Path | Purpose |
|---|---|
| `/churchos` | ChurchOS product landing page |
| `/churchos/support` | Support page (App Store Connect: Support URL) |
| `/churchos/privacy` | Privacy policy (App Store Connect: Privacy URL) |

## App Store Connect URLs

After Vercel deployment, enter these URLs in App Store Connect for the ChurchOS app record:

| Field | URL |
|---|---|
| Marketing URL | `https://<your-vercel-domain>/churchos` |
| Support URL | `https://<your-vercel-domain>/churchos/support` |
| Privacy Policy URL | `https://<your-vercel-domain>/churchos/privacy` |

Replace `<your-vercel-domain>` with the domain assigned by Vercel after deployment (e.g. `churchos-public-web.vercel.app`).

## Vercel Deploy Target

Deploy this repository root to Vercel. No build step required — all files are static HTML.

Vercel project settings:
- Framework preset: Other
- Build command: (none)
- Output directory: (leave blank / root)
- Install command: (none)

## What Is Not Here

- No ChurchOS application code
- No Flask backend
- No database or migration files
- No iOS Xcode project or Swift source
- No private TCO receipts, canon, or governance files
- No environment variables or private credentials
- No church member data

## Contact

support@thecreativeorigin.co
