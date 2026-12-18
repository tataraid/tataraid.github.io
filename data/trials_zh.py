"""把 wiki_trials_en.json 轉成中文試煉條件（規則翻譯；對不上的句子會列出來）"""
import json,re,sys
D=json.load(open('docs/data/tata_db.json'))
byen={t['en']:t for t in D['tatari']};byen['Humbeetle']=byen.get('Humbleetle')
zh=lambda en:(byen[en]['zh'] if en in byen and byen[en] else en)
W=json.load(open('data/wiki_trials_en.json'))
FOOD={'cookie':'餅乾','volcano pizza':'火山披薩','tempura plate':'天婦羅拼盤','bamboo stew':'竹筍燉菜','lava ramen':'熔岩拉麵','spicy soda':'辣味汽水',
 'rock sugar ring':'冰糖圈','gem taco':'寶石塔可','stone cake':'石頭蛋糕','fluff candy':'棉花糖','sunshine salad':'陽光沙拉','shaved ice':'刨冰',
 'bolt pudding':'閃電布丁','sushi skiff':'壽司船'}
EL={'Water':'水','Fire':'火','Grass':'草','Rock':'岩','Lightning':'電'}
def food(s):
  k=s.lower().strip().rstrip('s')
  if k.endswith('stew'):k='bamboo stew'
  for a,b in FOOD.items():
    if k.startswith(a) or a.startswith(k):return f'{b}（{s.strip()}）'
  return s
def n(x):return x.replace(',','')
def num(x):
  v=int(n(x));return f'{v:,}'
EV=[ # (regex, 中文)
 (r'Feed (?:this Tatari|\w+) to increase stats? 3 times?(?:\(s\))?','餵食提升能力 3 次'),
 (r'(?:Feed|Raise) this Tatari to B (?:quality|Quality|Tier)','餵食到 B 評級'),
 (r'Feed Borelord to increase stats 3 times','餵食提升能力 3 次（wiki 原文如此，可能其實是餵到 B 評級）'),
 (r'Shoot ([\d,]+) pinballs','射出 {0} 顆彈珠'),(r'Launch ([\d,]+) pinballs or unlock (\w+)\'s codex','射出 {0} 顆彈珠，或解鎖{T1}的圖鑑'),
 (r'(?:In Island Gold ?[Rr]ush,? )?[Uu]se ([\d,]+) energy drinks','海島奪金用掉 {0} 瓶能量飲料'),
 (r'(?:In Island Gold ?[Rr]ush,? )?[Uu]se [Ee]nergy [Dd]rinks? x([\d,]+)','海島奪金用掉 {0} 瓶能量飲料'),
 (r'In Island Gold ?[Rr]ush,? use energy drinks x([\d,]+)','海島奪金用掉 {0} 瓶能量飲料'),
 (r'Play (?:Snowboard Sprint/)?Marathon Party(?:/Raft Race)? \((?:[Uu]se )?(?:x([\d,]+) |)(?:skateboards?|boards)(?: x([\d,]+))?\) or Cozy Farm \((?:[Uu]se )?(?:x([\d,]+) |)[Ff]ertilizer(?: x([\d,]+))?\)','馬拉松派對／滑雪競速用掉 {0} 個滑板，或神奇農場用掉 {1} 個肥料'),
 (r'Play (?:Snowboard Sprint/)?Marathon Party(?:/Raft Race)? \((?:[Uu]se )?(?:x([\d,]+) |)(?:skateboards?|boards)(?: x([\d,]+))?\) or Fishing Contest \((?:[Uu]se )?(?:x([\d,]+) |)[Ff]ishing [Rr]ods?(?: x?([\d,]+)x?)?\)','馬拉松派對／滑雪競速用掉 {0} 個滑板，或釣魚大賽用掉 {1} 支釣竿'),
 (r'Play Fishing Contest \((?:[Uu]se )?(?:x([\d,]+) |)[Ff]ishing [Rr]ods?(?: x([\d,]+))?\) or (?:Snowboard Sprint/)?Marathon Party \((?:[Uu]se )?(?:x([\d,]+) |)(?:skateboards?|boards)(?: x([\d,]+))?\)','釣魚大賽用掉 {0} 支釣竿，或馬拉松派對／滑雪競速用掉 {1} 個滑板'),
 (r'Play Fishing Contest \((?:[Uu]se )?(?:x([\d,]+) |)[Ff]ishing [Rr]ods?(?: x([\d,]+))?\) or Zobo Shooter \((?:[Uu]se )?(?:x([\d,]+) |)[Bb]ullet [Cc]oins?(?: x([\d,]+))?\)','釣魚大賽用掉 {0} 支釣竿，或殭屍射擊用掉 {1} 枚子彈幣'),
 (r'Play Zobo Shooter \((?:[Uu]se )?(?:x([\d,]+) |)[Bb]ullet [Cc]oins?(?: x([\d,]+))?\) or Fishing Contest \((?:[Uu]se )?(?:x([\d,]+) |)[Ff]ishing [Rr]ods?(?: x([\d,]+))?\)','殭屍射擊用掉 {0} 枚子彈幣，或釣魚大賽用掉 {1} 支釣竿'),
 (r'Play (?:Snowboard Sprint/)?Marathon Party \(use x2000 boards\) or Fishing Contest \(use x2000 fertilizer\)','馬拉松派對／滑雪競速用掉 2,000 個滑板，或釣魚大賽用掉 2,000 支釣竿（wiki 原文寫肥料，應為釣竿）'),
 (r'Play Treasure Hunt \((?:[Dd]ig up )?(?:treasure x)?([\d,]+)(?: treasure)?\) or Cozy Farm \((?:[Uu]se )?(?:x([\d,]+) |)[Ff]ertilizer(?: x([\d,]+))?\)','尋寶挖開 {0} 格寶藏，或神奇農場用掉 {1} 個肥料'),
 (r'Clear Chapter (\d+), Stage (\d+)','通關第 {0} 章第 {1} 關'),
 (r'Reach difficulty (\d+) in any Boss Challenge','任一首領挑戰達到難度 {0}'),
 (r'Own 24-[Ss]tar (\w+) Tatari x(\d)','持有 {1} 隻 24 星{E0}系塔塔'),
 (r'Own 5 (\w+) Badges','取得 5 個{E0}系徽章'),
 (r'Obtain (\d+) more Tatari Wishboxes ?','再取得 {0} 個塔塔願望盒'),
 (r'Obtain (\d+) cards from card packs','從卡包取得 {0} 張卡'),
 (r'Obtain (\d+) more Glitter Fruit','再取得 {0} 個閃光果實'),
 (r'In Horde Invasion, upgrade (\w+) to Lvl\.? (\d) or above for a total of (\d+) times?(?:\(s\))?','臭潮來襲中把{T0}升到 {1} 級以上，累計 {2} 次'),
 (r'Repel (\d+) Zobo waves in Horde Invasion','臭潮來襲擊退 {0} 波殭屍'),
 (r'Bring (\w+) to Horde Invasion (\d+) times','帶{T0}參加臭潮來襲 {1} 次'),
 (r'Deal ([\d,]+) damage with Fire Tatari in Horde Invasion','臭潮來襲用火系塔塔造成 {0} 傷害'),
 (r'(?:Defeat|Kill) (\d+) Zobos while clearing stages','推關時擊倒 {0} 隻殭屍'),
 (r'Defeat (\d+) enemies in Island Goldrush','海島奪金擊倒 {0} 個敵人'),
 (r'Initiate or join (\d+) rally attacks in Island Gold ?[Rr]ush','海島奪金發起或參加 {0} 次集結攻擊'),
 (r'Use (\w+) to clear (\d+) stages','用{T0}通關 {1} 關'),
 (r'Use (\w+) and (\w+) on the same team to clear (\d+) stages','{T0}和{T1}同隊通關 {2} 關'),
 (r'Clear (\d+) stages with (\w+) and (\w+) together','{T1}和{T2}同隊通關 {0} 關'),
 (r'Attempt Boss Challenge (\d+) times','挑戰首領 {0} 次'),
 (r'Land (\d+) pinballs in the Star Slot','彈珠打進 Star Slot {0} 次'),
 (r'Obtain (?:Shield x(\d+)|(\d+) shield) via [Pp]inball','彈珠台取得 {0} 個護盾'),
 (r'Obtain ([\d,]+) Energy Drinks via pinball','彈珠台取得 {0} 瓶能量飲料'),
 (r'Harvest (\d+) pinballs from pinball trees','從彈珠樹收成 {0} 顆彈珠'),
 (r'Purchase any (\d+) buildings','購買任意 {0} 棟建築'),
 (r'Log in for (\d) days in a row','連續登入 {0} 天'),
 (r'In Tatari Catcher, capture (\d+) Tatari','塔塔捕手中捕捉 {0} 隻塔塔'),
 (r'(?:Finish crafting|Craft) (\d+) Bento\(s\) at the Bento Maker','便當機做出 {0} 個便當'),
 (r'Spend (\d+) Silver Bricks','花掉 {0} 個銀磚'),
 (r'Obtain (?:another|1 more) (\w+)(?: Tatari)? x?1?(?: via any means)?','再取得 1 隻{T0}'),
 (r'Obtain (\w+) x1','再取得 1 隻{T0}'),
 (r'Obtain (\d+) more Popa Tatari via any means','再取得 {0} 隻聽天鼠系列塔塔'),
 (r'Obtain Clucky or Roost x(\d+) via any method','取得{TClucky}或{TRoost}共 {0} 隻'),
 (r'Obtain a total of (\d+) of the following foods: Cookies, Rock Sugar Rings, Gem Tacos, or Stone Cakes \(any combination\)','取得 {0} 個指定食物（餅乾、冰糖圈、寶石塔可、石頭蛋糕任意組合）'),
 (r'Feed (?:\w+ )?any (\d+) food items','餵任意食物 {0} 次'),
 (r'Feed (\w+) ([A-Z][\w ]+?) x(\d+)$','餵{F1} {2} 個'),
 (r'Feed (?:\w+ )?x?(\d+) ([A-Z][\w ]+?)s?$','餵{F1} {0} 個'),
 (r'Feed (\w+) (\d+) ([\w ]+?)s?$','餵{F2} {1} 個'),
 (r'Feed (\d+) ([\w ]+?)s?$','餵{F1} {0} 個'),
 (r'Feed Souphog Lava Ramen x1, Spicy Soda x1, and Cookie x1','餵熔岩拉麵、辣味汽水、餅乾各 1 個'),
 (r'TBA','（wiki 尚未補上）'),
]
SPLIT=re.compile(r'(?<=[.!])\s+|\s+(?=(?:Play |Use Energy|In Island|In Horde|In Tatari|Own |Shoot |Feed \d|Obtain |Launch |Initiate |Repel |Deal ))')
FLAV=re.compile(r"^(Show 'em|Show them|Get inspired|Protect our|They love|May justice|Money can|Get closer|Give \w+ a|Revamp|Hug a|Easy peasy|Become|Time for|Bring your|Let their|Instant fluff|It's Hothog|Gotta eat|Dolphie's|Cavyzap wants|Drown those|Get new|to have a bunny)",re.I)
def tr_sentence(s):
  s=s.strip().rstrip('.').strip()
  for rx,out in EV:
    m=re.fullmatch(rx,s)
    if m:
      g=[x for x in m.groups()]
      def rep(mm):
        k=mm.group(1)
        if k.isdigit():v=g[int(k)];return num(v) if v and re.fullmatch(r'[\d,]+',v) else (v or '')
        if k[0]=='T' and k[1:].isdigit():return zh(g[int(k[1:])])
        if k[0]=='T':return zh(k[1:])
        if k[0]=='E':return EL.get(g[int(k[1:])],g[int(k[1:])])
        if k[0]=='F':return food(g[int(k[1:])])
      # 處理 (x2000 boards)/(boards x2000) 兩種位置：把成對的 None 合併
      if '{1}' in out and len(g)==4:g=[g[0] or g[1],g[2] or g[3]]
      if 'Treasure' in rx and len(g)==3:g=[g[0],g[1] or g[2]]
      if 'shield' in rx and len(g)==2:g=[g[0] or g[1]]
      return re.sub(r'\{(\w+)\}',rep,out)
  return None
out={};bad=[]
for en,v in W.items():
  if en=='_source':continue
  stars,to,txt=v
  txt=re.sub(r"to have a bunny party!","",txt).replace("Lvl. ","Lvl ")
  parts=[p for p in SPLIT.split(txt) if p and p.strip(' .')]
  tasks=[]
  for p in parts:
    p=p.strip()
    if FLAV.match(p) or not p.strip(' .!'):continue
    p=re.sub(r"[.!]?\s*(Show 'em who's boss|Show them the power of Azure Flare|Protect our home|Get inspired|They love to stick together|May justice overcome fear|Money can fall from trees after all|Get closer to nature|Give Skinklet a hiding spot|Revamp your Camp|Hug a Zobo today|Easy peasy|Become unstoppable|Become a master chef|Become the ultimate Tachelin chef|Time for a glow-up|Time for some courage|Time for a status check|Bring your Camp to life|Let their souls flourish|Instant fluff boost|It's Hothog's favorite|Gotta eat|Dolphie's in a great mood today|Cavyzap wants to feel safe|Drown those Zobos in slobber|Get new converts|Revamp the camp)!?$","",p)
    r=tr_sentence(p)
    if r is None:bad.append((en,p))
    tasks.append(r or p)
  sid=byen[en]['id'] if en in byen and byen[en] else en.lower()
  st=stars.replace('bronze stars','銅星').replace('silver stars','銀星').replace('silver moons','銀月').replace('iridescent moons','彩月').replace(' stars',' 星').replace('copies','隻')
  st=re.sub(r'(\d+) (銅星|銀星|銀月|彩月)',r'\1 \2',st)
  out[sid]={'to':byen[to]['id'] if to in byen and byen[to] else to.lower(),'unlock':st,'tasks':tasks}
STARONLY={'zapup':('zapooch','1 星'),'clucky':('cluckeroo','4 星'),'cindermunk':('embertail','4 星'),'shellshy':('boldclaw','6 星'),'capywata':('capypapa','4 星'),'sparkrow':('scorchwing','5 星'),'solpear':('pearpair','6 星'),'mudrump':('rockhog','5 星'),'wobbler':('boltskipper',''),'dozy':('snoozebo','')}
for k,(to,st) in STARONLY.items():out.setdefault(k,{'to':to,'unlock':st,'tasks':[],'note':'升星即可進化，沒有任務'+('' if st else '（星數以遊戲內為準）')})
out['zenscarab']['note']='wiki 寫 18 星解鎖，同階其他塔塔都是 36 星，可能是 wiki 筆誤'
for b in bad:print('UNMATCHED',b)
json.dump(out,open('data/evo_trials.json','w'),ensure_ascii=False,indent=1)
print(len(out),'steps')
