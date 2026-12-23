'use strict';
const get=id=>document.getElementById(id);
const records=new Map();
const fields=['mode','memo','mark1','mark2'];
const prompts={
  network:'質問と返事を一往復させよう。届かなかったら、どの地点まで確認できた？',
  control:'最初の二つの入力で出力を予想しよう。境界の値を変えても同じ動きかな？',
  digital:'先に紙の上で計算しよう。画面の結果と違ったら、どの単位から見直す？',
  media:'説明を足す前に、受け手の立場で試してみよう。どこで迷うと思う？',
  library:'元の表を残そう。条件を一つだけ変えたら、同じ結論になるかな？',
  pose:'結果を見る前に、困る誤りを一つ決めよう。その例だけを集めて確かめられる？',
  inquiry:'成功と判断する条件を先に書こう。別の人が同じ結果を出せる記録になった？',
  history:'資料から分かることと自分の推測を違う色で書こう。反例はあるかな？',
  code:'入力を先に決めて答えを手で求めよう。完成例は閉じて、新しい作品で試そう。'
};
function link(parent,url,text){
  const a=document.createElement('a');
  a.href=url;a.textContent=text;a.target='_blank';a.rel='noopener';
  get(parent).append(a,' ');
}
function paragraph(text){
  const p=document.createElement('p');
  p.textContent=text;
  get('sources').append(p);
}
function update(){
  const {mode,memo,mark1,mark2}=Object.fromEntries(fields.map(k=>[k,get(k).value]));
  records.set(get('item').value,{mode,memo,mark1,mark2});
  get('note').textContent=memo;
  const missing=[mark1,mark2].flatMap((v,i)=>v!=='2'?[i+1]:[]);
  get('feedback').textContent=mode!=='full'?'指定条件での評価は保留。未実施の操作と代替した部分を記録しよう。':
    !mark1||!mark2?'未観察の観点があります。':!memo.trim()?'点数の根拠を記録しよう。':
    (Number(mark1)+Number(mark2))+' / 4 点　'+(missing.length?'観点 '+missing.join('・')+' の根拠を補おう。':'次は別の条件でも確かめよう。');
}
async function start(){
  const res=await fetch('v1/school.json');
  if(!res.ok)throw Error(res.status);
  const data=await res.json(),rows=Object.values(data);
  for(const id of ['mark1','mark2']){
    for(const [v,label] of [['','未観察'],['0','0　根拠なし'],['1','1　一部'],['2','2　全体']])
      get(id).add(new Option(label,v));
  }
  for(const id of fields)get(id).oninput=update;
  function render(){
    const hash=location.hash.slice(1);
    const r=rows.find(x=>x.item===hash)||rows.find(x=>x.standard===hash)||rows[0];
    get('subject').value=r.standard;
    const options=rows.filter(x=>x.standard===r.standard);
    get('item').replaceChildren(...options.map((x,i)=>new Option((i+1)+'　'+x.title,x.item)));
    get('item').value=r.item;
    get('status').textContent='既存の教材を使い、項目ごとに提出物を確認する横断課題です。';
    for(const [id,value] of Object.entries({
      id:r.id+'　v'+r.version+' ／ '+r.edition+'年告示　'+r.locator,
      name:r.title,goal:r.goal,task:r.task,prompt:prompts[r.kind],condition:r.condition,
      artifact:r.artifact,first:'① '+r.criteria[0],second:'② '+r.criteria[1]
    }))get(id).textContent=value;
    get('links').replaceChildren();
    get('sources').replaceChildren();
    for(const [label,url] of r.sources)link(label==='実習の固定版'?'sources':'links',url,label);
    link('links',r.guide,'先に学ぶ　'+r.titleLesson);
    link('links',r.editor,'練習作品を開く');
    if(r.kind==='code')link('links','https://kubohiroya.github.io/turbowarp-plus-editor/editor.html?lang=ja&screen=editor','新しい作品で実装');
    link('sources',r.source,'学習指導要領');
    link('sources',r.pin,'前提単元の固定版');
    link('sources','audit.html#'+r.standard,'科目の監査結果');
    paragraph('単元の判定　前回 '+r.previous+' → 今回 '+r.decision);
    link('sources','https://github.com/kubohiroya/turbowarp-plus-curriculum/tree/'+r.baseline+'/data','前回の台帳');
    paragraph('前提単元の確認課題　'+r.practice);
    paragraph(r.evidence.length?'単元の個別根拠あり。詳細は次の記録を参照。':'単元単独の直接根拠は未確認。前提単元と追加課題を分けて採点する。');
    for(const e of r.evidence){
      link('sources',e.url,e.lesson);
      paragraph(e.reason);
    }
    paragraph('今回追加するのは上の提出物と二つの観点です。既存実習の記録で確認できる部分は再提出不要です。');
    get('sourceInfo').open=false;
    const record=records.get(r.item)||{};
    for(const id of fields)get(id).value=record[id]??'';
    update();
    document.title=r.title+'｜プラとモコの課題と評価';
  }
  get('filters').hidden=false;
  get('sheet').hidden=false;
  get('sheet').style.removeProperty('display');
  get('subject').onchange=()=>{location.hash=rows.find(r=>r.standard===get('subject').value).item};
  get('item').onchange=()=>{location.hash=get('item').value};
  window.onhashchange=render;
  get('clear').onclick=()=>{
    if(fields.some(k=>get(k).value)&&!confirm('この項目の記録を消しますか？'))return;
    records.delete(get('item').value);
    render();
  };
  get('print').onclick=()=>window.print();
  render();
}
start().catch(e=>{get('status').textContent='課題を読み込めませんでした。再読み込みしてください。';console.error(e)});
