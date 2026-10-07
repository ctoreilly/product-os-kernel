# Changelog

## 0.2.0

- New optional module, the design pipeline. It takes a feature from a PRD to engineering-ready screens of your product: a brief you approve, three design passes, two independent reviews, and a check with you before each next stage. Install it with `/pos:add-module design-pipeline`, fill its `system/` slots with your product's tokens and components when you are ready, and start a run with `/pos:design-pipeline <feature>`.
- New skills: `/pos:add-module` installs and lists optional modules, `/pos:upgrade` brings starter template changes into your repo without overwriting your content, and `/pos:call-sync` runs the call-sync module.
- Modules can now mark a need as optional, so a missing help center no longer blocks an install.

Update with `/plugin update pos@product-os`; no changes to your repo.

## 0.1.0

First version: twelve agents, six skills, the writing-standard hooks, and the `call-sync` module.
