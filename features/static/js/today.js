import {$, api, element, labels, notify} from './api.js'
export async function today(){
  const {state,day} = await api('today')
  $('#count').textContent = state.passed+' / '+state.total
  $('progress').max = state.total
  $('progress').value = state.passed
  $('#topic').textContent = day?.topic ?? '暂无待学任务'
  $('#week').textContent = day ? 'WEEK '+day.week+'   /   DAY '+day.day+'　 ·　'+day.id : ''
  $('#badge').textContent = labels[state.status] || '暂无任务'
  for(const s of ['#lesson','#checks','#files']) $(s).replaceChildren()
  if (!day) return
  const titles = {learning_goals:'学习目标',reading:'阅读材料',reading_questions:'阅读思考',implementation:'动手实践',verification:'验收标准',deliverables:'交付清单',test_command:'测试命令'}
  for(const [key, value] of Object.entries(day.lesson)){
    const card = element('article',''), list = element('ul','')
    for(const line of [value].flat()) list.append(element('li',typeof line==='string'?line:JSON.stringify(line)))
    card.append(element('h2',titles[key]),list)
    $(['verification','deliverables','test_command'].includes(key)?'#checks':'#lesson').append(card)
  }
  if (!$('#lesson').childElementCount) $('#lesson').textContent='日课详情待补充'
  if (!day.materials.length) $('#files').textContent='暂无实验材料'
  for(const path of day.materials){
    const b = element('button','↗　'+path.split('/').pop())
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
