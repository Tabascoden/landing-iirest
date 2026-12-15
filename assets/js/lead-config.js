/* Activate only after the receiver, durable storage, deduplication and consent
   document have been verified. See docs/release-procurement.md. No secrets here. */
window.iiRestLeadConfig = Object.freeze({
  enabled: false,
  endpoint: 'https://n8n.iirest.ru/webhook/website-lead-max',
  privacyUrl: '',
  consentVersion: '',
  deduplicationVerified: false
});
