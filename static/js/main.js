// Small shared interactions: confirm risky actions and request browser alert permission.
document.querySelectorAll('form[data-confirm]').forEach(form => {
  form.addEventListener('submit', event => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  });
});
const notifyButton = document.getElementById('enableBrowserNotifications');
if (notifyButton) notifyButton.addEventListener('click', async () => {
  if (!('Notification' in window)) { alert('This browser does not support notifications.'); return; }
  const result = await Notification.requestPermission();
  if (result === 'granted') new Notification('AutoPayShield', { body: 'Browser notifications are enabled while this page is open.' });
  else alert('Browser notification permission was not granted.');
});
