'use strict';
// Render TeX kept in data-free <span class="m">/<div class="eq"> nodes with the vendored KaTeX.
(() => {
  if (!window.katex) return;
  for (const node of document.querySelectorAll('.m, .eq .tex')) {
    const tex = node.textContent;
    try {
      katex.render(tex, node, { displayMode: node.classList.contains('tex'), throwOnError: false, strict: false, output: 'htmlAndMathml' });
      node.setAttribute('data-tex', tex);
    } catch (_) { /* keep the raw TeX visible */ }
  }
})();
