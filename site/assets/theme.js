// Applied before styles are painted; shared by all pages, including documents.
try {
  const preference = localStorage.getItem('atlas-theme')
    || localStorage.getItem('atlas-ai-theme') || localStorage.getItem('ffs-theme');
  if (preference === 'light' || preference === 'dark') document.documentElement.dataset.theme = preference;
} catch (_) { /* System preference works when storage is disabled. */ }
