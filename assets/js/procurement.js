(function () {
  'use strict';
  const flow = document.body.dataset.flow || 'contact';
  const version = document.body.dataset.version || 'procurement-v1';
  const allowedSources = new Set(['header', 'hero', 'outsourcing', 'consulting', 'audit', 'sticky_mobile', 'direct_form']);
  let source = 'direct_form';
  function track(event, params = {}) {
    try {
      if (typeof window.ym === 'function') window.ym(105886469, 'reachGoal', event, { ...params, landing_version: version });
    } catch (_) { /* Analytics must not interrupt the page or lead handling. */ }
  }
  window.iiRest = { track, version, getSource: () => source };

  const header = document.querySelector('.header');
  const toggle = document.querySelector('.menu-toggle');
  const nav = document.querySelector('.main-nav');
  const sticky = document.querySelector('.mobile-cta');
  const heroButton = document.querySelector('#hero-cta');
  const formSection = document.querySelector('#audit-form, #consultation');
  const mobile = window.matchMedia('(max-width: 900px)');
  let accepted = false;
  const examples = document.querySelector('.switch');
  if (examples) {
    const options = examples.querySelectorAll('button[aria-controls]');
    function selectExample(active) {
      for (const button of options) {
        button.setAttribute('aria-pressed', String(button === active));
        document.getElementById(button.getAttribute('aria-controls')).hidden = button !== active;
      }
    }
    for (const button of options) button.addEventListener('click', () => selectExample(button));
    selectExample(options[0]);
    examples.hidden = false;
    document.querySelector('.snapshot').addEventListener('click', () => selectExample(options[0]));
  }

  // Keep the contact links inline until the form handler has checked its configuration.
  let contactDialog;
  document.addEventListener('DOMContentLoaded', () => {
    if (flow !== 'consultation' || !formSection?.querySelector('.open-links')
        || !window.HTMLDialogElement?.prototype.showModal) return;
    contactDialog = document.createElement('dialog');
    contactDialog.setAttribute('aria-labelledby', 'dialog-title');
    contactDialog.innerHTML = '<button class="close" aria-label="Закрыть">×</button><h2 id="dialog-title">Обсудить закупки</h2>';
    contactDialog.append(document.getElementById('channels'));
    document.body.append(contactDialog);
    contactDialog.querySelector('button').addEventListener('click', () => contactDialog.close());
    contactDialog.addEventListener('click', event => {
      if (event.target !== contactDialog) return;
      const box = contactDialog.getBoundingClientRect();
      if (event.clientX < box.left || event.clientX > box.right ||
          event.clientY < box.top || event.clientY > box.bottom) contactDialog.close();
    });
    document.querySelectorAll('[data-cta]').forEach(link => link.setAttribute('aria-haspopup', 'dialog'));
  });

  function updateSticky() {
    if (!sticky || !heroButton || !formSection) return;
    const formRect = formSection.getBoundingClientRect();
    const viewportHeight = window.visualViewport ? window.visualViewport.height : window.innerHeight;
    const formVisible = formRect.top < viewportHeight && formRect.bottom > header.offsetHeight;
    const editing = formSection.contains(document.activeElement) && /INPUT|TEXTAREA/.test(document.activeElement.tagName);
    sticky.hidden = !mobile.matches || accepted || heroButton.getBoundingClientRect().bottom > header.offsetHeight || formVisible || editing || header.classList.contains('menu-open');
  }
  function setMenu(open, restoreFocus = false) {
    if (!toggle || !header) return;
    toggle.setAttribute('aria-expanded', String(open));
    header.classList.toggle('menu-open', open);
    if (restoreFocus) toggle.focus();
    updateSticky();
  }
  if (toggle && header && nav) {
    toggle.addEventListener('click', () => setMenu(toggle.getAttribute('aria-expanded') !== 'true'));
    nav.addEventListener('click', event => { if (event.target.closest('a')) setMenu(false); });
    document.addEventListener('keydown', event => { if (event.key === 'Escape' && header.classList.contains('menu-open')) setMenu(false, true); });
    mobile.addEventListener('change', () => { setMenu(false); updateSticky(); });
    header.classList.add('js-ready');
    toggle.hidden = false;
  }

  const query = new URLSearchParams(location.search);
  document.querySelectorAll('[data-cross]').forEach(link => {
    const url = new URL(link.href);
    for (const key of ['utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term']) {
      if (query.has(key)) url.searchParams.set(key, query.get(key).trim().slice(0, 200));
    }
    link.href = url.href;
  });

  document.addEventListener('click', event => {
    const cross = event.target.closest('[data-cross]');
    if (cross) track(flow === 'audit' ? 'audit_to_service_click' : 'audit_link_click',
      { placement: cross.closest('footer') ? 'footer' : cross.closest('header') ? 'header' : 'cross' });
    if (event.target.closest('[data-lead-form] [type=submit]')) {
      track(flow + '_cta_click', { placement: 'form', cta_source: source });
    }
    const cta = event.target.closest('[data-cta]');
    if (cta && formSection) {
      source = allowedSources.has(cta.dataset.cta) ? cta.dataset.cta : 'direct_form';
      track(flow + '_cta_click', { cta_source: source });
      event.preventDefault();
      setMenu(false);
      if (contactDialog) {
        contactDialog.showModal();
        contactDialog.querySelector('#channels').focus();
        return;
      }
      const confirmation = document.querySelector('.form-status.success');
      const input = formSection.querySelector('#contact:enabled');
      const destination = confirmation || (flow === 'consultation'
        ? input || document.querySelector('#channels')
        : document.querySelector('#form-title'));
      destination.focus({ preventScroll: true });
      (confirmation || (flow === 'audit' ? destination.closest('section') : destination))
        .scrollIntoView({ block: flow === 'consultation' ? 'center' : 'start' });
      history.replaceState(null, '', '#' + formSection.id);
    }
    const contact = event.target.closest('[data-contact]');
    if (contact && ['phone', 'email', 'telegram'].includes(contact.dataset.contact)) {
      track('contact_' + contact.dataset.contact, { placement: contact.dataset.placement || 'form' });
    }
  });

  let framePending = false;
  function scheduleSticky() {
    if (framePending) return;
    framePending = true;
    requestAnimationFrame(() => { framePending = false; updateSticky(); });
  }
  window.addEventListener('scroll', scheduleSticky, { passive: true });
  window.addEventListener('resize', scheduleSticky);
  window.visualViewport?.addEventListener('resize', scheduleSticky);
  document.addEventListener('focusin', scheduleSticky);
  document.addEventListener('focusout', scheduleSticky);
  document.addEventListener('lead:accepted', () => { accepted = true; updateSticky(); });
  updateSticky();

  function observeOnce(marker, goal, placement) {
    if (!marker || !('IntersectionObserver' in window)) return;
    const observer = new IntersectionObserver(entries => {
      if (entries.some(entry => entry.isIntersecting)) {
        track(goal, { placement });
        observer.disconnect();
      }
    });
    observer.observe(marker);
  }
  observeOnce(document.querySelector('[data-lead-form]'), flow + '_form_view', 'form');
  observeOnce(document.querySelector('#report'), 'audit_report_view', 'report');

  // No Webvisor or automatic link/query capture on pages collecting personal data.
  // Goals use an explicit allowlist above; canonical URL excludes arbitrary queries.
  if (location.hostname === 'iirest.ru' || location.hostname === 'www.iirest.ru') {
    window.ym = window.ym || function () { (window.ym.a = window.ym.a || []).push(arguments); };
    window.ym.l = Date.now();
    if (!document.querySelector('script[src="https://mc.yandex.ru/metrika/tag.js"]')) {
      const script = document.createElement('script');
      script.async = true; script.src = 'https://mc.yandex.ru/metrika/tag.js'; document.head.append(script);
      window.ym(105886469, 'init', { defer: true, clickmap: false, trackLinks: false, webvisor: false, trackHash: false });
      const canonical = document.querySelector('link[rel="canonical"]')?.href || 'https://iirest.ru/';
      window.ym(105886469, 'hit', canonical, { referer: '', title: document.title });
    }
  }
})();
