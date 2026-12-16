import {$, api, element, labels, notify} from './api.js'
const form = $('#record'), fields = form.elements
const names = $('#names'), source = $('#source')
const titles = {IN_PROGRESS:'Start learning',READY_FOR_REVIEW:'Submit for review',REWORK_REQUIRED:'Record rework',PASSED:'Confirm pass'}
const simulated = !!$('#testSession')
if (simulated) {
  titles.PASSED = 'Simulate pass'
  $('#reviewContext').textContent = 'Simulated review. Only this temporary session will advance. Your learning record stays unchanged.'
  $('#auth span').textContent = 'I confirm a simulated pass for this test session only'
  $('#ask').hidden = true
}
let files, selected, current, busy = false
const dirty = () => selected && files[selected].text !== source.value
window.addEventListener('beforeunload', e => {
  if (dirty()) { e.preventDefault(); e.returnValue = '' }
})

function showFile(){
  selected = names.value
  source.value = files[selected].text
  $('#saved').textContent = ''
}
function option(name){
  if (current.draft) return name
  return (files[name].ready ? '✓ ' : 'Incomplete · ')+name
}
names.onchange = () => {
  if (dirty()) {
    names.value = selected
    $('#saved').textContent = 'Save the current file first'
  } else showFile()
}
source.oninput = () => { $('#saved').textContent = dirty() ? 'Unsaved' : '' }

async function run(fn){
  if (busy) return
  busy = true
  $('#submit').inert = true
  notify('Processing…')
  try { await fn() }
  catch (error) { notify(error.message,true); window.scrollTo(0,0) }
  finally { busy = false; $('#submit').inert = false }
}

export async function submit(){
  const state = await api('state')
  const {task_id, actions, head} = state
  const key = {task_id, head}
  const working = actions.includes('READY_FOR_REVIEW')
  const reviewing = actions.includes('PASSED')
  const same = current && current.head === head && current.task_id === task_id
  if (!same && dirty()) throw Error('Progress has changed. Copy your unsaved edits before refreshing the page.')
  if (!same) {
    form.reset()
    selected = files = null
    names.replaceChildren()
    $('#editor').hidden = true
    $('#prompt').hidden = true
    $('#prompt').value = $('#result').value = ''
  }
  const view = {...key, draft:state.draft_workspace}
  current = view
  for (const item of names.options) item.textContent = option(item.value)
  $('#task').textContent = task_id ? task_id+' · '+labels[state.status] : 'No pending tasks'
  $('#workReason').textContent = state.reason || state.advisory || ''
  $('#rework').hidden = !state.rework_feedback
  $('#rework').textContent = 'Previous feedback\n'+(state.rework_feedback || '')
  $('#pending').textContent = reviewing && state.submission ? 'Submission '+state.submission : ''
  const draft = state.draft_workspace
  $('#work').hidden = !working && !draft
  $('#prepare').textContent = draft ? 'Reload existing files' : 'Prepare or load workspace'
  $('#prepareHelp').hidden = draft
  $('#testHelp').hidden = draft
  $('#command').hidden = draft
  if (draft) $('#workReason').textContent += ' You can save existing files. Submission is paused.'
  $('#assessment').hidden = !reviewing
  $('#reviewBody').hidden = true
  $('#manual').hidden = !state.path_hint
  $('#record').hidden = !actions.length
  $('#pathLabel span').textContent = reviewing?'Review evidence path':'Submission evidence path'
  $('#pathLabel small').textContent = state.path_hint || ''
  let info
  function render(){
    const manual = fields.manual.checked && !!state.path_hint
    $('#pathLabel').hidden = !manual
    fields.path.required = manual
    $('#auth').hidden = !reviewing || (!manual && info?.review?.verdict !== 'pass')
    fields.authorized.checked = false
    $('#actions').replaceChildren()
    for(const action of actions){
      if (reviewing && !manual && (!info?.review ||
          (action === 'PASSED') !== (info.review.verdict === 'pass'))) continue
      const button = element('button',working && !manual ? 'Collect evidence and submit for review' : titles[action])
      button.value = action
      $('#actions').append(button)
    }
  }
  fields.manual.onchange = render
  render()
  $('#prepare').onclick = () => run(async () => {
    if (dirty() && !window.confirm('Reloading will discard unsaved edits to this file. Continue?')) {
      notify()
      return
    }
    const data = await api('workspace',key)
    files = data.files
    $('#directory').textContent = data.directory
    $('#command').textContent = data.command || ''
    names.replaceChildren()
    for (const name of Object.keys(files)) names.add(new Option(option(name),name))
    if (selected && files[selected]) names.value = selected
    showFile()
    $('#editor').hidden = false
    notify(draft ? 'Existing files loaded. Submission is paused.' : 'Workspace loaded. A check mark means the file has content. It still needs review.')
  })
  $('#write').onclick = () => run(async () => {
    files[selected] = await api('workspace/save',{...key,name:selected,text:source.value,version:files[selected].version})
    names.selectedOptions[0].textContent = option(selected)
    $('#saved').textContent = 'Saved'
    notify()
  })
  form.onsubmit = event => {
    event.preventDefault()
    const to = event.submitter?.value
    if (!to || current !== view) return
    run(async () => {
      if (dirty()) throw Error('Save the current file first')
      const note = fields.note.value.trim()
      if (working && !fields.manual.checked) await api('collect',{...key,note})
      else await api('submit',{...key,to,note,learner_authorized:fields.authorized.checked,
        path:fields.manual.checked ? fields.path.value.trim() : info?.path || ''})
      await submit()
      notify((simulated ? 'Simulated ' : 'Recorded ')+task_id+' · '+labels[to])
      window.scrollTo(0,0)
    })
  }
  if (!reviewing) return
  info = await api('review/info',key)
  if (current !== view) return
  if (!info.available) fields.manual.checked = true
  $('#reviewBody').hidden = !info.available
  $('#scope').textContent = info.names.join(' · ')
  $('#methods').hidden = !!info.review
  $('#feedback').textContent = info.review ?
    (simulated ? 'Simulation · ' : '')+(info.review.verdict === 'pass' ? 'Pass recommended' : 'Rework required')+'\n'+info.review.feedback+
    '\n'+info.review.high_risk_defects.join('\n') : ''
  render()
  for (const [id,mode] of [['ask','ai'],['export','export'],['import','import']]){
    $('#'+id).onclick = () => run(async () => {
      const result = await api('review',{...key,mode,result:mode==='import'?$('#result').value:undefined})
      if (mode === 'export') {
        $('#prompt').value = result.prompt
        $('#prompt').hidden = false
        notify('Copy the full request and check its contents before sending.')
      } else {
        await submit()
        notify('Review saved. Check the results and enter your study notes.')
      }
    })
  }
}
