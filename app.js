'use strict'
const $ = id => document.getElementById(id)
const fields = ['topic','points','channel','tone','mode']
const read = () => Object.fromEntries(fields.map(k=>[k,$(k).value]))
const lines = () => $('points').value.split('\n').map(x=>x.trim()).filter(Boolean)
const key = 'list.studio.v1'
let source = '', previous = null, busy = false
const version = () => ({text:$('draft').value,source})
function apply(v) {
  $('draft').value = v.text
  source = v.source
}
function render() {
  const text = $('draft').value
  $('count').textContent = lines().length+' / 10'
  $('size').textContent = [...text].length+' зн.'
  $('source').textContent = source || 'Ручная правка'
  $('undo').disabled = !previous || busy
  for (const k of ['txt','md','copy']) $(k).disabled = !text.trim()
  const check=$('check'), facts=lines()
  const remaining=text.split('\n').map(x=>x.trim())
  const missed=facts.filter(point=>{
    const i=remaining.findIndex(x=>x===point || x.replace(/^(?:• |\d+\. )/,'')===point)
    if(i===-1)return true
    remaining.splice(i,1)
    return false
  })
  check.classList.toggle('warn', Boolean(text && missed.length))
  check.textContent=!text?'Загрузите пример или заполните материал.':
    !facts.length?'Нет исходных строк для сравнения.':
    missed.length?'Сверьте с оригиналом · '+missed.join(' / '):
    '✓ Дословно совпали '+facts.length+' из '+facts.length+' тезисов. Проверьте новые фразы.'
}
function save() {
  render()
  try {
    localStorage.setItem(key,JSON.stringify({...read(),...version(),previous}))
    $('saved').textContent = 'Сохранено в браузере'
  } catch { $('saved').textContent='Без автосохранения' }
}
function error(message='') {
  $('error').textContent=message
  $('error').hidden=!message
}
function populate(data) {
  for(const k of fields) if(typeof data[k]==='string') $(k).value=data[k]
}
try {
  const old=JSON.parse(localStorage.getItem(key))
  if(old && typeof old.text==='string') {
    populate(old)
    apply(old)
    previous=old.previous
    $('saved').textContent='Восстановлено'
  }
} catch { $('saved').textContent='Без восстановления' }
render()
for(const k of [...fields,'draft']) $(k).oninput=()=>{error();save()}
$('demo').onclick=async()=>{
  if(($('topic').value || $('points').value) && !confirm('Заменить исходные данные примером? Текст справа останется.'))return
  try {
    const r=await fetch('/example.json')
    populate(await r.json())
    error()
    save()
  }catch{error('Запустите server.py и откройте адрес сервера.')}
}
$('reset').onclick=()=>{
  if(!confirm('Удалить материал и обе версии текста из этого браузера?'))return
  $('brief').reset()
  apply({text:'',source:''})
  previous=null
  try{localStorage.removeItem(key)}catch{}
  $('saved').textContent='Новая сессия'
  error()
  render()
}
$('undo').onclick=()=>{
  const v=version()
  apply(previous)
  previous=v
  error()
  save()
}
async function build(fail=false) {
  if(busy)return
  error()
  busy=true
  const inputs=[...fields,'make','demo','fail','reset','undo']
  for(const k of inputs) $(k).disabled=true
  $('draft').readOnly=true
  const controller=new AbortController()
  const timeout=setTimeout(()=>controller.abort(),70000)
  $('make').textContent='Готовим текст…'
  try {
    const data=read()
    if(fail)data.mode='fail'
    const response=await fetch('/api/draft',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify(data),signal:controller.signal})
    const result=await response.json()
    if(!response.ok){error(result.error || 'Ошибка сервиса.');return}
    if(!result.text?.trim() || lines().some(x=>!result.text.includes(x)))throw Error()
    previous=$('draft').value.trim()?version():null
    apply(result)
    save()
    $('draft').focus()
    $('draft').setSelectionRange(0,0)
    $('draft').scrollTop=0
  }catch{error('Не удалось получить черновик. Проверьте локальный сервер и повторите запрос. Редактор не изменён.')}
  finally{
    clearTimeout(timeout)
    busy=false
    for(const k of inputs) $(k).disabled=false
    $('draft').readOnly=false
    $('make').textContent='Собрать черновик →'
    render()
  }
}
$('brief').onsubmit=e=>{e.preventDefault();build()}
$('fail').onclick=()=>build(true)
$('copy').onclick=async()=>{
  if(!approve())return
  try{await navigator.clipboard.writeText($('draft').value);$('copy').textContent='Скопировано'}
  catch{$('draft').select();$('copy').textContent='Нажмите Ctrl+C'}
  setTimeout(()=>$('copy').textContent='Копировать',2200)
}
function approve() {
  return !$('check').classList.contains('warn') || confirm('Часть тезисов изменена. Всё равно использовать этот текст?')
}
function download(ext) {
  if(!approve())return
  const text=$('draft').value
  if(!text.trim())return
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([ext==='md'?'# '+text:text],{type:'text/plain;charset=utf-8'}))
  a.download='post.'+ext
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
for(const ext of ['txt','md']) $(ext).onclick=()=>download(ext)
