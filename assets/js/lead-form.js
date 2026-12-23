(function () {
  'use strict';
  const pageFlow = document.body.dataset.flow || 'contact';
  const config = window.iiRestLeadConfig || {};
  const limits = { name: 100, contact: 120, company: 200, message: 1000 };
  const failure = 'Не удалось подтвердить отправку. Попробуйте ещё раз или свяжитесь с нами напрямую';
  const maxWebhook = config.receiver === 'n8n-max';
  const ready = config.enabled === true && /^https:\/\//.test(config.endpoint || '') && /^https:\/\//.test(config.privacyUrl || '') && Boolean(config.consentVersion) && (maxWebhook || config.deduplicationVerified === true);
  if (/^https:\/\//.test(config.privacyUrl || '')) document.querySelectorAll('[data-privacy-link]').forEach(placeholder => {
    const link = document.createElement('a');
    link.textContent = placeholder.textContent;
    link.href = config.privacyUrl;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    placeholder.replaceWith(link);
  });

  function parseContact(value) {
    if (/^[^\s@]+@[^\s@]+\.[^\s@.]+$/u.test(value)) return { email: value, phone: '' };
    if (/^\+?[\d\s().-]+$/.test(value)) {
      const digits = value.replace(/\D/g, '');
      if (digits.length >= 7 && digits.length <= 15) return { email: '', phone: value.startsWith('+') ? '+' + digits : '' };
    }
    return null;
  }
  function requestId() {
    if (crypto.randomUUID) return crypto.randomUUID();
    return Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, '0')).join('');
  }

  document.querySelectorAll('[data-lead-form]').forEach(form => {
    let flow = pageFlow;
    const fields = form.elements;
    const fieldset = form.querySelector('fieldset');
    const button = form.querySelector('[type="submit"]');
    const buttonHTML = button.innerHTML;
    const status = form.querySelector('.form-status');
    let pending = false, submitted = false, started = false, attempted = false;
    let fingerprint = '', id = '', createdAt = '', logicalSource = 'direct_form';
    const edited = new Set();
    const source = () => window.iiRest?.getSource() || 'direct_form';
    const track = (event, params = {}) => window.iiRest?.track(flow + '_' + event, { cta_source: source(), ...params });
    const auditHint = form.querySelector('#audit-hint');
    if (auditHint) {
      form.addEventListener('lead:mode', event => {
        const audit = event.detail === 'audit';
        if (pending || audit === (flow === 'audit')) return;
        flow = audit ? 'audit' : pageFlow;
        form.dataset.form = 'procurement-' + flow;
        form.querySelector('#callback-time').hidden = audit;
        fields.message.disabled = audit;
        fields.message.required = !audit;
        auditHint.hidden = !audit;
        if (submitted) form.reset();
        submitted = attempted = started = false;
        fingerprint = '';
        edited.clear();
        fieldset.hidden = !ready;
        fieldset.disabled = fieldset.hidden;
        status.textContent = '';
        status.className = 'form-status';
        form.querySelectorAll('.field-error').forEach(el => el.textContent = '');
        form.querySelectorAll('[aria-invalid]').forEach(el => el.removeAttribute('aria-invalid'));
        button.innerHTML = buttonHTML;
      });
    }

    function validate(name) {
      const input = fields.namedItem(name);
      let error = '';
      if (name === 'consent') {
        if (!input.checked) error = 'Подтвердите согласие на обработку данных';
      } else {
        const value = input.value.trim();
        if (value.length > limits[name]) error = 'Не больше ' + limits[name] + ' символов';
        else if (name === 'message' && input.required && !value) error = 'Укажите удобное время для связи';
        else if (name === 'contact' && !parseContact(value)) error = 'Укажите телефон или email';
      }
      form.querySelector('#' + name + '-error').textContent = error;
      input.setAttribute('aria-invalid', String(Boolean(error)));
      return !error;
    }
    form.addEventListener('input', event => {
      if (!ready || submitted) return;
      if (!started && event.isTrusted) { started = true; track('form_start'); }
      if (event.target.name) edited.add(event.target.name);
      if (attempted && event.target.name) validate(event.target.name);
    });
    form.addEventListener('focusout', event => {
      if (ready && edited.has(event.target.name)) validate(event.target.name);
    });

    // Registered even when unconfigured: never permit a native POST/GET fallback.
    form.addEventListener('submit', async event => {
      event.preventDefault();
      if (!ready || pending || submitted) return;
      attempted = true;
      const names = [...Object.keys(limits), 'consent'];
      const invalid = names.filter(name => fields.namedItem(name) && !validate(name));
      if (invalid.length) {
        const first = fields.namedItem(invalid[0]);
        const details = first.closest('details');
        if (details) details.open = true;
        first.focus();
        return;
      }
      const values = Object.fromEntries(Object.keys(limits).map(name => [name, fields.namedItem(name)?.value.trim() || '']));
      if (flow === 'audit') values.message = '';
      const currentFingerprint = JSON.stringify(values);
      if (currentFingerprint !== fingerprint) { fingerprint = currentFingerprint; id = requestId(); createdAt = new Date().toISOString(); logicalSource = source(); }
      const utm = {};
      const params = new URLSearchParams(location.search);
      ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'].forEach(key => {
        if (params.has(key)) utm[key] = params.get(key).trim().slice(0, 200);
      });
      const payload = {
        source: 'iirest.ru', form: form.dataset.form, page: form.dataset.canonical,
        landing_version: window.iiRest.version, request_id: id, cta_source: logicalSource,
        ...values, ...parseContact(values.contact), consent: { accepted: true, version: config.consentVersion }, utm, createdAt
      };
      if (maxWebhook) {
        // The existing MAX workflow reads the original form names and message.
        payload.form = flow === 'audit' ? 'contact' : 'zakupki-consult';
        payload.message = flow === 'audit'
          ? 'Заявка на бесплатный экспресс-аудит'
          : 'Консультация по закупкам. Удобное время для связи: ' + values.message;
        if (!payload.email && !payload.phone) payload.phone = values.contact.replace(/\D/g, '');
      }
      pending = true;
      fieldset.disabled = true;
      form.setAttribute('aria-busy', 'true');
      button.textContent = 'Отправляем…';
      status.className = 'form-status'; status.textContent = 'Отправляем заявку…';
      track('submit_attempt', { cta_source: logicalSource });
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 15000);
      let errorType = 'network';
      try {
        const response = await fetch(config.endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), signal: controller.signal, credentials: 'omit', referrerPolicy: 'no-referrer' });
        if (!response.ok || response.redirected) { errorType = 'server'; throw new Error('server'); }
        errorType = 'invalid_response';
        const text = (await response.text()).trim();
        let result;
        if (maxWebhook) {
          if (text.startsWith('<')) throw new Error('html_response');
          if (text && !/^ok$/i.test(text)) {
            result = JSON.parse(text);
            if (!result || result.error || result.accepted === false || result.success === false || result.ok === false) {
              throw new Error('rejected');
            }
          }
        } else {
          result = JSON.parse(text);
          if (![200, 201, 202].includes(response.status) || result?.accepted !== true || typeof result.lead_id !== 'string' || !result.lead_id.trim()) throw new Error('invalid_response');
        }
        submitted = true;
        fieldset.hidden = true;
        status.className = 'form-status success';
        status.setAttribute('tabindex', '-1');
        status.textContent = maxWebhook ? (flow === 'audit' ? 'Заявка на экспресс-аудит отправлена.' : 'Заявка отправлена. Свяжемся с вами в указанное время.') : {
          consultation: 'Заявка принята. Свяжемся с вами в указанное время.',
          audit: 'Заявка на аудит принята. Свяжемся с вами, чтобы согласовать период и способ передачи данных',
          contact: 'Заявка принята. Свяжемся с вами, чтобы обсудить задачу'
        }[flow];
        status.focus();
        track('submit_success', { cta_source: logicalSource });
        document.dispatchEvent(new Event('lead:accepted'));
      } catch (error) {
        if (controller.signal.aborted) errorType = 'timeout';
        status.className = 'form-status error';
        status.textContent = flow !== 'contact'
          ? 'Не удалось подтвердить отправку. Попробуйте ещё раз или свяжитесь с нами по телефону или почте'
          : errorType === 'timeout' && config.deduplicationVerified
          ? 'Ответ занимает больше времени. Попробуйте отправить ещё раз — повторную заявку не создадим'
          : failure;
        track('submit_error', { error_type: errorType, cta_source: logicalSource });
      } finally {
        clearTimeout(timer);
        pending = false;
        form.removeAttribute('aria-busy');
        if (!submitted) { fieldset.disabled = false; button.innerHTML = buttonHTML; }
      }
    });
    if (ready) {
      fieldset.disabled = false;
      fieldset.hidden = false;
      form.querySelector('.form-fallback').hidden = true;
    }
  });
})();
