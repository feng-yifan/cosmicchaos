/* ============ 迷乱奇境 · 机制手册 交互与数据 ============ */
(function () {
  "use strict";

  /* ---------- 数据 ---------- */
  var HEROES = [
    ["军团指挥官","Legion Commander","legion_commander"],["森海飞霞","Hoodwink","hoodwink"],["琼英碧灵","Muerta","muerta"],
    ["工程师","Techies","techies"],["凯兹","Kez","kez"],["剧毒术士","Venomancer","venomancer"],["拉尔戈","Largo","largo"],
    ["电炎绝手","Snapfire","snapfire"],["米拉娜","Mirana","mirana"],["莉娜","Lina","lina"],["水晶室女","Crystal Maiden","crystal_maiden"],
    ["火枪","Sniper","sniper"],["伐木机","Shredder","shredder"],["矮人直升机","Gyrocopter","gyrocopter"],["巨魔战将","Troll Warlord","troll_warlord"],
    ["昆卡","Kunkka","kunkka"],["黑暗贤者","Dark Seer","dark_seer"],["斧王","Axe","axe"],["虚无之灵","Void Spirit","void_spirit"],
    ["祈求者","Invoker","invoker"],["玛西","Marci","marci"],["天穹守望者","Arc Warden","arc_warden"],["戴泽","Dazzle","dazzle"],
    ["裂魂人","Spirit Breaker","spirit_breaker"],["熊战士","Ursa","ursa"],["神谕者","Oracle","oracle"],["光之守卫","Keeper of the Light","keeper_of_the_light"],
    ["风行者","Windrunner","windrunner"],["玛尔斯","Mars","mars"]
  ];

  var BOSSES = [
    {cn:"斧王 · 机械巨兽", en:"Axe — Mogul Mechanism", key:"axe", hp:40000, lvl:"—", mech:"狂战士之吼 / 战斗饥渴 / 反击螺旋 / 淘汰之刃"},
    {cn:"巫妖 · 埃斯林之构装", en:"Lich — Construct of Ethreain", key:"lich", hp:35000, lvl:"Rimes with Death", mech:"链霜、冰系 AOE 与减速"},
    {cn:"斯温 · 叛逆复制体", en:"Sven — Rogue Replica", key:"sven", hp:33000, lvl:"Clockwork Cleaver", mech:"风暴之锤 / 旋转护盾「复仇之盾」"},
    {cn:"变体精灵 · 元素拟态", en:"Morphling — Elemental Mimictron", key:"morphling", hp:30000, lvl:"Liquid Metal", mech:"8 秒内可复制约 25 位英雄技能，敏/力双形态切换"},
    {cn:"潮汐 · 玛尔雷恩造物", en:"Tidehunter — Maelrawn's Fabrication", key:"tidehunter", hp:15000, lvl:"Anchor Management", mech:"海妖外壳 / 锚击 / 毁灭"},
    {cn:"帕格纳 · 机械弥赛亚", en:"Pugna — Mechanical Messiah", key:"pugna", hp:12500, lvl:"Save Your Soul", mech:"幽冥爆轰 / 衰老 / 生命汲取 / 召唤幽冥守卫"},
    {cn:"嗜血 · 大牙托托 Mk2", en:"Life Stealer — Toothy Toothums Mk2", key:"life_stealer", hp:8500, lvl:"Devils Inside", mech:"感染 / 吸血近战"}
  ];

  var LADDER = [
    {tier:"Clown", cn:"小丑", color:"#3ee0cf", mod:"入门档，欢迎来到迷乱奇境！"},
    {tier:"Joker", cn:"王牌小丑", color:"#66d0ff", mod:"关卡结束后冷却不再刷新、神龛不回满血；敌人更强，邪异敌人更常见。"},
    {tier:"Jester", cn:"宫廷小丑", color:"#a768ff", mod:"开始出现负面邪异强化；敌人更强，邪异敌人更常见。"},
    {tier:"Harlequin", cn:"花衣小丑", color:"#ff7ab6", mod:"木偶王更强；敌人极强，邪异敌人极常见。"},
    {tier:"Puppet King", cn:"木偶王", color:"#ff9a3d", mod:"邪异敌人出现频率翻倍；敌人异常强大。"},
    {tier:"Insanity", cn:"疯魔", color:"#ff3d8b", infinite:true, mod:"每次胜利后难度无限递增，敌人强到无法理解。"}
  ];

  var EVENT_NPCS = [
    ["福图娜 Fortuna","掷骰博彩：安全领金币，或赌一把赢更多（含头奖）。"],
    ["胖胖 Tubby","变大/缩小：加最大生命减移速，或加移速减最大生命。"],
    ["基诺 Keeno","冷却缩减 ↔ 作用范围 互换。"],
    ["巴希 Bashy","玻璃大炮：高伤、低生存。"],
    ["阿斯莫德 Asmodeal","生命当铺：用一条命换强力增益。"],
    ["拉比克 Rubick","出售阿哈利姆神杖 / 卷轴。"],
    ["波戈 Pogo","卷轴商：随机强化 / 强化升级工具。"],
    ["回收商 Recycleseus","卖废品 / 回收装备。"],
    ["克伦皮 Crumpy（纪念品商）","纪念品商（crumpy_souvenir）：稀有/传奇纪念品强化、随机纪念品、以物换物。"],
    ["克伦皮 Crumpy（门奖）","通关门奖（door_prize）：免费选择一件纪念品（Choose your free souvenir）。"],
    ["纪念品商（Souvenir Dealer）","纪念品商单位（souvenir_dealer）：显示名疑与 Crumpy 同源，具体功能待核实（存疑）。"],
    ["希夫提 Shifty","强化铁匠：寄存物品，取回附带强化。"],
    ["史密提 Smitty","强化调音师：统一改为作用于同一技能/纪念品。"],
    ["复制哥 Ditto","复制已有的某个强化。"],
    ["扎皮 Zappy","电气类强化奖励。"],
    ["斯普拉希 Splashy","水花类强化（三维互换等）。"],
    ["杜奇 Doozy","各种强化奖励。"],
    ["蛋蛋 Eggmund","任务型 NPC。"],
    ["自动机刚背","商店老板。"],
    ["占卜师 Oracle","塔罗牌事件（22 张大阿卡纳）。"]
  ];

  var TAROT = [
    ["愚者","The Fool"],["魔术师","The Magician"],["女祭司","High Priestess"],["女皇","The Empress"],
    ["皇帝","The Emperor"],["教皇","The Hierophant"],["恋人","The Lovers"],["战车","The Chariot"],
    ["力量","Strength"],["隐者","The Hermit"],["命运之轮","Wheel of Fortune"],["正义","Justice"],
    ["倒吊人","The Hanged Man"],["死神","Death"],["节制","Temperance"],["恶魔","The Devil"],
    ["高塔","The Tower"],["星星","The Star"],["月亮","The Moon"],["太阳","The Sun"],
    ["审判","Judgement"],["世界","The World"]
  ];

  /* ---------- 工具 ---------- */
  function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
  /* 英文（含拉丁字母且无中文）→ 视为未本地化，前端统一追加「（未本地化）」标记 */
  function isEnglishText(s){return /[A-Za-z]/.test(String(s==null?"":s)) && !/[\u4e00-\u9fff]/.test(String(s==null?"":s));}
  function unlocMark(s){var t=esc(s); return isEnglishText(s)?(t+'<span class="aug-unloc">（未本地化）</span>'):t;}
  /* 是否为本模式 29 名可选英雄（隐藏 slark 不计入） */
  function isSelectableHero(hk){ return !!hk && HEROES.some(function(h){return h[2]===hk;}); }

  function augKind(a){return a.kind||(a.pct?"pct_reduce":"flat");}
  function augSuffix(a){var k=augKind(a); if(k==="pct_reduce")return "（百分比降低）"; if(k==="pct")return "（百分比）"; return "（数值）";}
  function augLabel(a){var l=(a.label||a.field||a.name||"强化"); return l+augSuffix(a);}
  function augLabelHtml(a){var raw=(a.label||a.field||a.name||"强化"); return unlocMark(raw)+esc(augSuffix(a));}
  function augVal(a,j){var v=(a.v||[])[j]; if(v==null||v===""){return "—";} var k=augKind(a); if(k==="pct_reduce"){ var n=Number(v); if(!isFinite(n)||n===0)return "0"; return (n<0?String(n):"-"+n)+"%"; } if(k==="pct"){ if(v===0||v==="0")return "0"; return v+"%"; } return String(v);}
  function augValJoin(a){var v=a.v||[]; return v.map(function(x,i){return augVal(a,i);}).join(" / ");}
  /* 池（来源）中文标签：Shard/Scepter/Item/Eldritch/EventNPC；无 pool 用统一兜底「常规强化」 */
  var POOL_ZH={Shard:"碎片强化",Scepter:"神杖强化",Eldritch:"邪异强化",Item:"装备强化",EventNPC:"事件NPC强化"};
  function poolInfo(pool){
    if(pool==null||pool==="") return {label:"常规强化",fallback:true};
    var zh=POOL_ZH[pool];
    if(zh) return {label:zh,fallback:false};
    return {label:String(pool),fallback:false,raw:true}; /* 取不到的池标签保留原文 */
  }
  function poolChip(pool){
    var info=poolInfo(pool);
    var cls="aug-pool"+(info.fallback?" aug-pool--fallback":"");
    var title=info.fallback?"无特定池标签（常规技能 / 纪念品强化）":("池（来源）："+info.label);
    return '<span class="'+cls+'" title="'+esc(title)+'">'+esc(info.label)+'</span>';
  }
  /* ---------- 强化卡（一条强化=一张卡，卡内多行效果） ---------- */
  function augEffectRow(e){
    return '<div class="aug-row"><span class="aug-label">'+augLabelHtml(e)+'</span><span class="aug-v">'+esc(augValJoin(e))+'</span></div>';
  }
  /* 多目标卡的 effect 带 target：在技能上下文中只显示属于该技能的效果 */
  function augCardEffectsForSkill(card, abilityId){
    var all=(card&&card.effects)||[];
    var effs=all.filter(function(e){return !e.target||e.target===abilityId;});
    return effs.length?effs:all;
  }
  function augCardHtml(card, opts){
    opts=opts||{};
    var name=(card&&(card.name||card.key))||"强化";
    var pool=poolChip(card?card.pool:null);
    var effs=opts.effects||(card&&card.effects)||[];
    var rows=effs.map(augEffectRow).join("");
    var desc=(card&&card.desc&&!opts.noDesc)?'<p class="aug-desc">'+esc(card.desc)+'</p>':'';
    /* 无 AbilityValues / effects 的卡（如邪异装备强化）：显示占位说明，不渲染空表 */
    var emptyNote=(rows?'':'<p class="aug-empty">无具体数值（仅机制/描述）</p>');
    return '<div class="aug-card'+(opts.compact?' aug-card--compact':'')+'">'+
      '<div class="aug-card-head"><b class="aug-name" title="名称按效果整理，非官方词缀名">'+unlocMark(name)+'</b>'+pool+'</div>'+
      desc+
      (rows?'<div class="aug-rows">'+rows+'</div>':emptyNote)+
    '</div>';
  }
  function augCardsHtml(cards, opts){
    if(!cards||!cards.length) return "";
    return '<div class="aug-cards">'+cards.map(function(c){return augCardHtml(c,opts);}).join("")+'</div>';
  }
  function hashHue(str){var h=0;for(var i=0;i<str.length;i++){h=str.charCodeAt(i)+((h<<5)-h);}return Math.abs(h)%360;}
  function avatarStyle(en){var h=hashHue(en);return "background:linear-gradient(135deg,hsl("+h+",70%,55%),hsl("+((h+60)%360)+",70%,45%))";}

  /* ---------- 渲染英雄 ---------- */
  function renderHeroes(){
    var wrap=document.getElementById("heroGrid"); if(!wrap) return;
    function chip(zh,en,key,hidden){
      return '<div class="hero-chip" data-key="'+key+'" role="button" tabindex="0">'+
        '<div class="avatar" style="'+avatarStyle(en)+'"><span class="av-l">'+esc(en[0])+'</span>'+
        '<img src="assets/heroes/'+key+'.png" alt="" loading="lazy" onerror="this.remove()"></div>'+
        '<div><b>'+esc(zh)+'</b><span>'+esc(en)+'</span></div>'+(hidden?'<span class="hidden-tag">隐藏</span>':'')+'</div>';
    }
    var html=HEROES.map(function(h){return chip(h[0],h[1],h[2],false);}).join("");
    html+=chip("斯拉克","Slark","slark",true);
    wrap.innerHTML=html;
    wrap.querySelectorAll(".hero-chip").forEach(function(el){
      var open=function(){openHero(el.getAttribute("data-key"));};
      el.addEventListener("click",open);
      el.addEventListener("keydown",function(e){if(e.key==="Enter"||e.key===" "){e.preventDefault();open();}});
    });
  }

  /* ---------- 渲染 Boss ---------- */
  function renderBosses(){
    var wrap=document.getElementById("bossGrid"); if(!wrap) return;
    var max=40000;
    wrap.innerHTML=BOSSES.map(function(b){
      var pct=Math.max(12,Math.round(b.hp/max*100));
      return '<div class="boss-card"><h4><span class="boss-name"><img class="boss-ico" src="assets/bosses/'+b.key+'.png" alt="" loading="lazy" onerror="this.remove()">'+esc(b.cn)+'</span><small>'+b.hp.toLocaleString()+' HP</small></h4>'+
        '<div class="hp"><i style="width:'+pct+'%"></i></div>'+
        '<div class="lvl">🎭 '+esc(b.lvl)+'</div>'+
        '<p>'+esc(b.mech)+'</p></div>';
    }).join("");
  }

  /* ---------- 渲染难度 ---------- */
  function renderLadder(){
    var wrap=document.getElementById("ladder"); if(!wrap) return;
    var n=0; /* 固定可选档序号：仅 5 档递增，Insanity 不计入固定档 */
    wrap.innerHTML=LADDER.map(function(r){
      var badge;
      if(r.infinite){
        /* Insanity 是无尽模式，不当作固定第 6 档；显示「疯魔：N 级 / 无尽」 */
        badge='<b>∞ · '+esc(r.cn)+'</b><span>'+esc(r.tier)+'</span>';
      }else{
        n++;
        badge='<b>'+n+' · '+esc(r.cn)+'</b><span>'+esc(r.tier)+'</span>';
      }
      var cls='rung'+(r.infinite?' rung--infinite':'');
      return '<div class="'+cls+'" style="--accent:'+r.color+'">'+
        '<div class="tier">'+badge+'</div>'+
        '<p class="mod">'+(r.infinite?'<b>疯魔：N 级 / 无尽</b> · ':'')+esc(r.mod)+'</p></div>';
    }).join("");
  }

  /* ---------- 渲染事件 NPC ---------- */
  function renderEventNpcs(){
    var wrap=document.getElementById("eventNpcGrid"); if(!wrap) return;
    wrap.innerHTML=EVENT_NPCS.map(function(n){
      return '<div class="npc"><b>'+esc(n[0])+'</b><p>'+esc(n[1])+'</p></div>';
    }).join("");
  }

  /* ---------- 渲染强化图鉴（装备强化 + 事件NPC强化） ---------- */
  function renderAugments(){
    var A=window.AUGMENT_DATA||{};
    var itemsWrap=document.getElementById("augItems");
    if(itemsWrap){
      var items=A.items||[];
      if(!items.length){itemsWrap.innerHTML='<div class="empty">暂无装备强化数据。</div>';}
      else itemsWrap.innerHTML=items.map(function(it){return augCardHtml(it);}).join("");
    }
    var npcWrap=document.getElementById("augEventNpc");
    if(npcWrap){
      var npcs=A.eventNpcs||[];
      if(!npcs.length){npcWrap.innerHTML='<div class="empty">暂无事件NPC强化数据。</div>';}
      else npcWrap.innerHTML=npcs.map(function(n){
        var desc=n.desc;
        if(!desc && n.values){
          desc=Object.keys(n.values).map(function(k){return k+"："+n.values[k].join("/");}).join("；");
        }
        return '<div class="aug-card">'+
          '<div class="aug-card-head"><b class="aug-name" title="名称按效果整理，非官方词缀名">'+esc(n.name||n.key||"—")+'</b>'+poolChip("EventNPC")+'</div>'+
          (desc?'<p class="aug-desc">'+esc(desc)+'</p>':'')+
          '</div>';
      }).join("");
    }
  }

  /* ---------- 渲染塔罗 ---------- */
  function renderTarot(){
    var wrap=document.getElementById("tarotGrid"); if(!wrap) return;
    var data=(typeof window!=="undefined"&&window.TAROT_DATA)?window.TAROT_DATA:null;
    if(data&&data.length){
      wrap.innerHTML=data.map(function(t){
        var eff=(t.hasEffect&&t.effect)
          ? '<div class="t-eff"'+(/X/.test(t.effect)?' title="X = 运行时/场景按实际结算的取值（非固定数值）"':'')+'>'+esc(t.effect)+'</div>'
          : '<div class="t-eff t-eff-missing">效果数据缺失（游戏文本未提供）</div>';
        return '<div class="tarot"><div class="tn">'+esc(t.zh)+'</div><div class="te">'+esc(t.en)+'</div>'+eff+'</div>';
      }).join("");
      return;
    }
    /* 回退：无 TAROT_DATA 时用内置名称列表 */
    wrap.innerHTML=TAROT.map(function(t){
      return '<div class="tarot"><div class="tn">'+esc(t[0])+'</div><div class="te">'+esc(t[1])+'</div></div>';
    }).join("");
  }

  /* ---------- 敌人图鉴（可筛选 · 详情弹窗） ---------- */
  var ENEMY_CATS=["首领","精英","小兵","机关","召唤物","事件NPC"];
  var ENEMY_EMOJI={"首领":"🎭","精英":"💀","小兵":"🤡","机关":"📦","召唤物":"🌀","事件NPC":"🎟️"};
  var enemyState={q:"",open:{}};

  function enemyEmoji(cat){return ENEMY_EMOJI[cat]||"❓";}
  /* 分类徽章：分类是启发式推断，徽章统一带「· 推断」并提供命中规则提示 */
  function enemyBadge(e){
    var tip="分类为按 key/血量/字段启发式推断，非游戏官方字段"+(e.catRule?"（依据："+e.catRule+"）":"");
    return '<span class="e-badge" data-cat="'+esc(e.cat)+'" title="'+esc(tip)+'">'+esc(e.cat)+' · 推断</span>';
  }

  /* 按分类分组的可折叠手风琴：搜索时过滤并自动展开命中分组 */
  function renderEnemyAccordion(){
    var data=(window.ENEMY_DATA||[]);
    var wrap=document.getElementById("enemyAccordion"); if(!wrap) return;
    var count=document.getElementById("enemyCount");
    var q=enemyState.q.trim().toLowerCase();

    if(!data.length){
      wrap.innerHTML='<div class="empty">暂无敌人数据。</div>';
      if(count) count.textContent="共 0 个单位";
      return;
    }

    /* 分组：按 ENEMY_CATS 顺序（数据中出现的分类），未知分类追加在后 */
    var byCat={};
    data.forEach(function(e){(byCat[e.cat]=byCat[e.cat]||[]).push(e);});
    var cats=ENEMY_CATS.filter(function(c){return byCat[c]&&byCat[c].length;});
    Object.keys(byCat).forEach(function(c){if(cats.indexOf(c)<0) cats.push(c);});

    function match(e){
      if(!q) return true;
      var abis=(e.abilities||[]).map(function(a){return a.n;}).join(" ");
      var hay=(e.n+" "+(e.key||"")+" "+(e.cat||"")+" "+abis).toLowerCase();
      return hay.indexOf(q)>=0;
    }

    function cardHtml(e){
      var ico=e.icon
        ? '<img class="e-ico" src="'+esc(e.icon)+'" alt="" loading="lazy" onerror="this.remove()">'
        : '<div class="e-ico e-ico-ph" data-cat="'+esc(e.cat)+'">'+esc(enemyEmoji(e.cat))+'</div>';
      var hptxt=(e.hp==null||e.hp==="")?"HP —":"HP "+Number(e.hp).toLocaleString();
      var atk=e.noAttack?' · <span class="e-noatk">无普攻</span>':'';
      return '<article class="enemy-card" data-key="'+esc(e.key)+'" role="button" tabindex="0">'+
        ico+
        '<div class="e-body"><h4 title="'+esc(e.n)+'">'+esc(e.n)+'</h4>'+
          enemyBadge(e)+
          '<div class="e-hp">'+hptxt+atk+'</div>'+
        '</div></article>';
    }

    var hitTotal=0;
    var html=cats.map(function(cat){
      var all=byCat[cat];
      var items=q?all.filter(match):all;
      if(q){hitTotal+=items.length; if(!items.length) return "";}
      var open=q?true:!!enemyState.open[cat];
      return '<section class="acc-item'+(open?" open":"")+'" data-cat="'+esc(cat)+'">'+
        '<button class="acc-head" type="button" aria-expanded="'+(open?"true":"false")+'">'+
          '<span class="acc-emoji">'+esc(enemyEmoji(cat))+'</span>'+
          '<span class="acc-title">'+esc(cat)+'</span>'+
          '<span class="acc-count">'+items.length+'</span>'+
          '<span class="acc-arrow">▸</span>'+
        '</button>'+
        '<div class="acc-body"><div class="enemy-grid">'+items.map(cardHtml).join("")+'</div></div>'+
      '</section>';
    }).join("");

    wrap.innerHTML=html || '<div class="empty">没有匹配的敌人，换个关键词试试。</div>';

    wrap.querySelectorAll(".acc-head").forEach(function(btn){
      btn.addEventListener("click",function(){
        var sec=btn.parentNode;
        var openNow=!sec.classList.contains("open");
        sec.classList.toggle("open",openNow);
        btn.setAttribute("aria-expanded",openNow?"true":"false");
        enemyState.open[sec.getAttribute("data-cat")]=openNow;
      });
    });
    wrap.querySelectorAll(".enemy-card").forEach(function(el){
      var open=function(){openEnemy(el.getAttribute("data-key"));};
      el.addEventListener("click",open);
      el.addEventListener("keydown",function(ev){if(ev.key==="Enter"||ev.key===" "){ev.preventDefault();open();}});
    });

    if(count){
      if(q) count.textContent="命中 "+hitTotal+" / 共 "+data.length+" 个单位";
      else count.textContent="共 "+data.length+" 个单位";
    }
  }

  function findEnemy(key){
    var data=window.ENEMY_DATA||[];
    for(var i=0;i<data.length;i++){if(data[i].key===key) return data[i];}
    return null;
  }

  /* 聚光灯技能数按数据实际派生（避免硬编码漂移） */
  function updateBossSpotlight(){
    var el=document.getElementById("cogSkillCount"); if(!el) return;
    var e=findEnemy("npc_dota_boss_cogliacci");
    if(e && e.abilities) el.textContent=String(e.abilities.length);
  }

  function openEnemy(key){
    var m=document.getElementById("enemyModal"); if(!m) return;
    var e=findEnemy(key); if(!e) return;
    var ico=e.icon
      ? '<img class="em-ico" src="'+esc(e.icon)+'" alt="" onerror="this.remove()">'
      : '<div class="em-ico em-ico-ph" data-cat="'+esc(e.cat)+'">'+esc(enemyEmoji(e.cat))+'</div>';
    function stat(k,v){return '<div class="em-stat"><span class="em-k">'+k+'</span><span class="em-v">'+v+'</span></div>';}
    var dmg=(e.dmgMin==null&&e.dmgMax==null)?"—":(esc(e.dmgMin)+" – "+esc(e.dmgMax));
    var atkTxt=e.noAttack?'<span class="em-noatk">无普攻</span>':dmg;
    var stats=stat("生命", e.hp==null?"—":Number(e.hp).toLocaleString())+
      stat("攻击", atkTxt)+
      stat("护甲", e.armor==null?"—":esc(e.armor))+
      stat("魔法抗性", e.mr==null?"—":esc(e.mr)+"%")+
      stat("移速", e.ms==null?"—":esc(e.ms))+
      stat("攻击距离", e.rng==null?"—":esc(e.rng))+
      stat("等级", e.level==null?"—":esc(e.level));
    var abis=(e.abilities||[]);
    var absHtml=abis.length
      ? '<div class="hm-abis">'+abis.map(function(a){
          return buildAbilityCard(a,{hero:false,escDesc:true,emptyText:"无可用数值"});
        }).join("")+'</div>'
      : '<p class="em-empty">无</p>';
    var desc=e.desc?'<p class="em-desc">'+esc(e.desc)+'</p>':"";
    m.innerHTML='<div class="modal-card" role="dialog" aria-modal="true">'+
      '<button class="modal-close" id="emClose" aria-label="关闭">✕</button>'+
      '<div class="em-head"><div class="em-icowrap">'+ico+'</div>'+
        '<div><h3>'+esc(e.n)+'</h3>'+enemyBadge(e)+'</div></div>'+
      desc+
      '<div class="em-stats">'+stats+'</div>'+
      '<div class="em-abi-block"><div class="rp-title">技能</div>'+absHtml+'</div>'+
      '</div>';
    m.hidden=false; document.body.classList.add("modal-open");
    var c=document.getElementById("emClose"); if(c) c.addEventListener("click",closeEnemy);
  }

  function closeEnemy(){var m=document.getElementById("enemyModal"); if(m) m.hidden=true; document.body.classList.remove("modal-open");}

  function setupEnemyModal(){
    var m=document.getElementById("enemyModal"); if(!m) return;
    m.addEventListener("click",function(e){ if(e.target===m) closeEnemy(); });
    document.addEventListener("keydown",function(e){
      if(e.key==="Escape"){
        closeEnemy();
        var hm=document.getElementById("heroModal"); if(hm && !hm.hidden) closeHero();
      }
    });
  }

  function setupEnemyControls(){
    var search=document.getElementById("enemySearch");
    if(search){search.addEventListener("input",function(){enemyState.q=search.value;renderEnemyAccordion();});}
  }

  /* ---------- 渲染纪念品（可筛选） ---------- */
  var relicState={q:"",inc:[],exc:[],hideDisabled:false};
  var itemState={q:"",view:"hero",heroKey:null,filter:"all",showUnverified:false};
  function relicAccent(cost){return {"5200":"#ffcf6b","4400":"#ff3d8b","4000":"#a768ff","3600":"#3ee0cf"}[cost]||"#3ee0cf";}

  function allTags(data){
    var set={};
    data.forEach(function(r){r.tags.forEach(function(t){set[t]=(set[t]||0)+1;});});
    return Object.keys(set).sort(function(a,b){return set[b]-set[a];});
  }

  function renderTagFilters(data){
    var wrap=document.getElementById("tagFilters"); if(!wrap) return;
    var tags=allTags(data);
    var html='<button class="tf tf-reset" data-reset="1">✕ 清除筛选</button>';
    html+=tags.map(function(t){
      var inc=relicState.inc.indexOf(t)>=0, exc=relicState.exc.indexOf(t)>=0;
      var cls="tf"+(inc?" inc":exc?" exc":"");
      var mark=inc?" ✓":(exc?" ✕":"");
      return '<button class="'+cls+'" data-tag="'+esc(t)+'" title="单击=包含，再点=排除，三点=清除">'+esc(t)+mark+'</button>';
    }).join("");
    wrap.innerHTML=html;
    wrap.querySelectorAll(".tf").forEach(function(btn){
      btn.addEventListener("click",function(){
        if(btn.getAttribute("data-reset")){relicState.inc=[];relicState.exc=[];renderTagFilters(data);renderRelics();return;}
        var t=btn.getAttribute("data-tag");
        var i=relicState.inc.indexOf(t), e=relicState.exc.indexOf(t);
        if(i>=0){relicState.inc.splice(i,1);relicState.exc.push(t);}      // 包含 -> 排除
        else if(e>=0){relicState.exc.splice(e,1);}                         // 排除 -> 清除
        else{relicState.inc.push(t);}                                      // 清除 -> 包含
        renderTagFilters(data); renderRelics();
      });
    });
  }

  function renderRelics(){
    var data=window.RELIC_DATA||[];
    var grid=document.getElementById("relicGrid");
    var empty=document.getElementById("relicEmpty");
    var count=document.getElementById("relicCount");
    if(!grid) return;
    var q=relicState.q.trim().toLowerCase();
    var list=data.filter(function(r){
      if(relicState.hideDisabled && r.disabled) return false;
      if(relicState.inc.length && !relicState.inc.every(function(t){return r.tags.indexOf(t)>=0;})) return false;
      if(relicState.exc.length && relicState.exc.some(function(t){return r.tags.indexOf(t)>=0;})) return false;
      if(q){
        var hay=(r.zh+" "+r.en+" "+(r.desc||"")+" "+r.tags.join(" ")).toLowerCase();
        if(hay.indexOf(q)<0) return false;
      }
      return true;
    });
    if(count) count.textContent="显示 "+list.length+" / "+data.length+" 件纪念品";
    if(empty) empty.hidden=list.length>0;
    grid.innerHTML=list.map(function(r){
      var chips=(r.tags||[]).slice(0,3).map(function(t){
        if(t==="英雄限定" && r.hardHero) return '<span class="rtag">英雄限定：'+esc(r.hardHero)+'</span>';
        return '<span class="rtag">'+esc(t)+'</span>';
      }).join("");
      return '<article class="relic" data-key="'+esc(r.k)+'" style="--accent:'+relicAccent(r.cost)+'">'+
        (r.disabled?'<span class="disabled-badge">已禁用</span>':'')+
        (r.relicHero&&!isSelectableHero(r.relicHero)?'<span class="warn-badge" title="绑定英雄（'+(r.hardHero||r.relicHero)+'）不在本模式可选名单，存疑/可能残留">⚠ 绑定不可选英雄</span>':'')+
        '<div class="relic-head">'+
          '<div class="relic-ico-wrap"><img class="relic-ico" src="'+esc(r.icon||"")+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'"></div>'+
          '<div class="relic-titlewrap"><h4>'+esc(r.zh)+(r.en?'<small>'+esc(r.en)+'</small>':'')+'</h4>'+
            '<div class="relic-tags">'+chips+'</div>'+
          '</div>'+
          '<span class="cost" data-tier="'+esc(r.cost)+'">'+(r.cost?("¥"+r.cost):"—")+'</span>'+
        '</div>'+
        '<p class="relic-desc">'+esc(r.desc||"（暂无描述）")+'</p>'+
        '</article>';
    }).join("");
    grid.querySelectorAll(".relic").forEach(function(el){
      el.addEventListener("click",function(){openRelic(el.getAttribute("data-key"));});
    });
  }

  /* 纪念品结构化弹窗 */
  function openRelic(key){
    var list=window.RELIC_DATA||[], r=null;
    for(var i=0;i<list.length;i++){ if(list[i].k===key){ r=list[i]; break; } }
    var m=document.getElementById("relicModal"); if(!m||!r) return;
    var tagChips=(r.tags||[]).map(function(t){return '<span class="rtag">'+esc(t)+'</span>';}).join("");
    var head='<div class="rm-head">'+
      '<div class="rm-icowrap"><img class="rm-ico" src="'+esc(r.icon||"")+'" alt="" onerror="this.style.visibility=\'hidden\'"></div>'+
      '<div class="rm-title"><h3>'+esc(r.zh)+(r.en?'<span class="rm-en">'+esc(r.en)+'</span>':'')+'</h3>'+
        '<div class="rm-meta"><span class="cost" data-tier="'+esc(r.cost)+'">'+(r.cost?("¥"+r.cost):"—")+'</span>'+
        '<div class="relic-tags">'+tagChips+'</div></div></div></div>';
    var effect='<div class="modal-sec"><div class="modal-sec-title">基础效果</div>'+
      '<p class="modal-text">'+esc(r.desc||"（暂无描述）")+'</p></div>';
    var params=(r.params||[]);
    var baseVal=params.length
      ? '<div class="kv">'+params.map(function(p){
          return '<div class="kv-row"><span class="kv-k">'+esc(p.l||p.k||"数值")+'</span><span class="kv-v">'+esc(p.v)+'</span></div>';
        }).join("")+'</div>'
      : '<p class="modal-empty">无</p>';
    var base='<div class="modal-sec"><div class="modal-sec-title">基础数值</div>'+baseVal+'</div>';
    var sv=(window.AUGMENT_DATA&&window.AUGMENT_DATA.souvenirs)?window.AUGMENT_DATA.souvenirs[r.k]:null;
    var cards=(sv&&sv.cards)||[];
    var augs=(sv&&sv.augments)||[];
    var augHtml;
    if(cards.length){
      /* 按卡分组：每张卡一个小标题，下面为该卡的多行 effect（项目/1级/2级/3级/4级）*/
      augHtml=cards.map(function(c){
        var pool=poolChip(c.pool);
        var effs=(c.effects||[]);
        var rows=effs.map(function(e){
          return '<tr><td class="augtable-k">'+augLabelHtml(e)+'</td>'+
            [0,1,2,3].map(function(j){return '<td>'+esc(augVal(e,j))+'</td>';}).join("")+'</tr>';
        }).join("");
        var body=effs.length
          ? '<table class="augtable"><thead><tr><th>项目</th><th>1级</th><th>2级</th><th>3级</th><th>4级</th></tr></thead><tbody>'+rows+'</tbody></table>'
          : '<p class="aug-empty">无具体数值（仅机制/描述）</p>';
        return '<div class="aug-cardgroup">'+
          '<div class="aug-cardgroup-title" title="名称按效果整理，非官方词缀名">'+unlocMark(c.name||c.key||"强化")+pool+'</div>'+
          body+
        '</div>';
      }).join("");
    } else if(augs.length){
      augHtml='<table class="augtable"><thead><tr><th>项目</th><th>1级</th><th>2级</th><th>3级</th><th>4级</th></tr></thead><tbody>'+
          augs.map(function(a){
            return '<tr><td class="augtable-k">'+augLabelHtml(a)+'</td>'+
              [0,1,2,3].map(function(j){return '<td>'+esc(augVal(a,j))+'</td>';}).join("")+'</tr>';
          }).join("")+'</tbody></table>';
    } else {
      augHtml='<p class="modal-empty">无强化条目</p>';
    }
    var augSec='<div class="modal-sec"><div class="modal-sec-title">升级（纪念品强化 1–4 级）</div>'+augHtml+'<p class="aug-note">※ 四个数值依次为强化 1/2/3/4 级；0 表示该级不生效；「百分比」按比例增减、「百分比降低」为按比例降低。卡名按效果字段整理，非游戏官方词缀名。</p></div>';
    var bindParts='';
    if(r.relicHero){
      /* 硬绑定：来自真实字段 RelicHero，不是描述推断 */
      bindParts+='<p class="modal-related">英雄绑定（RelicHero）：<b>'+esc(r.hardHero||r.hero||r.relicHero)+'</b>';
      if(!isSelectableHero(r.relicHero)) bindParts+=' <span class="warn-bind">⚠ 绑定到本模式不可选英雄，存疑（可能为旧框架残留）</span>';
      bindParts+='</p>';
    }else if(r.bindHero){
      bindParts+='<p class="modal-related">相关（推断，据描述，非游戏硬绑定）：<b>'+esc(r.bindHeroZh||r.hero||r.bindHero)+'</b></p>';
    }
    var src='<div class="modal-sec"><div class="modal-sec-title">来源</div><p class="modal-text">门奖 / Crumpy（纪念品商人）/ 限时特惠 / 英雄纪念品池 获得（非购买、非中立怪掉落）</p>'+bindParts+'</div>';
    m.innerHTML='<div class="modal-card" role="dialog" aria-modal="true">'+
      '<button class="modal-close" id="relicClose" aria-label="关闭">✕</button>'+
      head+effect+base+augSec+src+'</div>';
    m.hidden=false; document.body.classList.add("modal-open");
    var c=document.getElementById("relicClose"); if(c) c.addEventListener("click",closeRelic);
  }
  function closeRelic(){var m=document.getElementById("relicModal"); if(m) m.hidden=true; if(!anyModalVisible()) document.body.classList.remove("modal-open");}
  function anyModalVisible(){
    var ids=["enemyModal","heroModal","relicModal","itemModal"];
    for(var i=0;i<ids.length;i++){var el=document.getElementById(ids[i]); if(el&&!el.hidden) return true;}
    return false;
  }
  function setupRelicModal(){
    var m=document.getElementById("relicModal"); if(!m) return;
    m.addEventListener("click",function(e){ if(e.target===m) closeRelic(); });
    document.addEventListener("keydown",function(e){ if(e.key==="Escape") closeRelic(); });
  }

  /* ---------- 装备图鉴（英雄物品池模型） ---------- */
  function itemIndex(){ var m={}; (window.ITEM_DATA||[]).forEach(function(it){m[it.key]=it;}); return m; }
  function relicIndex(){ var m={}; (window.RELIC_DATA||[]).forEach(function(r){m[r.k]=r;}); return m; }
  function relicFromPoolKey(raw){ return String(raw||"").replace(/^item_dark_carnival_relic_/,""); }

  var SOURCE_CLASS={
    "英雄商店候选":"hero",
    "限时特惠（全英雄）":"limited",
    "可合成":"recipe",
    "标准商店":"std",
    "未验证":"unverified"
  };
  function sourceBadges(it){
    var srcs=(it.sources||[]).slice();
    if(it.unverified && srcs.indexOf("未验证")<0) srcs.push("未验证");
    if(!srcs.length) return "";
    return srcs.map(function(s){
      var cls=SOURCE_CLASS[s]||"std";
      var label=s;
      if(s==="英雄商店候选"){ var n=(it.heroPool||[]).length; if(n) label="英雄商店候选 ×"+n; }
      return '<span class="src-badge" data-src="'+esc(cls)+'">'+esc(label)+'</span>';
    }).join("");
  }

  function itemCard(it){
    var cat=it.category||"";
    var srcs2=it.sources||[];
    var showCat=cat && !(cat==="可合成" && srcs2.indexOf("可合成")>=0);
    return '<article class="item-card" data-key="'+esc(it.key)+'">'+
      '<div class="item-head">'+
        '<div class="item-ico-wrap"><img class="item-ico" src="'+esc(it.icon||"")+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'"></div>'+
        '<div class="item-titlewrap"><h4>'+esc(it.zh)+(it.en?'<small>'+esc(it.en)+'</small>':'')+'</h4>'+
          '<div class="item-badges">'+(showCat?'<span class="cat-badge" data-cat="'+esc(cat)+'">'+esc(cat)+'</span>':'')+sourceBadges(it)+'</div>'+
        '</div>'+
        '<span class="cost item-cost">'+(it.cost?("¥"+it.cost):"—")+'</span>'+
      '</div></article>';
  }

  /* 英雄池里的基础 / 古董物品卡（基础物品多为通用商店物品，图鉴未必收录详细数值） */
  function heroPoolCard(pit,kind){
    var idx=heroPoolCard._idx||(heroPoolCard._idx=itemIndex());
    var it=idx[pit.key];
    var icon=pit.icon||(it&&it.icon)||"";
    var zh=pit.zh||(it&&it.zh)||pit.key;
    var badges="";
    if(it&&it.category){ badges+='<span class="cat-badge" data-cat="'+esc(it.category)+'">'+esc(it.category)+'</span>'; }
    badges+='<span class="pool-kind-badge">'+esc(kind)+'</span>';
    return '<article class="item-card" data-key="'+esc(pit.key)+'" data-pool-item="1">'+
      '<div class="item-head">'+
        '<div class="item-ico-wrap"><img class="item-ico" src="'+esc(icon)+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'"></div>'+
        '<div class="item-titlewrap"><h4>'+esc(zh)+(it&&it.en?'<small>'+esc(it.en)+'</small>':'')+'</h4>'+
          '<div class="item-badges">'+badges+'</div>'+
        '</div>'+
        '<span class="cost item-cost">'+(it&&it.cost?("¥"+it.cost):"—")+'</span>'+
      '</div></article>';
  }

  /* 打开英雄池物品：图鉴已收录则用完整数据；未收录（多为通用商店基础物品）则用池内信息构造最小弹窗 */
  function openPoolItem(key){
    var idx=itemIndex();
    if(idx[key]){ openItem(key); return; }
    var pools=window.ITEM_POOLS||[], found=null, heroes=[];
    pools.forEach(function(p){
      (p.items||[]).forEach(function(it){ if(it.key===key){ if(!found) found=it; heroes.push({key:p.key,zh:p.zh,group:"基础"}); } });
      (p.antiques||[]).forEach(function(it){ if(it.key===key && !found){ found=it; } });
    });
    if(!found) return;
    var virt={ key:found.key, zh:found.zh, en:"", icon:found.icon, cost:null, category:"基础物品",
      quality:"", active:false, activeInfo:[], stats:[], recipe:[], disassemble:false, excludeCraftable:false,
      charges:"", desc:"该物品为英雄商店的基础（通用）物品；图鉴未收录其详细数值。",
      source:"英雄商店候选", sources:["英雄商店候选"], heroPool:heroes, inRoster:false, unverified:false };
    openItem(key, virt);
  }

  function relicPoolCard(raw){
    var idx=relicPoolCard._idx||(relicPoolCard._idx=relicIndex());
    var r=idx[relicFromPoolKey(raw)];
    if(!r) return "";
    var tag=(r.tags&&r.tags[0])||"纪念品";
    return '<article class="item-card relic-pool-card" data-relic="'+esc(r.k)+'">'+
      '<div class="item-head">'+
        '<div class="item-ico-wrap"><img class="item-ico" src="'+esc(r.icon||"")+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'"></div>'+
        '<div class="item-titlewrap"><h4>'+esc(r.zh)+'</h4>'+
          '<div class="item-badges"><span class="pool-kind-badge">'+esc(tag)+'</span></div>'+
        '</div>'+
        '<span class="cost item-cost">'+(r.cost?("¥"+r.cost):"—")+'</span>'+
      '</div></article>';
  }

  function dedupeRelics(arr){
    var seen={}, out=[];
    (arr||[]).forEach(function(raw){var k=relicFromPoolKey(raw); if(!seen[k]){seen[k]=1;out.push(raw);}});
    return out;
  }

  function itemGroupHtml(title,count,gridHtml,sub){
    return '<div class="item-group">'+
      '<div class="item-group-head"><h3>'+esc(title)+'</h3>'+
        '<span class="item-group-count">'+count+' 件</span>'+
        (sub?'<span class="item-group-sub">'+esc(sub)+'</span>':'')+
      '</div>'+
      (gridHtml?'<div class="item-grid">'+gridHtml+'</div>':'<p class="modal-empty">暂无</p>')+
    '</div>';
  }

  function renderItemHeroView(){
    var wrap=document.getElementById("itemHeroGroups");
    if(!wrap) return;
    var pools=window.ITEM_POOLS||[];
    if(!pools.length){ wrap.innerHTML='<div class="empty">暂无英雄物品池数据。</div>'; return; }
    var key=itemState.heroKey, p=null;
    for(var i=0;i<pools.length;i++){ if(pools[i].key===key){ p=pools[i]; break; } }
    if(!p){ p=pools[0]; itemState.heroKey=p.key; }
    var basics=(p.items||[]).map(function(it){return heroPoolCard(it,"基础物品");}).join("");
    var antiques=(p.antiques||[]).map(function(it){return heroPoolCard(it,"古董");}).join("");
    var relicKeys=dedupeRelics((p.souvenirs||[]).concat(p.flex||[]));
    var relics=relicKeys.map(relicPoolCard).filter(Boolean).join("");
    wrap.innerHTML=
      '<div class="hero-view-title">'+esc(p.zh)+' 的商店候选（非全部可获得）</div>'+
      itemGroupHtml("基础商店候选",(p.items||[]).length,basics,"该英雄商店基础候选池（仅代表该英雄可刷出）")+
      itemGroupHtml("古董候选",(p.antiques||[]).length,antiques,"该英雄古董候选池（仅代表该英雄可刷出）")+
      itemGroupHtml("纪念品候选池（数据存疑）",relicKeys.length,relics,"m_Souvenirs / m_FlexSouvenirPool（去重）；非硬绑定，刷新规则存疑");
    wrap.querySelectorAll(".item-card").forEach(function(el){
      if(el.getAttribute("data-relic")){
        el.addEventListener("click",function(){openRelic(el.getAttribute("data-relic"));});
      }else{
        el.addEventListener("click",function(){openPoolItem(el.getAttribute("data-key"));});
      }
    });
  }

  function renderItemAllView(){
    var data=window.ITEM_DATA||[];
    var grid=document.getElementById("itemGrid");
    var empty=document.getElementById("itemEmpty");
    var count=document.getElementById("itemCount");
    if(!grid) return;
    if(!data.length){
      if(count) count.textContent="暂无装备数据";
      if(empty) empty.hidden=false;
      grid.innerHTML="";
      return;
    }
    var unvN=data.filter(function(it){return it.unverified;}).length;
    var unusedLabel=document.getElementById("itemUnverifiedCount");
    if(unusedLabel) unusedLabel.textContent=unvN;
    var q=itemState.q.trim().toLowerCase();
    var list=data.filter(function(it){
      var srcs=it.sources||[];
      if(it.unverified && !itemState.showUnverified) return false;
      if(itemState.filter!=="all" && srcs.indexOf(itemState.filter)<0) return false;
      if(!q) return true;
      var hay=[it.zh||"",it.en||"",it.key||""].join(" ");
      (it.stats||[]).forEach(function(s){hay+=" "+(s.l||"")+" "+(s.v||"");});
      (it.recipe||[]).forEach(function(r){hay+=" "+(r.zh||r.key||"");});
      (srcs||[]).forEach(function(s){hay+=" "+s;});
      hay+=" "+(it.desc||"");
      return hay.toLowerCase().indexOf(q)>=0;
    });
    if(count) count.textContent="显示 "+list.length+" / "+data.length+" 件装备";
    if(empty) empty.hidden=list.length>0;
    grid.innerHTML=list.map(itemCard).join("");
    grid.querySelectorAll(".item-card").forEach(function(el){
      el.addEventListener("click",function(){openItem(el.getAttribute("data-key"));});
    });
  }

  function switchItemView(view){
    itemState.view=view;
    var heroBtn=document.querySelector('.view-btn[data-view="hero"]');
    var allBtn=document.querySelector('.view-btn[data-view="all"]');
    var heroView=document.getElementById("itemHeroView");
    var allView=document.getElementById("itemAllView");
    if(heroBtn){ heroBtn.classList.toggle("active",view==="hero"); heroBtn.setAttribute("aria-selected",view==="hero"?"true":"false"); }
    if(allBtn){ allBtn.classList.toggle("active",view==="all"); allBtn.setAttribute("aria-selected",view==="all"?"true":"false"); }
    if(heroView) heroView.hidden=(view!=="hero");
    if(allView) allView.hidden=(view!=="all");
    if(view==="hero") renderItemHeroView(); else renderItemAllView();
  }

  function heroPortrait(key){var H=window.HERO_DATA||{};return (H[key]&&H[key].portrait)||"";}
  function heroName(key){var H=window.HERO_DATA||{};return (H[key]&&H[key].zh)||key;}
  function renderHeroAvatars(el, keys, selKey, onPick){
    if(!el) return;
    el.innerHTML=keys.map(function(k){
      var act=(k===selKey)?" active":"";
      return '<button type="button" class="hero-avatar'+act+'" data-key="'+esc(k)+'" role="option" aria-selected="'+(k===selKey)+'" title="'+esc(heroName(k))+'">'+
        '<img src="'+esc(heroPortrait(k))+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'+
        '<span class="ha-name">'+esc(heroName(k))+'</span></button>';
    }).join("");
    el.querySelectorAll(".hero-avatar").forEach(function(b){
      b.addEventListener("click",function(){
        el.querySelectorAll(".hero-avatar").forEach(function(x){x.classList.remove("active");x.setAttribute("aria-selected","false");});
        b.classList.add("active"); b.setAttribute("aria-selected","true");
        onPick(b.getAttribute("data-key"));
      });
    });
  }

  function renderItems(){
    var pools=window.ITEM_POOLS||[];
    var box=document.getElementById("itemHeroSelect");
    if(box && !box.dataset.init && pools.length){
      if(!itemState.heroKey) itemState.heroKey=pools[0].key;
      renderHeroAvatars(box, pools.map(function(p){return p.key;}), itemState.heroKey, function(k){itemState.heroKey=k;renderItemHeroView();});
      box.dataset.init="1";
    }
    renderItemHeroView();
    renderItemAllView();
  }
  var QUALITY_ZH={"common":"普通","uncommon":"罕见","rare":"稀有","mythical":"神话","legendary":"传奇","artifact":"神器","secret":"珍稀","consumable":"消耗品","component":"组件","epic":"史诗"};
  function qualityZh(q){var k=String(q||"").toLowerCase();return QUALITY_ZH[k]||q||"";}
  function kvHtml(arr,lFallback){
    if(!arr||!arr.length) return '<p class="modal-empty">无</p>';
    return '<div class="kv">'+arr.map(function(p){
      return '<div class="kv-row"><span class="kv-k">'+esc(p.l||lFallback||"数值")+'</span><span class="kv-v">'+esc(p.v)+'</span></div>';
    }).join("")+'</div>';
  }
  /* 装备「获取」区（三渠道来源模型：英雄商店候选 / 限时特惠 / 可合成 / 未验证） */
  function itemAcquireSection(it){
    var srcs=it.sources||[];
    var h='<div class="modal-sec modal-acquire"><div class="modal-sec-title">获取</div>';
    if(!srcs.length){
      h+='<div class="acq-warn">未验证：解包数据中未找到可获得入口（不在英雄池 / 限时特惠池 / 配方，且不在物品强化名册）。倾向未使用或引擎侧另有入口，存疑。</div>';
    }else{
      if(srcs.indexOf("英雄商店候选")>=0){
        var hp=it.heroPool||[];
        var basics=hp.filter(function(x){return x.group==="基础";});
        var antiques=hp.filter(function(x){return x.group==="古董";});
        h+='<div class="acq-block"><p class="acq-lead acq-hero">① 英雄商店候选（仅代表该英雄可刷出，非全部可获得）</p>';
        if(antiques.length){
          h+='<div class="acq-group"><span class="acq-group-label">古董池英雄（'+antiques.length+'）</span><div class="acq-chips">'+
            antiques.map(function(x){return '<span class="acq-chip">'+esc(x.zh)+'</span>';}).join("")+'</div></div>';
        }
        if(basics.length){
          h+='<div class="acq-group"><span class="acq-group-label">基础池英雄（'+basics.length+'）</span><div class="acq-chips">'+
            basics.map(function(x){return '<span class="acq-chip">'+esc(x.zh)+'</span>';}).join("")+'</div></div>';
        }
        if(!hp.length){ h+='<p class="acq-note">无英雄池记录。</p>'; }
        h+='</div>';
      }
      if(srcs.indexOf("限时特惠（全英雄）")>=0){
        h+='<div class="acq-block"><p class="acq-lead acq-limited">② 限时特惠（全英雄）</p><p class="acq-note">来自全局限时特惠池，所有英雄都可能刷到并购买。</p></div>';
      }
      if(srcs.indexOf("可合成")>=0){
        h+='<div class="acq-block"><p class="acq-lead acq-recipe">③ 可合成（配方）</p>';
        var rec=it.recipe||[];
        if(rec.length){
          h+='<div class="acq-recipe-parts">'+rec.map(function(alt,idx){
            var chips=(Array.isArray(alt)?alt:[alt]).map(function(r){return '<span class="acq-chip">'+esc(r.zh||r.key)+'</span>';}).join('<span class="acq-plus">+</span>');
            return (rec.length>1?'<div class="acq-alt"><span class="acq-group-label">方案 '+(idx+1)+'</span>'+chips+'</div>':'<div>'+chips+'</div>');
          }).join("")+'</div>';
        }else{
          h+='<p class="acq-note">该物品为合成材料，作为「合成树」中上级物品的组件参与合成。</p>';
        }
        h+='</div>';
      }
      if(srcs.indexOf("标准商店")>=0){
        h+='<div class="acq-block"><p class="acq-lead">标准商店 / 合成</p><p class="acq-note">标准（非 DC 改版）物品，来自标准商店与合成体系。</p></div>';
      }
    }
    h+='<p class="acq-growth"><b>等级成长：</b>'+
      (it.inRoster
        ? "可被物品强化放大（被动 / 主动数值按 25/50/75/100% 提升，可附带 +1 充能）。"
        : "无等级成长。")+'</p>';
    h+='</div>';
    return h;
  }
  /* 合成树（上级/下级）：结构化三行——上级（可合成为）/ 本品 / 下级（合成材料） */
  function recipeTreeSection(it){
    var idx=itemIndex();
    function chip(o){
      var has=!!idx[o.key];
      var inner='<img class="rt-ico" src="'+esc(o.icon||"")+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'"><span class="rt-name">'+esc(o.zh||o.key||"")+'</span>';
      if(has){ return '<button type="button" class="rt-item" data-rtkey="'+esc(o.key)+'">'+inner+'</button>'; }
      return '<span class="rt-item rt-disabled" title="图鉴未收录：'+esc(o.zh||o.key||"")+'">'+inner+'</span>';
    }
    function joinChips(arr){ return arr.map(chip).join('<span class="rt-arrow">+</span>'); }
    var parents=it.parents||[];
    var children=it.children||[];
    // 合成树只认本模式插件定义的配方：上级、下级都没有时，直接说明本模式无合成配方
    if(!children.length && !parents.length){
      return '<div class="modal-sec"><div class="modal-sec-title">合成树（上级/下级）</div>'+
        '<div class="recipe-tree"><div class="rt-row"><span class="rt-label">合成树</span>'+
        '<div class="rt-empty">本模式无合成配方（商店 / 限时特惠直接获得）</div></div></div></div>';
    }
    // 上级（可合成为）
    var up=parents.length
      ? '<div class="rt-chips">'+joinChips(parents)+'</div>'
      : '<div class="rt-empty">（无上级，最终装备）</div>';
    // 本品（高亮）
    var self='<div class="rt-chips"><span class="rt-item rt-self" title="当前物品">'+
      '<img class="rt-ico" src="'+esc(it.icon||"")+'" alt="" onerror="this.style.visibility=\'hidden\'">'+
      '<span class="rt-name">'+esc(it.zh||it.key||"")+'</span></span></div>';
    // 下级（合成材料）：多套配方按"方案N"分组，否则单行
    var rec=it.recipe||[];
    var down;
    if(rec.length>1){
      down='<div class="rt-down rt-down-alts">'+rec.map(function(alt,i2){
        var arr=(Array.isArray(alt)?alt:[alt]);
        return '<div class="rt-alt"><span class="rt-alt-label">方案 '+(i2+1)+'</span><span class="rt-chips">'+joinChips(arr)+'</span></div>';
      }).join("")+'</div>';
    }else if(rec.length===1){
      down='<div class="rt-down"><div class="rt-chips">'+joinChips((Array.isArray(rec[0])?rec[0]:[rec[0]]))+'</div></div>';
    }else if(children.length){
      down='<div class="rt-down"><div class="rt-chips">'+joinChips(children)+'</div></div>';
    }else{
      down='<div class="rt-down"><div class="rt-empty">（无下级，基础物品）</div></div>';
    }
    return '<div class="modal-sec"><div class="modal-sec-title">合成树（上级/下级）</div>'+
      '<div class="recipe-tree">'+
        '<div class="rt-row"><span class="rt-label">上级<br><em>可合成为</em></span>'+up+'</div>'+
        '<div class="rt-row"><span class="rt-label">本品</span>'+self+'</div>'+
        '<div class="rt-row"><span class="rt-label">下级<br><em>合成材料</em></span>'+down+'</div>'+
      '</div></div>';
  }
  function openItem(key, override){
    var it=override||null;
    if(!it){
      var list=window.ITEM_DATA||[];
      for(var i=0;i<list.length;i++){ if(list[i].key===key){ it=list[i]; break; } }
    }
    var m=document.getElementById("itemModal"); if(!m||!it) return;
    var q=qualityZh(it.quality);
    var head='<div class="im-head">'+
      '<div class="im-icowrap"><img class="im-ico" src="'+esc(it.icon||"")+'" alt="" onerror="this.style.visibility=\'hidden\'"></div>'+
      '<div class="im-title"><h3>'+esc(it.zh)+(it.en?'<span class="rm-en">'+esc(it.en)+'</span>':'')+'</h3>'+
        '<div class="im-meta"><span class="cat-badge" data-cat="'+esc(it.category||"")+'">'+esc(it.category||"")+'</span>'+
          (q?'<span class="quality-badge">'+esc(q)+'</span>':'')+
          '<span class="cost item-cost">'+(it.cost?("¥"+it.cost):"—")+'</span></div></div></div>';
    var desc='<div class="modal-sec"><div class="modal-sec-title">描述</div>'+
      '<p class="modal-text">'+esc(it.desc||"无")+'</p></div>';
    var acquire=itemAcquireSection(it);
    var stats='<div class="modal-sec"><div class="modal-sec-title">属性（被动）</div>'+kvHtml(it.stats)+'</div>';
    var active='';
    if(it.active){
      active='<div class="modal-sec"><div class="modal-sec-title">主动</div>'+kvHtml(it.activeInfo)+'</div>';
    }
    var rec=it.recipe||[];
    var recipeHtml;
    if(rec.length){
      var chipOne=function(r){return '<span class="recipe-chip"><img class="recipe-chip-ico" src="'+esc(r.icon||"")+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'"><span>'+esc(r.zh||r.key||"")+'</span></span>';};
      var multi=rec.length>1;
      if(multi){
        var rows=rec.map(function(alt,idx){
          var chips=(Array.isArray(alt)?alt:[alt]).map(chipOne).join('<span class="recipe-plus">+</span>');
          return '<div class="recipe-alt"><span class="recipe-alt-label">方案 '+(idx+1)+'</span><span class="recipe-alt-items">'+chips+'</span></div>';
        }).join("");
        recipeHtml='<div class="recipe-hint">任选其一即可（共 '+rec.length+' 种合成方式）</div><div class="recipe-alts">'+rows+'</div>'+
          '<div class="recipe-note">'+[it.disassemble?"可拆分":"不可拆分", it.excludeCraftable?"不可作合成材料":""].filter(Boolean).join(" · ")+'</div>';
      }else{
        var chips=(Array.isArray(rec[0])?rec[0]:[rec[0]]).map(chipOne).join('<span class="recipe-plus">+</span>');
        recipeHtml='<div class="recipe-chips">'+chips+'</div>'+
          '<div class="recipe-note">'+[it.disassemble?"可拆分":"不可拆分", it.excludeCraftable?"不可作合成材料":""].filter(Boolean).join(" · ")+'</div>';
      }
    }else{
      recipeHtml='<p class="modal-empty">'+(it.category==="标准物品"?"无（商店/限时特惠获得）":"无（商店直接获取）")+'</p>';
    }
    var recipe='<div class="modal-sec"><div class="modal-sec-title">合成</div>'+recipeHtml+'</div>';
    var upParts=[];
    if(it.upgrade){
      var raw=String(it.upgrade).replace(/^可被「物品强化」放大：/,"");
      var segs=raw.split("；").map(function(x){return x.replace(/[。.]\s*$/,"").trim();}).filter(Boolean);
      var augTxt=segs[0]||raw, chargeSegs=[];
      if(segs[1]) chargeSegs.push(segs[1]);
      if(it.charges) chargeSegs.push("初始充能 "+it.charges);
      upParts.push('<p class="up-line"><b>物品强化：</b>'+esc(augTxt)+'</p>');
      if(chargeSegs.length) upParts.push('<p class="up-line"><b>充能：</b>'+esc(chargeSegs.join("；"))+'</p>');
    } else if(it.charges){
      upParts.push('<p class="up-line"><b>充能：</b>初始充能 '+esc(it.charges)+'</p>');
    }
    var upgrade='<div class="modal-sec"><div class="modal-sec-title">升级</div>'+(upParts.length?upParts.join(""):('<p class="modal-empty">'+(it.inRoster===false?'无等级成长（未在物品强化名册内）':'无')+'</p>'))+'</div>';
    var tree=recipeTreeSection(it);
    var source='<div class="modal-sec"><div class="modal-sec-title">来源</div><p class="modal-text">'+esc(it.source||"无")+'</p></div>';
    m.innerHTML='<div class="modal-card" role="dialog" aria-modal="true">'+
      '<button class="modal-close" id="itemClose" aria-label="关闭">✕</button>'+
      head+acquire+desc+stats+active+recipe+upgrade+tree+source+'</div>';
    m.hidden=false; document.body.classList.add("modal-open");
    var c=document.getElementById("itemClose"); if(c) c.addEventListener("click",closeItem);
    m.querySelectorAll('[data-rtkey]').forEach(function(el){
      el.addEventListener('click',function(){ openItem(el.getAttribute('data-rtkey')); });
    });
  }
  function closeItem(){var m=document.getElementById("itemModal"); if(m) m.hidden=true; if(!anyModalVisible()) document.body.classList.remove("modal-open");}
  function setupItemModal(){
    var m=document.getElementById("itemModal"); if(!m) return;
    m.addEventListener("click",function(e){ if(e.target===m) closeItem(); });
    document.addEventListener("keydown",function(e){ if(e.key==="Escape") closeItem(); });
  }
  function setupItemControls(){
    var s=document.getElementById("itemSearch");
    if(s){s.addEventListener("input",function(){itemState.q=s.value;renderItemAllView();});}
    var sw=document.getElementById("itemViewSwitch");
    if(sw){sw.querySelectorAll(".view-btn").forEach(function(b){b.addEventListener("click",function(){switchItemView(b.getAttribute("data-view"));});});}
    var filters=document.getElementById("itemPoolFilters");
    if(filters){filters.querySelectorAll(".item-filter").forEach(function(b){b.addEventListener("click",function(){
      itemState.filter=b.getAttribute("data-filter");
      filters.querySelectorAll(".item-filter").forEach(function(x){x.classList.toggle("active",x===b);});
      renderItemAllView();
    });});}
    var unused=document.getElementById("itemShowUnverified");
    if(unused){unused.addEventListener("change",function(){itemState.showUnverified=unused.checked;renderItemAllView();});}
  }

  /* ---------- 顶栏 / 滚动 ---------- */
  function setupNav(){
    var nav=document.getElementById("nav");
    var menuBtn=document.getElementById("menuBtn");
    if(menuBtn){menuBtn.addEventListener("click",function(){nav.classList.toggle("open");});}
    nav.querySelectorAll("a").forEach(function(a){a.addEventListener("click",function(){nav.classList.remove("open");});});

    var sections=Array.prototype.slice.call(document.querySelectorAll("section[id]"));
    var links={};
    nav.querySelectorAll("a").forEach(function(a){links[a.getAttribute("href").slice(1)]=a;});
    var obs=new IntersectionObserver(function(entries){
      entries.forEach(function(e){
        if(e.isIntersecting){
          Object.keys(links).forEach(function(k){links[k].classList.remove("active");});
          if(links[e.target.id]) links[e.target.id].classList.add("active");
        }
      });
    },{rootMargin:"-45% 0px -50% 0px",threshold:0});
    sections.forEach(function(s){obs.observe(s);});

    var toTop=document.getElementById("toTop");
    window.addEventListener("scroll",function(){
      if(toTop) toTop.classList.toggle("show",window.scrollY>700);
    },{passive:true});
  }

  function setupReveal(){
    var els=document.querySelectorAll("[data-reveal]");
    if(!("IntersectionObserver" in window)){els.forEach(function(e){e.classList.add("in");});return;}
    var obs=new IntersectionObserver(function(entries){
      entries.forEach(function(e){if(e.isIntersecting){e.target.classList.add("in");obs.unobserve(e.target);}});
    },{threshold:0,rootMargin:"0px 0px -5% 0px"});
    els.forEach(function(e){obs.observe(e);});
  }

  function setupRelicControls(){
    var search=document.getElementById("relicSearch");
    if(search){search.addEventListener("input",function(){relicState.q=search.value;renderRelics();});}
    var hd=document.getElementById("hideDisabled");
    if(hd){hd.addEventListener("change",function(){relicState.hideDisabled=hd.checked;renderRelics();});}
  }

  /* ---------- 英雄详情弹窗 ---------- */
  function heroMeta(key){
    var h=(window.HERO_DATA||{})[key];
    if(h) return h;
    var f=null; for(var i=0;i<HEROES.length;i++){if(HEROES[i][2]===key){f=HEROES[i];break;}}
    var zh=f?f[0]:(key==="slark"?"斯拉克":key), en=f?f[1]:(key==="slark"?"Slark":key);
    return {zh:zh,en:en,abilities:[],relics:[],portrait:"assets/heroes/"+key+".png"};
  }
  /* 生成单张技能卡（英雄与敌人共用同一套 .hm-abi 结构与样式）
     opts.hero     英雄模式：带 changed/innate 徽章、lore，描述按 HTML 直出
     opts.escDesc  描述做 HTML 转义（敌人纯文本）
     opts.emptyText params 为空时显示的灰字，默认「标准数值暂缺」 */
  function buildAbilityCard(a, opts){
    opts=opts||{};
    var isHero=!!opts.hero;
    var ic=a.icon?'<img src="'+a.icon+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'
                  :(isHero?'<span class="abi-l">'+esc((a.n||"?").charAt(0))+'</span>'
                          :'<span class="abi-l abi-l-ph" title="暂无技能图标">?</span>');
    var namewrap='<span class="hm-abi-namewrap">'+
      (isHero&&a.innate?'<img class="innate-ico" src="assets/ui/innate.png" alt="先天" title="先天技能">':'')+
      '<b>'+esc(a.n)+'</b>'+
      (!isHero&&a.nameFallback?'<span class="abi-fb" title="本地化无此技能名，显示原始 id">未本地化</span>':'')+
      '</span>';
    var badge=isHero?(a.changed?'<span class="badge changed">改动/重做</span>':'<span class="badge same">沿用基础</span>'):'';
    var params=(a.params||[]);
    var paramHtml=params.length
      ? '<div class="hm-params"><div class="rp-title">属性</div><div class="hm-params-grid">'+
          params.map(function(p){return '<div class="hm-param"><span class="hm-param-k">'+esc(p.l)+'</span><span class="hm-param-dots"></span><span class="hm-param-v">'+esc(p.v)+'</span></div>';}).join("")+
        '</div></div>'
      : '<div class="hm-params-empty">'+esc(opts.emptyText||"标准数值暂缺")+'</div>';
    var descHtml=isHero
      ? '<p class="hm-abi-desc">'+(a.d||"")+'</p>'
      : (a.d?'<p class="hm-abi-desc">'+(opts.escDesc?esc(a.d):a.d)+'</p>'
            :'<p class="hm-abi-desc hm-abi-desc-missing">暂无技能描述</p>');
    var lore=(isHero&&a.lore)?'<p class="hm-abi-lore">'+esc(a.lore)+'</p>':'';
    /* 可用强化：仅英雄弹窗显示，按 技能 id 从 AUGMENT_DATA 取；敌人弹窗不传 heroKey */
    var augHtml="";
    if(isHero && opts.heroKey && window.AUGMENT_DATA && window.AUGMENT_DATA.skills){
      var hs=window.AUGMENT_DATA.skills[opts.heroKey];
      var sk=hs && hs.skills && hs.skills[a.id];
      var cards=(sk && sk.cards)||[];
      var augs=(sk && sk.augments)||[];
      if(cards.length){
        augHtml='<div class="hm-augs"><div class="rp-title">可用强化</div><div class="aug-cards">'+
          cards.map(function(c){
            return augCardHtml(c,{effects:augCardEffectsForSkill(c,a.id),compact:true,noDesc:true});
          }).join("")+'</div></div>';
      }else if(augs.length){
        /* 兼容：无 cards 时回退旧的平铺 augments */
        augHtml='<div class="hm-augs"><div class="rp-title">可用强化</div><div class="aug-rows">'+
          augs.map(function(ag){
            return '<div class="hm-aug aug-row"><span class="aug-label">'+augLabelHtml(ag)+'</span><span class="aug-v">'+esc(augValJoin(ag))+'</span></div>';
          }).join("")+'</div></div>';
      }
    }
    return '<div class="hm-abi'+(isHero&&a.changed?' is-changed':'')+'">'+
      '<div class="hm-abi-ic">'+ic+'</div>'+
      '<div class="hm-abi-tx"><div class="hm-abi-head">'+namewrap+badge+'</div>'+
      descHtml+lore+paramHtml+augHtml+'</div></div>';
  }

  function openHero(key){
    var m=document.getElementById("heroModal"); if(!m) return;
    var d=heroMeta(key);
    var abs=(d.abilities||[]).map(function(a){return buildAbilityCard(a,{hero:true,heroKey:key});}).join("");
    var note=(d.abilities&&d.abilities.length)?"":'<p class="hm-note">该英雄在本模式沿用基础技能，暂无专属改动记录。</p>';
    /* 纪念品分组：硬绑定（RelicHero 真实字段）与描述推断分开，避免把硬事实降级成推断 */
    var RD=window.RELIC_DATA||[];
    var hardRelics=RD.filter(function(r){ return r.relicHero && r.relicHero===key; });
    var inferredRelics=RD.filter(function(r){ return !r.relicHero && r.bindHero===key; });
    var unavailHard=RD.filter(function(r){ return r.relicHero && !isSelectableHero(r.relicHero); });
    var souv=(window.AUGMENT_DATA&&window.AUGMENT_DATA.souvenirs)||{};
    var abilNames=(d.abilities||[]).map(function(a){return a.n;}).filter(function(n){return !!n;});
    function oneRelic(r){
      var tagBits=(r.tags||[]).map(function(t){return '<span class="chip">'+esc(t)+'</span>';});
      if(r.restrict==="Melee") tagBits.push('<span class="hm-relic-limit">近战限定</span>');
      else if(r.restrict==="Ranged") tagBits.push('<span class="hm-relic-limit">远程限定</span>');
      var tagsHtml=tagBits.length?'<div class="hm-relic-tags">'+tagBits.join("")+'</div>':'';
      /* 硬绑定英雄（来自真实字段 RelicHero）：显示"英雄限定：<英雄名>"，不标推断 */
      var hardHtml='';
      if(r.relicHero){
        hardHtml='<div class="hm-relic-hard">英雄限定（RelicHero）：<b>'+esc(r.hardHero||r.hero||r.relicHero)+'</b>';
        if(!isSelectableHero(r.relicHero)) hardHtml+=' <span class="warn-bind">⚠ 绑定到本模式不可选英雄，存疑（可能为旧框架残留）</span>';
        hardHtml+='</div>';
      }
      /* 强化的英雄技能：本英雄技能名出现在 r.desc 中 */
      var hitSkills=(r.desc&&abilNames.length)?abilNames.filter(function(n){return r.desc.indexOf(n)>=0;}):[];
      var skillHtml=hitSkills.length?'<div class="hm-relic-skill">强化技能：'+hitSkills.map(function(n){return '<b>'+esc(n)+'</b>';}).join("、")+'</div>':'';
      /* 基础数值：r.params（label：v） */
      var paramsHtml='';
      if(r.params&&r.params.length){
        paramsHtml='<div class="hm-relic-params"><div class="rp-title">基础数值</div>'+
          r.params.map(function(p){
            return '<div class="hm-relic-uprow"><span class="hm-relic-upk">'+esc(p.l||p.k||"数值")+'</span>'+
              '<span class="hm-relic-upv">'+esc(p.v)+'</span></div>';
          }).join("")+'</div>';
      }
      /* 升级信息：按卡分组展示（AUGMENT_DATA.souvenirs[r.k].cards，纪念品强化 1-4 级） */
      var sv=souv[r.k], upHtml;
      if(sv&&sv.cards&&sv.cards.length){
        upHtml='<div class="hm-relic-up"><div class="rp-title">升级信息（纪念品强化 1-4 级）</div>'+
          sv.cards.map(function(c){
            var pool=poolChip(c.pool);
            var effs=(c.effects||[]);
            var rows=effs.map(function(e){
              return '<div class="hm-relic-uprow"><span class="hm-relic-upk">'+augLabelHtml(e)+'</span>'+
                '<span class="hm-relic-upv">'+esc(augValJoin(e))+'</span></div>';
            }).join("");
            if(!effs.length) rows='<p class="aug-empty">无具体数值（仅机制/描述）</p>';
            return '<div class="hm-relic-cardgroup"><div class="hm-relic-cardtitle" title="名称按效果整理，非官方词缀名">'+unlocMark(c.name||c.key||"强化")+pool+'</div>'+rows+'</div>';
          }).join("")+'</div>';
      }else if(sv&&sv.augments&&sv.augments.length){
        upHtml='<div class="hm-relic-up"><div class="rp-title">升级信息（纪念品强化 1-4 级）</div>'+
          sv.augments.map(function(a){
            return '<div class="hm-relic-uprow"><span class="hm-relic-upk">'+augLabelHtml(a)+'</span>'+
              '<span class="hm-relic-upv">'+esc(augValJoin(a))+'</span></div>';
          }).join("")+'</div>';
      }else{
        upHtml='<p class="hm-relic-up-empty">该纪念品无强化（升级）条目</p>';
      }
      /* 来源（与纪念品详情弹窗 openRelic 一致，非中立怪掉落）与主动使用标记 */
      var metaBits=['来源：门奖 / Crumpy / 限时特惠 / 英雄纪念品池'];
      if(r.activatable) metaBits.push('可主动使用');
      var metaHtml='<div class="hm-relic-meta">'+esc(metaBits.join(" · "))+'</div>';
      return '<div class="hm-relic">'+
        '<img class="hm-relic-ico" src="'+esc(r.icon||"")+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'+
        '<div class="hm-relic-body">'+
          '<div class="hm-relic-top"><b>'+esc(r.zh)+'</b>'+
            (r.en?'<span class="hm-relic-en">'+esc(r.en)+'</span>':'')+
            (r.cost?'<span class="hm-relic-cost">¥'+esc(r.cost)+'</span>':'')+'</div>'+
          tagsHtml+hardHtml+skillHtml+
          (r.desc?'<p class="hm-relic-desc">'+esc(r.desc)+'</p>':'')+
          paramsHtml+upHtml+metaHtml+
        '</div>'+
      '</div>';
    }
    var rel='<div class="hm-relics">';
    if(hardRelics.length){
      rel+='<div class="rp-title">英雄限定纪念品（RelicHero 硬绑定）</div>'+hardRelics.map(oneRelic).join("");
    }
    rel+='<div class="rp-title">相关纪念品（【推断】，据技能描述，非游戏硬绑定）</div>'+
      (inferredRelics.length?inferredRelics.map(oneRelic).join(""):'<p class="hm-relic-empty">该英雄暂无（推断）相关纪念品</p>');
    if(unavailHard.length){
      rel+='<p class="hm-relic-note">注：'+unavailHard.map(function(r){return esc(r.zh)+'（RelicHero：'+esc(r.hardHero||r.relicHero)+'）';}).join("、")+
        ' 绑定到本模式不可选英雄，未在此列出，存疑/可能残留（可在纪念品图鉴查看）。</p>';
    }
    rel+='</div>';
    m.innerHTML='<div class="modal-card" role="dialog" aria-modal="true">'+
      '<button class="modal-close" id="hmClose" aria-label="关闭">✕</button>'+
      '<div class="hm-head"><div class="hm-portraitwrap"><img class="hm-portrait" src="'+d.portrait+'" alt="" onerror="this.remove()"></div>'+
        '<div><h3>'+esc(d.zh)+'</h3><div class="hm-en">'+esc(d.en)+'</div></div></div>'+
      note+'<div class="hm-abis">'+abs+'</div>'+rel+'</div>';
    m.hidden=false; document.body.classList.add("modal-open");
    var c=document.getElementById("hmClose"); if(c) c.addEventListener("click",closeHero);
  }
  function closeHero(){var m=document.getElementById("heroModal"); if(m) m.hidden=true; document.body.classList.remove("modal-open");}
  function setupHeroModal(){
    var m=document.getElementById("heroModal"); if(!m) return;
    m.addEventListener("click",function(e){ if(e.target===m) closeHero(); });
    document.addEventListener("keydown",function(e){ if(e.key==="Escape") closeHero(); });
  }

  /* ---------- 配装助手（启发式参考，不做关键词臆测） ---------- */
  /* 数据可信度图例（与页面静态图例一致） */
  var CRED_DEF={
    measured:{t:"实测",c:"measured",d:"直接来自解包源码 / 数据文件，可复现"},
    official:{t:"官方",c:"official",d:"游戏官方本地化文本 / 官方字段"},
    inferred:{t:"推断",c:"inferred",d:"由描述等证据推理，未运行时验证"},
    doubtful:{t:"存疑",c:"doubtful",d:"证据不足或互相冲突"}
  };
  function credChip(type){
    var x=CRED_DEF[type]||CRED_DEF.inferred;
    return '<span class="cred cred--'+x.c+'" title="'+esc(x.d)+'">'+x.t+'</span>';
  }

  /* 单张纪念品卡片（配装区复用；点击打开纪念品详情） */
  function plannerRelicCard(r){
    var cost=r.cost?("¥"+r.cost):"—";
    return '<article class="planner-relic" data-relic="'+esc(r.k)+'">'+
      '<div class="planner-relic-head"><b>'+esc(r.zh||r.en||"—")+'</b><span class="planner-cost">'+esc(cost)+'</span></div>'+
      '<p class="planner-relic-desc">'+esc(r.desc||"（暂无描述）")+'</p>'+
    '</article>';
  }

  /* 单张商店候选物品卡：用 ITEM_DATA 的 sources 显示获取渠道 */
  function plannerItemCard(pit){
    var it=(itemIndex())[pit.key]||{};
    var icon=pit.icon||it.icon||"";
    var zh=pit.zh||it.zh||pit.key;
    var badges="";
    if(it.category){ badges+='<span class="cat-badge" data-cat="'+esc(it.category)+'">'+esc(it.category)+'</span>'; }
    (it.sources||["英雄商店候选"]).forEach(function(src){
      var cls=SOURCE_CLASS[src]||"std";
      var label=(src==="英雄商店候选")?src+"（本英雄）":src;
      badges+='<span class="src-badge" data-src="'+esc(cls)+'">'+esc(label)+'</span>';
    });
    return '<article class="item-card planner-item" data-key="'+esc(pit.key)+'">'+
      '<div class="item-head">'+
        '<div class="item-ico-wrap"><img class="item-ico" src="'+esc(icon)+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'"></div>'+
        '<div class="item-titlewrap"><h4>'+esc(zh)+(it.en?'<small>'+esc(it.en)+'</small>':'')+'</h4>'+
          '<div class="item-badges">'+badges+'</div></div>'+
        '<span class="cost item-cost">'+(it.cost?("¥"+it.cost):"—")+'</span>'+
      '</div></article>';
  }

  function plannerGroupTitle(title,credType,count){
    return '<h4 class="planner-group-title">'+esc(title)+credChip(credType)+
      (count?'<span class="planner-count">'+count+'</span>':'')+'</h4>';
  }

  function renderPlannerFor(key){
    var out=document.getElementById("plannerOut"); if(!out) return;
    var HD=window.HERO_DATA||{};
    var RD=window.RELIC_DATA||[];
    var A=window.AUGMENT_DATA||{};
    var pools=window.ITEM_POOLS||[];
    var hero=HD[key]||{};
    var zh=hero.zh||key;
    var html="";

    /* a. 头部：英雄名 + 启发式声明 */
    html+='<div class="planner-head"><h3 class="planner-hero">'+esc(zh)+'</h3>'+
      '<div class="muted" style="font-size:13px">启发式配装参考：只陈列真实字段与数据池，不做关键词臆测；推断项非游戏字段，仅供参考。</div></div>';

    /* b. 英雄限定纪念品（RelicHero 硬绑定）— 实测 */
    var hardDedicated=RD.filter(function(r){ return r.relicHero && r.relicHero===key; });
    var inferredDedicated=RD.filter(function(r){ return !r.relicHero && r.bindHero===key; });
    if(hardDedicated.length){
      html+='<div class="planner-group">'+plannerGroupTitle("英雄限定纪念品（RelicHero 硬绑定）","measured",hardDedicated.length)+
        '<div class="planner-relic-list">'+hardDedicated.map(plannerRelicCard).join("")+'</div></div>';
    }

    /* c. 相关纪念品（描述推断，非硬绑定）— 推断 */
    html+='<div class="planner-group">'+plannerGroupTitle("相关纪念品（据描述推断，非硬绑定）","inferred",inferredDedicated.length||"")+
      '<p class="planner-hint">由纪念品描述文本推断与该英雄相关，非游戏硬绑定字段（RelicHero）。</p>';
    html+= inferredDedicated.length
      ? '<div class="planner-relic-list">'+inferredDedicated.map(plannerRelicCard).join("")+'</div>'
      : '<p class="muted">该英雄暂无（推断）相关纪念品。</p>';
    html+='</div>';

    /* d. 该英雄商店候选物品（基础 / 古董）— 实测（item_pool.vdata） */
    var pool=null;
    for(var i=0;i<pools.length;i++){ if(pools[i].key===key){ pool=pools[i]; break; } }
    html+='<div class="planner-group">'+plannerGroupTitle("该英雄商店候选物品（基础 / 古董）","measured","")+
      '<p class="planner-hint">以下为该英雄商店（m_Items / m_Antiques）可刷出的候选物品，<b>仅代表该英雄商店可刷出，并非全部可获得途径</b>；获取渠道取自装备数据 sources。</p>';
    if(pool){
      var basics=(pool.items||[]).map(plannerItemCard).join("");
      var antiques=(pool.antiques||[]).map(plannerItemCard).join("");
      html+='<div class="planner-subgroup"><h5 class="planner-subgroup-title">基础物品（m_Items）<span class="planner-count">'+(pool.items||[]).length+'</span></h5>'+
        (basics?'<div class="item-grid">'+basics+'</div>':'<p class="muted">无。</p>')+'</div>';
      html+='<div class="planner-subgroup"><h5 class="planner-subgroup-title">古董（m_Antiques）<span class="planner-count">'+(pool.antiques||[]).length+'</span></h5>'+
        (antiques?'<div class="item-grid">'+antiques+'</div>':'<p class="muted">无。</p>')+'</div>';
    }else{
      html+='<p class="muted">该英雄无物品池数据（隐藏英雄不在可选名单，无商店候选池）。</p>';
    }
    html+='</div>';

    /* e. 纪念品候选池（m_Souvenirs / m_FlexSouvenirPool）— 存疑（折叠） */
    if(pool){
      var relicKeys=dedupeRelics((pool.souvenirs||[]).concat(pool.flex||[]));
      var relicsHtml=relicKeys.map(relicPoolCard).filter(Boolean).join("");
      html+='<div class="planner-group">'+plannerGroupTitle("纪念品候选池（数据存疑）","doubtful",relicKeys.length)+
        '<details class="planner-details"><summary>展开 / 收起（'+relicKeys.length+' 件候选）</summary>'+
        '<p class="planner-hint">来自数据中的 m_Souvenirs / m_FlexSouvenirPool；这些纪念品如何刷入商店 / 门奖的确切规则数据层无法证明，标「存疑」，仅供参考。</p>'+
        (relicsHtml?'<div class="item-grid">'+relicsHtml+'</div>':'<p class="muted">无。</p>')+
        '</details></div>';
    }

    /* f. 可用技能强化 — 实测（数值来自解包 affix；卡名为整理名） */
    var hs=(A.skills||{})[key];
    html+='<div class="planner-group">'+plannerGroupTitle("可用技能强化","measured","")+
      '<p class="planner-hint">数值来自解包强化数据；卡名为按效果字段整理，非游戏官方词缀名。</p>';
    var skillHtml="";
    if(hs && hs.skills){
      Object.keys(hs.skills).forEach(function(skillId){
        var sk=hs.skills[skillId]||{};
        var cards=sk.cards||[];
        var augs=sk.augments||[];
        var inner="";
        if(cards.length){
          inner=cards.map(function(c){
            return augCardHtml(c,{effects:augCardEffectsForSkill(c,skillId),compact:true,noDesc:true});
          }).join("");
          skillHtml+='<div class="planner-skill"><div class="planner-skill-name">'+esc(sk.skillZh||skillId)+'</div>'+
            '<div class="aug-cards">'+inner+'</div></div>';
        }else if(augs.length){
          /* 兼容：无 cards 时回退旧的平铺 augments */
          inner=augs.map(function(ag){
            return '<div class="planner-aug-row"><span class="aug-label">'+augLabelHtml(ag)+'</span><span class="aug-v">'+esc(augValJoin(ag))+'</span></div>';
          }).join("");
          skillHtml+='<div class="planner-skill"><div class="planner-skill-name">'+esc(sk.skillZh||skillId)+'</div>'+
            '<div class="aug-rows">'+inner+'</div></div>';
        }
      });
    }
    html+=(skillHtml||'<p class="muted">该英雄暂无技能强化数据。</p>')+'</div>';

    /* g. 装备强化（通用）— 实测 */
    var items=A.items||[];
    html+='<div class="planner-group">'+plannerGroupTitle("装备强化（通用）","measured",items.length||"")+
      '<p class="planner-hint">通用装备强化，数值来自解包数据；卡名为按效果字段整理。</p>';
    if(items.length){
      html+='<div class="aug-grid">'+items.map(function(it){return augCardHtml(it);}).join("")+'</div>';
    }else{
      html+='<p class="muted">暂无装备强化数据。</p>';
    }
    html+='</div>';

    /* h. 结尾说明 */
    html+='<p class="planner-note">以上为启发式整理，仅供参考，非官方最优解；推断 / 存疑项已单独标注，请结合实战、队友与掉落自行取舍。</p>';

    out.innerHTML=html;
    /* 交互：商店候选物品打开装备详情；纪念品打开纪念品详情 */
    out.querySelectorAll(".planner-item").forEach(function(el){
      el.addEventListener("click",function(){ openPoolItem(el.getAttribute("data-key")); });
    });
    out.querySelectorAll(".planner-relic[data-relic]").forEach(function(el){
      el.addEventListener("click",function(){ openRelic(el.getAttribute("data-relic")); });
    });
  }

  var plannerState={heroKey:null};
  function renderPlanner(){
    var sel=document.getElementById("planHero");
    var out=document.getElementById("plannerOut");
    if(!sel||!out) return;
    var HD=window.HERO_DATA||{};
    var keys=Object.keys(HD);
    if(!keys.length){ out.innerHTML='<div class="empty">暂无英雄数据。</div>'; return; }
    if(!plannerState.heroKey || !HD[plannerState.heroKey]) plannerState.heroKey=keys[0];
    if(!sel.dataset.init){
      renderHeroAvatars(sel, keys, plannerState.heroKey, function(k){plannerState.heroKey=k; renderPlannerFor(k);});
      sel.dataset.init="1";
    }
    renderPlannerFor(plannerState.heroKey);
  }

  /* ---------- 启动 ---------- */
  function init(){
    renderHeroes(); renderBosses(); renderLadder(); renderEventNpcs(); renderTarot();
    renderAugments();
    renderTagFilters(window.RELIC_DATA||[]);
    renderRelics();
    renderItems();
    renderEnemyAccordion();
    updateBossSpotlight();
    setupEnemyControls();
    setupNav(); setupReveal(); setupRelicControls(); setupItemControls(); setupEnemyModal(); setupHeroModal(); setupRelicModal(); setupItemModal();
    renderPlanner();
    setTimeout(function(){document.querySelectorAll("[data-reveal]").forEach(function(e){e.classList.add("in");});},1200);
  }
  if(document.readyState==="loading") document.addEventListener("DOMContentLoaded",init);
  else init();
})();
