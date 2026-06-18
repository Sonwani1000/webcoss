// webcos-lms.js
// Handles sidebar toggle, menu collapse, and responsive submenu behavior

document.addEventListener('DOMContentLoaded', function () {
  // Toggle sidebar visibility (minify) when clicking the menu button
  var toggleBtn = document.getElementById('toggleMenu');
  var collapseBtn = document.getElementById('collapse_menu');
  var wrapper = document.querySelector('.wrapper');

  if (toggleBtn && wrapper) {
    toggleBtn.addEventListener('click', function (e) {
      e.preventDefault();
      wrapper.classList.toggle('wrapper__minify');
    });
  }

  if (collapseBtn && wrapper) {
    collapseBtn.addEventListener('click', function (e) {
      e.preventDefault();
      wrapper.classList.toggle('wrapper__minify');
    });
  }

  // Submenu toggle: clicking label expands/collapses submenu
  var submenuLabels = document.querySelectorAll('.menu--item__has_sub_menu > label');
  submenuLabels.forEach(function (label) {
    label.addEventListener('click', function (e) {
      e.preventDefault();
      var parent = label.parentElement;
      parent.classList.toggle('open');
    });
  });

  // Click outside to close any open submenus
  document.addEventListener('click', function (e) {
    var isClickInside = false;
    submenuLabels.forEach(function (label) {
      if (label.contains(e.target) || label.parentElement.contains(e.target)) {
        isClickInside = true;
      }
    });
    if (!isClickInside) {
      submenuLabels.forEach(function (label) {
        label.parentElement.classList.remove('open');
      });
    }
  });
});
