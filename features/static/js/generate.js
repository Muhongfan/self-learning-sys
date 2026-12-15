import {$, api, element, notify} from './api.js'

const create = $('#create'), preview = $('#preview'), confirm = $('#confirm'), save = $('#save')
const generate = $('#create button')
let id
const titles = {reading_assignment:'阅读任务',task:'实践任务',verification:'验收标准',
  mentor:'教学指南',references:'参考资料',sections:'课程章节',purpose:'目标',steps:'步骤',
  prerequisites:'先修要求',topics:'知识点',readings:'阅读指引',lab:'实验',checks:'自检',
  evidence_guidance:'证据要求',execution_boundary:'执行边界',teach_back:'复述练习',debug_hint:'调试提示'}

function display(value){
  if (typeof value !== 'object' || value === null) return element('p', value)
  if (!Object.keys(value).length) return element('p','无')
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
  notify('正在生成并校验草稿…')
  try {
    const result = await api('generate', {topic:create.elements.topic.value.trim()})
    id = result.id
    $('#draft').replaceChildren(display(result.draft))
    preview.hidden = false
    notify('请核对草稿，保存后仍需审核。')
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
    notify('已保存待审核草稿，课程和学习进度未变。')
    window.scrollTo(0,0)
  } catch (error) { notify(error.message,true) }
  finally {
    confirm.disabled = generate.disabled = false
    save.disabled = !confirm.checked
  }
}
