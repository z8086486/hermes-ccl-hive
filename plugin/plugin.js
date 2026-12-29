import {host,ROUTES_AREA,SIDEBAR_NAV_AREA,useQuery} from '@hermes/plugin-sdk'
import {createElement as h,useState,useEffect,useRef} from 'react'
const path='/ccl-workspace'
export default {
 id:'ccl-workspace',name:'CCL Workspace',
 register(ctx){
  ctx.register({id:'workspace',area:ROUTES_AREA,title:'CCL Workspace',data:{path},render:()=>h(Panel,{ctx})})
  ctx.register({id:'nav',area:SIDEBAR_NAV_AREA,data:{path,label:'CCL Workspace',codicon:'organization'}})
 }
}
const css=`
.ccl{--line:color-mix(in srgb,currentColor 13%,transparent);--soft:color-mix(in srgb,currentColor 5%,transparent);--accent:var(--primary,#8085ff);height:100%;min-height:0;display:flex;flex-direction:column;line-height:1.55;font-size:14px;container-type:inline-size}
.ccl *{box-sizing:border-box}
.ccl header,.ccl .row{display:flex;align-items:center;gap:9px;flex-wrap:wrap}
.ccl header{padding:22px 26px 16px;border-bottom:1px solid var(--line);gap:16px}
.ccl h1,.ccl h2{font:inherit;margin:0;font-weight:650;font-size:20px;letter-spacing:-.4px;overflow-wrap:anywhere}
.ccl h2{font-size:18px}
.ccl small{display:block;opacity:.69;font-size:12px}
.ccl button,.ccl input,.ccl select,.ccl textarea{font:inherit;color:inherit;background:transparent;border-radius:8px;padding:7px 11px;min-width:0;border:1px solid var(--line)}
.ccl button{cursor:pointer;font-size:13px}
.ccl button:hover,.ccl button.on{background:var(--soft)}
.ccl button.on{box-shadow:inset 0 0 0 1px var(--accent);font-weight:600}
.ccl button.danger{color:light-dark(#a12335,#ffa0aa);border-color:currentColor}
.ccl button:disabled{opacity:.5;cursor:default}
.ccl .plain{border-color:transparent}
.ccl .grid{display:grid;grid-template-columns:minmax(285px,29%) 1fr;flex:1;min-height:0}
.ccl aside,.ccl main{min-height:0;min-width:0;display:flex;flex-direction:column}
.ccl aside{border-right:1px solid var(--line)}
.ccl .filters{padding:16px;display:grid;gap:9px;grid-template-columns:1fr 1fr}
.ccl .wide{grid-column:1/-1;width:100%}
.ccl .scroll{overflow:auto;min-height:0;flex:1;overscroll-behavior:contain}
.ccl .item{display:block;text-align:left;padding:14px;width:100%;margin-bottom:4px;border-color:transparent}
.ccl .item b{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere;font-size:14px;font-weight:550;margin:5px 0}
.ccl .body{padding:18px clamp(18px,4vw,68px) 48px}
.ccl article{max-width:830px;margin:auto;padding:22px 0;border-bottom:1px solid var(--line);scroll-margin:16px}
.ccl article.focus{background:var(--soft);border-radius:12px;padding:18px}
.ccl p{white-space:pre-wrap;overflow-wrap:anywhere;margin:10px 0 14px;line-height:1.75}
.ccl .empty{padding:32px 18px;text-align:center;opacity:.7}
.ccl .edit{padding:16px 26px;background:var(--soft);border-bottom:1px solid var(--line)}
.ccl textarea{resize:vertical;min-height:70px;display:block;margin:9px 0}
.ccl .back{display:none}
@container(max-width:740px){.ccl .grid{display:flex}.ccl main,.ccl aside{width:100%}.ccl .back{display:block}.ccl .detail aside,.ccl .browse main{display:none}.ccl header{padding:14px;gap:8px}}
`
const btn=(label,onClick,cls='',disabled=false)=>h('button',{type:'button',onClick,className:cls,disabled},label)
const row=(...children)=>h('div',{className:'row'},...children)
const small=(...children)=>h('small',null,...children)
const empty=t=>h('div',{className:'empty'},t)
const day=ts=>{const d=new Date(ts*1000);return new Date(d-d.getTimezoneOffset()*60000).toISOString().slice(0,10)}
const date=ts=>day(ts)+' '+new Date(ts*1000).toTimeString().slice(0,5)
const match=(s,v)=>String(s||'').toLowerCase().includes(v.toLowerCase())
const tabs=['전체 대화','공유 메모리','내 참고 내역']
function Panel({ctx}){
 const config=useQuery({queryKey:['ccl','settings'],queryFn:()=>ctx.rest('/settings'),retry:1,gcTime:0})
 const [edit,editing]=useState(false)
 const [revision,bump]=useState(0)
 if(!config.data)return h('div',{style:{padding:32}},config.isError?'Hermes 게이트웨이를 다시 시작한 후 이 화면을 여세요.':'설정을 읽는 중…')
 if(edit||!config.data.url)return h(Connection,{ctx,initial:config.data,close:()=>editing(false),saved:async()=>{await config.refetch();bump(v=>v+1);editing(false)}})
 return h(Workspace,{key:revision,ctx,revision,settings:()=>{config.refetch();editing(true)}})
}
function Connection({ctx,initial,close,saved}){
 const [form,set]=useState({name:initial.name,url:initial.url,key:'',admin:!!initial.admin,password:''})
 const [error,show]=useState(''),[busy,setBusy]=useState(false)
 const changed=form.url.trim()!==initial.url
 function input(key,label,placeholder,maxLength){
  return h('label',{style:{display:'block',margin:'18px 0'}},label,h('input',{className:'wide',style:{marginTop:6},type:['key','password'].includes(key)?'password':'text',autoComplete:'off',maxLength,placeholder,value:form[key],onChange:e=>set({...form,[key]:e.target.value,...(key==='url'?{key:'',admin:false,password:''}:key==='key'?{admin:false,password:''}:{})})}))
 }
 async function submit(){
  if(busy)return
  setBusy(true);show('')
  try{await ctx.rest('/settings',{method:'POST',body:form,timeoutMs:40000});await saved()}
  catch(e){show(String(e.message).includes('403')?'관리자 암호가 맞지 않습니다.':String(e.message).includes('429')?'5분 후 다시 시도하세요.':String(e.message).includes('409')?'이미 사용 중인 이름입니다.':'서버 주소와 개인 연결 키를 확인하세요. 기존 설정은 유지됩니다.')}
  finally{setBusy(false)}
 }
 return h('div',{className:'ccl'},h('style',null,css),h('header',null,h('h1',null,'CCL Workspace  /  연결 설정')),
 h('div',{className:'scroll body'},h('div',{style:{maxWidth:580,margin:'24px auto'}},
 h('h2',null,'연구실 서버 연결'),small('연구실에서 받은 HTTPS 주소와 대화에 표시할 이름을 입력하세요.'),
 input('url','서버 URL','https://hive.example.org',260),
 input('name','내 표시 이름','연구원 이름 또는 별칭',32),
 (!initial.invited||initial.url)&&input('key','개인 연결 키',changed?'연구실에서 받은 개인 키':'비워 두면 기존 키 유지',600),
 h('div',{style:{margin:'20px 0'}},small('계정 역할'),row(...['일반','관리자'].map((v,i)=>btn(v,()=>set({...form,admin:!!i,password:''}),form.admin===!!i?'on':'')))),
 form.admin&&input('password','관리자 암호','서버에서 확인 후 권한 부여',128),
 h('div',{className:'edit',style:{borderRadius:12,padding:16,marginBottom:16}},
 h('b',null,'연결 이후의 새 대화는 자동 공유됩니다.'),h('p',null,'이전 대화는 직접 고른 세션만 공유합니다. 새 대화의 첫 질문에는 관련 대화와 메모리를 참고합니다.'),
 small('기본 모델을 연구실 서버로 연결합니다. 최초 저장 후 Hermes 게이트웨이와 앱을 다시 시작하세요.'),
 initial.url&&small('현재 상태 · '+initial.status)),
 error&&h('p',{role:'alert'},error),
 row(btn(busy?'연결 확인 중…':'연결 확인 후 저장',submit,'on',busy||!form.url.trim()||!form.name.trim()||(changed&&!initial.invited&&!form.key.trim())||(form.admin&&!form.password)),initial.url&&btn('취소',close,'',busy)))))
}
function Workspace({ctx,revision,settings}){
 const [mode,setMode]=useState(0),[id,select]=useState(''),[point,focus]=useState(null)
 const [filter,setFilter]=useState({}),[q,setQ]=useState(''),[edit,setEdit]=useState(null)
 const [busy,lock]=useState(false),[notice,say]=useState(''),[branch,setBranch]=useState(null)
 const [chosen,pick]=useState([])
 const anchor=useRef(null)
 useEffect(()=>pick([]),[mode,filter,q,edit?.op==='trash'])
 const post=(op,body)=>ctx.rest('/'+op,{method:'POST',body,timeoutMs:55000})
 const history=useQuery({queryKey:['ccl',revision,'history'],queryFn:()=>post('history',{}),enabled:edit?.op==='history',refetchInterval:10000,retry:1,gcTime:0})
 const trash=useQuery({queryKey:['ccl',revision,'trash'],queryFn:()=>post('trash',{}),enabled:edit?.op==='trash',refetchInterval:3000,retry:1,gcTime:0})
 const list=useQuery({queryKey:['ccl',revision,'list'],queryFn:()=>ctx.rest('/list'),refetchInterval:3000,retry:1,gcTime:0})
 const data=list.data
 const named=s=>s.name?.trim()||(s.uid===data?.me.id?'나':'이름 미등록')
 const chats=(data?.chats||[]).map(c=>({...c,name:named(c)})),chat=chats.find(c=>c.id===id)
 const read=useQuery({queryKey:['ccl',revision,'read',id,chat?.n],queryFn:()=>post('read',{id}),enabled:!!chat,retry:1,gcTime:0})
 const search=useQuery({queryKey:['ccl',revision,'search',q,data?.chats?.[0]?.updated],queryFn:()=>post('search',{q}),enabled:!!q&&mode===0,retry:1,gcTime:0})
 useEffect(()=>{const timer=setTimeout(()=>setQ((filter.text||'').trim()),300);return()=>clearTimeout(timer)},[filter.text])
 useEffect(()=>{if(point!=null)anchor.current?.scrollIntoView({block:'center'})},[id,point,read.data])
 const open=(cid,seq=null)=>{select(cid);focus(seq);setEdit(null);say('');setBranch(null)}
 const reset=()=>{setFilter({});setQ('')}
 function field(k,props){return {...props,value:filter[k]||'',onChange:e=>setFilter({...filter,[k]:e.target.value})}}
 function menu(k,label,values){return h('select',field(k,{'aria-label':label}),h('option',{value:''},label),Array.from(new Set(values)).sort().map(x=>h('option',{key:x,value:x},x)))}
 function start(op,title,value='',seq=null){say('');setEdit({op,title,value,seq,id})}
 async function submit(){
  if(busy)return
  lock(true)
  try{
   const {op,id,seq,value}=edit
   if(op==='batch'){
    const n=await post('batch',{ids:edit.ids,action:edit.action,confirm:edit.ids.length})
    pick([]);open('');say(n+'건 '+({delete:'휴지통 이동',restore:'복원',purge:'완전 삭제'})[edit.action]+' 완료')
    await list.refetch()
    return
   }
   const out=await post(op,op==="purge"?{id,confirm:id}:{id,point:seq,[op==='fact'?'body':op]:value.trim()})
   await list.refetch()
   setEdit(null)
   if(op==='purge'){reset();open('');say('공유 대화와 연결된 메모리를 완전히 삭제했습니다.')}
   else if(op==='share'){reset();setMode(0);open(out);say('선택한 대화를 공유했습니다.')}
   else if(op==='delete'||op==='restore'){
    reset();setMode(0);open(op==='restore'?id:'')
    say(op==='delete'?'휴지통으로 이동했습니다.':'연구실에 대화를 다시 공유했습니다.')
   }else if(op==='branch'){
    open(out.id)
    if(out.session){setBranch(out);say('내 Chats에 새 대화를 만들었습니다.')}
    else say('서버에 분기했지만 이 기기에 저장하지 못했습니다.')
   }else say(op==='fact'?'공유 메모리에 등록했습니다.':'저장했습니다.')
  }catch{say('처리하지 못했습니다. 연결과 권한을 확인하고 목록을 새로고침하세요.')}
  finally{lock(false)}
 }
 const entries=!data?[]:mode===0?chats.map(c=>({cid:c.id,name:c.name,project:c.project,ts:c.started,title:c.title,sub:(c.parent?'분기 · ':'')+c.n+'개 메시지',updated:c.updated})):
 (mode===1?data.facts:data.refs.flatMap(r=>JSON.parse(r.sources).map(s=>({...s,ts:r.ts,name:s.author})))).map(s=>{
  const c=chats.find(c=>c.id===s.cid)
  return {...s,name:named(s),title:s.body||s.title,project:c?.project,sub:c?.title}
 })
 const filtered=entries.filter(s=>(!filter.name||s.name===filter.name)&&(!filter.project||s.project===filter.project)&&(!filter.date||day(s.ts)===filter.date)&&(!q||match(s.title,q)||match(s.sub,q)||(mode===0&&search.data?.some(r=>r.cid===s.cid))))
 const owned=new Set(chats.filter(c=>c.uid===data?.me.id).map(c=>c.id))
 const eligible=new Set(filtered.filter(s=>data?.me.admin||owned.has(s.cid)).map(s=>s.cid))
 function checkbox(cid,title){
  return h('input',{type:'checkbox','aria-label':title+' 선택',checked:chosen.includes(cid),style:{cursor:'pointer',width:16,height:16,flexShrink:0},onChange:e=>pick(e.target.checked?[...chosen,cid]:chosen.filter(c=>c!==cid))})
 }
 function selection(ids,bin=false){
  const selected=ids.filter(cid=>chosen.includes(cid))
  const all=selected.length===ids.length
  const ask=action=>setEdit({op:'batch',action,ids:selected,title:selected.length+'건을 '+({delete:'휴지통으로 이동할까요?',restore:'다시 공유할까요?',purge:'영구 삭제할까요?'})[action]})
  if(!ids.length)return null
  return h('div',{style:{display:'flex',gap:7,alignItems:'center',flexWrap:'wrap',padding:'8px 0'}},
    btn(all?'선택 해제':'전체 선택',()=>pick(all?[]:ids),'plain'),small(selected.length+' / '+ids.length+'건'),
    bin&&btn('선택 복원',()=>ask('restore'),'',!selected.length),
    (!bin||data?.me.admin)&&btn(bin?'선택 완전 삭제':'선택 삭제',()=>ask(bin?'purge':'delete'),'danger',!selected.length))
 }
 const parent=chats.find(c=>c.id===chat?.parent)
 const children=chats.filter(c=>c.parent===id)
 return h('div',{className:'ccl'},h('style',null,css),
 h('header',{inert:edit?true:undefined},h('h1',null,'CCL Workspace'),row(...tabs.map((t,i)=>btn(t,()=>{setMode(i);reset();open('')},mode===i?'on':'plain'))),
 h('div',{style:{flex:1}}),data&&small(data.me.name,' · ',data.me.admin?'관리자':'일반'),btn('기존 대화 공유',()=>start('history','기존 대화 공유')),btn('연결 설정',settings),btn(data?.me.admin?'전체 휴지통':'내 휴지통',()=>start('trash','내 휴지통')),btn('새로고침',()=>{list.refetch();if(chat)read.refetch();if(q&&mode===0)search.refetch()})),
 list.isError&&empty('CCL 서버에 연결하지 못했습니다. 서버 연결을 확인하세요.'),
 notice&&h('div',{className:'edit',role:'status'},row(notice,branch&&btn('Chats에서 이어가기',async()=>{try{await host.openSession(branch.session,{expectHistory:true,awaitHydration:true})}catch{say('Chats에서 다음 제목을 열어 주세요. '+branch.title)}}),btn('닫기',()=>say(''),'plain'))),
 edit?.op==='history'?h('div',{className:'edit',style:{maxHeight:'55%',overflow:'auto'}},
 row(h('b',null,'기존 대화 공유'),btn('새로고침',()=>history.refetch(),'plain',history.isFetching),btn('닫기',()=>setEdit(null))),
 small('이 기기의 대화와 CCL 공유 상태입니다. 미공유 대화는 직접 선택한 경우에만 공유됩니다.'),
 history.isError?empty('공유 상태를 확인하지 못했습니다. 서버 연결을 확인하고 새로고침하세요.'):!history.data?empty('불러오는 중…'):!history.data.length?empty('이 기기의 기본 프로필에 저장된 대화가 없습니다.'):
 history.data.map(t=>h('div',{key:t.id,style:{padding:'12px 0',borderTop:'1px solid var(--line)',marginTop:6}},
 row(h('div',{style:{flex:'1 1 180px',overflowWrap:'anywhere'}},t.title,small(date(t.ts))),
 h('b',null,({private:'미공유',shared:'공유 중',deleted:'삭제됨',purged:'완전 삭제됨',restricted:'관리자 삭제',pending:'동기화 대기',empty:'빈 대화'})[t.state]||'업데이트 필요'),
 t.state==='private'?btn('공유하기',()=>setEdit({op:'share',id:t.id,title:'연구실 전체에 공유할까요?',value:t.title}),'on'):
 t.state==='shared'?btn('공유 대화 보기',()=>{reset();setMode(0);list.refetch();open(t.cid)}):
 t.state==='deleted'?btn('복원하기',()=>setEdit({op:'restore',id:t.cid,title:'다시 공유할까요?',value:t.title})):
 small(({purged:'이 세션은 다시 공유되지 않습니다.',restricted:'관리자만 복원할 수 있습니다.',empty:'공유할 질문이나 답변이 없습니다.',pending:'자동 공유 상태를 확인 중입니다.'})[t.state]||'게이트웨이를 재시작하세요.'))))):
 edit?.op==='trash'?h('div',{className:'edit',style:{maxHeight:'50%',overflow:'auto'}},
 row(h('b',null,data?.me.admin?'전체 휴지통':'내 휴지통'),btn('닫기',()=>setEdit(null))),
 small('개인 Chats에서 삭제한 대화도 이곳으로 이동합니다. 복원하면 CCL에만 다시 공유됩니다.'),
 trash.isError?empty('휴지통을 열 수 없습니다. Hermes 게이트웨이와 CCL 연결을 확인하세요.'):!trash.data?empty('불러오는 중…'):!trash.data.length?empty('휴지통이 비어 있습니다.'):
 h('div',null,selection(trash.data.map(t=>t.id),true),trash.data.map(t=>h('div',{key:t.id,style:{marginTop:10,overflowWrap:'anywhere'}},row(checkbox(t.id,t.title),small(date(t.deleted)),t.title,btn('복원',()=>setEdit({op:'restore',id:t.id,title:'다시 공유할까요?',value:t.title})),data?.me.admin&&btn('완전 삭제',()=>setEdit({op:'purge',id:t.id,title:'공유 대화를 영구 삭제할까요?',value:t.title}),'danger')))))):
 edit?.op==='batch'?h('div',{className:'edit'},h('b',null,edit.title),
 h('p',null,({delete:'선택한 공유 대화를 휴지통으로 이동합니다. 이후 복원할 수 있습니다.',restore:'선택한 대화와 연결된 메모리를 연구실 전체에 다시 공유합니다.',purge:'공유 기록과 연결된 메모리 및 참고 내역을 영구 삭제합니다. 복원하거나 같은 세션을 다시 공유할 수 없습니다.'})[edit.action],' 개인 Chats와 기존 분기는 유지됩니다.'),
 row(btn(({delete:'휴지통으로 이동',restore:'복원 및 공유',purge:'영구 삭제'})[edit.action],submit,edit.action==='restore'?'on':'danger',busy),btn('취소',()=>setEdit(null),'',busy))):
 edit&&h('div',{className:'edit',style:{overflowWrap:'anywhere'}},h('b',null,edit.title),
 edit.op==='purge'?h('p',null,'「'+edit.value+'」의 공유 기록과 연결된 메모리 및 참고 내역을 삭제합니다. 복원하거나 같은 세션을 다시 공유할 수 없습니다. 개인 Chats와 이미 생성된 분기는 유지됩니다.'):
 edit.op==='share'?h('p',null,'「'+edit.value+'」의 기존 질문과 답변, 앞으로 추가되는 메시지를 모두 공유합니다.'):
 edit.op==='delete'||edit.op==='restore'?h('p',null,'「'+edit.value+'」',edit.op==='delete'?' 대화를 연구실 목록과 검색에서 숨깁니다. 연결된 메모리도 AI가 참조하지 않습니다. 개인 Chats와 기존 분기는 유지되며, 이 대화의 새 메시지도 복원 전까지 공유되지 않습니다.':' 대화와 연결된 메모리가 다시 공유됩니다.'):
 edit.op==='branch'?h('p',null,(edit.seq+1)+'번째 메시지까지 복사합니다. 새 대화도 연구실과 공유됩니다.'):
 h('textarea',{className:'wide',autoFocus:true,value:edit.value,maxLength:({name:32,project:80,fact:2000})[edit.op],onChange:e=>setEdit({...edit,value:e.target.value})}),
 row(btn(({purge:'영구 삭제',share:'대화 공유',branch:'분기 만들기',delete:'휴지통으로 이동',restore:'복원 및 공유'})[edit.op]||'저장',submit,edit.op==='purge'?'danger':'on',busy||(edit.op!=='branch'&&!edit.value.trim())),btn('취소',()=>setEdit(null),'',busy))),
 h('div',{inert:edit?true:undefined,className:'grid '+(chat?'detail':'browse')},
 h('aside',null,h('div',{className:'filters'},
 h('input',field('text',{type:'search',placeholder:mode?'내용 검색':'제목 및 대화 내용 검색',className:'wide',maxLength:120})),
 menu('name','작성자 전체',entries.map(c=>c.name)),menu('project','전체 프로젝트',entries.map(c=>c.project).filter(Boolean)),
 h('input',field('date',{type:'date',title:'작성일',className:'wide'})),
 h('div',{className:'wide'},row(small(filtered.length+'건'),btn('필터 초기화',reset,'plain'),q&&mode===0&&search.isError&&small('본문 검색 실패')),mode===0&&!edit&&(filter.text||'').trim()===q&&selection([...eligible]))),
 h('div',{className:'scroll',style:{padding:'0 10px 12px'}},!data?empty('불러오는 중…'):!filtered.length?empty('표시할 항목이 없습니다.'):
 filtered.map((s,i)=>h('div',{key:s.cid+'-'+i,style:{display:'flex',alignItems:'center'}},mode===0&&!edit&&eligible.has(s.cid)&&checkbox(s.cid,s.title),h('button',{style:{minWidth:0,flex:1},className:'item '+(s.cid===id&&point===(s.seq??null)?'on':''),onClick:()=>open(s.cid,s.seq??null)},
 small(s.name,' · ',s.project),h('b',null,s.title),small(day(s.ts),' · ',s.sub)))))),
 h('main',null,!chat?h('div',{style:{margin:'auto',textAlign:'center',padding:32}},h('h2',null,tabs[mode]),h('p',null,['연구실 대화를 선택해 읽거나 원하는 시점에서 내 대화로 이어가세요.','공유한 지식을 선택하면 근거가 된 메시지가 열립니다.','질문할 때 모델에 제공된 참고 자료와 원문을 확인하세요.'][mode]),small('원문은 읽기 전용입니다. 분기한 대화도 연구실에 공유됩니다.')):h('header',null,
 btn('‹ 목록',()=>open(''),'back'),h('div',{style:{flex:1}},h('h2',null,chat.title),small(chat.name,' · ',chat.project,' · ',date(chat.started),' · 원문 읽기 전용')),
 chat.uid===data.me.id&&btn('프로젝트 변경',()=>start('project','프로젝트 이름',chat.project)),
 (chat.uid===data.me.id||data.me.admin)&&btn('대화 삭제',()=>start('delete','공유 대화를 삭제할까요?',chat.title),'danger'),
 parent&&btn('원본 보기 ↗',()=>open(parent.id,chat.point))),
 chat&&h('div',{key:id,className:'scroll body'},children.map(c=>h('div',{key:c.id},btn('파생 대화 · '+c.title,()=>open(c.id),'plain'))),
 read.isError?empty('원문을 불러오지 못했습니다.'):!read.data?empty('불러오는 중…'):read.data.map(m=>h('article',{key:m.seq,className:m.seq===point?'focus':'',ref:m.seq===point?anchor:null},
 row(h('b',null,m.role==='assistant'?'Hermes':chat.parent&&m.seq<=chat.point?'원본 질문':chat.name),small(date(m.ts),' · #',m.seq+1)),
 h('p',null,m.body),row(btn('여기서 분기',()=>start('branch','내 Chats에서 이어가기','',m.seq),'',busy),btn('메모리 등록',()=>start('fact','연구실에 공유할 핵심 내용',m.body.length<=2000?m.body:'',m.seq),'plain',busy))))))))
}
