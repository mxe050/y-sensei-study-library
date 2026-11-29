// Restore the persisted display preference when reopening the application.
try {
  const preferences = JSON.parse(localStorage.getItem('oralcare-app') || '{}');
  document.documentElement.classList.toggle('dark', preferences?.state?.darkMode === true);
} catch {
  // The app can still run when browser storage is unavailable.
}

const scope = '/special/oral-care/';
if ('serviceWorker' in navigator && window.top === window &&
    !location.search && [scope, scope + 'index.html'].includes(location.pathname)) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register(scope + 'sw.js', {scope, updateViaCache: 'none'})
      .catch(error => console.warn('オフライン利用の登録に失敗しました。', error));
  });
}
