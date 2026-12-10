/* ============ 迷乱奇境 · 机制手册 交互与数据 ============ */
(function () {
  "use strict";

  /* ---------- 缓存失效工具（图片版本化，按文件内容哈希） ---------- */
  function assetVer(u){
    if(!u) return u;
    if(/^(https?:|data:|\/\/)/.test(u)) return u;
    if(/[?&]v=/.test(u)) return u;
    var map=window.ASSET_HASH||{};
    var key=u.replace(/^\.?\/+/,""); // 归一化开头的 ./ 或 /
    var h=map[key];
    if(!h) return u;
    return u+(u.indexOf("?")<0?"?":"&")+"v="+h;
  }
  function bustImgs(root){
    (root||document).querySelectorAll("img[src]").forEach(function(i){
      var s=i.getAttribute("src");
      var n=assetVer(s);
      if(n&&n!==s) i.setAttribute("src",n);
    });
  }

  /* ---------- 数据 ---------- */
  var HEROES = [
    ["军团指挥官","Legion Commander","legion_commander"],["森海飞霞","Hoodwink","hoodwink"],["琼英碧灵","Muerta","muerta"],
    ["工程师","Techies","techies"],["凯","Kez","kez"],["剧毒术士","Venomancer","venomancer"],["朗戈","Largo","largo"],
    ["贝格至友","Bex","bex"],["破晓辰星","Dawnbreaker","dawnbreaker"],["电炎绝手","Snapfire","snapfire"],["米拉娜","Mirana","mirana"],["莉娜","Lina","lina"],["水晶室女","Crystal Maiden","crystal_maiden"],
    ["火枪","Sniper","sniper"],["伐木机","Shredder","shredder"],["矮人直升机","Gyrocopter","gyrocopter"],["巨魔战将","Troll Warlord","troll_warlord"],
    ["昆卡","Kunkka","kunkka"],["黑暗贤者","Dark Seer","dark_seer"],["斧王","Axe","axe"],["虚无之灵","Void Spirit","void_spirit"],
    ["祈求者","Invoker","invoker"],["玛西","Marci","marci"],["天穹守望者","Arc Warden","arc_warden"],["戴泽","Dazzle","dazzle"],
    ["裂魂人","Spirit Breaker","spirit_breaker"],["熊战士","Ursa","ursa"],["神谕者","Oracle","oracle"],["光之守卫","Keeper of the Light","keeper_of_the_light"],
    ["风行者","Windrunner","windrunner"],["玛尔斯","Mars","mars"]
  ];

  /* ---------- 强制英雄顺序（site/data_hero_order.js） ---------- */
  /* 按 window.HERO_ORDER 中的索引排序；未列出的英雄排最后 */
  function heroRank(key){
    var order=window.HERO_ORDER||[];
    var i=order.indexOf(key);
    return i<0?1e9:i;
  }
  /* 返回按 heroRank 升序排列的 key 副本，不修改入参 */
  function sortHeroKeys(keys){
    return (keys||[]).slice().sort(function(a,b){return heroRank(a)-heroRank(b);});
  }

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
  /* 强化稀有度档（官方配色见 augment_details.css）。数值数组 4 档=普通/罕见/稀有/传说；远古为第5档，按等差外推：末档+(末档-前一档)。 */
  var AUG_TIERS=[
    {name:"普通",cls:"aug-r-0",idx:0},
    {name:"罕见",cls:"aug-r-1",idx:1},
    {name:"稀有",cls:"aug-r-2",idx:2},
    {name:"传说",cls:"aug-r-3",idx:3},
    {name:"远古",cls:"aug-r-4",idx:3,ext:true}
  ];
  function fmtAugN(e,n){ var k=augKind(e); if(k==="pct_reduce"){ if(!isFinite(n)||n===0)return "0"; return (n<0?String(n):"-"+n)+"%"; } if(k==="pct"){ if(n===0)return "0"; return n+"%"; } return String(n); }
  function augExtrap(e){ var v=e.v||[]; var a=Number(v[3]), b=Number(v[2]); if(!isFinite(a)||!isFinite(b)) return "—"; return fmtAugN(e, a+(a-b)); }
  function augTierPresent(effs){
    var t=AUG_TIERS.filter(function(t){
      return (effs||[]).some(function(e){ var arr=e.v||[]; var idx=t.ext?3:t.idx; var v=arr[idx]; return v!=null && v!=="" && Number(v)!==0; });
    });
    return t.length?t:[AUG_TIERS[2]];
  }
  function augTableHtml(effs){
    var tiers=augTierPresent(effs);
    var head='<tr><th>项目</th>'+tiers.map(function(t){return '<th class="'+t.cls+'">'+t.name+'</th>';}).join("")+'</tr>';
    var rows=(effs||[]).map(function(e){
      return '<tr><td class="augtable-k">'+augLabelHtml(e)+'</td>'+tiers.map(function(t){
        var s;
        if(t.ext){ s=augExtrap(e); }
        else { var v=(e.v||[])[t.idx]; s=(v==null||v===''||Number(v)===0)?'—':augVal(e,t.idx); }
        return '<td class="'+t.cls+'">'+esc(s)+'</td>';
      }).join('')+'</tr>';
    }).join("");
    return '<table class="augtable"><thead>'+head+'</thead><tbody>'+rows+'</tbody></table>';
  }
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
    var sortedHeroes=HEROES.slice().sort(function(a,b){return heroRank(a[2])-heroRank(b[2]);});
    var html=sortedHeroes.map(function(h){return chip(h[0],h[1],h[2],false);}).join("");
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
  var itemState={q:"",heroKey:null,showUnverified:false};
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
      /* 紧凑卡片：只保留真实标签（剔除「被动」与「已禁用」状态），最多 3 个 */
      var chips=(r.tags||[]).filter(function(t){return t!=="被动";}).slice(0,3).map(function(t){
        return '<span class="rtag'+(t==="已禁用"?" rtag-disabled":"")+'">'+esc(t)+'</span>';
      }).join("");
      return '<article class="relic relic--compact" data-key="'+esc(r.k)+'" style="--accent:'+relicAccent(r.cost)+'">'+
        '<div class="relic-head">'+
          '<div class="relic-ico-wrap"><img class="relic-ico" src="'+esc(r.icon||"")+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'"></div>'+
          '<div class="relic-titlewrap"><h4>'+esc(r.zh)+'</h4>'+
            (chips?'<div class="relic-tags">'+chips+'</div>':'')+
          '</div>'+
          '<span class="cost" data-tier="'+esc(r.cost)+'">'+(r.cost?("¥"+r.cost):"—")+'</span>'+
        '</div>'+
        '</article>';
    }).join("");
    grid.querySelectorAll(".relic").forEach(function(el){
      el.addEventListener("click",function(){openRelic(el.getAttribute("data-key"));});
    });
  }

  /* 纪念品结构化弹窗 */
  /* 纪念品 → 可获取英雄：按 ITEM_POOLS 各英雄的 souvenirs/flex 反查 */
  function relicHeroSection(r){
    var pools=window.ITEM_POOLS||[];
    if(!pools.length) return "";
    var H=window.HERO_DATA||{};
    var seen={}, list=[];
    pools.forEach(function(p){
      var arr=dedupeRelics((p.souvenirs||[]).concat(p.flex||[]));
      for(var i=0;i<arr.length;i++){
        if(relicFromPoolKey(arr[i])===r.k){ if(!seen[p.key]){seen[p.key]=1; list.push({key:p.key, zh:p.zh});} break; }
      }
    });
    list.sort(function(a,b){ return heroRank(a.key)-heroRank(b.key); });
    function avatar(x){
      var key=x.key||"", zh=x.zh||(H[key]&&H[key].zh)||key, portrait=(H[key]&&H[key].portrait)||"";
      var initial=zh?zh.slice(0,1):"";
      return '<span class="hp-avatar" title="'+esc(zh)+'">'+
        (portrait?'<img src="'+esc(portrait)+'" alt="" loading="lazy" onerror="this.style.display=\'none\'">':'')+
        '<i class="hp-ph">'+esc(initial)+'</i></span>';
    }
    var suffix;
    if(!list.length) suffix="（所有英雄均可获得）";
    else if(list.length===pools.length) suffix="（所有英雄 "+list.length+" 位）";
    else suffix="（共 "+list.length+" 位）";
    var row=list.length?('<div class="hp-row">'+list.map(avatar).join("")+'</div>'):"";
    return '<div class="modal-sec relic-hero-sec"><div class="modal-sec-title">可获取英雄'+suffix+'</div>'+row+'</div>';
  }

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
      /* 按卡分组：每张卡一个小标题，下面为该卡的多行 effect（按实际有值的稀有度档动态列）*/
      augHtml=cards.map(function(c){
        var pool=poolChip(c.pool);
        var effs=(c.effects||[]);
        var body=effs.length
          ? augTableHtml(effs)
          : '<p class="aug-empty">无具体数值（仅机制/描述）</p>';
        return '<div class="aug-cardgroup">'+
          '<div class="aug-cardgroup-title" title="名称按效果整理，非官方词缀名">'+unlocMark(c.name||c.key||"强化")+pool+'</div>'+
          body+
        '</div>';
      }).join("");
    } else if(augs.length){
      augHtml=augTableHtml(augs);
    } else {
      augHtml='<p class="modal-empty">无强化条目</p>';
    }
    var augSec='<div class="modal-sec"><div class="modal-sec-title">强化（按稀有度档，仅显示实际有值的档）</div>'+augHtml+'<p class="aug-note">※ 稀有度档按官方配色：普通/罕见/稀有/传说/远古；「—」表示该档不生效。远古为第 5 档，数值按前四档等差外推（末档+(末档−前一档)）。卡名按效果字段整理，非游戏官方词缀名。</p></div>';
    var bindParts='';
    if(r.relicHero){
      /* RelicHero 仅为关联英雄/技能来源/主题，非获取限定（实测 side_gunner 并不限定） */
      bindParts+='<p class="modal-related">关联英雄（技能来源，非限定）：<b>'+esc(r.hardHero||r.hero||r.relicHero)+'</b>';
      if(!isSelectableHero(r.relicHero)) bindParts+='（非本模式可选，仅主题）';
      bindParts+='</p>';
    }else if(r.bindHero){
      bindParts+='<p class="modal-related">相关纪念品（推断，据描述，非获取限定）：<b>'+esc(r.bindHeroZh||r.hero||r.bindHero)+'</b></p>';
    }
    var heroSec=relicHeroSection(r);
    var src='<div class="modal-sec"><div class="modal-sec-title">来源</div><p class="modal-text">门奖 / Crumpy（纪念品商人）/ 限时特惠 / 英雄纪念品池 获得（非购买获得）</p>'+bindParts+'</div>';
    m.innerHTML='<div class="modal-card" role="dialog" aria-modal="true">'+
      '<button class="modal-close" id="relicClose" aria-label="关闭">✕</button>'+
      head+heroSec+effect+base+augSec+src+'</div>';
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
  };
  function sourceBadges(it){
    var srcs=(it.sources||[]).slice();
    if(!srcs.length) return "";
    return srcs.map(function(s){
      var cls=SOURCE_CLASS[s]||"std";
      var label=s;
      if(s==="英雄商店候选"){ var n=(it.heroPool||[]).length; if(n) label="英雄商店候选 ×"+n; }
      return '<span class="src-badge" data-src="'+esc(cls)+'">'+esc(label)+'</span>';
    }).join("");
  }

  /* 装备简卡：只显示物品图标（按原图比例 contain）+ 中文名称（一行省略），其余信息仅在弹窗中展示 */
  /* 装备镶孔数：整条合成树上的每个散件各贡献 1 孔（图纸/卷轴不计，重复散件按数量计；阿哈利姆魔晶无孔） */
  var SOCKET_MEMO={}, SOCKET_INDEX=null;
  function socketIndex(){ if(!SOCKET_INDEX){ SOCKET_INDEX={}; (window.ITEM_DATA||[]).forEach(function(x){SOCKET_INDEX[x.key]=x;}); } return SOCKET_INDEX; }
  function socketCountKey(k){
    if(SOCKET_MEMO[k]!=null) return SOCKET_MEMO[k];
    var it=socketIndex()[k], n;
    if(!it){ n=(String(k).indexOf('item_recipe_')===0)?0:1; SOCKET_MEMO[k]=n; return n; }
    var rec=it.recipe||[];
    if(!rec.length){ n=(k==='item_aghanims_shard')?0:1; SOCKET_MEMO[k]=n; return n; }
    SOCKET_MEMO[k]=0; /* 防环 */
    n=0; rec[0].forEach(function(c){ n+=socketCountKey(c.key); });
    SOCKET_MEMO[k]=n; return n;
  }
  function itemSocketCount(it){ return (it&&it.key)?socketCountKey(it.key):0; }
  function socketBadgeHtml(it){
    var n=itemSocketCount(it);
    if(!n) return '';
    return '<span class="socket-badge" title="镶孔 '+n+'"><img src="assets/ui/socket.png" alt=""><b>'+n+'</b></span>';
  }
  function itemCard(it){
    return '<article class="item-card item-card--dense" data-key="'+esc(it.key)+'" title="'+esc(it.zh)+'">'+
      '<div class="ic-fig"><img class="ic-img" src="'+esc(it.icon||"")+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'+socketBadgeHtml(it)+'</div>'+
      '<div class="ic-name">'+esc(it.zh)+'</div>'+
    '</article>';
  }

  /* 英雄池里的基础 / 古董物品卡：同样仅图标+名称，点击打开该物品详情弹窗 */
  function heroPoolCard(pit,kind){
    var idx=heroPoolCard._idx||(heroPoolCard._idx=itemIndex());
    var it=idx[pit.key];
    var icon=pit.icon||(it&&it.icon)||"";
    var zh=pit.zh||(it&&it.zh)||pit.key;
    return '<article class="item-card item-card--dense item-card--icononly" data-key="'+esc(pit.key)+'" data-pool-item="1" title="'+esc(zh)+'">'+
      '<div class="ic-fig"><img class="ic-img" src="'+esc(icon)+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'+socketBadgeHtml(it||{key:pit.key})+'</div>'+
    '</article>';
  }

  /* 限时特惠：折扣来自 dark_carnival_game_mode.vdata 的 m_flLimitedTimeOfferPriceDiscount = 20（%） */
  var LIMITED_DISCOUNT=20;
  var LIMITED_TOOLS=[{key:"item_dark_carnival_socket_tool_upgrade",zh:"强化升级工具",cost:1500,
    icon:"assets/items/item_dark_carnival_socket_tool_upgrade.png",desc:"点击选择一个要升级的强化，将其提升 1 级稀有度。"},
    {key:"item_dark_carnival_socket_tool_cleanse",zh:"强化净化工具",cost:1000,
    icon:"assets/items/item_dark_carnival_socket_tool_cleanse.png",desc:"点击选择一个邪异强化进行净化：普通强化失去邪异效果，纯粹的邪异强化会被摧毁。"}];
  function limitedNow(cost){ var c=Number(cost); return (isFinite(c)&&c>0)?Math.round(c*(100-LIMITED_DISCOUNT)/100):null; }
  function limitedPriceHtml(cost){
    var c=Number(cost), n=limitedNow(c);
    if(!isFinite(c)||!n) return '';
    return '<div class="limited-price"><span class="lp-now">¥'+n+'</span></div>';
  }
  function limitedItemCard(it){
    return '<article class="item-card limited-card" data-key="'+esc(it.key)+'" title="'+esc(it.zh)+'">'+
      '<div class="ic-fig"><img class="ic-img" src="'+esc(it.icon||"")+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'+socketBadgeHtml(it)+'</div>'+
      '<div class="ic-name">'+esc(it.zh)+'</div>'+limitedPriceHtml(it.cost)+'</article>';
  }
  function limitedRelicCard(raw){
    var idx=limitedRelicCard._idx||(limitedRelicCard._idx=relicIndex());
    var r=idx[relicFromPoolKey(raw)];
    if(!r) return "";
    var base=relicPoolCard(raw); if(!base) return "";
    var n=limitedNow(r.cost); if(!n) return base;
    return base.replace(/<span class="cost"[^>]*>[^<]*<\/span>/,'<span class="cost" data-tier="'+esc(r.cost)+'">¥'+n+'</span>');
  }
  function limitedToolCard(t){
    return '<article class="item-card limited-card limited-tool" data-tool="1" title="'+esc(t.zh)+'：'+esc(t.desc)+'">'+
      '<div class="ic-fig"><img class="ic-img" src="'+esc(t.icon)+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'"></div>'+
      '<div class="ic-name">'+esc(t.zh)+'</div>'+limitedPriceHtml(t.cost)+'</article>';
  }
  function relicGroupHtml(title,count,gridHtml,sub,gridClass){
    return '<div class="item-group">'+
      '<div class="item-group-head"><h3>'+esc(title)+'</h3>'+
        '<span class="item-group-count">'+count+' 件</span>'+
        (sub?'<span class="item-group-sub">'+esc(sub)+'</span>':'')+
      '</div>'+
      (gridHtml?'<div class="relic-grid'+(gridClass?' '+gridClass:'')+'">'+gridHtml+'</div>':'<p class="modal-empty">暂无</p>')+
    '</div>';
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
    var chips=(r.tags||[]).filter(function(t){return t!=="被动" && t!=="纪念品";}).slice(0,3).map(function(t){
      return '<span class="rtag'+(t==="已禁用"?" rtag-disabled":"")+'">'+esc(t)+'</span>';
    }).join("");
    return '<article class="relic relic--compact" data-relic="'+esc(r.k)+'" style="--accent:'+relicAccent(r.cost)+'">'+
      '<div class="relic-head">'+
        '<div class="relic-ico-wrap"><img class="relic-ico" src="'+esc(r.icon||"")+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'"></div>'+
        '<div class="relic-titlewrap"><h4>'+esc(r.zh)+'</h4>'+
          (chips?'<div class="relic-tags">'+chips+'</div>':'')+
        '</div>'+
        '<span class="cost" data-tier="'+esc(r.cost)+'">'+(r.cost?("¥"+r.cost):"—")+'</span>'+
      '</div></article>';
  }

  function dedupeRelics(arr){
    var seen={}, out=[];
    (arr||[]).forEach(function(raw){var k=relicFromPoolKey(raw); if(!seen[k]){seen[k]=1;out.push(raw);}});
    return out;
  }

  function itemGroupHtml(title,count,gridHtml,sub,dense,gridClass){
    return '<div class="item-group">'+
      '<div class="item-group-head"><h3>'+esc(title)+'</h3>'+
        '<span class="item-group-count">'+count+' 件</span>'+
        (sub?'<span class="item-group-sub">'+esc(sub)+'</span>':'')+
      '</div>'+
      (gridHtml?'<div class="item-grid'+(dense?' item-grid--dense':'')+(gridClass?' '+gridClass:'')+'">'+gridHtml+'</div>':'<p class="modal-empty">暂无</p>')+
    '</div>';
  }

  function renderItemHeroView(){
    var wrap=document.getElementById("itemHeroGroups");
    if(!wrap) return;
    var pools=window.ITEM_POOLS||[];
    if(!pools.length){ wrap.innerHTML='<div class="empty">暂无英雄物品池数据。</div>'; return; }
    var key=itemState.heroKey, p=null;
    for(var i=0;i<pools.length;i++){ if(pools[i].key===key){ p=pools[i]; break; } }
    if(!p){
      var _order=window.HERO_ORDER||[], _def=null;
      for(var oi=0;oi<_order.length;oi++){
        for(var pi=0;pi<pools.length;pi++){ if(pools[pi].key===_order[oi]){ _def=pools[pi]; break; } }
        if(_def) break;
      }
      p=_def||pools[0];
      itemState.heroKey=p.key;
    }
    var basics=(p.items||[]).map(function(it){return heroPoolCard(it,"基础物品");}).join("");
    var antiques=(p.antiques||[]).map(function(it){return heroPoolCard(it,"古董");}).join("");
    var relicKeys=dedupeRelics((p.souvenirs||[]).concat(p.flex||[]));
    /* 排序与「纪念品」模块保持一致：按 RELIC_DATA 的原始顺序 */
    var _ridx={}; (window.RELIC_DATA||[]).forEach(function(r,i){_ridx[r.k]=i;});
    relicKeys.sort(function(a,b){var ka=relicFromPoolKey(a),kb=relicFromPoolKey(b);return (_ridx[ka]==null?1e9:_ridx[ka])-(_ridx[kb]==null?1e9:_ridx[kb]);});
    var relics=relicKeys.map(relicPoolCard).filter(Boolean).join("");
    var limItems=(window.ITEM_DATA||[]).filter(function(it){return (it.sources||[]).indexOf("限时特惠（全英雄）")>=0;});
    var limCards=limItems.map(limitedItemCard).join("");
    var limRelics=relicKeys.map(limitedRelicCard).filter(Boolean).join("");
    var limTools=LIMITED_TOOLS.map(limitedToolCard).join("");
    var limTotal=limItems.length+relicKeys.length+LIMITED_TOOLS.length;
    wrap.innerHTML=
      itemGroupHtml("物品池",(p.items||[]).length,basics,"",true)+
      itemGroupHtml("古董池",(p.antiques||[]).length,antiques,"",true)+
      '<div class="item-group limited-pool-group"><div class="item-group-head"><h3>限时特惠池</h3>'+
        '<span class="item-group-count">'+limTotal+' 件</span>'+
        '<span class="item-group-sub">所有英雄共享 · 折扣 -'+LIMITED_DISCOUNT+'%</span></div>'+
        '<div class="limited-stack">'+
          '<div class="item-grid limited-grid limited-equip">'+limCards+'</div>'+
          '<div class="relic-grid limited-grid limited-relics">'+limRelics+'</div>'+
          '<div class="item-grid limited-grid limited-tools">'+limTools+'</div>'+
        '</div></div>'+
      '<div class="item-group"><div class="item-group-head"><h3>纪念品候选池</h3><span class="item-group-count">'+relicKeys.length+' 件</span></div>'+
      (relics?'<div class="relic-grid">'+relics+'</div>':'<p class="modal-empty">暂无</p>')+'</div>';
    wrap.querySelectorAll(".item-card, .relic").forEach(function(el){
      if(el.getAttribute("data-tool")){
        return; /* 强化升级工具：无独立详情弹窗 */
      }else if(el.getAttribute("data-relic")){
        el.addEventListener("click",function(){openRelic(el.getAttribute("data-relic"));});
      }else{
        el.addEventListener("click",function(){openPoolItem(el.getAttribute("data-key"));});
      }
    });
  }

  /* 官网商店分类分组顺序（与 raw/datafeed/itemscategory.json 一致） */
  var SHOP_GROUP_ORDER=["基础分类","合成分类","古董","其它"];
  var SHOP_CAT_ORDER={
    "基础分类":["消耗品","属性","装备","其它","神秘商店"],
    "合成分类":["配件","辅助","法器","防具","兵刃","宝物"],
    "古董":["古董"],
    "其它":["未分类"]
  };

  /* 装备 «全部图鉴»：按 item.shopGroup / item.shopCat 分组，渲染高密度图标网格 */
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
    var unvLabel=document.getElementById("itemUnverifiedCount");
    if(unvLabel) unvLabel.textContent=unvN;
    var q=itemState.q.trim().toLowerCase();
    var list=data.filter(function(it){
      if(it.unverified && !itemState.showUnverified) return false;
      if(!q) return true;
      var hay=[it.zh||"",it.en||"",it.key||""].join(" ");
      (it.stats||[]).forEach(function(s){hay+=" "+(s.l||"")+" "+(s.v||"");});
      (it.recipe||[]).forEach(function(r){hay+=" "+(r.zh||r.key||"");});
      (it.sources||[]).forEach(function(s){hay+=" "+s;});
      hay+=" "+(it.desc||"")+" "+(it.shopGroup||"")+" "+(it.shopCat||"");
      return hay.toLowerCase().indexOf(q)>=0;
    });
    if(count) count.textContent="显示 "+list.length+" / "+data.length+" 件装备";
    if(empty) empty.hidden=list.length>0;

    /* 多列布局：每列一个类别，图标竖向堆叠；古董列最左；消耗品独立一列；各列等宽铺满 */
    var byCat={};
    list.forEach(function(it){ var c=it.shopCat||"其它"; (byCat[c]=byCat[c]||[]).push(it); });
    var ORDER=["古董","消耗品","属性","装备","神秘商店","配件","辅助","法器","防具","兵刃","宝物","其它"];
    var cols=ORDER.filter(function(c){return byCat[c]&&byCat[c].length;});
    Object.keys(byCat).forEach(function(c){ if(cols.indexOf(c)<0 && byCat[c].length) cols.push(c); });
    var html='<div class="item-cols">'+cols.map(function(c){
      var arr=byCat[c];
      return '<div class="item-col"><div class="item-col-head">'+esc(c)+'<span class="item-col-n">'+arr.length+'</span></div>'+
        arr.map(function(it){return heroPoolCard(it);}).join("")+'</div>';
    }).join("")+'</div>';
    grid.innerHTML=html;
    grid.querySelectorAll(".item-card").forEach(function(el){
      el.addEventListener("click",function(){openItem(el.getAttribute("data-key"));});
    });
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
      var keys=sortHeroKeys(pools.map(function(p){return p.key;}));
      if(!itemState.heroKey){
        var _def=null, _order=window.HERO_ORDER||[];
        for(var oi=0;oi<_order.length;oi++){ if(keys.indexOf(_order[oi])>=0){ _def=_order[oi]; break; } }
        itemState.heroKey=_def||keys[0];
      }
      renderHeroAvatars(box, keys, itemState.heroKey, function(k){itemState.heroKey=k;renderItemHeroView();});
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
  /* 合成树（上级/下级）：仅当存在上级或下级时才显示；不显示「本品」行 */
  function recipeTreeSection(it){
    var idx=itemIndex();
    function chip(o){
      var has=!!idx[o.key];
      var ico=o.icon?('<img class="rt-ico" src="'+esc(o.icon)+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'):'<span class="rt-ico"></span>';
      var inner=ico+'<span class="rt-name">'+esc(o.zh||o.key||"")+'</span>';
      if(has){ return '<button type="button" class="rt-item" data-rtkey="'+esc(o.key)+'">'+inner+'</button>'; }
      return '<span class="rt-item rt-disabled" title="图鉴未收录：'+esc(o.zh||o.key||"")+'">'+inner+'</span>';
    }
    function joinChips(arr){ return arr.map(chip).join('<span class="rt-arrow">+</span>'); }
    /* 图纸 chip：配方（不是物品），不可点击；图标右下角叠加图纸售价角标 */
    function recipeChipHtml(rc){
      if(!rc) return "";
      var hasCost=(rc.cost!==null && rc.cost!==undefined && rc.cost!=="");
      var priceTxt=hasCost?(rc.cost===0?"0":("¥"+rc.cost)):"";
      var badge=hasCost?('<span class="rc-price">'+esc(priceTxt)+'</span>'):"";
      var zh=rc.zh||"图纸";
      var title=zh+(hasCost?("　图纸售价 "+rc.cost):"　图纸售价未知");
      return '<span class="rc-recipe" role="img" aria-label="'+esc(title)+'" title="'+esc(title)+'">'+
        '<span class="rc-recipe-ico"><img src="'+esc(rc.icon||"")+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'+badge+'</span>'+
        '<span class="rt-name">'+esc(zh)+'</span></span>';
    }
    var parents=it.parents||[];
    var children=it.children||[];
    var rc=it.recipeChip||null;
    // 上级、下级、图纸都没有 → 整块不显示（返回空字符串）
    if(!parents.length && !children.length && !rc){ return ""; }
    var rows=[];
    // 上级（可合成为）
    if(parents.length){
      rows.push('<div class="rt-row"><span class="rt-label">上级<br><em>可合成为</em></span><div class="rt-chips">'+joinChips(parents)+'</div></div>');
    }
    // 下级（合成材料）：多套配方按"方案N"分组，否则单行；图纸 chip 追加在材料之后
    if(children.length || rc){
      var rec=it.recipe||[];
      var rcSep=(children.length&&rc)?'<span class="rt-arrow">+</span>':"";
      var down;
      if(rec.length>1){
        down='<div class="rt-down rt-down-alts">'+rec.map(function(alt,i2){
          var arr=(Array.isArray(alt)?alt:[alt]);
          return '<div class="rt-alt"><span class="rt-alt-label">方案 '+(i2+1)+'</span><span class="rt-chips">'+joinChips(arr)+'</span></div>';
        }).join("")+(rc?('<div class="rt-alt"><span class="rt-alt-label">图纸</span><span class="rt-chips">'+recipeChipHtml(rc)+'</span></div>'):"")+'</div>';
      }else if(rec.length===1){
        var arr1=(Array.isArray(rec[0])?rec[0]:[rec[0]]);
        down='<div class="rt-down"><div class="rt-chips">'+joinChips(arr1)+((arr1.length&&rc)?'<span class="rt-arrow">+</span>':"")+recipeChipHtml(rc)+'</div></div>';
      }else{
        down='<div class="rt-down"><div class="rt-chips">'+joinChips(children)+rcSep+recipeChipHtml(rc)+'</div></div>';
      }
      rows.push('<div class="rt-row"><span class="rt-label">下级<br><em>合成材料</em></span>'+down+'</div>');
    }
    return '<div class="modal-sec"><div class="modal-sec-title">合成树（上级/下级）</div>'+
      '<div class="recipe-tree">'+rows.join("")+'</div></div>';
  }

  /* 所属英雄池：用英雄头像图标展示该物品所在英雄商店候选池（基础池 / 古董池），不显示英雄名称文字 */
  function heroPoolSection(it){
    var hp=it.heroPool||[];
    if(!hp.length) return "";
    var h='<div class="modal-sec hero-pool-sec"><div class="modal-sec-title">所属英雄池</div>';
    var H=window.HERO_DATA||{};
    function avatar(x){
      var key=(x&&x.key)||"";
      var zh=(x&&x.zh)||(H[key]&&H[key].zh)||key||"";
      var portrait=(H[key]&&H[key].portrait)||"";
      var initial=zh?zh.slice(0,1):"";
      return '<span class="hp-avatar" title="'+esc(zh)+'">'+
        (portrait?'<img src="'+esc(portrait)+'" alt="" loading="lazy" onerror="this.style.display=\'none\'">':'')+
        '<i class="hp-ph">'+esc(initial)+'</i></span>';
    }
    function poolRank(x){ return heroRank((x&&x.key)||""); }
    var basics=hp.filter(function(x){return x.group==="基础";}).sort(function(a,b){return poolRank(a)-poolRank(b);});
    var antiques=hp.filter(function(x){return x.group==="古董";}).sort(function(a,b){return poolRank(a)-poolRank(b);});
    function group(label,arr){
      if(!arr.length) return "";
      return '<div class="hp-group"><span class="hp-group-label">'+esc(label)+'（'+arr.length+'）</span>'+
        '<div class="hp-row">'+arr.map(avatar).join("")+'</div></div>';
    }
    h+=group("基础池",basics)+group("古董池",antiques);
    return h+'</div>';
  }
  function openItem(key, override){
    var it=override||null;
    if(!it){
      var list=window.ITEM_DATA||[];
      for(var i=0;i<list.length;i++){ if(list[i].key===key){ it=list[i]; break; } }
    }
    var m=document.getElementById("itemModal"); if(!m||!it) return;
    var q=qualityZh(it.quality);
    var catBadge=(it.category&&it.category!=="标准物品")?'<span class="cat-badge" data-cat="'+esc(it.category)+'">'+esc(it.category)+'</span>':'';
    var limited=(it.sources&&it.sources.indexOf("限时特惠（全英雄）")>=0)?'<span class="limit-badge">限时特惠</span>':'';
    var head='<div class="im-head">'+
      '<div class="im-icowrap"><img class="im-ico" src="'+esc(it.icon||"")+'" alt="" onerror="this.style.visibility=\'hidden\'"></div>'+
      '<div class="im-title"><h3>'+esc(it.zh)+(it.en?'<span class="rm-en">'+esc(it.en)+'</span>':'')+'</h3>'+
        '<div class="im-meta">'+limited+catBadge+
          (q?'<span class="quality-badge">'+esc(q)+'</span>':'')+
          '<span class="cost item-cost">'+(it.cost?("¥"+it.cost):"—")+'</span></div></div></div>';
    var heroPool=heroPoolSection(it);
    var tree=recipeTreeSection(it);
    var desc=(it.desc&&String(it.desc).trim())?('<div class="modal-sec"><div class="modal-sec-title">描述</div>'+
      '<p class="modal-text">'+esc(it.desc)+'</p></div>'):'';
    var stats=(it.stats&&it.stats.length)?('<div class="modal-sec"><div class="modal-sec-title">属性（被动）</div>'+kvHtml(it.stats)+'</div>'):'';
    var active='';
    if(it.active && it.activeInfo && it.activeInfo.length){
      active='<div class="modal-sec"><div class="modal-sec-title">主动</div>'+kvHtml(it.activeInfo)+'</div>';
    }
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
    var upgrade=upParts.length?('<div class="modal-sec"><div class="modal-sec-title">升级</div>'+upParts.join("")+'</div>'):'';
    m.innerHTML='<div class="modal-card" role="dialog" aria-modal="true">'+
      '<button class="modal-close" id="itemClose" aria-label="关闭">✕</button>'+
      head+heroPool+tree+upgrade+desc+stats+active+'</div>';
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
  /* ---------- 搜索历史（纪念品 / 装备共用同一套逻辑） ---------- */
  var SEARCH_HISTORY_MAX=8;
  var SEARCH_HISTORY_DEBOUNCE=800;
  function searchHistoryLoad(key){
    try{
      var raw=window.localStorage.getItem(key);
      if(!raw) return [];
      var arr=JSON.parse(raw);
      return Array.isArray(arr)?arr.filter(function(x){return typeof x==="string"&&x; }):[];
    }catch(e){ return []; }
  }
  function searchHistorySave(key,arr){
    try{ window.localStorage.setItem(key,JSON.stringify(arr)); }catch(e){}
  }
  /* opts: { inputId, containerId, storageKey, onSelect(word) } */
  function setupSearchHistory(opts){
    var input=document.getElementById(opts.inputId);
    var box=document.getElementById(opts.containerId);
    if(!input||!box) return;
    var history=searchHistoryLoad(opts.storageKey);
    var timer=null;
    function render(){
      if(!history.length){ box.hidden=true; box.innerHTML=""; return; }
      box.hidden=false;
      box.innerHTML='<span class="search-history-label">搜索记录：</span>'+
        history.map(function(w){
          return '<button type="button" class="search-history-chip" data-word="'+esc(w)+'">'+esc(w)+'</button>';
        }).join("")+
        '<button type="button" class="search-history-clear" data-clear="1">清除</button>';
    }
    function add(word){
      word=(word||"").replace(/\s+/g," ").trim();
      if(!word) return;
      var idx=history.indexOf(word);
      if(idx>=0) history.splice(idx,1);
      history.unshift(word);
      if(history.length>SEARCH_HISTORY_MAX) history=history.slice(0,SEARCH_HISTORY_MAX);
      searchHistorySave(opts.storageKey,history);
      render();
    }
    box.addEventListener("click",function(e){
      var clearBtn=e.target.closest?e.target.closest("[data-clear]"):null;
      if(clearBtn){ history=[]; searchHistorySave(opts.storageKey,history); render(); return; }
      var chip=e.target.closest?e.target.closest(".search-history-chip"):null;
      if(!chip) return;
      var word=chip.getAttribute("data-word")||"";
      if(!word) return;
      input.value=word;
      add(word);
      if(opts.onSelect) opts.onSelect(word);
    });
    input.addEventListener("input",function(){
      if(timer) clearTimeout(timer);
      timer=setTimeout(function(){ timer=null; add(input.value); },SEARCH_HISTORY_DEBOUNCE);
    });
    input.addEventListener("keydown",function(e){
      if(e.key==="Enter"){
        if(timer){ clearTimeout(timer); timer=null; }
        add(input.value);
      }
    });
    render();
  }

  function setupItemControls(){
    var s=document.getElementById("itemSearch");
    if(s){s.addEventListener("input",function(){itemState.q=s.value;renderItemAllView();});}
    var unused=document.getElementById("itemShowUnverified");
    if(unused){unused.addEventListener("change",function(){itemState.showUnverified=unused.checked;renderItemAllView();});}
    setupSearchHistory({inputId:"itemSearch",containerId:"itemSearchHistory",storageKey:"dc_item_search_history",onSelect:function(w){itemState.q=w;renderItemAllView();}});
  }

  /* ---------- 顶栏 / 滚动 ---------- */
  function setupNav(){
    var nav=document.getElementById("nav");
    var menuBtn=document.getElementById("menuBtn");
    if(menuBtn){menuBtn.addEventListener("click",function(){nav.classList.toggle("open");});}
    nav.querySelectorAll("a").forEach(function(a){a.addEventListener("click",function(){nav.classList.remove("open");});});

    var sections=Array.prototype.slice.call(document.querySelectorAll("section[id]"));
    var links={};
    nav.querySelectorAll("a").forEach(function(a){var href=a.getAttribute("href")||""; if(href.charAt(0)==="#") links[href.slice(1)]=a;});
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
    setupSearchHistory({inputId:"relicSearch",containerId:"relicSearchHistory",storageKey:"dc_relic_search_history",onSelect:function(w){relicState.q=w;renderRelics();}});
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
        augHtml='<div class="hm-augs"><div class="rp-title">可用强化（按稀有度档）</div>'+
          cards.map(function(c){
            var effs=(c.effects||[]);
            return '<div class="aug-cardgroup"><div class="aug-cardgroup-title">'+unlocMark(c.name||c.key||"强化")+poolChip(c.pool)+'</div>'+
              (effs.length?augTableHtml(effs):'<p class="aug-empty">无具体数值</p>')+'</div>';
          }).join("")+'</div>';
      }else if(augs.length){
        augHtml='<div class="hm-augs"><div class="rp-title">可用强化（按稀有度档）</div>'+augTableHtml(augs)+'</div>';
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
    /* 纪念品分组：RelicHero 仅为关联英雄/技能来源/主题（非获取限定），与描述推断一并归入"相关纪念品" */
    var RD=window.RELIC_DATA||[];
    var relatedRelics=RD.filter(function(r){ return (r.relicHero && r.relicHero===key) || (!r.relicHero && r.bindHero===key); });
    var souv=(window.AUGMENT_DATA&&window.AUGMENT_DATA.souvenirs)||{};
    var abilNames=(d.abilities||[]).map(function(a){return a.n;}).filter(function(n){return !!n;});
    function oneRelic(r){
      var tagBits=(r.tags||[]).map(function(t){return '<span class="chip">'+esc(t)+'</span>';});
      if(r.restrict==="Melee") tagBits.push('<span class="hm-relic-limit">近战限定</span>');
      else if(r.restrict==="Ranged") tagBits.push('<span class="hm-relic-limit">远程限定</span>');
      var tagsHtml=tagBits.length?'<div class="hm-relic-tags">'+tagBits.join("")+'</div>':'';
      /* RelicHero 仅为关联英雄/技能来源/主题，非获取限定 */
      var assocHtml='';
      if(r.relicHero){
        assocHtml='<div class="hm-relic-assoc">关联英雄（技能来源，非限定）：<b>'+esc(r.hardHero||r.hero||r.relicHero)+'</b></div>';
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
      /* 来源（与纪念品详情弹窗 openRelic 一致）与主动使用标记 */
      var metaBits=['来源：门奖 / Crumpy / 限时特惠 / 英雄纪念品池'];
      if(r.activatable) metaBits.push('可主动使用');
      var metaHtml='<div class="hm-relic-meta">'+esc(metaBits.join(" · "))+'</div>';
      return '<div class="hm-relic">'+
        '<img class="hm-relic-ico" src="'+esc(r.icon||"")+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'+
        '<div class="hm-relic-body">'+
          '<div class="hm-relic-top"><b>'+esc(r.zh)+'</b>'+
            (r.en?'<span class="hm-relic-en">'+esc(r.en)+'</span>':'')+
            (r.cost?'<span class="hm-relic-cost">¥'+esc(r.cost)+'</span>':'')+'</div>'+
          tagsHtml+assocHtml+skillHtml+
          (r.desc?'<p class="hm-relic-desc">'+esc(r.desc)+'</p>':'')+
          paramsHtml+upHtml+metaHtml+
        '</div>'+
      '</div>';
    }
    var rel='<div class="hm-relics">';
    rel+='<div class="rp-title">相关纪念品（主题/来源，非限定，标【推断】）</div>'+
      '<p class="hm-relic-note">注：RelicHero 仅为关联英雄（技能来源/主题），非获取限定；无 RelicHero 的条目据技能描述推断，标【推断】。</p>'+
      (relatedRelics.length?relatedRelics.map(oneRelic).join(""):'<p class="hm-relic-empty">该英雄暂无相关纪念品</p>');
    rel+='</div>';
    var skillCount=(d.abilities||[]).length;
    var tabs='<div class="hm-tabs" role="tablist">'+
      '<button type="button" class="hm-tab active" data-tab="skills" role="tab" aria-selected="true">技能<span class="hm-tab-n">'+skillCount+'</span></button>'+
      '<button type="button" class="hm-tab" data-tab="relics" role="tab" aria-selected="false">纪念品<span class="hm-tab-n">'+relatedRelics.length+'</span></button>'+
    '</div>';
    m.innerHTML='<div class="modal-card" role="dialog" aria-modal="true">'+
      '<button class="modal-close" id="hmClose" aria-label="关闭">✕</button>'+
      '<div class="hm-head"><div class="hm-portraitwrap"><img class="hm-portrait" src="'+d.portrait+'" alt="" onerror="this.remove()"></div>'+
        '<div><h3>'+esc(d.zh)+'</h3><div class="hm-en">'+esc(d.en)+'</div></div></div>'+
      tabs+
      '<div class="hm-panel" data-panel="skills">'+note+'<div class="hm-abis">'+abs+'</div></div>'+
      '<div class="hm-panel" data-panel="relics" hidden>'+rel+'</div>'+
    '</div>';
    m.hidden=false; document.body.classList.add("modal-open");
    m.querySelectorAll('.hm-tab').forEach(function(btn){
      btn.addEventListener('click',function(){
        var t=btn.getAttribute('data-tab');
        m.querySelectorAll('.hm-tab').forEach(function(b){var on=(b===btn);b.classList.toggle('active',on);b.setAttribute('aria-selected',on?'true':'false');});
        m.querySelectorAll('.hm-panel').forEach(function(pnl){pnl.hidden = pnl.getAttribute('data-panel')!==t;});
      });
    });
    var c=document.getElementById("hmClose"); if(c) c.addEventListener("click",closeHero);
  }
  function closeHero(){var m=document.getElementById("heroModal"); if(m) m.hidden=true; document.body.classList.remove("modal-open");}
  function setupHeroModal(){
    var m=document.getElementById("heroModal"); if(!m) return;
    m.addEventListener("click",function(e){ if(e.target===m) closeHero(); });
    document.addEventListener("keydown",function(e){ if(e.key==="Escape") closeHero(); });
  }

  /* ---------- 更新记录（版本时间线） ---------- */
  /* change 文本里的装备/英雄/纪念品名称链接化：按中文名长度降序一次替换，命中段包装为 .cl-link */
  var _clNameMap=null, _clNameRe=null;
  function changelogNameIndex(){
    if(_clNameMap) return;
    _clNameMap={};
    /* 同名冲突优先级：装备 > 英雄 > 纪念品（先到先得） */
    function add(name,type,key){
      if(!name) return;
      if(!Object.prototype.hasOwnProperty.call(_clNameMap,name)) _clNameMap[name]={type:type,key:key};
    }
    (window.ITEM_DATA||[]).forEach(function(it){ add(it&&it.zh,"item",it&&it.key); });
    var H=window.HERO_DATA||{};
    Object.keys(H).forEach(function(k){ add(H[k]&&H[k].zh,"hero",k); });
    (window.RELIC_DATA||[]).forEach(function(r){ add(r&&r.zh,"relic",r&&r.k); });
    var names=Object.keys(_clNameMap).sort(function(a,b){ return b.length-a.length; });
    if(!names.length){ _clNameRe=null; return; }
    _clNameRe=new RegExp(names.map(function(n){ return n.replace(/[.*+?^${}()|[\]\\]/g,"\\$&"); }).join("|"),"g");
  }
  function changelogLinkText(text){
    var s=String(text==null?"":text);
    changelogNameIndex();
    if(!_clNameRe) return esc(s);
    var out="", last=0, m;
    _clNameRe.lastIndex=0;
    while((m=_clNameRe.exec(s))){
      if(m[0].length===0){ _clNameRe.lastIndex++; continue; }
      if(m.index>last) out+=esc(s.slice(last,m.index));
      var info=_clNameMap[m[0]];
      out+='<span class="cl-link" data-open-type="'+esc(info.type)+'" data-open-key="'+esc(info.key)+'">'+esc(m[0])+'</span>';
      last=m.index+m[0].length;
    }
    if(last<s.length) out+=esc(s.slice(last));
    return out;
  }
  function setupChangelogLinks(){
    var wrap=document.getElementById("changelogList"); if(!wrap||wrap.__clBound) return;
    wrap.__clBound=true;
    wrap.addEventListener("click",function(e){
      var t=e.target;
      while(t&&t!==wrap&&!(t.classList&&t.classList.contains("cl-link"))) t=t.parentNode;
      if(!t||t===wrap) return;
      e.stopPropagation();
      var type=t.getAttribute("data-open-type"), key=t.getAttribute("data-open-key");
      if(type==="item") openItem(key);
      else if(type==="hero") openHero(key);
      else if(type==="relic") openRelic(key);
    });
  }
  function renderChangelog(){
    var wrap=document.getElementById("changelogList"); if(!wrap) return;
    var data=(typeof window!=="undefined"&&window.CHANGELOG)?window.CHANGELOG:[];
    if(!data||!data.length){
      wrap.innerHTML='<div class="empty">暂无更新记录</div>';
      return;
    }
    wrap.innerHTML='<div class="changelog-list">'+data.map(function(c){
      var changes=(c.changes||[]).map(function(x){return '<li>'+changelogLinkText(x)+'</li>';}).join("");
      return '<article class="cl-item">'
        +'<div class="cl-card">'
          +'<div class="cl-head">'
            +'<span class="cl-ver">版本 '+esc(c.version)+'（build '+esc(c.build)+'）</span>'
            +'<time class="cl-time">'+esc(c.time)+'</time>'
          +'</div>'
          +'<div class="cl-label">'+esc(c.label)+'</div>'
          +'<ul class="cl-changes">'+changes+'</ul>'
        +'</div>'
      +'</article>';
    }).join("")+'</div>';
  }

  /* ---------- 启动 ---------- */
  function setupPointsCalc(){
    var TOTAL=146, TOTAL_GEARS=24090;
    var inp=document.getElementById("pcPoints");
    if(!inp) return;
    var cur=document.getElementById("pcCur"), used=document.getElementById("pcUsed"), need=document.getElementById("pcNeed"), tot=document.getElementById("pcTotal");
    function cogs(x){ return x*x+19*x; }
    function fmt(n){ return Math.round(n).toLocaleString("en-US"); }
    if(tot) tot.textContent=fmt(TOTAL)+" 点 · "+fmt(TOTAL_GEARS)+" 齿轮";
    function calc(){
      var x=parseInt(inp.value,10);
      if(isNaN(x)||x<0) x=0;
      if(x>TOTAL) x=TOTAL;
      var ux=cogs(x), needGears=Math.max(0, TOTAL_GEARS-ux), remainPt=TOTAL-x;
      if(cur) cur.textContent="当前点数 "+x+" / "+TOTAL;
      if(used) used.textContent=x+" 点 · "+fmt(ux)+" 齿轮";
      if(need) need.textContent=remainPt+" 点 · "+fmt(needGears)+" 齿轮";
    }
    inp.addEventListener("input",calc);
    inp.addEventListener("change",calc);
    calc();
  }

  function init(){
    renderHeroes(); renderBosses(); renderLadder(); renderEventNpcs(); renderTarot(); renderChangelog(); setupChangelogLinks();
    setupPointsCalc();
    renderAugments();
    renderTagFilters(window.RELIC_DATA||[]);
    renderRelics();
    renderItems();
    renderEnemyAccordion();
    updateBossSpotlight();
    setupEnemyControls();
    setupNav(); setupReveal(); setupRelicControls(); setupItemControls(); setupEnemyModal(); setupHeroModal(); setupRelicModal(); setupItemModal();
    setTimeout(function(){document.querySelectorAll("[data-reveal]").forEach(function(e){e.classList.add("in");});},1200);
    bustImgs(document);
    try{
      var __mo=new MutationObserver(function(muts){
        muts.forEach(function(m){
          var added=m.addedNodes;
          if(!added) return;
          for(var k=0;k<added.length;k++){
            var node=added[k];
            if(!node||node.nodeType!==1) continue;
            try{
              if(node.tagName==="IMG"){
                var s=node.getAttribute("src");
                var n=assetVer(s);
                if(n&&n!==s) node.setAttribute("src",n);
              }
              bustImgs(node);
            }catch(e){}
          }
        });
      });
      if(document.body) __mo.observe(document.body,{childList:true,subtree:true});
    }catch(e){}
  }
  if(document.readyState==="loading") document.addEventListener("DOMContentLoaded",init);
  else init();
})();
