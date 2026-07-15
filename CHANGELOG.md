# Changelog

All notable changes to this project will be documented in this file.

## [v0.1.0] - 2026-07-15

### Added
- Initial project structure for eSocial portal with frontend and backend modules.
- FastAPI backend with authentication and tenant-aware user flows.
- First access onboarding flow with approval, activation, login and session endpoints.
- Invitation flow with tenant inheritance for new users.
- Password recovery flow with:
  - reset token issuance,
  - same-password blocking,
  - password history reuse blocking,
  - cooldown window between sequential resets.
- Email outbox processing architecture with worker pattern and stub/smtp support.
- Operational admin panel in frontend for:
  - first access pending approvals,
  - tenant user listing,
  - user invitation.
- Module 1 initial operational flow for certificates/proxy scope:
  - direct flow aligned to business process (certificate selection + CNPJ proxy selection),
  - Windows certificate store listing endpoint,
  - module validation endpoints.

### Changed
- UI cleaned from temporary manual laboratory approval flow in main operational path.
- Correlation ID generation hardened to avoid duplicate key collisions in outbox under rapid calls.
- Frontend session refresh behavior improved to reduce manual page refresh dependence.

### Fixed
- Stabilized password reset behavior under repeated attempts.
- Prevented reuse of current and previously used passwords.
- Resolved 500 errors caused by outbox correlation collisions in rapid forgot-password requests.

### Git
- Baseline tag created and published: `v0.1.0`.
