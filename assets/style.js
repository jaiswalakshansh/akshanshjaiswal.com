/* akshanshjaiswal.com — progressive enhancement only.
   All content renders without JS; this adds the terminal flourishes. */
(function () {
  'use strict';
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  document.addEventListener('DOMContentLoaded', function () {

    /* ---------- Mobile nav ---------- */
    var hamburger = document.querySelector('.hamburger');
    var navLinks = document.querySelector('.nav-links');
    var body = document.body;

    if (hamburger && navLinks) {
      hamburger.closest('.navbar').classList.add('enhanced-nav');
      function closeMenu() {
        hamburger.setAttribute('aria-expanded', 'false');
        hamburger.classList.remove('active');
        navLinks.classList.remove('active');
        body.classList.remove('menu-open');
      }
      hamburger.addEventListener('click', function (e) {
        e.stopPropagation();
        var open = hamburger.classList.toggle('active');
        hamburger.setAttribute('aria-expanded', String(open));
        navLinks.classList.toggle('active', open);
        body.classList.toggle('menu-open', open);
      });
      navLinks.querySelectorAll('a').forEach(function (a) {
        a.addEventListener('click', closeMenu);
      });
      document.addEventListener('click', function (e) {
        if (!hamburger.contains(e.target) && !navLinks.contains(e.target)) closeMenu();
      });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && hamburger.classList.contains('active')) {
          closeMenu();
          hamburger.focus();
        }
      });
      window.addEventListener('resize', function () { if (window.innerWidth > 768) closeMenu(); });
    }

    /* ---------- Active nav link ---------- */
    var here = location.pathname.replace(/index\.html$/, '').replace(/\/$/, '');
    document.querySelectorAll('.nav-links a').forEach(function (a) {
      var href = a.getAttribute('href') || '';
      var path = href.replace(/^(\.\.?\/)+/, '').replace(/index\.html$/, '').replace(/\/$/, '');
      var cur = here.split('/').pop();
      if ((path && cur === path) || (path === '' && cur === '')) {
        a.setAttribute('aria-current', 'page');
      }
    });

    /* ---------- Footer year ---------- */
    var y = document.getElementById('year');
    if (y) {
      var now = new Date().getFullYear();
      y.textContent = now > 2020 ? '2020–' + now : String(now);
    }

    /* ---------- Terminal typing effect (decorative) ---------- */
    var typeEl = document.querySelector('.type');
    if (typeEl) {
      var text = typeEl.getAttribute('data-type') || typeEl.textContent || '';
      if (reduce) {
        typeEl.textContent = text;
        typeEl.classList.add('done');
      } else {
        typeEl.textContent = '';
        var i = 0;
        (function tick() {
          if (i <= text.length) {
            typeEl.textContent = text.slice(0, i);
            i++;
            setTimeout(tick, 60 + Math.floor(Math.random() * 50));
          } else {
            typeEl.classList.add('done');
          }
        })();
      }
    }
  });
})();
