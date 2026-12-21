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

  // Full screens. Every cropped frame gets a round button at its crop edge that opens or closes
  // just that frame (by pointer or keyboard); tapping the screenshot does the same. The button
  // under the tiles opens or closes the three tiles at once.
  var seeAll = document.getElementById('seeAll');
  var frames = Array.prototype.slice.call(document.querySelectorAll('.reveal'));
  var tileFrames = frames.filter(function (frame) { return frame.closest('.tile'); });
  var chevron = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';

  function setOpen(frame, open) {
    frame.classList.toggle('open', open);
    var more = frame.querySelector('.more');
    var name = frame.getAttribute('data-name') || 'screen';
    more.setAttribute('aria-expanded', String(open));
    more.setAttribute('aria-label', (open ? 'Show less of the ' : 'Show the whole ') + name);
  }
  function syncButton() {
    if (!seeAll) return;
    var open = tileFrames.length > 0 && tileFrames.every(function (frame) { return frame.classList.contains('open'); });
    seeAll.setAttribute('aria-expanded', String(open));
    seeAll.querySelector('span').textContent = open ? 'Show less' : 'Show full screens';
  }
  // While the screens above or around a control grow or shrink, scroll by the same amount, so the
  // control stays under the finger and the reader keeps their place.
  function holdPlace(control) {
    var top = control.getBoundingClientRect().top;
    var until = Date.now() + 900;
    (function follow() {
      var drift = control.getBoundingClientRect().top - top;
      if (Math.abs(drift) >= 1) window.scrollBy(0, drift);
      if (Date.now() < until) window.requestAnimationFrame(follow);
    })();
  }

  frames.forEach(function (frame) {
    var more = document.createElement('button');
    more.type = 'button';
    more.className = 'more';
    more.setAttribute('aria-controls', frame.id);
    more.innerHTML = chevron;
    frame.appendChild(more);
    setOpen(frame, false);
    more.addEventListener('click', function () {
      holdPlace(more);
      setOpen(frame, !frame.classList.contains('open'));
      syncButton();
    });
    frame.querySelectorAll('.shot').forEach(function (shot) {
      shot.addEventListener('click', function () {
        setOpen(frame, !frame.classList.contains('open'));
        syncButton();
      });
    });
  });
  if (seeAll) seeAll.addEventListener('click', function () {
    var open = seeAll.getAttribute('aria-expanded') !== 'true';
    holdPlace(seeAll);
    tileFrames.forEach(function (frame) { setOpen(frame, open); });
    syncButton();
  });

  // Month / Year switch inside a card.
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
