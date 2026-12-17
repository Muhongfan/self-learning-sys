export const $ = selector => document.querySelector(selector)
export async function api(route, body) {
  const session = $('#testSession')?.dataset.session
  const headers = session ? {'X-Test-Session':session} : {}
  if (body) headers['Content-Type'] = 'application/json'
  const response = await fetch('/api/'+route, {headers, method:body?'POST':'GET', body:JSON.stringify(body)})
  const data = await response.json()
  if (!response.ok) throw Error(data.error)
  return data
}
export function notify(text='', error=false){
  const n = $('#notice')
  n.hidden = !text
  n.className = error ? 'error' : ''
  n.textContent = text
}
export function element(tag, text){
  const node = document.createElement(tag)
  node.textContent = text
  return node
}
export const labels = {IN_PROGRESS:'In progress', READY_FOR_REVIEW:'Awaiting review', NOT_STARTED:'Not started', REWORK_REQUIRED:'Rework required', PASSED:'Passed'}
