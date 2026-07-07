# CertifyMe eLearning (Odoo module)

Odoo addon that automatically issues a CertifyMe credential when a learner
completes a course in Odoo's eLearning (`website_slides`) app, plus a manual
issuance button for course managers.

## Status: fully working end-to-end, live-tested (2026-07-07)

Unlike Schoology (SaaS-only, no self-hosting possible), Odoo Community
Edition is free and self-hostable, so this was built and fully proven
locally before any marketplace submission — same rigor as the Open edX and
Sakai integrations.

### Real bug caught only by actually installing and running it
The initial plan assumed a plain boolean `completed` field existed on
`slide.channel.partner` (based on web research) and planned to override
`write()` to watch it. That field **does not exist** in Odoo 18 — confirmed
by installing the module and querying it directly, which raised
`AttributeError: no attribute 'completed'`. Reading the real
`website_slides` source (`slide_channel.py`) instead revealed the actual,
correct, purpose-built extension point: `_post_completion_update_hook()`,
called by `_recompute_completion()` exactly once, only on the recordset
that just transitioned into fully completed — architecturally the same
role as `COURSE_PASSING_STATUS_UPDATED` in Open edX or the gradebook event
in Sakai. This is what `models/slide_channel_partner.py` overrides.

**Lesson, consistent with every other integration in this project**: web
research gives a plausible starting point, never the final answer — the
real field/hook names only surfaced by actually installing the module
against real Odoo source and running it.

### Two other real things confirmed only by running it live
1. Also caught via actual research-then-verify: two menu/view assumptions
   (`website_slides.website_slides_menu_settings` as a menu parent,
   assuming an XML ID) were wrong before ever touching Odoo — grepping the
   real `website_slides` view source first caught both, avoiding two
   dead-on-arrival XML records.
2. **Real successful issuance took ~24 seconds** (`POST` to
   `apac.platform.certifyme.dev` at 08:49:37, response at 08:50:01) —
   consistent with the ~20s latency already documented for the Open edX
   and Sakai integrations. Confirms background/async processing (the
   `ir.cron` job, never the request that triggered completion) is not
   optional here either.

### Proven live, both ways
- **Automatic**: forced a real demo enrollment through Odoo's actual
  completion path (`slide.slide.partner` records marked `completed=True`
  for every slide, then `_recompute_completion()` — the same call Odoo's
  own code paths make) → `_post_completion_update_hook` fired → a
  `certifyme.certificate` row was queued with zero manual intervention →
  processed → real CertifyMe response, `certificate_id: e7441b3e29251`.
- **Manual**: `action_certifyme_manual_issue()` button (added to the
  Attendees list view) on a different, still-`ongoing` enrollment → real
  CertifyMe response, `certificate_id: 165806a629251`.
- Both used a **fresh, dedicated CertifyMe API token** for this
  integration (consistent with Open edX/Sakai each having their own,
  since tokens have gone stale independently before), reusing the same
  `template_id: 29251` and `apac` server as the CertifyMe account's
  existing credential design.

## Architecture

- `models/certifyme_client.py` — plain-Python REST client, no Odoo
  dependencies, ported from the proven `openedx-certifyme` contract
  (regional server, raw-token auth, `template_ID` as JSON int).
- `models/certifyme_certificate.py` — `certifyme.certificate` tracking
  model (pending/issued/failed, unique per learner+course), the
  `action_process()` method that actually calls CertifyMe, and a blanket
  exception handler so a batch failure or unexpected error can never
  vanish silently (same lesson learned the hard way on Sakai's raw
  `ExecutorService` bug).
- `models/slide_channel_partner.py` — the completion hook + manual-issue
  button.
- `models/res_config_settings.py` + `views/res_config_settings_views.xml`
  — CertifyMe settings under Settings > CertifyMe (server, token,
  template ID, auto-issue toggle).
- `data/ir_cron_data.xml` — a 1-minute cron processing any `pending`
  certificates, decoupling the (~20-24s) CertifyMe call from whatever
  Odoo request triggered the completion.

## Local dev environment

- Odoo source: shallow-cloned (`--depth 1 --branch 18.0`) to
  `/home/matin/Projects/odoo-build` — full source not needed, this isn't a
  compiled multi-module build like Sakai's.
- Python: dedicated venv at `/home/matin/Projects/odoo-build-venv`
  (Python 3.12). Two packages in Odoo's own `requirements.txt` needed
  patching to install without root/apt access: `python-ldap` (needs system
  `libldap`/`lber.h` dev headers — dropped entirely, only needed for
  optional LDAP auth) and `psycopg2` (needs `libpq-dev` to compile from
  source — swapped for the precompiled `psycopg2-binary`).
- PostgreSQL: a rootless Docker container (`odoo-postgres`, port 5433) —
  avoided needing `sudo`/`systemctl` for the system Postgres install,
  same pattern as Sakai's `sakai-mysql` container.
- Config: `/home/matin/Projects/odoo-build/odoo-certifyme.conf` — addons
  path includes both `odoo-build/addons` and this module's parent
  directory.
- Test DB: `certifyme_test`, installed with `website_slides` demo data
  (real sample courses/learners already present, e.g. "Basics of
  Gardening").

## Still to do before Odoo Apps Store submission

1. Add `static/description/icon.png` (required for the store listing,
   not required for local install/testing — skipped so far).
2. Push this to a **public** GitHub/GitLab/Bitbucket repo and authorize
   Odoo's bot user to read it (`online-odoo` for GitHub) — required by
   their publishing mechanism.
3. Register/submit at https://apps.odoo.com/apps/upload. Per their vendor
   guidelines: free apps need a public repo and no support service: Odoo
   does **not** pre-review every module before publishing (unlike
   Moodle/WordPress/Schoology) — it only pulls modules reactively if
   something's reported wrong. For a working, honestly-described app,
   this is the lowest-friction marketplace of everything evaluated this
   project.
4. Write a pytest suite for `certifyme_client.py` and the certificate
   model's status transitions — not yet started (same gap as Schoology's
   integration).
