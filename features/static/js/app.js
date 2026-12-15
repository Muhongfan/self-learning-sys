import {notify} from './api.js'
import {today} from './today.js'
import {submit} from './submit.js'
import './generate.js'

const pages = new Map([['today', today], ['submit', submit], ['generate', () => {}]])
async function navigate(){
  const hash = location.hash.slice(1)
  const page = pages.has(hash) ? hash : 'today'
  notify()
  for (const section of document.querySelectorAll('main > section')) {
    section.hidden = section.id !== page
  }
  for (const link of document.querySelectorAll('nav a')) {
    if (link.hash === '#'+page) link.setAttribute('aria-current', 'page')
    else link.removeAttribute('aria-current')
  }
  window.scrollTo(0, 0)
  try { await pages.get(page)() }
  catch (error) { notify(error.message, true) }
}
window.addEventListener('hashchange', navigate)
navigate()
