/* Landing page motion: the glow and the arms follow the pointer, and sections
   fade up as they scroll in. Everything here is decoration — the page is
   complete without it, and it stays off under prefers-reduced-motion. */
(function () {
  'use strict';
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;

  var stage = document.getElementById('hero-stage');
  if (stage && window.matchMedia('(pointer: fine)').matches) {
    var crest = stage.querySelector('.hero-crest');
    var raf = 0;
    stage.addEventListener('pointermove', function (e) {
      if (raf) return;
      raf = requestAnimationFrame(function () {
        raf = 0;
        var r = stage.getBoundingClientRect();
        var x = (e.clientX - r.left) / r.width;
        var y = (e.clientY - r.top) / r.height;
        stage.style.setProperty('--mx', (x * 100).toFixed(1) + '%');
        stage.style.setProperty('--my', (y * 100).toFixed(1) + '%');
        if (crest) {
          crest.style.setProperty('--ry', ((x - 0.25) * 22).toFixed(1) + 'deg');
          crest.style.setProperty('--rx', ((0.5 - y) * 14).toFixed(1) + 'deg');
        }
      });
    });
    stage.addEventListener('pointerleave', function () {
      stage.style.removeProperty('--mx');
      stage.style.removeProperty('--my');
      if (crest) { crest.style.removeProperty('--ry'); crest.style.removeProperty('--rx'); }
    });
  }

  if (!('IntersectionObserver' in window)) return;
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); }
    });
  }, { rootMargin: '0px 0px -10% 0px' });
  document.querySelectorAll('main .band').forEach(function (el) {
    if (el.getBoundingClientRect().top < window.innerHeight) return;
    el.classList.add('reveal');
    io.observe(el);
  });
})();
