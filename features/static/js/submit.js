import {$, api, element, labels, notify} from './api.js'
const form = $('#record'), fields = form.elements
const names = $('#names'), source = $('#source')
const titles = {IN_PROGRESS:'开始学习',READY_FOR_REVIEW:'提交审核',REWORK_REQUIRED:'记录返工',PASSED:'确认通过'}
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
  return (files[name].ready ? '✓ ' : '待填写 · ')+name
}
names.onchange = () => {
  if (dirty()) {
    names.value = selected
    $('#saved').textContent = '请先保存当前文件'
  } else showFile()
}
source.oninput = () => { $('#saved').textContent = dirty() ? '未保存' : '' }

async function run(fn){
  if (busy) return
  busy = true
  $('#submit').inert = true
  notify('正在处理…')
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
  if (!same && dirty()) throw Error('进度已变化，请先复制未保存内容，再刷新页面。')
  if (!same) {
    form.reset()
    selected = files = null
    $('#editor').hidden = true
    $('#prompt').hidden = true
    $('#prompt').value = $('#result').value = ''
  }
  current = key
  $('#task').textContent = task_id ? task_id+'　·　'+labels[state.status] : '暂无待学任务'
  $('#rework').hidden = !state.rework_feedback
  $('#rework').textContent = '上次返工建议\n'+(state.rework_feedback || '')
  $('#pending').textContent = reviewing && state.submission ? '本次提交 '+state.submission : ''
  $('#work').hidden = !working
  $('#assessment').hidden = !reviewing
  $('#reviewBody').hidden = true
  $('#manual').hidden = !state.path_hint
  $('#record').hidden = !actions.length
  $('#pathLabel span').textContent = reviewing?'评审证据路径':'提交证据路径'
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
      const button = element('button',working && !manual ? '收集证据并提交审核' : titles[action])
      button.value = action
      $('#actions').append(button)
    }
  }
  fields.manual.onchange = render
  render()
  $('#prepare').onclick = () => run(async () => {
    if (dirty() && !window.confirm('重新载入会放弃当前文件未保存的修改。继续吗？')) {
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
    notify('已载入工作区。勾号表示文件已有内容，仍需评审。')
  })
  $('#write').onclick = () => run(async () => {
    files[selected] = await api('workspace/save',{...key,name:selected,text:source.value,version:files[selected].version})
    names.selectedOptions[0].textContent = option(selected)
    $('#saved').textContent = '已保存'
    notify()
  })
  form.onsubmit = event => {
    event.preventDefault()
    const to = event.submitter?.value
    if (!to || current !== key) return
    run(async () => {
      if (dirty()) throw Error('请先保存当前文件')
      const note = fields.note.value.trim()
      if (working && !fields.manual.checked) await api('collect',{...key,note})
      else await api('submit',{...key,to,note,learner_authorized:fields.authorized.checked,
        path:fields.manual.checked ? fields.path.value.trim() : info?.path || ''})
      await submit()
      notify('已记录 '+task_id+' · '+labels[to])
      window.scrollTo(0,0)
    })
  }
  if (!reviewing) return
  info = await api('review/info',key)
  if (current !== key) return
  if (!info.available) fields.manual.checked = true
  $('#reviewBody').hidden = !info.available
  $('#scope').textContent = info.names.join(' · ')
  $('#methods').hidden = !!info.review
  $('#feedback').textContent = info.review ?
    (info.review.verdict === 'pass' ? '建议通过' : '需要返工')+'\n'+info.review.feedback+
    '\n'+info.review.high_risk_defects.join('\n') : ''
  render()
  for (const [id,mode] of [['ask','ai'],['export','export'],['import','import']]){
    $('#'+id).onclick = () => run(async () => {
      const result = await api('review',{...key,mode,result:mode==='import'?$('#result').value:undefined})
      if (mode === 'export') {
        $('#prompt').value = result.prompt
        $('#prompt').hidden = false
        notify('请复制完整请求，发送前核对其中的内容。')
      } else {
        await submit()
        notify('评审已保存。请核对结果并填写学习记录。')
      }
    })
  }
}
