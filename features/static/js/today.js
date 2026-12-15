import {$, api, element, labels, notify} from './api.js'
export async function today(){
  const {state,day} = await api('today')
  $('#count').textContent = state.passed+' / '+state.total
  $('progress').max = state.total
  $('progress').value = state.passed
  $('#topic').textContent = day?.topic ?? 'No pending tasks'
  $('#week').textContent = day ? 'WEEK '+day.week+'   /   DAY '+day.day+'  · '+day.id : ''
  $('#badge').textContent = labels[state.status] || 'No tasks'
  for(const s of ['#lesson','#checks','#files']) $(s).replaceChildren()
  if (!day) return
  const titles = {learning_goals:'Learning goals',reading:'Reading materials',reading_questions:'Reading questions',implementation:'Hands-on practice',verification:'Acceptance criteria',deliverables:'Deliverables',test_command:'Test command'}
  for(const [key, value] of Object.entries(day.lesson)){
    const card = element('article',''), list = element('ul','')
    for(const line of [value].flat()) list.append(element('li',typeof line==='string'?line:JSON.stringify(line)))
    card.append(element('h2',titles[key]),list)
    $(['verification','deliverables','test_command'].includes(key)?'#checks':'#lesson').append(card)
  }
  if (!$('#lesson').childElementCount) $('#lesson').textContent='Lesson details pending'
  if (!day.materials.length) $('#files').textContent='No lab materials available'
  for(const path of day.materials){
    const b = element('button','↗ '+path.split('/').pop())
    b.onclick = async () => {
      try {
        const file = await api('materials?name='+encodeURIComponent(path))
        $('#filename').textContent = file.name
        $('#text').textContent = file.text
        $('dialog').showModal()
      } catch(e){notify(e.message,true)}
    }
    $('#files').append(b)
  }
}
