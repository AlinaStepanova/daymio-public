(function () {
  'use strict';

  // Fade each block in once, when about 20% of it is visible.
  var blocks = document.querySelectorAll('.rv');
  if ('IntersectionObserver' in window) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('in');
        observer.unobserve(entry.target);
      });
    }, { threshold: 0.2 });
    blocks.forEach(function (block) { observer.observe(block); });
  } else {
    blocks.forEach(function (block) { block.classList.add('in'); });
  }

  // Full screens. The hero phones and each timeline phone are cropped: a round button on the crop edge,
  // outside the clipped frame, opens or closes that frame only (by pointer or keyboard), and so does a tap on a phone.
  var chevron = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';

  function setOpen(frame, open) {
    frame.classList.toggle('open', open);
    var more = frame.parentNode.querySelector('.more');
    var name = frame.getAttribute('data-name') || 'screen';
    more.setAttribute('aria-expanded', String(open));
    more.setAttribute('aria-label', (open ? 'Show less of the ' : 'Show the whole ') + name);
  }
  // While the phones grow or shrink, scroll by the same amount, so the button stays under the finger.
  function holdPlace(control) {
    var top = control.getBoundingClientRect().top;
    var until = Date.now() + 900;
    (function follow() {
      var drift = control.getBoundingClientRect().top - top;
      if (Math.abs(drift) >= 1) window.scrollBy(0, drift);
      if (Date.now() < until) window.requestAnimationFrame(follow);
    })();
  }

  document.querySelectorAll('.reveal').forEach(function (frame) {
    var more = document.createElement('button');
    more.type = 'button';
    more.className = 'more';
    more.setAttribute('aria-controls', frame.id);
    more.innerHTML = chevron;
    frame.parentNode.appendChild(more);
    setOpen(frame, false);
    more.addEventListener('click', function () {
      holdPlace(more);
      setOpen(frame, !frame.classList.contains('open'));
    });
    frame.querySelectorAll('.shot').forEach(function (shot) {
      shot.addEventListener('click', function () { setOpen(frame, !frame.classList.contains('open')); });
    });
  });

  // Month / Year switch beside the statistics screen.
  document.querySelectorAll('.seg').forEach(function (segment) {
    var card = segment.closest('[data-view]');
    var tabs = segment.querySelectorAll('button');
    tabs.forEach(function (tab) {
      tab.addEventListener('click', function () {
        var view = tab.getAttribute('data-view');
        card.setAttribute('data-view', view);
        tabs.forEach(function (other) {
          other.setAttribute('aria-pressed', String(other === tab));
        });
        card.querySelector('.view.m').setAttribute('aria-hidden', String(view !== 'month'));
        card.querySelector('.view.y').setAttribute('aria-hidden', String(view !== 'year'));
      });
    });
  });
})();
