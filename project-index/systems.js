const OWNER='BearBabyBaby-ai';
/* 功能分類與判斷用的關鍵字（程式碼裡出現兩次以上才算有這項功能） */
const CATS=[
 ['在地資料','#0a6fb3',[['美食',['美食']],['景點',['景點']],['廟宇',['廟宇']],['其他店家',['其他店家']],['行程業者',['行程業者']],['港口',['港口']],['公務單位',['公務單位']]]],
 ['潮汐天氣','#0d7d8a',[['奎壁山分海',['奎壁山']],['30天潮汐預報',['30天潮汐','潮汐預報']],['風浪天氣',['風浪']],['池西岩瀑',['池西岩瀑']]]],
 ['交通航班','#9a6700',[['航班動態',['航班']],['查機位',['查機位']],['候補資訊',['候補']],['船舶動態',['船舶']]]],
 ['地圖導航','#c2410c',[['互動地圖',['地圖']],['立體地圖',['3D']],['導航',['導航']],['路線',['路線']],['測速與科技執法',['測速']]]],
 ['活動廟宇','#b71c1c',[['月曆活動',['月曆']],['元宵資訊',['元宵']],['花火節',['花火']],['集章',['集章']],['主祀判斷',['主祀']]]],
 ['個人管理','#6b3fa0',[['重要資訊提醒',['重要資訊提醒']],['財務管理',['財務']],['機票搶票提醒',['搶票']],['特殊日期生日',['特殊日期']],['工作模式查詢',['工作模式']],['後台編修',['後台']]]]
];
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const $=id=>document.getElementById(id);

/* 不列入的程式庫 */
const SKIP=['bear-game','adsb-list','bearbabybaby-ai.github.io','repository-name'];
/* 已知系統的中文名稱；新程式庫會自動用它網頁的標題 */
const KNOWN=['bearbear','bearbao','bearbao-mini','Lantern-Festival','penghu-bear-journey','penghu-food','penghu-film'];
const NAME={'bearbear':'熊熊綜合系統','bearbao':'熊寶系統','bearbao-mini':'熊寶小資訊','lantern-festival':'2027澎湖元宵','penghu-bear-journey':'熊熊澎湖之旅','penghu-food':'澎湖資訊推薦','penghu-film':'澎湖電影場景之旅'};
/* 主網域程式庫裡的系統：資料夾、名稱 */
const INNER=[['penghu-quote','澎湖報價系統']];
const BAD=/(^|\/)(lib|libs|node_modules|tests?|assets|icons|scripts|tools|sources|docs|google-sites|build|apk|\.github|native\/www|www\/lib|leaflet|markercluster)\//i;
const CODE=/\.(html|js|cjs|mjs)$/i;
async function j(u){const r=await fetch(u);if(!r.ok)throw new Error(r.status);return r.json()}
async function t(u){try{const r=await fetch(u);return r.ok?await r.text():''}catch(e){return ''}}
const raw=(repo,br,p)=>`https://raw.githubusercontent.com/${OWNER}/${repo}/${br}/${p.split('/').map(encodeURIComponent).join('/')}`;
const count=(txt,kws)=>kws.reduce((s,k)=>s+txt.split(k).length-1,0);
/* 每次打開都直接掃描 GitHub 上各系統的程式碼 */
async function live(){
const repos=(await j(`https://api.github.com/users/${OWNER}/repos?per_page=100`)).filter(r=>!r.fork&&r.size>0&&!SKIP.includes(r.name.toLowerCase()));
 const systems=[];
 for(const r of repos){
  const br=r.default_branch;
  const tree=(await j(`https://api.github.com/repos/${OWNER}/${r.name}/git/trees/${br}?recursive=1`)).tree.filter(x=>x.type==='blob');
  const subs=[...new Set(tree.filter(x=>/^[^\/]+-app\/package\.json$/.test(x.path)).map(x=>x.path.split('/')[0]))];
  const files=tree.filter(x=>CODE.test(x.path)&&!BAD.test(x.path)&&!/\.min\.js$|(^|\/)sw\.js$/.test(x.path)&&x.size<3e6);
  const read=async list=>(await Promise.all(list.map(x=>t(raw(r.name,br,x.path))))).join('\n');
  const feats=txt=>CATS.flatMap(([,,fs])=>fs.filter(([,kw])=>count(txt,kw)>=2).map(([fn])=>fn));
  let name=NAME[r.name.toLowerCase()];
  if(!name){const idx=tree.find(x=>/(^|\/)index\.html$/.test(x.path));const h=idx?await t(raw(r.name,br,idx.path)):'';name=((h.match(/<title>([^<]+)/)||[])[1]||r.name).trim()}
  systems.push({n:name,u:r.homepage||`https://${OWNER.toLowerCase()}.github.io/${r.name}/`,f:feats(await read(files.filter(x=>!subs.some(s=>x.path.startsWith(s+'/')))))});
  for(const s of subs){
   let nm=s;try{nm=JSON.parse(await t(raw(r.name,br,s+'/package.json'))).productName||s}catch(e){}
   systems.push({n:nm,u:`https://github.com/${OWNER}/${r.name}/releases`,f:feats(await read(files.filter(x=>x.path.startsWith(s+'/'))))});
  }
 }
 /* 放在主網域程式庫裡的系統（資料夾） */
 for(const [dir,nm] of INNER){
  const br='main';
  const tree=(await j(`https://api.github.com/repos/${OWNER}/${OWNER}.github.io/git/trees/${br}?recursive=1`)).tree.filter(x=>x.type==='blob'&&x.path.startsWith(dir+'/')&&CODE.test(x.path));
  const txt=(await Promise.all(tree.map(x=>t(raw(OWNER+'.github.io',br,x.path))))).join('\n');
  systems.push({n:nm,u:`https://${OWNER.toLowerCase()}.github.io/${dir}/`,f:CATS.flatMap(([,,fs])=>fs.filter(([,kw])=>count(txt,kw)>=2).map(([fn])=>fn))});
 }
 systems.sort((a,b)=>a.n.localeCompare(b.n,'zh-Hant'));
 return systems;
}
/* GitHub 每小時只給 60 次查詢；用完時改讀最近一次掃描的結果，不會讀取失敗 */
async function load(){try{return await live()}catch(e){const r=await fetch('data.json?'+Date.now(),{cache:'no-store'});if(!r.ok)throw e;return (await r.json()).systems}}

export { CATS, load, esc };
