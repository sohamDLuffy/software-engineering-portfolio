/**
 * Tab-switch prevention for quiz/lesson pages.
 *
 * Honest scope: a browser cannot truly "prevent" switching tabs. What this
 * guard does is (1) detect visibilitychange + window blur, (2) warn the
 * recruit immediately, (3) report every event to the server, which counts
 * them and locks the attempt once the quiz limit is exceeded, and
 * (4) show a lockout overlay when the server says the attempt is locked.
 * Enforcement lives server-side (QuizService::recordTabSwitch), so editing
 * or disabling this script does not keep a locked attempt alive.
 *
 * Usage (Blade): <body data-tab-guard data-attempt-id=".." data-limit="3">
 */
(function () {
  const el = document.querySelector('[data-tab-guard]');
  if (!el) return;
  const attemptId = el.dataset.attemptId || null;
  const limit = parseInt(el.dataset.limit || '3', 10);
  const endpoint = el.dataset.endpoint || '/tab-switch-events';
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || '';
  let warnings = 0;
  let lastSent = 0;

  function showWarning(count) {
    warnings = count;
    let banner = document.getElementById('tab-switch-warning');
    if (!banner) {
      banner = document.createElement('div');
      banner.id = 'tab-switch-warning';
      banner.setAttribute('role', 'alert');
      banner.style.cssText = 'background:#fef3c7;border:1px solid #f59e0b;padding:12px 16px;border-radius:10px;margin-bottom:16px;font-weight:600';
      document.querySelector('main')?.prepend(banner);
    }
    banner.textContent = `Warning: tab switch detected (${count}/${limit + 1}). ` +
      'Exceeding the limit locks this quiz attempt.';
  }

  function showLockout() {
    const overlay = document.getElementById('quiz-lockout');
    if (overlay) overlay.style.display = 'grid';
    document.querySelectorAll('#quiz-form button, #quiz-form input')
      .forEach((node) => { node.disabled = true; });
  }

  function report(eventType) {
    const now = Date.now();
    if (now - lastSent < 800) return; // blur + visibilitychange often pair up
    lastSent = now;
    // _token must ride in the payload: sendBeacon cannot set the
    // X-CSRF-TOKEN header, and without it Laravel's CSRF middleware
    // rejects the beacon (419) while sendBeacon still reports success.
    const payload = JSON.stringify({ quiz_attempt_id: attemptId, event_type: eventType, _token: csrf });
    // sendBeacon survives the tab actually being hidden; fall back to fetch.
    const beacon = new Blob([payload], { type: 'application/json' });
    if (!(navigator.sendBeacon && navigator.sendBeacon(endpoint, beacon))) {
      fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRF-TOKEN': csrf, Accept: 'application/json' },
        body: payload,
        keepalive: true,
      }).then((r) => r.json()).then((data) => {
        if (data.locked) showLockout(); else showWarning(data.tab_switch_count);
      }).catch(() => showWarning(warnings + 1));
    } else {
      // Beacon gives no response; warn optimistically, server still enforces.
      showWarning(warnings + 1);
      if (warnings > limit) showLockout();
    }
  }

  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') report('visibility_hidden');
  });
  window.addEventListener('blur', () => report('window_blur'));
  // Discourage casual copy/paste of questions (deterrent only, not security).
  document.addEventListener('contextmenu', (e) => { if (el.dataset.quiz) e.preventDefault(); });
})();
