import {$, api, element, notify} from './api.js'

const create = $('#create'), preview = $('#preview'), confirm = $('#confirm'), save = $('#save')
const generate = $('#create button')
let id
const titles = {reading_assignment:'Reading assignment',task:'Practical task',verification:'Acceptance criteria',
  mentor:'Teaching guide',references:'References',sections:'Lesson sections',purpose:'Goal',steps:'Steps',
  prerequisites:'Prerequisites',topics:'Concepts',readings:'Reading guide',lab:'Lab',checks:'Self-check',
  evidence_guidance:'Evidence requirements',execution_boundary:'Execution limits',teach_back:'Teach back',debug_hint:'Debugging tip'}

function display(value){
  if (typeof value !== 'object' || value === null) return element('p', value)
  if (!Object.keys(value).length) return element('p','None')
  const group = document.createElement('dl')
  for (const [key,item] of Object.entries(value)){
    const label = Array.isArray(value) ? Number(key)+1 : titles[key] || key
    const detail = document.createElement('dd')
    detail.append(display(item))
    group.append(element('dt',label),detail)
  }
  return group
}

create.onsubmit = async event => {
  event.preventDefault()
  generate.disabled = true
  preview.hidden = true
  confirm.checked = false
  save.disabled = true
  notify('Generating and validating the draft…')
  try {
    const result = await api('generate', {topic:create.elements.topic.value.trim()})
    id = result.id
    $('#draft').replaceChildren(display(result.draft))
    preview.hidden = false
    notify('Check the draft. It will still need review after you save it.')
  } catch (error) { notify(error.message,true) }
  finally { generate.disabled = false }
}
confirm.onchange = () => { save.disabled = !confirm.checked }
save.onclick = async () => {
  save.disabled = confirm.disabled = generate.disabled = true
  try {
    await api('drafts/save',{id, confirmed:confirm.checked})
    preview.hidden = true
    confirm.checked = false
    notify('Draft saved for review. Your course and progress are unchanged.')
    window.scrollTo(0,0)
  } catch (error) { notify(error.message,true) }
  finally {
    confirm.disabled = generate.disabled = false
    save.disabled = !confirm.checked
  }
}
