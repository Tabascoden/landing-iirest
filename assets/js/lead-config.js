/* Public integration settings only. MAX credentials stay in n8n. */
window.iiRestLeadConfig = Object.freeze({
  enabled: true,
  receiver: 'n8n-max',
  endpoint: 'https://n8n.iirest.ru/webhook/website-lead-max',
  privacyUrl: 'https://app.iirest.ru/legal/privacy-policy',
  consentVersion: 'procurement-v2',
  deduplicationVerified: false
});
