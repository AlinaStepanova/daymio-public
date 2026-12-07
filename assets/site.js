(function () {
  'use strict';

  var root = document.documentElement;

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

  // Open or close every screenshot at once; the button and the screenshots share one state.
  var seeAll = document.getElementById('seeAll');
  function toggleFull() {
    var open = root.classList.toggle('full');
    if (!seeAll) return;
    seeAll.setAttribute('aria-expanded', String(open));
    seeAll.querySelector('span').textContent = open ? 'Show less' : 'Show full screens';
  }
  if (seeAll) seeAll.addEventListener('click', toggleFull);
  document.querySelectorAll('.reveal .shot').forEach(function (shot) {
    shot.addEventListener('click', toggleFull);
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
