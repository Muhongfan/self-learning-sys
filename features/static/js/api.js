export const $ = selector => document.querySelector(selector)
export async function api(route, body) {
  const response = await fetch('/api/'+route, body ? {
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)
  } : {})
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
export const labels = {IN_PROGRESS:'学习中', READY_FOR_REVIEW:'待评审', NOT_STARTED:'待开始', REWORK_REQUIRED:'需返工', PASSED:'已通过'}
