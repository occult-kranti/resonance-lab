// The host snapshot exposes an ordinary navigation landmark. Keep its router intact.
const navSelector = 'nav[aria-label="Main navigation"]'
const entry = new URL('./', import.meta.url)
function install() {
  const nav = document.querySelector(navSelector)
  if (!nav || nav.querySelector('[data-observatory]')) return
  const a = document.createElement('a')
  a.className = 'nav-item'
  a.href = entry.href
  a.dataset.observatory = 'true'
  a.style.textDecoration = 'none'
  a.innerHTML =
    '<svg width="18" height="18" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.65" fill="none" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M2 12h5l2-5 4 10 3-8 1 3h5"/></svg><span>Schumann Observatory</span>'
  a.addEventListener('click', () =>
    window.dispatchEvent(
      new CustomEvent('resonance:before-workbench-navigation', {
        detail: { url: a.href },
      }),
    ),
  )
  nav.append(a)
}
install()
new MutationObserver((mutations) => {
  if (
    mutations.some((m) =>
      [...m.addedNodes].some(
        (n) =>
          n.nodeType === 1 &&
          (n.matches(navSelector) || n.querySelector(navSelector)),
      ),
    )
  )
    install()
}).observe(document.getElementById('root'), { subtree: true, childList: true })
