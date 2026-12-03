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
    {tier:"Joker", cn:"鬼牌", color:"#66d0ff", mod:"关卡结束后冷却不再刷新、神龛不回满血；敌人更强，邪异敌人更常见。"},
    {tier:"Jester", cn:"弄臣", color:"#a768ff", mod:"开始出现负面邪异强化；敌人更强，邪异敌人更常见。"},
    {tier:"Harlequin", cn:"丑角", color:"#ff7ab6", mod:"木偶王更强；敌人极强，邪异敌人极常见。"},
    {tier:"Puppet King", cn:"木偶王", color:"#ff9a3d", mod:"邪异敌人出现频率翻倍；敌人异常强大。"},
    {tier:"Insanity", cn:"疯狂", color:"#ff3d8b", mod:"每次胜利后难度无限递增，敌人强到无法理解。"}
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
    ["克伦皮 Crumpy","纪念品商：稀有/传奇纪念品强化、随机纪念品、以物换物。"],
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
    wrap.innerHTML=LADDER.map(function(r,i){
      return '<div class="rung" style="--accent:'+r.color+'">'+
        '<div class="tier"><b>'+(i+1)+' · '+esc(r.cn)+'</b><span>'+esc(r.tier)+'</span></div>'+
        '<p class="mod">'+esc(r.mod)+'</p></div>';
    }).join("");
  }

  /* ---------- 渲染事件 NPC ---------- */
  function renderEventNpcs(){
    var wrap=document.getElementById("eventNpcGrid"); if(!wrap) return;
    wrap.innerHTML=EVENT_NPCS.map(function(n){
      return '<div class="npc"><b>'+esc(n[0])+'</b><p>'+esc(n[1])+'</p></div>';
    }).join("");
  }

  /* ---------- 渲染塔罗 ---------- */
  function renderTarot(){
    var wrap=document.getElementById("tarotGrid"); if(!wrap) return;
    wrap.innerHTML=TAROT.map(function(t){
      return '<div class="tarot"><div class="tn">'+esc(t[0])+'</div><div class="te">'+esc(t[1])+'</div></div>';
    }).join("");
  }

  /* ---------- 渲染纪念品（可筛选） ---------- */
  var relicState={q:"",tag:"全部",hideDisabled:false};
  function relicAccent(cost){return {"5200":"#ffcf6b","4400":"#ff3d8b","4000":"#a768ff","3600":"#3ee0cf"}[cost]||"#3ee0cf";}

  function allTags(data){
    var set={};
    data.forEach(function(r){r.tags.forEach(function(t){set[t]=(set[t]||0)+1;});});
    return Object.keys(set).sort(function(a,b){return set[b]-set[a];});
  }

  function renderTagFilters(data){
    var wrap=document.getElementById("tagFilters"); if(!wrap) return;
    var tags=["全部"].concat(allTags(data));
    wrap.innerHTML=tags.map(function(t){
      return '<button class="tf'+(t===relicState.tag?" active":"")+'" data-tag="'+esc(t)+'">'+esc(t)+'</button>';
    }).join("");
    wrap.querySelectorAll(".tf").forEach(function(btn){
      btn.addEventListener("click",function(){
        relicState.tag=btn.getAttribute("data-tag");
        wrap.querySelectorAll(".tf").forEach(function(b){b.classList.toggle("active",b===btn);});
        renderRelics();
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
      if(relicState.tag!=="全部" && r.tags.indexOf(relicState.tag)<0) return false;
      if(q){
        var hay=(r.zh+" "+r.en+" "+(r.desc||"")+" "+r.tags.join(" ")).toLowerCase();
        if(hay.indexOf(q)<0) return false;
      }
      return true;
    });
    if(count) count.textContent="显示 "+list.length+" / "+data.length+" 件纪念品";
    if(empty) empty.hidden=list.length>0;
    grid.innerHTML=list.map(function(r){
      var params=(r.params||[]).map(function(p){
        return '<span class="pv"><b>'+esc(p.l)+'</b>'+esc(p.v)+'</span>';
      }).join("");
      return '<article class="relic" style="--accent:'+relicAccent(r.cost)+'">'+
        (r.disabled?'<span class="disabled-badge">已禁用</span>':'')+
        '<div class="relic-head">'+
          '<div class="relic-ico-wrap"><img class="relic-ico" src="'+esc(r.icon)+'" alt="" loading="lazy" onerror="this.remove()"></div>'+
          '<div class="relic-titlewrap"><h4>'+esc(r.zh)+'<small>'+esc(r.en)+'</small></h4>'+
            '<div class="relic-tags">'+r.tags.map(function(t){return '<span class="rtag">'+esc(t)+'</span>';}).join("")+'</div></div>'+
          '<span class="cost" data-tier="'+esc(r.cost)+'">'+(r.cost?("¥"+r.cost):"—")+'</span>'+
        '</div>'+
        '<p class="relic-desc">'+esc(r.desc||"（暂无描述）")+'</p>'+
        (params?'<div class="relic-params"><div class="rp-title">详细参数</div><div class="rp-grid">'+params+'</div></div>':'')+
        '<div class="relic-more">▾ 点击展开详细参数</div>'+
        '</article>';
    }).join("");
    grid.querySelectorAll(".relic").forEach(function(el){
      el.addEventListener("click",function(){el.classList.toggle("open");});
    });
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
    },{threshold:0.12});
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
  function openHero(key){
    var m=document.getElementById("heroModal"); if(!m) return;
    var d=heroMeta(key);
    var abs=(d.abilities||[]).map(function(a){
      var ic=a.icon?'<img src="'+a.icon+'" alt="" loading="lazy" onerror="this.style.visibility=\'hidden\'">'
                    :'<span class="abi-l">'+esc((a.n||"?").charAt(0))+'</span>';
      return '<div class="hm-abi"><div class="hm-abi-ic">'+ic+'</div><div class="hm-abi-tx"><b>'+esc(a.n)+'</b><p>'+a.d+'</p></div></div>';
    }).join("");
    var note=(d.abilities&&d.abilities.length)?"":'<p class="hm-note">该英雄在本模式沿用基础技能，暂无专属改动记录。</p>';
    var rel=(d.relics&&d.relics.length)?'<div class="hm-relics"><div class="rp-title">专属纪念品</div>'+d.relics.map(function(r){return '<span class="pv"><b>'+esc(r)+'</b></span>';}).join("")+'</div>':"";
    m.innerHTML='<div class="modal-card" role="dialog" aria-modal="true">'+
      '<button class="modal-close" id="hmClose" aria-label="关闭">✕</button>'+
      '<div class="hm-head"><div class="hm-portraitwrap"><img class="hm-portrait" src="'+d.portrait+'" alt="" onerror="this.remove()"></div>'+
        '<div><h3>'+esc(d.zh)+'</h3><div class="hm-en">'+esc(d.en)+'</div><div class="hm-sub">本模式中重做 / 使用的技能</div></div></div>'+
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

  /* ---------- 启动 ---------- */
  function init(){
    renderHeroes(); renderBosses(); renderLadder(); renderEventNpcs(); renderTarot();
    renderTagFilters(window.RELIC_DATA||[]);
    renderRelics();
    setupNav(); setupReveal(); setupRelicControls(); setupHeroModal();
  }
  if(document.readyState==="loading") document.addEventListener("DOMContentLoaded",init);
  else init();
})();
